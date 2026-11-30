# Lampiran — UTS SIBC 2026

Berkas pendukung laporan yang diminta pada bagian Lampiran soal UTS:
tautan repositori, tautan video demonstrasi, dan formulir persetujuan subjek.

## 1. Repositori kode

<https://github.com/rasiqiaraputriaridharma-netizen/uts-sibc-emg-robot-hand>

Petunjuk menjalankan ulang seluruh tahap ada pada `README.md` di akar repositori
(tabel Alur Penggunaan, langkah 0 sampai 6).

## 2. Video demonstrasi

Durasi maksimum 3 menit sesuai ketentuan soal.

Tautan: https://drive.google.com/drive/folders/1n0zKV5BMIPZ_EeNE7RzubZuC_qTS2d9L

Isi video yang perlu tampak: kendali real-time (rileks - genggam), uji genggam
objek, dan mode fallback saat komputer diputus.

## 3. Formulir persetujuan subjek

Soal mensyaratkan perekaman dilakukan pada anggota kelompok sendiri (minimal 2
orang) dengan persetujuan tertulis. Subjek perekaman data latih pada proyek ini:

| Subjek | Berkas data | Status formulir |
|---|---|---|
| Nai'lah Faustina Utari (Asti) | `data/latih/andi_*.csv` | _[belum diunggah]_ |
| Muhammad Rizqi Aminuddin | `data/latih/rizqi_*.csv` | _[belum diunggah]_ |

Cetak templat di bawah, tanda tangani, pindai, lalu unggah ke folder ini dengan
nama `persetujuan_<nama>.pdf`.

> Catatan: berkas data latih menggunakan awalan `andi_` karena nama panggilan
> subjek saat sesi perekaman. Subjek yang dimaksud adalah Nai'lah Faustina Utari.

---

## Templat formulir persetujuan

```
FORMULIR PERSETUJUAN SUBJEK PEREKAMAN SINYAL EMG

Proyek      : Sistem Kendali Tangan Robot Berbasis Sinyal Elektromiografi (EMG)
Mata Kuliah : Sistem Instrumentasi Biomedis Cerdas (SIBC) 2026
Departemen  : Teknik Elektro dan Teknologi Informasi, FT UGM

A. IDENTITAS SUBJEK
   Nama lengkap : ..........................................
   NIM          : ..........................................

B. PENJELASAN PROSEDUR
   Subjek bersedia menjalani perekaman sinyal elektromiografi (EMG) permukaan
   pada lengan bawah dengan ketentuan berikut:
   1. Perekaman bersifat non-invasif menggunakan elektroda permukaan yang
      ditempelkan pada kulit lengan bawah, dengan elektroda referensi pada
      area tulang yang minim aktivitas otot.
   2. Subjek diminta melakukan gerakan menggenggam dan rileks sesuai instruksi
      yang ditampilkan pada layar.
   3. Perekaman dilakukan dalam 2 sesi, masing-masing sekitar 20 detik per
      kondisi (rileks dan genggam), dengan elektroda dilepas dan dipasang
      kembali di antara sesi.
   4. Perangkat yang digunakan adalah Arduino UNO dengan shield Olimex
      SHIELD-EKG-EMG, bersumber daya dari komputer melalui kabel USB.

C. RISIKO DAN KETIDAKNYAMANAN
   Prosedur ini tidak menimbulkan rasa sakit. Risiko yang mungkin timbul
   terbatas pada iritasi ringan dan sementara pada kulit akibat perekat
   elektroda.

D. KESUKARELAAN
   Keikutsertaan bersifat sukarela. Subjek berhak menghentikan perekaman
   sewaktu-waktu tanpa konsekuensi apa pun.

E. PENGGUNAAN DATA
   Data rekaman digunakan semata-mata untuk keperluan tugas proyek Ujian
   Tengah Semester mata kuliah SIBC 2026, disimpan dalam repositori kode
   kelompok, dan tidak disebarluaskan di luar keperluan tersebut.

F. PERNYATAAN
   Saya telah membaca dan memahami penjelasan di atas, dan dengan ini
   menyatakan bersedia menjadi subjek perekaman.

   Yogyakarta, ............................ 2026

   Subjek,                            Perekam/Penanggung jawab,


   (..............................)   (..............................)
   NIM:                               NIM:
```
