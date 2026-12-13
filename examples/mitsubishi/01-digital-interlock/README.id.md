# 01 · Interlock pelindung dan horn

[English](README.md) · **Bahasa Indonesia** · [Panduan offline](../README.id.md)

Aktifkan StopHealthy (X1), EStopHealthy (X2) dan GuardHealthy (X3) pada simulator. Jika Start (X0) sudah ditahan sebelum syarat terpenuhi, kedua keluaran tetap mati. Lepaskan X0 agar M0 siap, lalu tekan lagi untuk mengunci permintaan jalan M1. Horn Y1 aktif selama T0 menghitung K30 (3 detik, 100 ms per hitungan). Setelah itu Y1 mati dan motor Y0 aktif.

Saat simulasi, X3 dimatikan ketika motor berjalan. Kedua keluaran mati. Pemulihan X3 saat X0 ditahan melebihi waktu tunda tidak menyalakan motor. Setelah X0 dilepas dan ditekan lagi, horn berbunyi. X1 dimatikan untuk menghentikannya. Sinyal virtual ini bukan rangkaian keselamatan.

GX Works2 menampilkan 27 step. Dua network, 25 instruksi termasuk END dan sembilan komentar cocok dengan hasil baca balik.

[Masukan Ladder](request.json) · [Ekspor MAIN](native/MAIN.csv) · [Baca balik](native/readback.json) · [Sinyal](signals.csv) · [Hasil pengujian](native-evidence.json) · [SHA-256](source-files.json)
