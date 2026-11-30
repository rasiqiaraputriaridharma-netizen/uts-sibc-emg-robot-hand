#!/usr/bin/env python3
"""
Rekam data latih untuk tahap 3: RILEKS 20 s lalu GENGGAM 20 s (satu perintah).

    python rekam_data.py --port COM3 --nama andi --sesi 1
    (lepas-pasang elektroda)
    python rekam_data.py --port COM3 --nama andi --sesi 2
    ... ulangi untuk anggota kedua (Rizqi).

Hasil: data/latih/<nama>_s<sesi>_relax.csv dan ..._grip.csv (kolom t,raw)
"""
import argparse
import os
import time

import numpy as np

from emg_common import FS, LATIH_DIR, SerialReader


def record(rd, seconds):
    n_target = int(seconds * FS)
    rd.ser.reset_input_buffer()
    vals, t0 = [], time.perf_counter()
    last_print = -1
    while len(vals) < n_target:
        vals += rd.read_available()
        s = int(time.perf_counter() - t0)
        if s != last_print:
            print(f"   {s:2d} s", end="\r", flush=True)
            last_print = s
    dur = time.perf_counter() - t0
    return np.array(vals[:n_target]), n_target / dur


def countdown(msg, n=3):
    for k in range(n, 0, -1):
        print(f"{msg} dalam {k}...", end="\r", flush=True)
        time.sleep(1)
    print(" " * 60, end="\r")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--nama", required=True)
    ap.add_argument("--sesi", type=int, required=True)
    ap.add_argument("--durasi", type=float, default=20.0)
    args = ap.parse_args()

    os.makedirs(LATIH_DIR, exist_ok=True)
    rd = SerialReader(args.port)
    try:
        for label, teks in [("relax", "RILEKS — tangan lemas"),
                            ("grip", "GENGGAM — kepalkan kuat & tahan")]:
            input(f"\n[{args.nama} sesi {args.sesi}] Siap {teks}? tekan Enter")
            countdown("Mulai")
            print(f">>> {teks}  ({args.durasi:.0f} s)")
            raw, fs = record(rd, args.durasi)
            fname = os.path.join(LATIH_DIR, f"{args.nama}_s{args.sesi}_{label}.csv")
            t = np.arange(len(raw)) / FS
            np.savetxt(fname, np.column_stack([t, raw]), delimiter=",",
                       header="t,raw", comments="", fmt=["%.4f", "%d"])
            x0 = raw - raw.mean()
            print(f"Tersimpan {fname} | {fs:.0f} sampel/s | RMS {np.sqrt(np.mean(x0**2)):.1f} | "
                  f"min {raw.min()} max {raw.max()} | saturasi {int(np.sum((raw<=0)|(raw>=1023)))}")
    finally:
        rd.close()
    print("\nSelesai. Kalau sesi 1: lepas elektroda, pasang ulang, lalu jalankan --sesi 2.")


if __name__ == "__main__":
    main()
