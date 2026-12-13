# Sysmac Studio: interlock digital dan klakson peringatan

[English](README.md) · **Bahasa Indonesia** · [Katalog](../../README.id.md)

Latihan lima rung ini memakai variabel lokal NX1P2-1040DT. Saat ketiga syarat operasi terpenuhi, lepaskan Start lalu tekan kembali. Klakson diberi perintah aktif selama tiga detik sebelum perintah motor. Jika satu syarat hilang, permintaan jalan gugur dan Start harus dilepas lalu ditekan lagi. Ini perilaku rancangan ladder, bukan hasil pengukuran mesin. `EStopHealthy` dan `GuardHealthy` hanya masukan latihan, bukan fungsi keselamatan.

## Mengulangi uji offline

1. Tutup Sysmac Studio. Aktifkan backend `sysmac` dengan Python Windows, pywinauto, pywin32, Sysmac Studio 1.47 berbahasa Inggris dan `--allow-write`. Gunakan satu sesi MCP. Jangan gunakan desktop selama otomasi berlangsung.
2. Kirim `program`, `variables`, dan `rungs` dari [request.json](request.json) ke `sysmac_validate`. [Program0.xml](Program0.xml) adalah berkas masukan IEC 61131-10, bukan proyek lengkap atau hasil ekspor vendor. Impor saja tidak mengatur penjadwalan.
3. Kirim permintaan lengkap ke `sysmac_write_program`. Backend mengganti Program0 kosong pada proyek baru, memasukkan program hasil impor ke PrimaryTask, menyimpan, menutup, membuka ulang, lalu menjalankan build offline. Pastikan `ok`, `saved_closed_reopened`, `logic_matches`, dan `task_bound` bernilai `true`.
4. Panggil `sysmac_read_program` dengan `{"program":"Program0"}` dan `sysmac_build` dengan `{}`. Bandingkan lima rung dan penugasan dengan [bukti native](native-evidence.json). Di **Configurations and Setup → Task Settings → Program Assignment Settings**, periksa bahwa Program0 berada pada urutan pertama di PrimaryTask dengan status awal Run. Ini tidak mengubah mode operasi PLC.

Editor tetap terbuka untuk ditinjau. Tutup editor sebelum memulai sesi berikutnya. Task khusus, pemetaan [sinyal](signals.csv) fisik, simulasi, dan perangkat keras belum diuji. Lihat [catatan verifikasi](../../../docs/operations/cross-vendor-examples.md#sysmac-studio-task-assignment) dan [hash berkas](source-files.json).
