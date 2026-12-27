# Mitsubishi FX3U · GX Works2

[English](README.md) · **Bahasa Indonesia**

Ketiga latihan memakai GX Works2 1.580.0.1 berbahasa Inggris, FX3U/FX3UC, Simple Project tanpa label dan program Ladder `MAIN`. Mulai dengan memori latihan kosong. Jangan gunakan untuk fungsi keselamatan, lalu lintas nyata atau mesin produksi.

- [01 · Interlock dan horn](01-digital-interlock/README.id.md): 27 step, 25 instruksi termasuk END, 9 komentar perangkat.
- [02 · Start/stop bertimer](02-digital-start-stop/README.id.md): 26 step, 24 instruksi, 8 komentar.
- [07 · Lampu lalu lintas dan penyeberang](07-traffic-light/README.id.md): 182 step, 166 instruksi, 52 komentar.

## Membuka latihan secara offline

1. Buat proyek baru lewat **Project → New**. Pilih **FXCPU → FX3U/FX3UC → Simple Project → Ladder**. Nonaktifkan **Use Label**. Jangan gunakan proyek pribadi. Impor CSV mengganti isi editor aktif. Saat agen mengendalikan GUI, jangan gunakan mouse, keyboard atau PC sampai selesai.
2. Buka MAIN kosong. Pilih **Edit → Read from CSV File**, lalu `native/MAIN.csv` dalam folder kasus. Berkas ini ekspor asli editor dalam UTF-16 dengan pemisah tab. Jangan simpan ulang melalui spreadsheet. Isikan pasangan alamat dan nama dari `device_comments` di `request.json` ke **Global Device Comment**. Impor komentar terpisah sempat terlihat selesai padahal tabel masih kosong.
3. Kembali ke MAIN. Jalankan **Compile → Rebuild All** lalu **Tool → Check Program** dengan kelima pemeriksaan aktif. Simpan sebagai `.gxw` baru, tutup dan buka ulang. Ketiga kasus menghasilkan “No error found”. Jumlah error dan warning kompilator secara terpisah tidak tersedia.
4. Jalankan `mitsubishi_inspect_gxw_project` pada berkas tersimpan. Simpan objek `data` dari hasilnya sebagai JSON lokal. Dari direktori utama repositori, bandingkan dengan ekspor editor dan daftar komentar:

```sh
python3 examples/mitsubishi/verify.py examples/mitsubishi/01-digital-interlock /lokasi/inspeksi.json
```

Pemeriksa hanya membaca berkas. Ia menggabungkan operand timer pada baris lanjutan dan menyamakan penulisan X000 dengan X0. Urutan instruksi termasuk END dan komentar harus cocok. Memakai `native/readback.json` hanya memeriksa bukti yang disertakan, bukan build baru. Arsip `.gxw` asli disimpan lokal karena memuat jalur komputer.

## Membuat ulang lewat MCP

Panggil `list_plc_backends` dan gunakan awalan `mitsubishi_`. Pakai runtime GXWorks Agent dengan indeks FX3U. Buat proyek `FX3U` dengan `target_mode=ladder`, lalu panggil `get_generation_context` dengan spesifikasi lengkap dan `workflow=direct_generation`. Selesaikan seluruh halaman konteks. Pada rilis 0.3.3, isi `request.json` langsung menjadi parameter `ladder` untuk `create_program_candidate`, bukan pembungkus `result`. Gunakan `program_name=MAIN` dan `generation_context_id` baru. Jalankan `validate_current_program` dan ambil CSV melalui `get_project_artifacts` untuk langkah 2. Jika balasannya berisi `duplicate_coils`, perbaiki dulu sebelum memakai berkasnya. Pertahankan persetujuan operator. Usulan impor belum berarti impor dijalankan.

[Generator bersama](../teaching_cases.py) memakai `request_for('mitsubishi', nomor)`. Penggabungan cabang membuat jumlah baris masukan berbeda dari jumlah network, instruksi dan step. Lihat [catatan validasi](../../docs/operations/cross-vendor-examples.md#mitsubishi-gx-works2-fx3u) untuk batas parser snapshot 1.580E.

## Simulasi saja

Pilih **Debug → Start/Stop Simulation** tanpa simulator lain yang aktif. Pastikan simulator FX, status RUN dan `Monitor Executing MAIN (Read Only)` sebelum mengubah input virtual. Jika target tidak jelas, jangan ubah nilai. Hentikan simulasi setelah selesai. Pengamatan ini bukan trace MX Component, pengukuran waktu tiap scan atau uji PLC fisik. `signals.csv` hanya peta logika baca-saja.
