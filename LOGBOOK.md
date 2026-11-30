# Logbook Kelompok — UTS SIBC 2026

Catatan kegiatan tiap anggota kelompok, dirangkum per orang (riwayat commit lengkap tersedia di tab **Commits** repositori ini).

## Penanggung jawab tahap

| Tahap | Penanggung jawab | Berkas utama |
|---|---|---|
| 1 — Akuisisi sinyal real-time | Rasi Qiara Putri Aridharma | `tahap1_realtime_plot.py`, `emg_robot_hand_uts/`, `data/tahap1_*.csv` |
| 2 — Filter digital | Nai'lah Faustina Utari | `tahap2_filter.py`, `tahap2_evaluasi.py`, `emg_common.py`, `figures/tahap2_*.png` |
| 3 — Persamaan & learning | Muhammad Rizqi Aminuddin | `tahap3_learning.py`, `rekam_data.py`, `model.json` |
| 4 — Keputusan & kendali servo | Regita Aulia | `tahap4_control.py`, `ukur_latensi.py`, `log_*.csv` |

Koordinasi repositori dan penyusunan naskah laporan: Qiara.

## Ringkasan kontribusi

| Anggota | Ringkasan kegiatan | Commit |
|---|---|---|
| Qiara | Inisialisasi repositori & baseline kode; akuisisi dan analisis sinyal Tahap 1 (Tabel III); penyusunan naskah Overleaf Bab 1–4.1; koordinasi materi dan logbook tim. | `da71fe2`, `131339c`, `6499cf2`, `168b108` |
| Asti (Nai'lah) | Filter digital Tahap 2 dan evaluasi kuantitatif (redaman, validasi sosfilt vs filtfilt); penulisan/perapian naskah Bab 2, 3.2, 4.2, 5; pemangkasan laporan ke 8 halaman. | `d357354`, `89ae38e`, `0ab5b2d` |
| Rizqi | Perekaman data latih; persamaan fitur & learning Tahap 3, validasi ambang ZC, dan pembuatan video demo | `15aa94b`, `b9dc40d`, `ab76f61` |
| Regita | Logika kendali servo Tahap 4; pengukuran latensi end-to-end dari rekaman video. | `060eaed` |

Kegiatan laboratorium bersama (perakitan alat, sesi perekaman Tahap 1, 2026-11-17) dan kegiatan non-commit lain (pengujian, penulisan bagian naskah di Overleaf, pengambilan video demo) menjadi bagian dari ringkasan di atas dan tidak dirinci per tanggal demi efisiensi waktu.
