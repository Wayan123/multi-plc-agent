# 08 — Progres batch lima unit

**TM221C24R · EcoStruxure Machine Expert - Basic 1.3** · [English](README.md)

[Program LD](native/BatchProgress.smbp) ini menghitung persentase dari pencacah turun, bukan dari masukan analog. [Daftar sinyal](signals.csv) hanya untuk dibaca. Alamatnya bukan konfirmasi pemasangan kabel.

## Urutan yang diharapkan

Pastikan `UNIT_PULSE` mati. Aktifkan `LOAD_BATCH` minimal satu siklus program, lalu lepaskan saat `UNIT_PULSE` masih mati. Program mengisi target dan `%C1.V` dengan angka lima. Jangan mengandalkan nilai lama sebelum langkah ini. Setiap transisi pulsa dari mati ke aktif menurunkan sisa satu unit. Pulsa yang ditahan tidak dihitung berulang kali.

Setelah pulsa pertama, progres menjadi 20%. Pulsa kelima membuat progres mencapai 100% dan `BATCH_DONE` aktif. Kondisi `%C1.V > 0` mencegah putaran dari nol ke 9999 pada pulsa berikutnya. `%C1.D` menunjukkan nilai sama dengan preset, bukan sisa nol. `UNIT_NUMBER` menampilkan nomor unit berikutnya dan tetap lima setelah selesai. Aktifkan `LOAD_BATCH` lagi untuk batch berikutnya.

## Mengulang secara offline

1. Panggil `schneider_new_project` dengan `template: "TM221C24R"` dan `path` baru berakhiran `.smbp`. Alamat contoh ini melebihi kapasitas I/O template bawaan TM221M16R/G.
2. Tambahkan `path` itu ke [request.json](request.json) untuk `schneider_validate`, kemudian `schneider_write_program`. Penulisan mengganti seluruh rung POU pertama dan menyimpan cadangan `.bak`.
3. Jalankan `schneider_compile` dengan `path`, `rungs` dan `to_ladder: true`. Periksa kedua status compiler, tujuh rung LD, IL, ekspresi dan preset yang tersimpan.
4. Buka ulang dan compile tanpa konversi. Bandingkan `schneider_read_program` dengan permintaan awal. Lihat [bukti native](native-evidence.json) dan [hash file](source-files.json).

Argumen pertama operasi adalah tujuan `%MW`. `%Cn.V` hanya bisa dibaca. Pembagi berupa register wajib diperiksa dengan `NE`, `GT` atau `LT` terhadap nol secara seri di luar cabang. Pemeriksaan itu tidak menjamin operasi lain bebas overflow. Periksa `%S18` jika mengubah rentang nilai.

Urutan di atas adalah perilaku rancangan, bukan hasil simulasi. Tidak ada koneksi PLC, pengujian I/O fisik atau verifikasi keselamatan.
