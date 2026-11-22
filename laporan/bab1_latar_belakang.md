# Bab 1. Latar Belakang dan Tujuan

## 1.1 Latar Belakang

Sinyal elektromiografi (EMG) merekam aktivitas listrik yang dihasilkan otot rangka saat
berkontraksi. Sinyal ini banyak dimanfaatkan dalam instrumentasi biomedis cerdas, antara
lain untuk alat bantu gerak (assistive device), prostesis tangan, serta sistem rehabilitasi
yang menerjemahkan niat gerak pengguna menjadi perintah mekanis. Pemanfaatan EMG sebagai
antarmuka kendali menuntut sistem yang mampu memperoleh sinyal otot secara real-time,
menyaring derau yang menyertainya, mengekstraksi ciri (feature) yang relevan, serta
mengambil keputusan gerak secara cepat dan konsisten.

Dalam praktiknya, sinyal EMG permukaan (surface EMG) rentan terhadap berbagai sumber
derau, terutama interferensi jala-jala listrik 50 Hz, pergeseran elektroda, dan gangguan
elektris dari aktuator di sekitarnya. Tantangan inilah yang mendasari perlunya rangkaian
pengondisian sinyal (filtering) yang tepat sebelum sinyal dapat dipakai sebagai dasar
pengambilan keputusan oleh sistem kendali.

Proyek ini dikembangkan sebagai bagian dari mata kuliah Sistem Instrumentasi Biomedis
Cerdas (SIBC), dengan studi kasus tangan robot yang dikendalikan oleh sinyal EMG lengan
bawah pengguna. Sistem dibangun secara bertahap, dimulai dari akuisisi sinyal mentah,
penyaringan derau, ekstraksi ciri dan pembelajaran pola genggam/rileks, hingga pengambilan
keputusan yang menggerakkan aktuator (servo) pada tangan robot.

## 1.2 Tujuan

Tujuan dari proyek ini adalah merancang dan menguji sebuah rantai pemrosesan sinyal EMG
end-to-end, yang terdiri atas empat tahap berikut:

1. **Akuisisi sinyal real-time** — memperoleh sinyal EMG mentah dari elektroda permukaan
   melalui mikrokontroler dengan laju cuplik tetap, serta memverifikasi kualitas sinyal
   (rasio amplitudo kondisi genggam terhadap rileks) sebelum dilanjutkan ke tahap
   berikutnya.
2. **Penyaringan sinyal (digital filtering)** — merancang dan menerapkan filter digital
   kausal (band-pass dan notch) untuk meredam derau jala-jala 50 Hz beserta harmoniknya,
   sekaligus menjaga tunda kelompok (group delay) tetap rendah agar sesuai untuk
   pemrosesan real-time.
3. **Ekstraksi ciri dan pembelajaran** — mengekstraksi ciri domain waktu (MAV, RMS, WL,
   ZC) dari sinyal yang telah disaring, kemudian melatih model klasifikasi (regresi
   logistik) untuk membedakan kondisi genggam dan rileks, serta memvalidasi model
   tersebut pada data dari sesi perekaman yang berbeda.
4. **Pengambilan keputusan dan kendali aktuator** — menerjemahkan hasil klasifikasi
   menjadi perintah gerak pada servo yang menggerakkan tangan robot secara real-time,
   lengkap dengan mekanisme jaga-jaga (fallback) apabila komunikasi dengan komputer
   terputus.

Keberhasilan sistem dievaluasi terhadap target kuantitatif yang telah ditetapkan untuk
setiap tahap, meliputi rasio kualitas sinyal, akurasi klasifikasi pada data uji,
jumlah gerakan keliru, serta latensi respons sistem terhadap kontraksi otot.
