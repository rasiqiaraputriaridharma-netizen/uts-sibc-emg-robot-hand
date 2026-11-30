# Logbook Kelompok — UTS SIBC 2026

Catatan kegiatan tiap anggota kelompok. Entri yang berasal dari riwayat commit
GitHub dicantumkan beserta hash commit-nya; kegiatan di luar repositori (sesi
laboratorium, perekaman data, pengujian, penulisan naskah laporan) diisi manual
oleh masing-masing anggota.

## Penanggung jawab tahap

| Tahap | Penanggung jawab | Berkas utama |
|---|---|---|
| 1 — Akuisisi sinyal real-time | Rasi Qiara Putri Aridharma | `tahap1_realtime_plot.py`, `emg_robot_hand_uts/`, `data/tahap1_*.csv` |
| 2 — Filter digital | Nai'lah Faustina Utari | `tahap2_filter.py`, `tahap2_evaluasi.py`, `emg_common.py`, `figures/tahap2_*.png` |
| 3 — Persamaan & learning | Muhammad Rizqi Aminuddin | `tahap3_learning.py`, `rekam_data.py`, `model.json` |
| 4 — Keputusan & kendali servo | Regita Aulia | `tahap4_control.py`, `ukur_latensi.py`, `log_*.csv` |

Koordinasi repositori dan penyusunan naskah laporan: Qiara.

## Catatan kegiatan

| Tanggal | Anggota | Kegiatan | Keluaran / commit |
|---|---|---|---|
| 2026-11-17 | Seluruh anggota | Sesi laboratorium: perakitan Arduino UNO + shield Olimex SHIELD-EKG-EMG + servo; perekaman terpandu Tahap 1 (6 sesi) | `data/tahap1_*.csv`, `figures/tahap1_*.png` |
| 2026-11-17 | Asti, Rizqi | Perekaman data latih sebagai subjek (2 subjek x 2 sesi x 20 s rileks/genggam; elektroda dilepas-pasang antar sesi) | `data/latih/*.csv` |
| 2026-11-23 | Qiara | Inisialisasi repositori, unggah baseline kode Tahap 1-4, penyusunan README | `da71fe2`, `131339c` |
| 2026-11-23 | Qiara | Penyusunan kerangka naskah di Overleaf (format IEEE dua kolom); penulisan Bab 1 (latar belakang & tujuan) dan Bab 2 (arsitektur umum, diagram blok TikZ, tabel komponen perangkat keras) | naskah Overleaf |
| 2026-11-23 | Qiara | Penulisan Bab 3.1 (metode akuisisi Tahap 1) dan Bab 4.1 (hasil verifikasi); analisis ulang 6 berkas `data/tahap1_*.csv` untuk menurunkan Tabel III (fs, saturasi, rasio RMS, porsi dengung 50 Hz) | naskah Overleaf, Tabel III |
| 2026-11-23 | Qiara | Penyiapan paket materi (kode, data, gambar, sumber LaTeX) untuk dibagikan ke seluruh anggota | `PANDUAN_TIM.md`, arsip materi |
| 2026-11-28 | Regita | Pengukuran latensi end-to-end dari rekaman video 30 fps | `060eaed` - `ukur_latensi.py`, `hasil_IMG_4518_Relax_Grip_20_times.csv` |
| 2026-11-30 | Asti | Skrip evaluasi kuantitatif Tahap 2: redaman 50/100 Hz per sesi, validasi `sosfilt` vs `filtfilt`, streaming vs offline | `d357354`, `89ae38e`, `0ab5b2d` - `tahap2_evaluasi.py` |
| 2026-11-30 | Rizqi | Dokumentasi validasi model dan penetapan ambang ZC pada Tahap 3 | `15aa94b`, `b9dc40d`, `ab76f61` - `tahap3_learning.py` |
| 2026-11-30 | Qiara | Pemeriksaan naskah final terhadap soal dan rubrik UTS; identifikasi butir yang belum terpenuhi (nilai gain, penempatan elektroda di Bab 2, pertanyaan penelitian, lampiran, diagram alir logika kontrol, target latensi p95) | daftar perbaikan untuk tiap anggota |
| 2026-11-30 | Qiara | Koreksi inkonsistensi naskah: rentang sudut servo (20 - 25 derajat), istilah rasio MAV - rasio RMS pada Intisari, status pencapaian latensi pada Tabel X | naskah Overleaf |
| 2026-11-30 | Qiara | Penyusunan LOGBOOK.md dan berkas lampiran | `6499cf2` |

## Diisi masing-masing anggota

Lengkapi baris di bawah dengan kegiatan yang tidak meninggalkan jejak commit.
Contoh: penulisan bagian naskah di Overleaf, sesi pengujian di laboratorium,
uji genggam objek, pengambilan video demonstrasi, penandatanganan formulir
persetujuan subjek.

| Tanggal | Anggota | Kegiatan | Keluaran / commit |
|---|---|---|---|
| 2026-11-23 | Asti | Analisis kuantitatif filter Tahap 2 pada 6 sesi Tahap 1: redaman terukur 50/100 Hz (Welch), porsi dengung 45–55 Hz, tunda kelompok, median envelope; penulisan Bab 4.2 dan Tabel IV | naskah Overleaf, Tabel IV |
| 2026-11-23 | Asti | Validasi filter kausal `sosfilt` terhadap `filtfilt` (korelasi envelope 0,92, tunda 34–42 ms) dan uji streaming vs offline (selisih 0) | naskah Overleaf (Bab 4.2 bagian 3) |
| 2026-11-23 | Asti | Revisi Bab 3.2 agar sesuai kode: lebar notch Q=5 (±45–55 Hz) dan peran envelope (pemantauan visual, bukan input ciri) | naskah Overleaf |
| 2026-11-23 | Asti | Penambahan 5 referensi Tahap 2 (Welch, Smith, Olimex, Gustafsson, SciPy) dan perbaikan berkas `IEEEtran.cls` yang rusak | naskah Overleaf |
| 2026-11-24 | Asti | Perapian istilah asing (cetak miring EYD) di Bab 2, Bab 3.2, Bab 4.2, Tabel I dan II; penyeragaman nama Olimex SHIELD-EKG-EMG | naskah Overleaf |
| 2026-11-30 | Asti | Penambahan pembahasan pilihan jenis keluaran sensor (sinyal mentah, bukan envelope analog) di Bab 3.2 sesuai rubrik Tahap 2 | naskah Overleaf |
| 2026-11-30 | Asti | Pemangkasan naskah dari 9 ke 8 halaman A4 (ukuran kertas A4, penghapusan paragraf berulang); pemulihan Tabel X; pengurutan referensi sesuai format IEEE | naskah Overleaf |
| 2026-11-30 | Asti | Penyusunan ulang Bab 5 sesuai soal: tabel perbaikan terukur, jadwal 8 minggu, PJ per tahap, risiko dan mitigasi | naskah Overleaf, Tabel XI |
| 2026-11-30 | Asti | Pembaruan README: langkah 3b `tahap2_evaluasi.py` dan berkas Asti di tabel Pembagian Tanggung Jawab | commit README |
|  | Rizqi | _[mis. penulisan Bab 3.3, Bab 3.4, dan Bab 4.3 di Overleaf]_ |  |
|  | Regita | _[mis. uji genggam objek, pengambilan video demonstrasi, penulisan Bab 4.4]_ |  |
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |
