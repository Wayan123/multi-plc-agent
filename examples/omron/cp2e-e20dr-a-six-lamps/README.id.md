# Enam lampu indikator pada Omron CP2E-E20DR-A

[English](README.md) · **Bahasa Indonesia** · [Contoh Omron](../README.id.md)

Contoh ladder ini diuji pada trainer CP2E-E20DR-A yang terisolasi dengan enam lampu indikator 24 VDC. Backend MCP Omron membuat dan memeriksa proyek secara **offline**. Operator mengunduh program melalui CX-Programmer. Setelah itu, agen memakai GUI CX-Programmer melalui Windows-MCP untuk membandingkan program yang terpasang dan menjalankan tiga siklus. Backend MCP tidak terhubung ke PLC dan tidak menulis ke perangkat fisik.

![Rekaman webcam enam lampu indikator menyala berurutan selama tiga siklus](../../../contoh/omron/cp2e-e20dr-a-six-lamps/media/cp2e-six-lamps.gif)

Cuplikan webcam 27 detik ini mencakup ketiga urutan. Jeda di antara siklus dipotong. Pada `00:00`, `00:09`, dan `00:18`, tiap cuplikan dimulai dengan semua lampu padam. Lampu menyala berurutan, lalu padam lagi. Ini rekaman perangkat fisik, bukan simulasi atau pengukuran waktu.

## Ladder dan peta output

Pada scan pertama, ladder memerintahkan keenam coil padam. Setelah itu, lampu 01–06 menyala satu per satu menggunakan enam instruksi `TIM` dengan preset BCD `#0010` (nominal satu detik per lampu). Rung timer dieksekusi dalam urutan terbalik agar timer berikutnya mulai pada scan selanjutnya. Setiap output ditulis oleh satu coil. Setelah lampu 06, semua output tetap padam sampai scan pertama berikutnya. **Urutan dimulai otomatis saat PLC mulai menjalankan program. Tidak ada input Start atau pengulangan terus-menerus.**

| Lampu trainer | Coil output CIO |
| --- | --- |
| 01 | `100.00` |
| 02 | `100.01` |
| 03 | `100.02` |
| 04 | `100.03` |
| 05 | `100.04` |
| 06 | `100.05` |

Alamat tersebut adalah pemetaan yang diverifikasi pada satu trainer, bukan susunan terminal atau diagram pengawatan. Gunakan meja praktikum khusus dengan pengawatan output dan common yang sudah diperiksa serta catu 24 VDC yang sesuai untuk lampu. Jangan gunakan contoh ini pada mesin produksi, untuk pengawatan tegangan listrik PLN, atau untuk fungsi keselamatan.

## Membuka, memeriksa, dan membuat ulang proyek

1. Buka salinan [CP2E_Six_Lamps.cxp](../../../contoh/omron/cp2e-e20dr-a-six-lamps/mcp/CP2E_Six_Lamps.cxp) secara offline di CX-Programmer berlisensi. Periksa perangkat `CP2E`, CPU `E`, dan `Main → Six_Lamp_Sequence`. Editor menampilkan keluarga CPU; `CP2E-E20DR-A` adalah model trainer fisik.
2. Periksa [sumber JSON](../../../contoh/omron/cp2e-e20dr-a-six-lamps/program.json), [mnemonic](../../../contoh/omron/cp2e-e20dr-a-six-lamps/program.il), [baca balik CXP tersimpan](../../../contoh/omron/cp2e-e20dr-a-six-lamps/mcp/CP2E_Six_Lamps.readback.il), dan [peta sinyal hanya-baca](../../../contoh/omron/cp2e-e20dr-a-six-lamps/signals.csv). Jalankan **PLC → Compile All PLC Programs** secara offline. CX-Programmer 9.75 (`9.7.5.6`) melaporkan **0 error / 0 warning** sebelum dan sesudah simpan/buka ulang, dengan Unit Ver. 1.0 untuk pemeriksaan program.
3. Untuk membuat ulang, gunakan [loader MCP Omron](../../../contoh/omron/README.md#rebuilding-through-the-installed-mcp) dengan JSON sumber, jalur keluaran baru, serta CXT kosong `CP2E / E` yang dibuat di CX-Programmer dengan mode timer BCD (`--template`). Backend eksternal memerlukan koreksi profil CP2E-E lokal, yang **tidak disertakan**. Jangan anggap seed draf atau backend tanpa koreksi mendukung target ini. CXP yang disediakan bisa dibuka tanpa backend itu. Setelah penyuntingan, kompilasi, simpan/buka ulang, dan baca balik hasilnya.
4. Untuk uji fisik opsional, operator yang berwenang memastikan trainer terisolasi, tidak memiliki beban lain, dan proyek lama sudah dicadangkan. Pada uji asli, operator mengunduh program secara manual, lalu memakai **Transfer → Compare with PLC → Program(s)**. Webcam sudah merekam sebelum PLC mulai menjalankan program. Setiap perpindahan **PROGRAM → RUN** memulai satu urutan. Tiga siklus dijalankan tanpa unduh ulang, force, atau perubahan ladder dan parameter. Mode terakhir yang teramati: **RUN**.

## Memeriksa tanpa PLC

Gunakan Python 3.10+ dari root repo dan jalankan [perintah uji model scan Omron](README.md#check-without-a-plc). Hasil yang diharapkan: 81 scan lulus, semua lampu padam saat inisialisasi, keenam output menyala berurutan, lalu tetap padam.

## Hasil verifikasi

| Bukti | Hasil |
| --- | --- |
| Penulisan offline melalui MCP dan baca balik CXP tersimpan | 12 rung dan 35 instruksi cocok setelah menyamakan alias scan pertama dan nol di depan nomor timer |
| Kompilasi vendor sebelum dan sesudah simpan/buka ulang | 0 error / 0 warning pada kedua percobaan |
| Model scan Python | 81 scan dengan langkah model 100 ms; bukan CX-Simulator |
| PLC fisik | `Compare successful` untuk **Program(s)**; tiga urutan terlihat pada satu trainer CP2E-E20DR-A |
| CX-Simulator, ketepatan waktu, dan fungsi keselamatan | Tidak diuji |

[Bukti verifikasi dan hash SHA-256](../../../contoh/omron/cp2e-e20dr-a-six-lamps/verification.json). Hasil uji fisik hanya berlaku untuk trainer ini dan keenam lampunya. Rujukan: [manual perangkat keras CP2E W613](https://assets.omron.eu/downloads/latest/manual/en/w613_cp2e_hardware_users_manual_en.pdf) dan [manual pengoperasian CX-Programmer W446](https://files.omron.eu/downloads/latest/manual/en/w446_cx-programmer_operation_manual_en.pdf).
