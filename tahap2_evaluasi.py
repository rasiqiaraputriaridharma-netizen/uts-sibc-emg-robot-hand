#!/usr/bin/env python3
"""
Tahap 2 - Evaluasi kuantitatif filter pada 6 sesi rekaman Tahap 1 (Bab IV.B laporan).

Menghasilkan ulang semua angka Bab IV.B:
  1) Redaman terukur 50 Hz & 100 Hz (PSD Welch, sebelum/sesudah filter)      -> Tabel IV
  2) Porsi daya pita 45-55 Hz sebelum & sesudah filter                       -> Tabel IV
  3) Median envelope rileks/genggam per sesi (margin 0,75 s di transisi)     -> Tabel IV
  4) Tunda kelompok band-pass+notch (20-40 Hz) dan envelope LP (0,5-5 Hz)
  5) Validasi filter kausal (sosfilt) terhadap filtfilt (fase-nol)
  6) Kesetaraan filter streaming (potongan acak 5-60 sampel) vs offline

Semua filter diambil dari emg_common.py, sama dengan yang dipakai Tahap 1, 3, dan 4.

Pakai:
    python tahap2_evaluasi.py                 # semua file data/tahap1_*.csv
    python tahap2_evaluasi.py data/tahap1_X.csv
Hasil juga disimpan ke figures/tahap2_evaluasi.csv
"""
import glob
import os
import sys

import numpy as np
import pandas as pd
from scipy import signal

import emg_common as ec

FS = ec.FS
MARGIN_S = 0.75                       # buang data di sekitar transisi fase (sama dengan Tahap 1)
FASE = [(0, 3, "RILEKS"), (3, 7, "GENGGAM"), (7, 10, "RILEKS")]


def tunda_kelompok_ms(sos, freqs):
    """Tunda kelompok (ms) filter SOS pada frekuensi tertentu."""
    b, a = signal.sos2tf(sos)
    _, gd = signal.group_delay((b, a), w=np.atleast_1d(freqs), fs=FS)
    return gd / FS * 1000.0


def redaman_db(f, p_sebelum, p_sesudah, f0):
    """Redaman terukur di f0: rasio PSD Welch pada 3 bin di sekitar f0."""
    k = np.argmin(np.abs(f - f0))
    sl = slice(k - 1, k + 2)
    return 10 * np.log10(p_sebelum[sl].sum() / p_sesudah[sl].sum())


def mask_bersih(t, phase, label):
    """Sampel fase `label` setelah margin 0,75 s di sekitar transisi dibuang."""
    m = np.zeros(len(t), bool)
    for a, b, _ in FASE:
        m |= (t >= a + MARGIN_S) & (t < b - MARGIN_S)
    return m & (t >= 0.5) & (phase == label)


def evaluasi_sesi(path, flt, rng):
    d = pd.read_csv(path)
    raw = d["raw"].to_numpy(float)
    t = d["t"].to_numpy(float)
    phase = d["phase"].to_numpy()
    sesi = os.path.basename(path).replace("tahap1_", "").replace(".csv", "").split("_")[-1]

    # filter kausal offline (sama persis dengan Tahap 1/3)
    y, env = ec.filter_offline(raw)

    # 1-2) redaman dan porsi dengung (PSD Welch)
    f, p_raw = signal.welch(raw - raw.mean(), fs=FS, nperseg=1024)
    _, p_y = signal.welch(y, fs=FS, nperseg=1024)
    pita = (f >= 45) & (f <= 55)

    # 3) median envelope rileks/genggam
    env_rel = np.median(env[mask_bersih(t, phase, "RILEKS")])
    env_grp = np.median(env[mask_bersih(t, phase, "GENGGAM")])

    # 5) sosfilt (kausal) vs filtfilt (fase-nol) dengan koefisien yang sama
    x0 = raw - raw[:FS].mean()
    y_ff = signal.sosfiltfilt(flt["band"], x0)
    env_ff = signal.sosfiltfilt(flt["env"], np.abs(y_ff))
    s = t >= 0.5
    kor_sinyal = np.corrcoef(y[s], y_ff[s])[0, 1]
    kor_env, tunda = 0.0, 0
    for lag in range(0, 30):                       # kompensasi tunda envelope kausal (0-58 ms)
        c = np.corrcoef(env[s][lag:], env_ff[s][:len(env_ff[s]) - lag])[0, 1]
        if c > kor_env:
            kor_env, tunda = c, lag
    rel, grp = mask_bersih(t, phase, "RILEKS"), mask_bersih(t, phase, "GENGGAM")
    rms = lambda v: np.sqrt(np.mean(v ** 2))
    rasio_sos = rms(y[grp]) / rms(y[rel])
    rasio_ff = rms(y_ff[grp]) / rms(y_ff[rel])

    # 6) streaming (potongan acak 5-60 sampel) vs offline
    sf = ec.StreamFilter(FS, offset=raw[:FS].mean())
    potongan, i = [], 0
    while i < len(raw):
        n = int(rng.integers(5, 61))
        potongan.append(sf.process(raw[i:i + n])[0])
        i += n
    selisih_stream = float(np.max(np.abs(np.concatenate(potongan) - y)))

    return dict(
        sesi=sesi,
        redaman_50Hz_dB=redaman_db(f, p_raw, p_y, 50.0),
        redaman_100Hz_dB=redaman_db(f, p_raw, p_y, 100.0),
        dengung_sebelum_pct=100 * p_raw[pita].sum() / p_raw.sum(),
        dengung_sesudah_pct=100 * p_y[pita].sum() / p_y.sum(),
        env_rileks=env_rel,
        env_genggam=env_grp,
        env_rasio=env_grp / env_rel,
        puncak_dengung_Hz=f[np.argmax(p_raw)],
        kor_sinyal_sos_ff=kor_sinyal,
        kor_env_sos_ff=kor_env,
        tunda_env_ms=tunda * 1000.0 / FS,
        rasio_rms_sos=rasio_sos,
        rasio_rms_ff=rasio_ff,
        selisih_stream_max=selisih_stream,
    )


def main():
    files = sys.argv[1:] or sorted(glob.glob(os.path.join("data", "tahap1_*.csv")))
    if not files:
        sys.exit("Tidak ada data/tahap1_*.csv. Jalankan Tahap 1 dulu (tombol 'r').")

    flt = ec.design_filters()
    rng = np.random.default_rng(0)

    # 4) tunda kelompok (tidak bergantung data)
    gd_band = tunda_kelompok_ms(flt["band"], np.linspace(20, 40, 200))
    gd_env = tunda_kelompok_ms(flt["env"], np.linspace(0.5, 5, 200))
    fr = np.linspace(40, 60, 20001)
    _, h = signal.sosfreqz(flt["notch"][:1], worN=fr, fs=FS)
    pita3 = fr[20 * np.log10(np.abs(h) + 1e-15) < -3]

    print("=== Tahap 2: evaluasi filter (Bab IV.B) ===")
    print(f"Tunda kelompok band-pass+notch 20-40 Hz : {gd_band.min():.1f}-{gd_band.max():.1f} ms "
          f"(median {np.median(gd_band):.1f} ms)  [target < 20 ms]")
    print(f"Tunda kelompok envelope LP 0,5-5 Hz     : median {np.median(gd_env):.1f} ms  [target < 20 ms]")
    print(f"Lebar pita -3 dB notch 50 Hz (Q={ec.NOTCH_Q:g}) : {pita3.min():.1f}-{pita3.max():.1f} Hz")
    for f0 in (49.8, 50.3):
        _, h0 = signal.sosfreqz(flt["band"], worN=[f0], fs=FS)
        print(f"Redaman teoretis rantai di {f0} Hz      : {-20 * np.log10(abs(h0[0])):.1f} dB")

    hasil = pd.DataFrame([evaluasi_sesi(p, flt, rng) for p in files])
    pd.set_option("display.width", 200)
    print("\nTabel IV (per sesi):")
    print(hasil[["sesi", "redaman_50Hz_dB", "redaman_100Hz_dB", "dengung_sebelum_pct",
                 "dengung_sesudah_pct", "env_rileks", "env_genggam", "env_rasio"]]
          .round(2).to_string(index=False))
    print("\nValidasi sosfilt vs filtfilt dan streaming vs offline:")
    print(hasil[["sesi", "puncak_dengung_Hz", "kor_sinyal_sos_ff", "kor_env_sos_ff", "tunda_env_ms",
                 "rasio_rms_sos", "rasio_rms_ff", "selisih_stream_max"]]
          .round(3).to_string(index=False))
    print("\nRata-rata:")
    print(hasil.drop(columns="sesi").mean().round(3).to_string())

    os.makedirs("figures", exist_ok=True)
    out = os.path.join("figures", "tahap2_evaluasi.csv")
    hasil.round(4).to_csv(out, index=False)
    print(f"\nDisimpan: {out}")


if __name__ == "__main__":
    main()
