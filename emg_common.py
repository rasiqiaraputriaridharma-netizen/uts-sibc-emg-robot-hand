"""
emg_common.py — modul bersama UTS SIBC 2026 (dipakai tahap 2, 3, 4).

Filter dan fitur di sini HARUS sama persis saat pelatihan dan real-time,
karena itu semuanya ada di satu file.
"""
import glob
import os
import time

import numpy as np
from scipy import signal

# ---------------------------------------------------------------------------
# Parameter (ubah di sini saja)
# ---------------------------------------------------------------------------
FS = 500                 # Hz, sama dengan SAMPLE_US 2000 di Arduino
BAUD = 115200

# Filter. Catatan: Olimex SHIELD-EKG-EMG sudah memotong di ~40 Hz (Bessel orde 3),
# jadi energi EMG yang tersisa ada di bawah ~40-60 Hz.
BP_LOW, BP_HIGH, BP_ORDER = 20.0, 100.0, 2   # butter N=2 -> band-pass orde 4
NOTCH_F, NOTCH_Q = 50.0, 5.0       # Q kecil = notch lebar: dengung lab menyebar 49-51 Hz
NOTCH2_F = 100.0                    # harmonik ke-2 dengung listrik
ENV_FC, ENV_ORDER = 12.0, 2                  # low-pass envelope

# Jendela fitur
WIN = 100                # 200 ms
STEP = 25                # 50 ms

# Fallback Arduino (harus sama dengan sketch .ino)
ARD_COMB_N = 10          # |x[n] - x[n-10]| : buang 50 Hz + harmonik
ARD_MAV_SHIFT = 5        # MAV EMA alpha = 1/32 (~64 ms)


# ---------------------------------------------------------------------------
# Filter
# ---------------------------------------------------------------------------
def design_filters(fs=FS):
    bp = signal.butter(BP_ORDER, [BP_LOW, BP_HIGH], btype="bandpass", fs=fs, output="sos")
    b, a = signal.iirnotch(NOTCH_F, NOTCH_Q, fs=fs)
    b2, a2 = signal.iirnotch(NOTCH2_F, NOTCH_Q, fs=fs)
    notch = np.vstack([signal.tf2sos(b, a), signal.tf2sos(b2, a2)])   # notch 50 Hz + 100 Hz
    band = np.vstack([bp, notch])            # rantai band-pass + notch
    env = signal.butter(ENV_ORDER, ENV_FC, btype="lowpass", fs=fs, output="sos")
    return {"bp": bp, "notch": notch, "band": band, "env": env}


def filter_offline(raw, fs=FS):
    """Filter KAUSAL (sosfilt, bukan filtfilt) untuk seluruh rekaman.
    Mengembalikan (terfilter, envelope). State awal diisi agar tidak ada lonjakan."""
    f = design_filters(fs)
    x = np.asarray(raw, dtype=float)
    x = x - x[: min(len(x), fs)].mean()      # buang offset DC kasar
    zi = signal.sosfilt_zi(f["band"]) * x[0]
    y, _ = signal.sosfilt(f["band"], x, zi=zi)
    env, _ = signal.sosfilt(f["env"], np.abs(y), zi=signal.sosfilt_zi(f["env"]) * abs(y[0]))
    return y, env


class StreamFilter:
    """Versi real-time: memproses potongan demi potongan dengan state zi dibawa
    antar-potongan. Hasilnya identik dengan filter_offline."""

    def __init__(self, fs=FS, offset=None):
        self.f = design_filters(fs)
        self.zi_band = None
        self.zi_env = None
        self.offset = offset       # None -> rata-rata potongan pertama

    def process(self, chunk):
        x = np.asarray(chunk, dtype=float)
        if len(x) == 0:
            return x, x
        first = self.zi_band is None
        if first:
            if self.offset is None:
                self.offset = x.mean()
            self.zi_band = signal.sosfilt_zi(self.f["band"]) * (x[0] - self.offset)
        y, self.zi_band = signal.sosfilt(self.f["band"], x - self.offset, zi=self.zi_band)
        if first:
            self.zi_env = signal.sosfilt_zi(self.f["env"]) * abs(y[0])
        e, self.zi_env = signal.sosfilt(self.f["env"], np.abs(y), zi=self.zi_env)
        return y, e


# ---------------------------------------------------------------------------
# Fitur (persamaan di soal)
# ---------------------------------------------------------------------------
FEATURE_NAMES = ["MAV", "RMS", "WL", "ZC"]


def features(x, zc_thr):
    """x = satu jendela sinyal terfilter (panjang N)."""
    x = np.asarray(x, dtype=float)
    dx = np.diff(x)
    mav = np.mean(np.abs(x))                                   # (1/N) Σ|x[n]|
    rms = np.sqrt(np.mean(x ** 2))                             # √((1/N) Σ x[n]²)
    wl = np.sum(np.abs(dx))                                    # Σ|x[n] − x[n−1]|
    zc = np.sum((x[1:] * x[:-1] < 0) & (np.abs(dx) > zc_thr))  # tanda berganti & |Δ| > thr
    return np.array([mav, rms, wl, zc], dtype=float)


def window_features(y, zc_thr, win=WIN, step=STEP):
    out = [features(y[s:s + win], zc_thr) for s in range(0, len(y) - win + 1, step)]
    return np.array(out).reshape(-1, len(FEATURE_NAMES))


# ---------------------------------------------------------------------------
# Keputusan (persamaan di soal) — numpy saja
# ---------------------------------------------------------------------------
def p_grip(feat, model):
    z = model["b0"] + np.sum(np.asarray(model["w"]) *
                             (feat - np.asarray(model["mu"])) / np.asarray(model["sigma"]))
    return 1.0 / (1.0 + np.exp(-z))


# ---------------------------------------------------------------------------
# Emulasi fallback Arduino (integer, sama dengan .ino) untuk memilih ambang
# ---------------------------------------------------------------------------
def arduino_fallback_mav(raw):
    raw = np.asarray(raw, dtype=np.int64)
    mav = 0
    out = np.empty(len(raw))
    for i, v in enumerate(raw):
        old = int(raw[i - ARD_COMB_N]) if i >= ARD_COMB_N else int(v)
        dev = abs(int(v) - old) << 4                  # |x[n] - x[n-10]| * 16
        mav += dev - (mav >> ARD_MAV_SHIFT)
        out[i] = (mav >> ARD_MAV_SHIFT) / 16.0
    return out


# ---------------------------------------------------------------------------
# Serial
# ---------------------------------------------------------------------------
class SerialReader:
    """Membaca "raw,xxx\\n" per batch (bukan readline per sampel) supaya tidak tertinggal."""

    def __init__(self, port, baud=BAUD):
        import serial
        self.ser = serial.Serial(port, baud, timeout=0.02)
        time.sleep(2.0)                       # Arduino reset saat port dibuka
        self.ser.reset_input_buffer()
        self._pending = b""

    def read_available(self):
        chunk = self.ser.read(self.ser.in_waiting or 1)
        if not chunk:
            return []
        self._pending += chunk
        *lines, self._pending = self._pending.split(b"\n")
        vals = []
        for ln in lines:
            try:
                vals.append(int(ln.split(b",")[0]))
            except ValueError:
                pass
        return vals

    def send_cmd(self, angle):
        self.ser.write(f"S{int(angle)}\n".encode("ascii"))

    def close(self):
        self.ser.close()


# ---------------------------------------------------------------------------
# Data latih
# ---------------------------------------------------------------------------
LATIH_DIR = os.path.join("data", "latih")
TRIM_S = 1.0             # buang 1 s awal & akhir tiap rekaman (transisi)


def load_latih(folder=LATIH_DIR):
    """File: <nama>_s<sesi>_<label>.csv dengan kolom t,raw."""
    import pandas as pd
    recs = []
    for f in sorted(glob.glob(os.path.join(folder, "*_s*_*.csv"))):
        base = os.path.splitext(os.path.basename(f))[0]
        nama, sesi, label = base.rsplit("_", 2)
        raw = pd.read_csv(f)["raw"].to_numpy()
        recs.append(dict(file=f, nama=nama, sesi=int(sesi[1:]), label=label, raw=raw))
    return recs
