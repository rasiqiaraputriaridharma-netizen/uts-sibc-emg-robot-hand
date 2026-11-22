#!/usr/bin/env python3
"""
Tahap 1 - Baca sinyal EMG real-time (UTS SIBC 2026)

Pakai sketch emg_robot_hand.ino (kirim "raw,avg\\n" @500 Hz, 115200 baud).

    pip install pyserial numpy matplotlib
    python tahap1_realtime_plot.py --port COM3          # Windows
    python tahap1_realtime_plot.py --port /dev/ttyACM0  # Linux/Mac
    python tahap1_realtime_plot.py --sim                # uji tanpa Arduino

Tombol di jendela plot:
    r  -> rekam 10 s terpandu: RILEKS 3 s - GENGGAM 4 s - RILEKS 3 s
          hasil: data/tahap1_<waktu>.csv + figures/tahap1_<waktu>.png
          + ringkasan RMS rileks vs genggam, saturasi, laju sampel
    f  -> ganti tampilan: TERFILTER (buang dengung 50 Hz + envelope) <-> MENTAH
    q  -> keluar
"""
import argparse
import os
import threading
import time
from collections import deque
from datetime import datetime

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

import emg_common as ec

FS_NOMINAL = 500
SHOW_S = 3
BUF_N = FS_NOMINAL * SHOW_S
REC_PHASES = [("RILEKS", 3.0), ("GENGGAM", 4.0), ("RILEKS", 3.0)]
MARGIN_S = 0.75        # buang 0,75 s di sekitar tiap transisi (waktu reaksi subjek)


# ----------------------------------------------------------------------------
# Sumber data
# ----------------------------------------------------------------------------
class SerialSource(threading.Thread):
    def __init__(self, port, baud):
        super().__init__(daemon=True)
        import serial
        self.ser = serial.Serial(port, baud, timeout=0.05)
        time.sleep(2.0)                     # Arduino reset saat port dibuka
        self.ser.reset_input_buffer()
        self.buf = deque(maxlen=BUF_N)
        self.total = 0                      # jumlah sampel valid diterima
        self.sink = None                    # list penampung saat merekam
        self.running = True

    def run(self):
        pending = b""
        while self.running:
            chunk = self.ser.read(self.ser.in_waiting or 1)
            if not chunk:
                continue
            pending += chunk
            *lines, pending = pending.split(b"\n")
            for ln in lines:
                try:
                    raw = int(ln.split(b",")[0])
                except ValueError:
                    continue
                self.push(raw)

    def push(self, raw):
        self.buf.append(raw)
        self.total += 1
        if self.sink is not None:
            self.sink.append((time.perf_counter(), raw))

    def stop(self):
        self.running = False
        try:
            self.ser.close()
        except Exception:
            pass


class SimSource(SerialSource):
    """Sinyal buatan: offset + dengung 50 Hz + derau; burst EMG saat 'genggam'."""
    def __init__(self):
        threading.Thread.__init__(self, daemon=True)
        self.buf = deque(maxlen=BUF_N)
        self.total = 0
        self.sink = None
        self.running = True
        self.grip = False

    def run(self):
        rng = np.random.default_rng(0)
        n, t_next = 0, time.perf_counter()
        while self.running:
            t_next += 1 / FS_NOMINAL
            amp = 120 if self.grip else 8
            v = 400 + 6 * np.sin(2 * np.pi * 50 * n / FS_NOMINAL) + amp * rng.standard_normal()
            self.push(int(np.clip(v, 0, 1023)))
            n += 1
            dt = t_next - time.perf_counter()
            if dt > 0:
                time.sleep(dt)

    def stop(self):
        self.running = False


# ----------------------------------------------------------------------------
# Analisis rekaman 10 s
# ----------------------------------------------------------------------------
def analyse(rec):
    t = np.array([r[0] for r in rec])
    x = np.array([r[1] for r in rec], dtype=float)
    t = t - t[0]
    dur = t[-1] if len(t) > 1 else 1.0
    fs_meas = (len(x) - 1) / dur

    # label fase berdasarkan waktu terima
    bounds = np.cumsum([0] + [d for _, d in REC_PHASES])
    label = np.empty(len(x), dtype=object)
    use = np.zeros(len(x), dtype=bool)
    for k, (name, _) in enumerate(REC_PHASES):
        m = (t >= bounds[k]) & (t < bounds[k + 1])
        label[m] = name
        use |= (t >= bounds[k] + MARGIN_S) & (t < bounds[k + 1] - MARGIN_S)
    label[label == None] = REC_PHASES[-1][0]  # noqa: E711

    x0 = x - np.mean(x)                         # buang offset DC
    rel = use & (label == "RILEKS")
    grp = use & (label == "GENGGAM")
    rms_rel = float(np.sqrt(np.mean(x0[rel] ** 2)))
    rms_grp = float(np.sqrt(np.mean(x0[grp] ** 2)))
    n_sat = int(np.sum((x <= 0) | (x >= 1023)))
    # versi terfilter (BP + notch 50 Hz) -> memperlihatkan sinyal otot di balik dengung
    y, env = ec.filter_offline(x)
    use_f = use & (t >= 0.5)                    # buang transien awal filter
    rms_rel_f = float(np.sqrt(np.mean(y[use_f & (label == "RILEKS")] ** 2)))
    rms_grp_f = float(np.sqrt(np.mean(y[use_f & (label == "GENGGAM")] ** 2)))
    # porsi daya di 45-55 Hz (dengung listrik)
    from scipy import signal as _sg
    fw, p = _sg.welch(x0, fs=FS_NOMINAL, nperseg=min(1024, len(x0)))
    hum = float(100 * p[(fw >= 45) & (fw <= 55)].sum() / max(p.sum(), 1e-12))
    return dict(t=t, x=x, label=label, fs=fs_meas, rms_rel=rms_rel,
                rms_grp=rms_grp, ratio=rms_grp / max(rms_rel, 1e-9),
                rms_rel_f=rms_rel_f, rms_grp_f=rms_grp_f,
                ratio_f=rms_grp_f / max(rms_rel_f, 1e-9), hum=hum,
                y=y, env=env, n_sat=n_sat, n=len(x))


def save_recording(res, stamp):
    os.makedirs("data", exist_ok=True)
    os.makedirs("figures", exist_ok=True)
    csv = f"data/tahap1_{stamp}.csv"
    with open(csv, "w") as f:
        f.write("t,raw,phase\n")
        for ti, xi, li in zip(res["t"], res["x"], res["label"]):
            f.write(f"{ti:.5f},{int(xi)},{li}\n")

    fig, axs = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    axs[0].plot(res["t"], res["x"] - np.mean(res["x"]), lw=0.6, color="0.2")
    axs[1].plot(res["t"], res["y"], lw=0.6, color="tab:blue", label="terfilter (BP + notch 50 Hz)")
    axs[1].plot(res["t"], res["env"], lw=1.5, color="tab:orange", label="envelope")
    axs[1].set_ylim(-4 * max(res["rms_grp_f"], 1), 4 * max(res["rms_grp_f"], 1))
    axs[1].legend(fontsize=8, loc="upper right")
    for ax in axs:
        b = 0.0
        for name, d in REC_PHASES:
            if name == "GENGGAM":
                ax.axvspan(b, b + d, color="tab:orange", alpha=0.15, lw=0)
            b += d
        ax.grid(alpha=0.3)
    b = 0.0
    for name, d in REC_PHASES:
        axs[0].text(b + d / 2, 1.0, name, transform=axs[0].get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=9)
        b += d
    axs[1].set_xlabel("Waktu (s)")
    axs[0].set_ylabel("Mentah - offset")
    axs[1].set_ylabel("Terfilter")
    axs[0].set_title(f"Mentah: rasio {res['ratio']:.1f}x (dengung 50 Hz {res['hum']:.0f}% daya) | "
                     f"saturasi {res['n_sat']} | {res['fs']:.0f} sampel/s", fontsize=10)
    axs[1].set_title(f"Terfilter: RMS rileks {res['rms_rel_f']:.1f}, genggam {res['rms_grp_f']:.1f} "
                     f"-> rasio {res['ratio_f']:.1f}x", fontsize=10)
    fig.tight_layout()
    png = f"figures/tahap1_{stamp}.png"
    fig.savefig(png, dpi=150)
    plt.close(fig)
    return csv, png


def print_summary(res, csv, png):
    ok = lambda c: "LOLOS" if c else "BELUM"   # noqa: E731
    print("\n================ HASIL TAHAP 1 ================")
    print(f"Sampel diterima     : {res['n']}  ({res['fs']:.1f} sampel/s)  "
          f"[{ok(res['fs'] >= 490)} target >= 490]")
    print(f"Sampel saturasi     : {res['n_sat']}  [{ok(res['n_sat'] == 0)} target 0]")
    print(f"RMS rileks          : {res['rms_rel']:.2f} count")
    print(f"RMS genggam         : {res['rms_grp']:.2f} count")
    print(f"Rasio genggam/rileks: {res['ratio']:.2f}x  [{ok(res['ratio'] >= 5)} target >= 5x]  (MENTAH)")
    print(f"Porsi dengung 50 Hz : {res['hum']:.1f}% dari daya sinyal mentah")
    print(f"Setelah filter (buang 50 Hz): RMS rileks {res['rms_rel_f']:.2f}, genggam {res['rms_grp_f']:.2f}"
          f" -> rasio {res['ratio_f']:.2f}x  [{ok(res['ratio_f'] >= 5)} target >= 5x]")
    print(f"Tersimpan: {csv}\n           {png}")
    print("===============================================\n")


# ----------------------------------------------------------------------------
# Tampilan real-time
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--sim", action="store_true", help="pakai sinyal buatan")
    args = ap.parse_args()
    if not args.sim and not args.port:
        ap.error("isi --port atau pakai --sim")

    src = SimSource() if args.sim else SerialSource(args.port, args.baud)
    src.start()

    fig, ax = plt.subplots(figsize=(11, 4.5))
    t_axis = np.arange(-BUF_N, 0) / FS_NOMINAL
    (line,) = ax.plot(t_axis, np.zeros(BUF_N), lw=0.7, color="tab:blue")
    ax.set_xlim(-SHOW_S, 0)
    ax.set_xlabel("Waktu (s) — 3 s terakhir")
    ax.set_ylabel("ADC - offset otomatis (count)")
    ax.grid(alpha=0.3)
    phase_txt = ax.text(0.5, 0.85, "", transform=ax.transAxes, ha="center",
                        fontsize=26, fontweight="bold", color="tab:red")
    info_txt = ax.text(0.01, 0.02, "", transform=ax.transAxes, fontsize=9,
                       family="monospace")

    (env_line,) = ax.plot(t_axis, np.full(BUF_N, np.nan), lw=1.5, color="tab:orange")
    state = dict(filt=True, scale=50.0, last_total=0, last_t=time.perf_counter(), fs=0.0,
                 rec=None, rec_t0=None, raw_last=0)

    def on_key(ev):
        if ev.key == "f":
            state["filt"] = not state["filt"]
            state["scale"] = 1.0
        if ev.key == "r" and state["rec"] is None:
            state["rec"] = []
            src.sink = state["rec"]
            state["rec_t0"] = time.perf_counter()
            print("Merekam 10 s... ikuti tulisan di layar.")

    fig.canvas.mpl_connect("key_press_event", on_key)

    def update(_):
        data = np.array(src.buf, dtype=float)
        if len(data) < 50:
            return line,
        # offset otomatis: median 1 s terakhir
        offset = np.median(data[-FS_NOMINAL:])
        if state["filt"]:
            yf, ev_ = ec.filter_offline(data)
            cut = min(FS_NOMINAL // 2, len(yf) // 4)      # sembunyikan transien awal filter
            yf[:cut] = np.nan; ev_[:cut] = np.nan
            y, e = yf, ev_
        else:
            y, e = data - offset, np.full(len(data), np.nan)
        if len(y) < BUF_N:
            pad = np.full(BUF_N - len(y), np.nan)
            y, e = np.concatenate([pad, y]), np.concatenate([pad, e])
        line.set_ydata(y)
        env_line.set_ydata(e)
        ax.set_ylabel("TERFILTER (tanpa 50 Hz) + envelope" if state["filt"] else "MENTAH - offset")

        # skala stabil: naik cepat, turun pelan
        target = max(5.0 if state["filt"] else 20.0, 1.3 * np.nanpercentile(np.abs(y), 99.5))
        s = state["scale"]
        state["scale"] = target if target > s else 0.97 * s + 0.03 * target
        ax.set_ylim(-state["scale"], state["scale"])

        # laju sampel nyata (diperbarui tiap ~1 s)
        now = time.perf_counter()
        if now - state["last_t"] >= 1.0:
            state["fs"] = (src.total - state["last_total"]) / (now - state["last_t"])
            state["last_total"], state["last_t"] = src.total, now
        n_sat = int(np.sum((data <= 0) | (data >= 1023)))
        info_txt.set_text(f"laju {state['fs']:5.0f} sampel/s | offset {offset:6.1f} | "
                          f"saturasi(3 s) {n_sat} | min {data.min():.0f} max {data.max():.0f}"
                          f"   [r]=rekam 10 s  [f]=filter on/off  [q]=keluar")

        # rekaman terpandu
        if state["rec"] is not None:
            el = now - state["rec_t0"]
            b, name = 0.0, None
            for nm, d in REC_PHASES:
                if el < b + d:
                    name = f"{nm}  {b + d - el:3.1f}s"
                    if isinstance(src, SimSource):
                        src.grip = nm == "GENGGAM"
                    break
                b += d
            if name is None:                       # selesai
                src.sink = None
                rec, state["rec"] = state["rec"], None
                phase_txt.set_text("")
                if isinstance(src, SimSource):
                    src.grip = False
                res = analyse(rec)
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                csv, png = save_recording(res, stamp)
                print_summary(res, csv, png)
                ax.set_title(f"Terakhir: rasio mentah {res['ratio']:.1f}x, terfilter {res['ratio_f']:.1f}x | "
                             f"dengung 50 Hz {res['hum']:.0f}% | saturasi {res['n_sat']} | {res['fs']:.0f} sampel/s")
            else:
                phase_txt.set_text(name)
        return line, env_line, phase_txt, info_txt

    ani = FuncAnimation(fig, update, interval=50, blit=False, cache_frame_data=False)
    fig.tight_layout()
    try:
        plt.show()
    finally:
        src.stop()
    _ = ani


if __name__ == "__main__":
    main()
