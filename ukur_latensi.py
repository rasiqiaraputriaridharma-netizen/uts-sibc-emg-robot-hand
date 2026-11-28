#!/usr/bin/env python3
"""
Ukur latensi kontraksi -> gerak servo dari video (30/60/240 fps, VFR aman).

Pemakaian:
  python ukur_latensi.py info video.mov
  python ukur_latensi.py ukur video.mov [--mulai 5] [--out hasil_custom.csv]

Tombol di mode 'ukur' (klik jendela video dulu agar fokus):
  d / a : maju / mundur 1 bingkai
  w / s : maju / mundur 10 bingkai
  e / q : maju / mundur 1 detik (pakai fps rata-rata)
  o     : tandai bingkai jari SUBJEK mulai bergerak (onset)
  p     : tandai bingkai jari SERVO mulai bergerak -> hitung 1 latensi
  u     : batalkan pengukuran terakhir (atau onset yang belum berpasangan)
  x     : selesai & simpan

Latensi = stempel waktu bingkai servo - stempel waktu bingkai onset (ms).
Stempel waktu dibaca sekali untuk semua bingkai, jadi VFR tidak jadi masalah.
"""
import argparse, csv, os, sys
import cv2
import numpy as np


def baca_timestamp(path):
    """Kembalikan (ts_ms[array], fps_meta, n_bingkai). Fallback ke i/fps bila stempel tak valid."""
    v = cv2.VideoCapture(path)
    if not v.isOpened():
        sys.exit(f"Tidak bisa membuka {path}")
    fps = v.get(cv2.CAP_PROP_FPS)
    ts = []
    while True:
        ok, _ = v.read()
        if not ok:
            break
        ts.append(v.get(cv2.CAP_PROP_POS_MSEC))
    v.release()
    ts = np.array(ts, float)
    valid = len(ts) > 2 and np.all(np.diff(ts) > 0)
    if not valid:
        print("PERINGATAN: stempel waktu bingkai tidak valid, pakai i*1000/fps.")
        ts = np.arange(len(ts)) * 1000.0 / (fps if fps > 0 else 30.0)
    return ts, fps, len(ts)


def ringkas(lat_ms, interval_ms):
    h = np.asarray(lat_ms, float)
    if len(h) == 0:
        return "Belum ada pengukuran."
    return (f"n={len(h)} | median {np.median(h):.0f} ms | rata-rata {h.mean():.0f} ms | "
            f"P95 {np.percentile(h, 95):.0f} ms | min {h.min():.0f} ms | maks {h.max():.0f} ms | "
            f"resolusi 1 bingkai = {interval_ms:.1f} ms")


def cmd_info(path):
    ts, fps, n = baca_timestamp(path)
    d = np.diff(ts)
    print(f"File           : {path}")
    print(f"fps metadata   : {fps:.3f}")
    print(f"Jumlah bingkai : {n}   Durasi: {ts[-1]/1000:.2f} s")
    print(f"fps terukur    : {1000/np.median(d):.2f} (dari median jarak bingkai {np.median(d):.2f} ms)")
    print(f"Jarak bingkai  : min {d.min():.2f} | median {np.median(d):.2f} | maks {d.max():.2f} ms")
    vfr = (d.max() - d.min()) > 0.25 * np.median(d)
    print("VFR            :", "YA, jarak bingkai tidak seragam (pakai stempel waktu, jangan i/fps)" if vfr else "tidak (seragam)")
    print("Cek: bandingkan 'fps terukur' dengan fps rekam yang kalian set di HP.")


def cmd_ukur(path, mulai, out):
    ts, fps, n = baca_timestamp(path)
    interval = float(np.median(np.diff(ts)))
    fps_eff = 1000.0 / interval
    print(f"{n} bingkai, fps terukur {fps_eff:.1f}, resolusi {interval:.1f} ms/bingkai")
    v = cv2.VideoCapture(path)
    i = int(np.searchsorted(ts, mulai * 1000.0)) if mulai else 0
    i = min(i, n - 1)
    onset = None
    rows = []  # (f_on, f_servo)

    def simpan():
        with open(out, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["no", "bingkai_onset", "bingkai_servo", "t_onset_ms", "t_servo_ms", "latensi_ms"])
            for k, (a, b) in enumerate(rows, 1):
                w.writerow([k, a, b, f"{ts[a]:.2f}", f"{ts[b]:.2f}", f"{ts[b]-ts[a]:.2f}"])

    while True:
        v.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = v.read()
        if not ok:
            i = max(0, min(i, n - 1))
            continue
        f = cv2.resize(f, None, fx=0.6, fy=0.6)
        last_lat = f" | terakhir: {ts[rows[-1][1]] - ts[rows[-1][0]]:.1f} ms" if rows else ""
        info = f"bingkai {i}/{n-1}  t={ts[i]/1000:.3f}s  onset={onset}  n={len(rows)}{last_lat}"
        cv2.putText(f, info, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4)
        cv2.putText(f, info, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.imshow("latensi", f)
        k = cv2.waitKey(0) & 0xFF
        if k == ord('d'): i = min(i + 1, n - 1)
        elif k == ord('a'): i = max(i - 1, 0)
        elif k == ord('w'): i = min(i + 10, n - 1)
        elif k == ord('s'): i = max(i - 10, 0)
        elif k == ord('e'): i = min(i + int(round(fps_eff)), n - 1)
        elif k == ord('q'): i = max(i - int(round(fps_eff)), 0)
        elif k == ord('o'):
            onset = i
        elif k == ord('p'):
            if onset is None:
                print("Tandai onset (o) dulu.")
            elif i < onset:
                print("Bingkai servo harus setelah onset.")
            else:
                lat = ts[i] - ts[onset]
                rows.append((onset, i))
                onset = None
                print(f"n={len(rows)} : {lat:.1f} ms")
                simpan()
        elif k == ord('u'):
            if onset is not None: onset = None
            elif rows: rows.pop(); simpan()
        elif k == ord('x'):
            break
    v.release(); cv2.destroyAllWindows()
    simpan()
    print(ringkas([ts[b] - ts[a] for a, b in rows], interval))
    print(f"Tersimpan: {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["info", "ukur"])
    ap.add_argument("video")
    ap.add_argument("--mulai", type=float, default=0.0, help="mulai dari detik ke-")
    ap.add_argument("--out", default=None, help="nama file output csv (opsional)")
    a = ap.parse_args()

    if a.out is None:
        nama_video = os.path.splitext(os.path.basename(a.video))[0]
        a.out = f"hasil_{nama_video}.csv"

    cmd_info(a.video) if a.mode == "info" else cmd_ukur(a.video, a.mulai, a.out)