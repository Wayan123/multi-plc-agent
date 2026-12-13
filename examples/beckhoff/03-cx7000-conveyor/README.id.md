# Konveyor CX7000: ladder offline ARMV7-M

[English](README.md) · **Bahasa Indonesia** · [Contoh PLC](../../README.id.md)

Buka salinan [solusi TwinCAT](native/Conveyor.sln) atau buat ulang dari [request.json](request.json). Keenam rung menggunakan logika yang sama dengan [versi RT x64](../01-twincat-rt-x64-conveyor/). Perbedaannya ada pada target kompilasi, bukan pengawatan.

## Permintaan pembuatan program

> Gunakan MCP Beckhoff dengan target `cx7000`. Buat solusi konveyor offline baru. Pertahankan permintaan jalan setelah StartPB ditekan selama StopNC dan EStopHealthy aktif dan batch belum selesai. Bunyikan Horn selama tiga detik sebelum Motor aktif. Hitung transisi naik `Motor AND PartSensor`, gunakan CountReset untuk mereset penghitung, dan nyalakan BatchLamp saat hitungan mencapai sepuluh. Hentikan permintaan jalan pada siklus berikutnya. Panggil MAIN melalui PlcTask setiap 10 ms. Simpan, buka ulang, kompilasi dan bandingkan hasil ekspor. Jangan aktifkan konfigurasi, sambungkan PLC, atau unduh program.

## Mengulangi verifikasi

1. Siapkan [backend offline](../../../backends/beckhoff/) di ruang kerja khusus. Aktifkan izin tulis hanya untuk pembuatan proyek. Kirim objek JSON ke `beckhoff_validate`, lalu tambahkan `"path": "arm/Conveyor.sln"` untuk `beckhoff_write_ladder`. Pertahankan `"target": "cx7000"` pada kedua panggilan.
2. Salin hanya berkas dalam [daftar SHA-256](source-files.json) dari `native/` ke direktori `cold/` baru. Pertahankan struktur folder dan `.beckhoff-mcp.json`. Jangan salin `.vs`, pustaka atau cache kompilasi.
3. Panggil `beckhoff_export_pou` dan `beckhoff_build` dengan `{"path":"cold/Conveyor.sln"}`. Keduanya membaca target dari berkas penanda. Periksa platform aktif dan konfigurasi Engineering pada log build.

## Hasil 13 Desember 2026

XAE 3.1.4026.27 awalnya membuka salinan tanpa cache pada `TwinCAT OS (x64)`. Backend memilih **TwinCAT OS (ARMV7-M)** sebelum ekspor. Kompilasi awal dan kompilasi ulang masing-masing menghasilkan **0 error, 0 warning, 0 proyek gagal**. Tiga sesi XAE menghasilkan enam rung, sebelas deklarasi (sembilan BOOL, TON, dan CTU), serta pemanggilan tugas 10 ms yang cocok. Lihat [bukti native](native-evidence.json).

[Daftar sinyal](signals.csv) belum memuat alamat terminal. Konfigurasi slot CX7028, simulasi, koneksi perangkat keras, dan eksekusi pada PLC belum diuji. Jika StartPB tetap ditekan saat syarat operasi kembali terpenuhi, urutan bisa berjalan lagi. Contoh latihan ini bukan pengendali keselamatan atau prosedur commissioning.
