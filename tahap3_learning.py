#!/usr/bin/env python3
"""
Tahap 3 — Persamaan fitur & regresi logistik.

    python tahap3_learning.py

Input : data/latih/<nama>_s<sesi>_<relax|grip>.csv  (dari rekam_data.py)
Output: model.json  (b0, w, mu, sigma, zc_thr, ...) untuk tahap 4
        figures/tahap3_*.png  (sebaran fitur, korelasi, confusion matrix)
        saran ambang fallback Arduino (TH_ON / TH_OFF)

Validasi (jujur):
  - CV  : hanya data sesi 1, tiap rekaman dipotong 5 blok berurutan dan blok
          dipakai sebagai grup (GroupKFold) -> jendela yang tumpang tindih tidak
          bocor ke data uji.
  - Sesi kedua: latih di SEMUA sesi 1, uji di SEMUA sesi 2 (elektroda dipasang ulang).
  - Pembanding: ambang tunggal MAV (ambang dipilih dari sesi 1, diuji di sesi 2).
Model akhir untuk tahap 4 dilatih ulang dengan semua sesi.

Catatan penjelasan (ditambahkan):
  - Fitur per jendela (urutan ec.FEATURE_NAMES): MAV, RMS, WL, ZC
    (indeks 0 = MAV dipakai untuk pembanding ambang tunggal).
  - Fitur distandarisasi (mu, sigma dari data latih) sebelum masuk regresi
    logistik, sehingga besar bobot antar-fitur bisa dibandingkan langsung.
  - Keputusan: P(grip) > 0,6 -> grip, P < 0,4 -> relax (zona 0,4-0,6 dipakai
    sebagai histeresis di tahap 4 supaya keluaran tidak berkedip).
  - Di tahap 4 keputusan masih melewati voting berturut-turut dan jeda 0,5 s
    setelah ganti keadaan.
"""
import json
import os
import sys

import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import GroupKFold

import emg_common as ec

# Jumlah blok berurutan per rekaman, sekaligus jumlah lipatan (fold) CV.
# Alasan memakai blok (bukan acak): jendela dibuat dengan geser (STEP) < panjang
# jendela (WIN), jadi jendela bertetangga saling tumpang tindih dan nilai
# fiturnya hampir identik. Kalau dipecah acak per jendela, jendela "kembaran"
# bisa jatuh satu di data latih dan satu di data uji -> akurasi tampak jauh
# lebih tinggi dari aslinya (data leakage). Dengan blok berurutan, semua jendela
# yang berdekatan tetap berada di sisi yang sama.
N_BLOCKS = 5

# Pengali ambang zero-crossing (ZC). Ambang = ZC_K x simpangan baku sinyal
# terfilter saat rileks. ZC hanya dihitung bila lompatan sinyal melewati nol
# DAN lebih besar dari ambang, supaya derau kecil di sekitar nol tidak ikut
# terhitung sebagai persilangan. Nilai 3.0 = sekitar 3 sigma: derau rileks
# (kira-kira berdistribusi normal) hampir semuanya berada di bawah ambang,
# sedangkan sinyal otot saat genggam jauh lebih besar. Jika terlalu kecil ->
# ZC rileks ikut naik oleh derau; jika terlalu besar -> ZC genggam ikut hilang.
ZC_K = 3.0          # ambang ZC = ZC_K x simpangan baku sinyal terfilter saat rileks (sesi 1)


def build(recs, zc_thr):
    """Ubah daftar rekaman jadi matriks fitur per jendela.

    Return: X (fitur), y (1=grip, 0=relax), sesi, block (ID grup untuk
    GroupKFold), nama.
    """
    X, y, sesi, block, nama = [], [], [], [], []
    for r in recs:
        yf, _ = ec.filter_offline(r["raw"])
        # buang bagian awal/akhir rekaman (transien filter & gerakan awal/akhir)
        trim = int(ec.TRIM_S * ec.FS)
        yf = yf[trim:len(yf) - trim]
        F = ec.window_features(yf, zc_thr)
        n = len(F)
        X.append(F)
        y += [1 if r["label"] == "grip" else 0] * n
        sesi += [r["sesi"]] * n
        nama += [r["nama"]] * n
        # bagi jendela rekaman ini menjadi N_BLOCKS blok berurutan (0..N_BLOCKS-1);
        # ID blok unik per (nama, sesi, label, blok) dipakai sebagai grup CV
        blk = np.minimum(np.arange(n) * N_BLOCKS // max(n, 1), N_BLOCKS - 1)
        block += [f"{r['nama']}_s{r['sesi']}_{r['label']}_b{b}" for b in blk]
    return np.vstack(X), np.array(y), np.array(sesi), np.array(block), np.array(nama)


def fit(X, y):
    """Standarisasi fitur lalu latih regresi logistik (C=1.0, regularisasi L2).

    mu/sigma disimpan bersama bobot karena tahap 4 harus memakai standarisasi
    yang sama persis saat prediksi real-time.
    """
    mu, sd = X.mean(0), X.std(0) + 1e-12      # 1e-12 menghindari pembagian nol
    clf = LogisticRegression(C=1.0, max_iter=1000).fit((X - mu) / sd, y)
    return dict(b0=float(clf.intercept_[0]), w=clf.coef_[0].tolist(),
                mu=mu.tolist(), sigma=sd.tolist())


def predict(X, m):
    """Probabilitas P(grip) tiap jendela memakai model dict `m`."""
    return np.array([ec.p_grip(x, m) for x in X])


def mav_threshold_fit(mav, y):
    """Cari ambang MAV tunggal dengan akurasi terbaik (pembanding sederhana).

    Semua nilai MAV unik dicoba sebagai kandidat ambang; dipilih yang
    akurasinya tertinggi pada data yang diberikan (sesi 1).
    """
    cands = np.unique(mav)
    accs = [np.mean((mav > c) == y) for c in cands]
    return float(cands[int(np.argmax(accs))])


def plot_cm(ax, cm, title):
    ax.imshow(cm, cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, cm[i, j], ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=12)
    ax.set_xticks([0, 1], ["relax", "grip"]); ax.set_yticks([0, 1], ["relax", "grip"])
    ax.set_xlabel("Prediksi"); ax.set_ylabel("Sebenarnya"); ax.set_title(title, fontsize=10)


def main():
    recs = ec.load_latih()
    if not recs:
        sys.exit(f"Tidak ada file di {ec.LATIH_DIR}. Jalankan rekam_data.py dulu.")
    print("Rekaman:")
    for r in recs:
        print(f"  {os.path.basename(r['file']):30s} {len(r['raw'])/ec.FS:5.1f} s")
    s1 = [r for r in recs if r["sesi"] == 1]
    s2 = [r for r in recs if r["sesi"] == 2]
    if not s1:
        sys.exit("Butuh data sesi 1.")

    # ambang ZC dari derau rileks sesi 1
    # (buang 1 detik pertama [ec.FS sampel] karena filter masih menyesuaikan)
    relax_y = np.concatenate([ec.filter_offline(r["raw"])[0][ec.FS:] for r in s1 if r["label"] == "relax"])
    zc_thr = float(ZC_K * np.std(relax_y))
    print(f"\nAmbang ZC = {ZC_K} x std(rileks terfilter) = {zc_thr:.2f} count")

    X1, y1, _, g1, _ = build(s1, zc_thr)
    os.makedirs("figures", exist_ok=True)
    out = {}

    # ---------- CV (sesi 1, blok berurutan) ----------
    # GroupKFold: semua jendela dalam satu blok selalu masuk fold yang sama,
    # jadi tidak ada jendela tumpang tindih yang terbagi ke latih & uji.
    gkf = GroupKFold(n_splits=N_BLOCKS)
    pred_cv = np.zeros_like(y1)
    for tr, te in gkf.split(X1, y1, groups=g1):
        m = fit(X1[tr], y1[tr])
        pred_cv[te] = (predict(X1[te], m) > 0.5).astype(int)
    acc_cv = accuracy_score(y1, pred_cv)
    cm_cv = confusion_matrix(y1, pred_cv, labels=[0, 1])
    out["acc_cv"] = acc_cv

    # ---------- Sesi 2 ----------
    # Uji generalisasi: latih di semua sesi 1, uji di sesi 2 (elektroda dipasang
    # ulang), jadi lebih jujur daripada CV dalam satu sesi.
    m1 = fit(X1, y1)
    if s2:
        X2, y2, _, _, _ = build(s2, zc_thr)
        p2 = predict(X2, m1)
        acc_s2 = accuracy_score(y2, p2 > 0.5)
        cm_s2 = confusion_matrix(y2, (p2 > 0.5).astype(int), labels=[0, 1])
        # pembanding: ambang MAV tunggal dipilih di sesi 1, diuji apa adanya di sesi 2
        thr_mav = mav_threshold_fit(X1[:, 0], y1)
        acc_mav_s1 = np.mean((X1[:, 0] > thr_mav) == y1)
        acc_mav_s2 = np.mean((X2[:, 0] > thr_mav) == y2)
    else:
        print("\n(!) Belum ada data sesi 2 — akurasi sesi kedua belum bisa dihitung.")

    # ---------- Model akhir (semua sesi) ----------
    # Dilatih ulang dengan semua data; metadata (fs, win, step, filter) ikut
    # disimpan agar tahap 4 memproses sinyal dengan parameter yang sama.
    Xa, ya, _, _, _ = build(recs, zc_thr)
    mf = fit(Xa, ya)
    mf.update(zc_thr=zc_thr, fs=ec.FS, win=ec.WIN, step=ec.STEP,
              features=ec.FEATURE_NAMES,
              filter=dict(bp=[ec.BP_LOW, ec.BP_HIGH], bp_order=2 * ec.BP_ORDER,
                          notch=[ec.NOTCH_F, ec.NOTCH2_F], notch_q=ec.NOTCH_Q, env_fc=ec.ENV_FC))
    with open("model.json", "w") as f:
        json.dump(mf, f, indent=2)

    # ---------- Saran ambang fallback Arduino ----------
    mav_ard = {0: [], 1: []}
    for r in recs:
        a = ec.arduino_fallback_mav(r["raw"])[ec.FS:]          # buang 1 s awal (baseline menyesuaikan)
        mav_ard[1 if r["label"] == "grip" else 0].append(a)
    # persentil-99 rileks (batas atas derau) vs persentil-10 genggam (batas bawah
    # genggam): kalau tidak tumpang tindih, ambang bisa diletakkan di antaranya
    rel_hi = np.percentile(np.concatenate(mav_ard[0]), 99)
    grp_lo = np.percentile(np.concatenate(mav_ard[1]), 10)

    # ---------- Gambar ----------
    fig, axs = plt.subplots(1, 4, figsize=(15, 3.5))
    for k, ax in enumerate(axs):
        for lab, c, nm in [(0, "tab:blue", "relax"), (1, "tab:orange", "grip")]:
            ax.hist(Xa[ya == lab, k], bins=40, alpha=0.6, color=c, label=nm)
        ax.set_title(ec.FEATURE_NAMES[k]); ax.grid(alpha=0.3)
    axs[0].legend()
    fig.suptitle("Sebaran fitur per kelas (semua sesi)"); fig.tight_layout()
    fig.savefig("figures/tahap3_sebaran_fitur.png", dpi=150); plt.close(fig)

    corr = np.corrcoef(Xa.T)
    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    for i in range(4):
        for j in range(4):
            ax.text(j, i, f"{corr[i, j]:.2f}", ha="center", va="center", fontsize=9)
    ax.set_xticks(range(4), ec.FEATURE_NAMES); ax.set_yticks(range(4), ec.FEATURE_NAMES)
    ax.set_title("Korelasi antar-fitur"); fig.tight_layout()
    fig.savefig("figures/tahap3_korelasi_fitur.png", dpi=150); plt.close(fig)

    fig, axs = plt.subplots(1, 2 if s2 else 1, figsize=(8 if s2 else 4, 3.6))
    axs = np.atleast_1d(axs)
    plot_cm(axs[0], cm_cv, f"CV sesi 1 (blok): {acc_cv*100:.1f}%")
    if s2:
        plot_cm(axs[1], cm_s2, f"Latih s1 → uji s2: {acc_s2*100:.1f}%")
    fig.tight_layout(); fig.savefig("figures/tahap3_confusion.png", dpi=150); plt.close(fig)

    # ---------- Ringkasan ----------
    ok = lambda c: "LOLOS" if c else "BELUM"   # noqa: E731
    print("\n================ HASIL TAHAP 3 ================")
    print(f"Jendela: {ec.WIN} sampel ({ec.WIN/ec.FS*1000:.0f} ms), geser {ec.STEP} ({ec.STEP/ec.FS*1000:.0f} ms)")
    print(f"Jumlah jendela: sesi 1 = {len(y1)}, total = {len(ya)}")
    print(f"Akurasi CV (sesi 1, GroupKFold {N_BLOCKS} blok): {acc_cv*100:.1f}%   [{ok(acc_cv >= .95)} target >= 95%]")
    print("  confusion matrix [baris: relax, grip]:\n ", cm_cv.tolist())
    if s2:
        print(f"Akurasi sesi kedua (latih s1, uji s2)      : {acc_s2*100:.1f}%   [{ok(acc_s2 >= .85)} target >= 85%]")
        print("  confusion matrix:\n ", cm_s2.tolist())
        print(f"Pembanding ambang tunggal MAV > {thr_mav:.2f}: s1 {acc_mav_s1*100:.1f}%, s2 {acc_mav_s2*100:.1f}%")
    print("\nPersamaan model AKHIR (semua sesi) -> model.json:")
    w, mu, sd = mf["w"], mf["mu"], mf["sigma"]
    terms = " ".join(f"{'+' if wi >= 0 else '-'} {abs(wi):.3f}·({n}−{m:.2f})/{s:.2f}"
                     for wi, n, m, s in zip(w, ec.FEATURE_NAMES, mu, sd))
    print(f"  z = {mf['b0']:.3f} {terms}")
    print("  P(grip) = 1 / (1 + e^(−z));  grip jika P > 0,6, relax jika P < 0,4")
    print("Bobot (fitur sudah distandarisasi, jadi besarnya bisa dibandingkan):")
    for n, wi in sorted(zip(ec.FEATURE_NAMES, w), key=lambda p: -abs(p[1])):
        print(f"  {n:4s} w = {wi:+.3f}")
    print(f"  Korelasi MAV-RMS = {corr[0,1]:.2f}  (tinggi -> bobot keduanya bisa 'berbagi'/bertanda aneh)")
    print("\nSaran ambang FALLBACK Arduino (emulasi algoritma .ino):")
    print(f"  MAV rileks persentil-99 = {rel_hi:.1f}, MAV genggam persentil-10 = {grp_lo:.1f}")
    if grp_lo > rel_hi:
        # TH_ON dan TH_OFF dibuat berbeda (histeresis) supaya output tidak
        # bolak-balik saat sinyal berada dekat ambang
        th_off = rel_hi + 0.25 * (grp_lo - rel_hi)
        th_on = rel_hi + 0.75 * (grp_lo - rel_hi)
        print(f"  -> TH_ON = {th_on:.1f}, TH_OFF = {th_off:.1f}   (isi di emg_robot_hand_uts.ino)")
    else:
        print("  (!) Rileks dan genggam bertumpuk untuk ambang sederhana — perbaiki sinyal/elektroda dulu.")
    print("Gambar: figures/tahap3_sebaran_fitur.png, tahap3_korelasi_fitur.png, tahap3_confusion.png")
    print("===============================================")


if __name__ == "__main__":
    main()
