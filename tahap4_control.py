#!/usr/bin/env python3
"""
Tahap 4 — Keputusan real-time -> servo (numpy saja, tanpa scikit-learn).

    python tahap4_control.py --port COM3
    python tahap4_control.py --port COM3 --vote 3     # lebih anti-getar, lebih lambat
    python tahap4_control.py --port COM3 --mav 3      # MODE AMBANG MAV: grip jika MAV > 3, selain itu relax

Alur tiap 50 ms: filter kausal -> fitur MAV/RMS/WL/ZC jendela 200 ms
  -> z -> P(grip) -> histeresis (P>0,6 grip, P<0,4 relax, di antaranya tetap)
  -> voting (keadaan baru harus muncul --vote kali berturut-turut)
  -> kirim S70 / S45 saat berubah + heartbeat tiap 200 ms (supaya Arduino tidak fallback).

Log: kontrol_log.csv (t, n_sampel, MAV, P, kandidat, keadaan, perintah)
Ctrl+C untuk berhenti -> ringkasan jumlah pergantian keadaan.
"""
import argparse
import csv
import json
import time
from collections import deque

import numpy as np

import emg_common as ec

ANGLE = {"relax": 45, "grip": 70}
P_ON, P_OFF = 0.6, 0.4
HEARTBEAT_S = 0.2
WARMUP_S = 1.0          # abaikan 1 s pertama (filter baru mulai -> ada lonjakan)
STATUS_S = 0.5          # tampilkan P & MAV tiap 0,5 s
BLANK_S = 0.5           # setelah ganti keadaan, tahan 0,5 s (servo bergerak -> derau)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--model", default="model.json")
    ap.add_argument("--vote", type=int, default=2, help="keputusan berturut-turut sebelum ganti keadaan")
    ap.add_argument("--log", default="kontrol_log.csv")
    ap.add_argument("--mav", type=float, default=None,
                    help="pakai ambang MAV saja (tanpa regresi logistik): grip jika MAV > nilai ini")
    args = ap.parse_args()

    model = json.load(open(args.model))
    win, step, zc_thr = model["win"], model["step"], model["zc_thr"]
    print(f"Model: b0={model['b0']:.3f}, w={np.round(model['w'], 3).tolist()}, zc_thr={zc_thr:.2f}")
    if args.mav is not None:
        print(f"MODE AMBANG MAV: grip jika MAV > {args.mav}, relax jika MAV <= {args.mav} (P hanya ditampilkan)")

    rd = ec.SerialReader(args.port)
    sf = ec.StreamFilter()
    buf = deque(maxlen=win)
    since_step = 0
    state, cand, cand_n = "relax", "relax", 0
    n_total, n_changes = 0, 0
    last_send = 0.0
    last_status = 0.0
    last_change = -10.0
    warm_n = int(WARMUP_S * ec.FS)
    t0 = time.perf_counter()
    rd.send_cmd(ANGLE[state])

    with open(args.log, "w", newline="") as fh:
        log = csv.writer(fh)
        log.writerow(["t", "n_sampel", "MAV", "P", "kandidat", "keadaan", "perintah"])
        print("Kontrol berjalan. Ctrl+C untuk berhenti.")
        try:
            while True:
                vals = rd.read_available()
                if not vals:
                    continue
                y, _ = sf.process(vals)
                for v in y:
                    buf.append(v)
                    n_total += 1
                    since_step += 1
                    if len(buf) < win or since_step < step:
                        continue
                    since_step = 0

                    feat = ec.features(np.fromiter(buf, float), zc_thr)
                    p = float(ec.p_grip(feat, model))
                    now = time.perf_counter()
                    if n_total < warm_n:                 # masa pemanasan: tetap relax
                        if now - last_send >= HEARTBEAT_S:
                            rd.send_cmd(ANGLE["relax"]); last_send = now
                        continue
                    if now - last_status >= STATUS_S:
                        last_status = now
                        bar = "#" * int(p * 20)
                        print(f"  t={now - t0:6.1f}s  P={p:4.2f} |{bar:<20s}|  MAV={feat[0]:5.2f}  "
                              f"keadaan={state.upper()}", flush=True)

                    if args.mav is not None:             # mode ambang MAV
                        want = "grip" if feat[0] > args.mav else "relax"
                    # histeresis regresi logistik
                    elif p > P_ON:
                        want = "grip"
                    elif p < P_OFF:
                        want = "relax"
                    else:
                        want = state
                    if now - last_change < BLANK_S:      # servo baru bergerak: abaikan
                        want = state
                    # voting berturut-turut
                    if want == cand:
                        cand_n += 1
                    else:
                        cand, cand_n = want, 1

                    cmd = ""
                    if cand != state and cand_n >= args.vote:
                        state = cand
                        n_changes += 1
                        last_change = now
                        rd.send_cmd(ANGLE[state]); last_send = now
                        cmd = f"S{ANGLE[state]}"
                        print(f">>> [{now - t0:7.2f} s] GANTI KE {state.upper()}  P={p:.2f}  MAV={feat[0]:.2f}")
                    elif now - last_send >= HEARTBEAT_S:
                        rd.send_cmd(ANGLE[state]); last_send = now
                        cmd = f"S{ANGLE[state]}(hb)"
                    log.writerow([f"{now - t0:.4f}", n_total, f"{feat[0]:.3f}", f"{p:.4f}",
                                  want, state, cmd])
        except KeyboardInterrupt:
            pass
        finally:
            rd.send_cmd(ANGLE["relax"])
            rd.close()

    dur = time.perf_counter() - t0
    print(f"\nSelesai. Durasi {dur:.1f} s, sampel {n_total} ({n_total/dur:.0f}/s), "
          f"pergantian keadaan {n_changes}. Log: {args.log}")


if __name__ == "__main__":
    main()