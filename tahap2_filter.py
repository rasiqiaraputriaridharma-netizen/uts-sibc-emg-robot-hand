#!/usr/bin/env python3
"""
Tahap 2 — Filter digital (offline, pakai rekaman yang sudah ada).

    python tahap2_filter.py                       # pakai rekaman tahap1 terbaru
    python tahap2_filter.py data/tahap1_xxx.csv   # file tertentu

Hasil (folder figures/):
    tahap2_bode.png      respons magnitudo + delay grup rantai filter & envelope
    tahap2_waktu.png     mentah vs terfilter vs envelope
    tahap2_welch.png     spektrum Welch sebelum/sesudah
Angka di terminal: redaman 50 Hz, delay grup, uji kausal streaming, cek 'lubang' envelope.
"""
import glob
import os
import sys

import numpy as np
import matplotlib.pyplot as plt
from scipy import signal

import emg_common as ec


def load(path):
    import pandas as pd
    df = pd.read_csv(path)
    raw = df["raw"].to_numpy(dtype=float)
    phase = df["phase"].to_numpy() if "phase" in df else None
    return raw, phase


def main():
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        files = sorted(glob.glob("data/tahap1_*.csv"))
        if not files:
            sys.exit("Tidak ada data/tahap1_*.csv. Rekam dulu di tahap 1 (tombol r).")
        path = files[-1]
    print(f"File: {path}")
    os.makedirs("figures", exist_ok=True)
    fs = ec.FS
    f = ec.design_filters(fs)
    raw, phase = load(path)
    y, env = ec.filter_offline(raw, fs)
    x0 = raw - raw.mean()

    # ---------------- 1) Bode + delay grup ----------------
    freqs = np.linspace(0.5, fs / 2 - 0.5, 4000)
    fig, axs = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for name, sos, c in [("Band-pass", f["bp"], "tab:blue"), ("Notch 50 + 100 Hz", f["notch"], "tab:green"),
                         ("Band-pass + notch", f["band"], "k"), (f"Envelope LP {ec.ENV_FC:.0f} Hz", f["env"], "tab:orange")]:
        _, h = signal.sosfreqz(sos, worN=freqs, fs=fs)
        axs[0].plot(freqs, 20 * np.log10(np.abs(h) + 1e-12), label=name, color=c,
                    lw=2 if name.startswith("Band-pass +") else 1)
        b, a = signal.sos2tf(sos)
        _, gd = signal.group_delay((b, a), w=freqs, fs=fs)
        axs[1].plot(freqs, gd / fs * 1000, color=c, lw=2 if name.startswith("Band-pass +") else 1)
    axs[0].axvline(40, ls=":", color="r"); axs[0].text(41, -75, "LPF shield 40 Hz", color="r", fontsize=8)
    axs[0].set_ylim(-80, 5); axs[0].set_ylabel("Magnitudo (dB)"); axs[0].legend(fontsize=8)
    axs[0].set_title(f"Respons filter (fs={fs} Hz): BP {ec.BP_LOW:.0f}–{ec.BP_HIGH:.0f} Hz orde {2*ec.BP_ORDER}, "
                     f"notch 50+100 Hz Q={ec.NOTCH_Q:.0f}, envelope LP orde {ec.ENV_ORDER}")
    axs[1].set_ylim(0, 60); axs[1].axhline(20, ls="--", color="r", lw=0.8)
    axs[1].set_ylabel("Delay grup (ms)"); axs[1].set_xlabel("Frekuensi (Hz)")
    for a in axs: a.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig("figures/tahap2_bode.png", dpi=150); plt.close(fig)

    # angka delay grup
    def gd_ms(sos, band):
        b, a = signal.sos2tf(sos)
        w = np.linspace(*band, 200)
        _, g = signal.group_delay((b, a), w=w, fs=fs)
        return g / fs * 1000
    g_band = gd_ms(f["band"], (ec.BP_LOW, 40.0))
    g_env = gd_ms(f["env"], (0.5, 5.0))
    _, h50 = signal.sosfreqz(f["band"], worN=[50.0], fs=fs)

    # ---------------- 2) Domain waktu ----------------
    t = np.arange(len(raw)) / fs
    fig, axs = plt.subplots(3, 1, figsize=(11, 7), sharex=True)
    axs[0].plot(t, x0, lw=0.5, color="0.4"); axs[0].set_ylabel("Mentah − offset")
    axs[1].plot(t, y, lw=0.5, color="tab:blue"); axs[1].set_ylabel("Terfilter")
    axs[2].plot(t, env, lw=1.2, color="tab:orange"); axs[2].set_ylabel("Envelope")
    if phase is not None:
        g = phase == "GENGGAM"
        if g.any():
            for a in axs:
                a.axvspan(t[g][0], t[g][-1], color="tab:orange", alpha=0.1, lw=0)
    axs[2].set_xlabel("Waktu (s)")
    for a in axs: a.grid(alpha=0.3)
    axs[0].set_title("Mentah vs terfilter (BP + notch) vs envelope — semua kausal")
    fig.tight_layout(); fig.savefig("figures/tahap2_waktu.png", dpi=150); plt.close(fig)

    # ---------------- 3) Welch ----------------
    nper = min(1024, len(raw))
    fw, p_raw = signal.welch(x0, fs=fs, nperseg=nper)
    _, p_y = signal.welch(y, fs=fs, nperseg=nper)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.semilogy(fw, p_raw, label="Sebelum (mentah)", color="0.5")
    ax.semilogy(fw, p_y, label="Sesudah (BP + notch)", color="tab:blue")
    ax.axvline(50, ls=":", color="r")
    ax.set_xlabel("Frekuensi (Hz)"); ax.set_ylabel("PSD (count²/Hz)")
    ax.set_title("Spektrum Welch sebelum/sesudah filter"); ax.legend(); ax.grid(alpha=0.3, which="both")
    fig.tight_layout(); fig.savefig("figures/tahap2_welch.png", dpi=150); plt.close(fig)

    k50 = np.argmin(np.abs(fw - 50))
    sl = slice(max(k50 - 1, 0), k50 + 2)
    drop_meas = 10 * np.log10(p_raw[sl].sum() / max(p_y[sl].sum(), 1e-20))

    # ---------------- 4) Uji kausal streaming == offline ----------------
    sf = ec.StreamFilter(fs, offset=raw[:fs].mean())   # offset sama dengan versi offline
    ys = []
    rng = np.random.default_rng(0)
    i = 0
    while i < len(raw):
        n = int(rng.integers(5, 60))           # potongan acak, seperti data serial
        ys.append(sf.process(raw[i:i + n])[0]); i += n
    ys = np.concatenate(ys)
    tail = slice(0, None)
    stream_err = np.max(np.abs(ys[tail] - y[tail])) / (np.std(y[tail]) + 1e-12)

    # ---------------- 5) Cek lubang envelope saat genggam ----------------
    hole = None
    if phase is not None and (phase == "GENGGAM").any():
        g = np.where(phase == "GENGGAM")[0]
        m = g[(g > g[0] + fs // 2) & (g < g[-1] - fs // 2)]
        rel = phase == "RILEKS"
        if len(m):
            hole = (env[m].min(), np.median(env[m]), np.median(env[rel]) if rel.any() else np.nan)

    ok = lambda c: "LOLOS" if c else "BELUM"   # noqa: E731
    print("\n================ HASIL TAHAP 2 ================")
    print(f"Filter: BP {ec.BP_LOW:.0f}-{ec.BP_HIGH:.0f} Hz (Butterworth orde {2*ec.BP_ORDER}), "
          f"notch {ec.NOTCH_F:.0f}+{ec.NOTCH2_F:.0f} Hz Q={ec.NOTCH_Q:.0f}, envelope |x| -> LP {ec.ENV_FC:.0f} Hz orde {ec.ENV_ORDER}")
    print(f"Redaman 50 Hz (respons filter) : {-20*np.log10(abs(h50[0])+1e-12):.1f} dB")
    print(f"Redaman 50 Hz (terukur, Welch) : {drop_meas:.1f} dB   [{ok(drop_meas >= 20)} target >= 20 dB]")
    print(f"Delay grup BP+notch, {ec.BP_LOW:.0f}-40 Hz : median {np.median(g_band):.1f} ms, maks {g_band.max():.1f} ms"
          f"   [{ok(g_band.max() < 20)} target < 20 ms]")
    print(f"Delay grup envelope LP (<5 Hz) : {np.median(g_env):.1f} ms   [{ok(np.median(g_env) < 20)} target < 20 ms]")
    print(f"Uji kausal: streaming vs offline, selisih maks {stream_err:.2e} x std  "
          f"[{ok(stream_err < 1e-6)} identik]")
    if hole:
        print(f"Envelope saat genggam: min {hole[0]:.1f}, median {hole[1]:.1f}; median rileks {hole[2]:.1f}"
              f"   [{ok(hole[0] > 2 * hole[2])} tanpa lubang: min genggam > 2x rileks]")
    print("Gambar: figures/tahap2_bode.png, tahap2_waktu.png, tahap2_welch.png")
    print("===============================================")


if __name__ == "__main__":
    main()
