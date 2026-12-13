# Konveyor CX7000 dengan I/O digital CX7028

[English](README.md) · **Bahasa Indonesia** · [Contoh PLC](../../README.id.md)

Contoh ini menggunakan [enam rung konveyor ARM](../03-cx7000-conveyor/README.id.md) dengan konfigurasi onboard terpisah. Target kompilasinya **TwinCAT OS (ARMV7-M)**. Empat slot digital menyediakan delapan input dan empat output. Lima input dan tiga output dipakai. `RunReq` tetap internal.

## Mengulangi pemeriksaan offline

1. Gunakan [backend Beckhoff](../../../backends/beckhoff/) dengan XAE 3.1.4026.27 dan deskripsi OnboardIo CX7028-0000-0121. Buka salinan [Conveyor.sln](native/Conveyor.sln) secara offline atau salin enam [berkas sumber](source-files.json) dari `native/` ke subfolder `cold/` baru di ruang kerja. Pertahankan struktur folder dan `.beckhoff-mcp.json`.
2. Panggil `beckhoff_export_pou` dengan `{"path":"cold/Conveyor.sln","include_xml":true}`. Bandingkan deklarasi, tugas dan [tautan native](native-links.xml) dengan [daftar sinyal](signals.csv). Jalankan `beckhoff_build` dengan `{"path":"cold/Conveyor.sln"}`. Pastikan `ok` dan `io_mapping_verified` sama-sama bernilai `true`.
3. Untuk membuat ulang, kirim [request.json](request.json) ke `beckhoff_validate`. Tambahkan `"path":"fresh/Conveyor.sln"` lalu panggil `beckhoff_write_ladder` dengan izin tulis aktif. Tidak perlu memindai perangkat atau membuat tautan secara manual. Validasi input saja bukan bukti bahwa pemetaan tersimpan.

## Pemetaan kanal digital

| Slot | Modul XAE | Mode | Input | Output |
| --- | --- | --- | --- | --- |
| 1 | 1 | DIO_2x | DI1 StartPB, DI2 StopNC | DO1 Horn, DO2 Motor |
| 2 | 3 | DIO_2x | DI3 EStopHealthy, DI4 PartSensor | DO3 BatchLamp, DO4 kosong |
| 3 | 5 | DI_2x | DI5 CountReset, DI6 kosong | — |
| 4 | 7 | DI_2x | DI7 dan DI8 kosong | — |

Alamat IEC di CSV adalah bit memori I/O PLC, bukan nomor terminal listrik. Posisi genap pada daftar modul ESI kosong. Hanya revisi 0121 diterima karena saat permintaan uji menyebut 0118, editor justru membuat 0121.

## Hasil dan batas pengujian

[Bukti native](native-evidence.json) mencatat pembuatan, simpan/buka ulang, ekspor dari salinan tanpa cache, dan kompilasi ulang. Kedua kompilasi menghasilkan 0 error, 0 warning dan 0 proyek gagal. Keenam rung, sebelas deklarasi, delapan tautan dan pemanggilan MAIN setiap 10 ms cocok pada ketiga pemeriksaan. Salinan portabel tidak menyertakan AMS Net ID komputer, ikon, TMC, pustaka atau cache IDE.

Tidak ada pemindaian, aktivasi, download, simulasi, atau uji perangkat keras. `EStopHealthy` hanya sinyal status untuk latihan, bukan fungsi keselamatan. Start yang tetap aktif dapat memulai urutan lagi. Contoh ini bukan diagram pengawatan.
