# UTS SIBC 2026 — Tangan Robot EMG

Arduino UNO + Olimex SHIELD-EKG-EMG (A0) + servo (pin 9, baterai eksternal, ground bersama).

```
pip install pyserial numpy scipy matplotlib pandas scikit-learn
```

| Urutan | Perintah | Hasil |
|---|---|---|
| 0 | Upload `emg_robot_hand_uts/emg_robot_hand_uts.ino` (cek `OPEN_DEG`/`GRIP_DEG` dulu!) | Arduino kirim `raw,mav` @500 Hz |
| 1 | `python tahap1_realtime_plot.py --port COM3` → tekan `r` | rasio RMS, saturasi, sampel/s; `data/tahap1_*.csv` |
| 2 | `python rekam_data.py --port COM3 --nama andi --sesi 1` (lalu lepas-pasang elektroda, `--sesi 2`; ulangi untuk anggota lain) | `data/latih/*.csv` |
| 3 | `python tahap2_filter.py` | Bode, waktu, Welch di `figures/`; redaman 50 Hz & delay |
| 4 | `python tahap3_learning.py` | `model.json`, akurasi CV & sesi 2, persamaan z, saran TH_ON/TH_OFF |
| 5 | Isi TH_ON/TH_OFF di `.ino` → upload ulang | fallback siap |
| 6 | `python tahap4_control.py --port COM3` | kontrol servo + `kontrol_log.csv` |

Fallback: hentikan Python (Ctrl+C) atau cabut USB lalu pasang baterai ke barrel jack →
setelah 1 s LED pin 13 menyala dan Arduino memakai ambang sendiri.

Filter & fitur ada di `emg_common.py` (dipakai tahap 2, 3, 4 supaya identik).
Shield Olimex sudah memotong di ~40 Hz, karena itu band-pass 20–100 Hz (bukan 20–450 Hz).

## Pembagian tugas & penanggung jawab

Seluruh tahap dikembangkan dan diuji bersama dalam satu sesi lab (17 November 2026).
Pembagian berikut menentukan siapa menyelesaikan/merapikan bagian mana serta siapa yang
commit dari akunnya masing-masing untuk file terkait:

| Penanggung jawab | Tahap | File |
|---|---|---|
| Qiara/Giussepine | Tahap 1 (akuisisi real-time) + koordinasi repo | `tahap1_realtime_plot.py`, `data/tahap1_*.csv`, `emg_robot_hand_uts/emg_robot_hand_uts.ino`, `README.md` |
| Asti/Andi | Tahap 2 (filtering) | `tahap2_filter.py`, `emg_common.py`, `hasil_tahap2.txt`, `figures/tahap2_*.png` |
| Rizqi | Tahap 3 (fitur & learning) + logika mode ambang MAV di Tahap 4 | `rekam_data.py`, `tahap3_learning.py`, `model.json`, `hasil_tahap3.txt`, bagian decision-logic (`--mav`) di `tahap4_control.py` |
| Regita | Eksekusi & pengujian Tahap 4, video, lampiran | bagian loop kontrol/logging di `tahap4_control.py`, `log_*.csv`, tabel uji genggam benda, video demo, formulir consent |

Setiap orang meng-commit dari akun GitHub-nya sendiri agar riwayat commit mencerminkan
kontribusi individu sesuai kebutuhan penilaian.
