# Logbook Kelompok — UTS SIBC 2026

Catatan kegiatan tiap anggota kelompok. Entri yang berasal dari riwayat commit
GitHub dicantumkan beserta hash commit-nya; kegiatan di luar repositori (sesi
laboratorium, perekaman data, pengujian, penulisan naskah laporan) diisi manual
oleh masing-masing anggota.

## Penanggung jawab tahap

| Tahap | Penanggung jawab | Berkas utama |
|---|---|---|
| 1 — Akuisisi sinyal real-time | Rasi Qiara Putri Aridharma | `tahap1_realtime_plot.py`, `emg_robot_hand_uts/`, `data/tahap1_*.csv` |
| 2 — Filter digital | Nai'lah Faustina Utari | `tahap2_filter.py`, `tahap2_evaluasi.py`, `emg_common.py` |
| 3 — Persamaan & learning | Muhammad Rizqi Aminuddin | `tahap3_learning.py`, `rekam_data.py`, `model.json` |
| 4 — Keputusan & kendali servo | Regita Aulia | `tahap4_control.py`, `ukur_latensi.py`, `log_*.csv` |

Koordinasi repositori dan penyusunan naskah laporan: Qiara.

## Catatan kegiatan

| Tanggal | Anggota | Kegiatan | Keluaran / commit |
|---|---|---|---|
| 2026-11-17 | Seluruh anggota | Sesi laboratorium: perakitan Arduino UNO + shield Olimex SHIELD-EKG-EMG + servo; perekaman terpandu Tahap 1 (6 sesi) | `data/tahap1_*.csv`, `figures/tahap1_*.png` |
| 2026-11-17 | Asti, Rizqi | Perekaman data latih sebagai subjek (2 subjek x 2 sesi x 20 s rileks/genggam; elektroda dilepas-pasang antar sesi) | `data/latih/*.csv` |
| 2026-11-23 | Qiara | Inisialisasi repositori, unggah baseline kode Tahap 1-4, penyusunan README | `da71fe2`, `131339c` |
| 2026-11-28 | Regita | Pengukuran latensi end-to-end dari rekaman video 30 fps | `060eaed` - `ukur_latensi.py`, `hasil_IMG_4518_Relax_Grip_20_times.csv` |
| 2026-11-30 | Asti | Skrip evaluasi kuantitatif Tahap 2: redaman 50/100 Hz per sesi, validasi `sosfilt` vs `filtfilt`, streaming vs offline | `d357354`, `89ae38e`, `0ab5b2d` - `tahap2_evaluasi.py` |
| 2026-11-30 | Rizqi | Dokumentasi validasi model dan penetapan ambang ZC pada Tahap 3 | `15aa94b`, `b9dc40d`, `ab76f61` - `tahap3_learning.py` |

## Diisi masing-masing anggota

| Tanggal | Anggota | Kegiatan | Keluaran / commit |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |

> Kegiatan yang tidak menghasilkan commit tetap perlu dicatat di sini - misalnya
> penulisan bagian naskah laporan di Overleaf, sesi pengujian di laboratorium,
> uji genggam objek, pengambilan video demonstrasi, serta penyusunan formulir
> persetujuan subjek - karena riwayat commit saja tidak menangkapnya.
