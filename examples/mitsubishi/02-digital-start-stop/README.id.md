# 02 · Start/stop bertimer

[English](README.md) · **Bahasa Indonesia** · [Panduan offline](../README.id.md)

X1 (StopHealthy) dan X2 (EStopHealthy) harus aktif. Kasus ini tidak memakai input pelindung. Lepaskan Start (X0) agar M0 siap, lalu tekan untuk mengunci permintaan jalan M1. T0 memakai K30 dengan basis 100 ms. Horn Y1 aktif selama waktu tunda. Setelah sekitar tiga detik Y1 mati dan motor Y0 aktif.

Di GX Simulator2, menahan X0 sebelum X1 dan X2 aktif tidak menyalakan keluaran. Melepas lalu menekan X0 memulai urutan horn dan motor. X2 dimatikan saat motor berjalan dan kedua keluaran mati. Pemulihan X2 selama X0 ditahan tidak memicu start ulang. Horn baru aktif setelah X0 dilepas dan ditekan lagi. X1 dimatikan untuk menghentikannya. X2 hanya simulasi, bukan fungsi henti darurat.

GX Works2 menampilkan 26 step. Dua network, 24 instruksi termasuk END dan delapan komentar cocok dengan hasil baca balik.

[Masukan Ladder](request.json) · [Ekspor MAIN](native/MAIN.csv) · [Baca balik](native/readback.json) · [Sinyal](signals.csv) · [Hasil pengujian](native-evidence.json) · [SHA-256](source-files.json)
