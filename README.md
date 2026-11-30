# UTS SIBC 2026 — Sistem Kendali Tangan Robot Berbasis Sinyal EMG

Proyek Ujian Tengah Semester mata kuliah Sistem Instrumentasi Biomedis Cerdas (SIBC),
DTETI UGM, 2026. Sistem terdiri atas empat tahap: akuisisi sinyal EMG real-time,
penyaringan sinyal digital, ekstraksi ciri dan pembelajaran mesin, serta pengambilan
keputusan untuk mengendalikan servo pada tangan robot.

## Perangkat Keras

Arduino UNO, Olimex SHIELD-EKG-EMG (kanal A0), dan servo (pin 9, catu daya baterai
terpisah dengan ground bersama terhadap Arduino).

## Instalasi

```
pip install pyserial numpy scipy matplotlib pandas scikit-learn
```

## Alur Penggunaan

| Urutan | Perintah | Hasil |
|---|---|---|
| 0 | Unggah `emg_robot_hand_uts/emg_robot_hand_uts.ino` (periksa nilai `OPEN_DEG`/`GRIP_DEG` terlebih dahulu) | Arduino mengirim `raw,mav` pada 500 Hz |
| 1 | `python tahap1_realtime_plot.py --port COM3`, lalu tekan `r` | Rasio RMS, status saturasi, laju sampel; tersimpan di `data/tahap1_*.csv` |
| 2 | `python rekam_data.py --port COM3 --nama <subjek> --sesi 1` (lepas-pasang elektroda, ulangi dengan `--sesi 2`; diulang untuk setiap subjek) | `data/latih/*.csv` |
| 3 | `python tahap2_filter.py` | Diagram Bode, sinyal waktu, Welch PSD di `figures/`; nilai redaman 50 Hz dan tunda kelompok |
| 3b | `python tahap2_evaluasi.py` | Tabel IV laporan: redaman 50/100 Hz per sesi, validasi sosfilt vs filtfilt, streaming vs offline → `figures/tahap2_evaluasi.csv` |
| 4 | `python tahap3_learning.py` | `model.json`, akurasi validasi silang dan sesi 2, persamaan model, saran ambang fallback |
| 5 | Isi nilai ambang fallback pada `.ino`, lalu unggah ulang | Mekanisme fallback siap digunakan |
| 6 | `python tahap4_control.py --port COM3` | Kendali servo real-time; log tersimpan di `kontrol_log.csv` |

Mekanisme fallback: menghentikan program Python (Ctrl+C) atau mencabut kabel USB,
kemudian menyambungkan baterai ke barrel jack. Setelah ±1 detik, LED pada pin 13
menyala dan Arduino menggunakan ambang keputusannya sendiri tanpa komputer.

Modul filter dan ekstraksi ciri terdapat pada `emg_common.py`, digunakan bersama oleh
tahap 2, 3, dan 4 agar hasilnya konsisten. Shield Olimex memiliki pemotongan frekuensi
bawaan di sekitar 40 Hz, sehingga filter band-pass dirancang pada rentang 20–100 Hz.

## Struktur Repositori

```
tahap1_realtime_plot.py   Akuisisi dan visualisasi sinyal real-time (Tahap 1)
tahap2_filter.py          Perancangan dan evaluasi filter digital (Tahap 2)
tahap3_learning.py        Ekstraksi ciri dan pelatihan model klasifikasi (Tahap 3)
tahap4_control.py         Pengambilan keputusan dan kendali servo (Tahap 4)
rekam_data.py             Perekaman data latih
emg_common.py             Modul bersama: filter, ekstraksi ciri, fungsi keputusan
emg_robot_hand_uts/       Firmware Arduino
data/                     Data rekaman
figures/                  Hasil visualisasi
laporan/                  Draf naskah laporan
```

## Pembagian Tanggung Jawab

Pengembangan dan pengujian sistem dilakukan bersama oleh seluruh anggota kelompok dalam
satu sesi laboratorium. Pembagian berikut menetapkan penanggung jawab penyelesaian,
pengujian lanjutan, dan penulisan laporan untuk setiap tahap:

| Penanggung Jawab | Tahap | Berkas Terkait |
|---|---|---|
| Qiara | Tahap 1 — Akuisisi sinyal real-time; koordinasi repositori | `tahap1_realtime_plot.py`, `data/tahap1_*.csv`, `emg_robot_hand_uts/emg_robot_hand_uts.ino`, `README.md` |
| Asti | Tahap 2 — Penyaringan sinyal digital | `tahap2_filter.py`, `tahap2_evaluasi.py`, `emg_common.py`, `figures/tahap2_*.png` |
| Rizqi | Tahap 3 — Ekstraksi ciri dan pembelajaran mesin; strategi keputusan ambang pada Tahap 4 | `rekam_data.py`, `tahap3_learning.py`, `model.json`, bagian logika keputusan pada `tahap4_control.py` |
| Regita | Tahap 4 — Pengujian dan eksekusi kendali; dokumentasi lampiran | bagian pencatatan log pada `tahap4_control.py`, `log_*.csv`, tabel pengujian genggam objek, video demonstrasi, formulir persetujuan subjek |

Setiap anggota melakukan commit dari akun masing-masing untuk berkas yang menjadi
tanggung jawabnya, sehingga riwayat commit mencerminkan kontribusi individu.

> Catatan: data latih pada `data/latih/` menggunakan label nama depan subjek
> perekaman (`andi_*`, `rizqi_*`) sebagaimana tercatat saat sesi perekaman berlangsung.
