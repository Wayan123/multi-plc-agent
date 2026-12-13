# 08 — Menghitung lima komponen dengan Delta DVP-ES2

[English](README.md)

Buka [ES2Batch.dvp](native/ES2Batch.dvp) secara offline di WPLSoft 2.52 berbahasa Inggris. Contoh ini hanya memakai relay dan register internal, tanpa alamat I/O fisik. [request.json](request.json) memuat sumber ladder. [signals.csv](signals.csv) adalah referensi baca saja, bukan konfigurasi koneksi HMI.

## Cara membaca ladder

Mulai dengan `M0` mati. Saat `M1` aktif, target `D1` diisi lima dan hitungan `D0` dihapus. Setelah reset dilepas, setiap transisi naik `M0` menambah satu sampai target tercapai. Transisi turun menyalin hitungan ke `D5000`. Register ini tersedia di ES2 tetapi di luar rentang SS2. Reset tidak menghapus nilai pada transisi turun terakhir.

Cabang paralel mengaktifkan `M2` jika hitungan negatif atau melebihi target. `D2` menyimpan jumlah tersisa. `MUL D0 K100 D4` menyimpan hasil pada pasangan `D5:D4`. Dengan batas lima komponen, hasil masih muat di satu word bertanda. Jika `D1 > 0`, `DIV D4 D1 D6` menghasilkan persentase bulat di `D6` dan sisa pembagian di `D7`. Urutan yang diharapkan setelah reset adalah 0, 20, 40, 60, 80, 100 persen. `M3` menandai batch selesai dengan target bukan nol. Jika syarat rung aritmetika tidak terpenuhi, register menyimpan hasil terakhir. Urutan ini merupakan rancangan, bukan hasil uji runtime.

## Membuat ulang melalui MCP

1. Tutup WPLSoft. Biarkan desktop Windows terbuka dan jangan gunakan mouse atau keyboard selama proses. Gunakan backend `delta`, Python Windows dengan pywinauto dan pywin32, serta `--allow-write`. Pilih lokasi proyek baru di folder lokal tepercaya.
2. Jalankan `delta_validate` dengan seluruh isi permintaan. Panggil `delta_new_project` dengan `template: "ES2"` dan jalur berkas, lalu `delta_write_ladder` dengan jalur dan permintaan yang sama. Periksa `written`, `saved`, `model_matches`, `il_matches`, `aliases_match`, dan `rung_comments_written`.
3. Panggil `delta_compile` dalam sesi editor baru, lalu `delta_read_il`. Cocokkan IL, komentar perangkat, dan teks segmen. Nomor baris dimulai dari nol. Karena cabang perbandingan memakai dua baris, komentar berikutnya ada di baris 11, bukan 10.

Lihat [bukti native](native-evidence.json) dan [hash SHA-256](source-files.json). WPLSoft melaporkan kesalahan tata bahasa, tanpa jumlah peringatan terpisah. Tidak ada simulasi, transfer PLC, pemeriksaan pengawatan, atau pengujian I/O fisik. Berkas ini bukan proyek DIADesigner.
