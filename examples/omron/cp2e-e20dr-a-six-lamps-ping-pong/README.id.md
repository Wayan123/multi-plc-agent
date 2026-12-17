# Enam lampu bolak-balik pada Omron CP2E-E20DR-A

[English](README.md) · **Bahasa Indonesia** · [Contoh Omron](../README.id.md)

Program terpisah untuk trainer enam lampu. [Contoh satu arah](../cp2e-e20dr-a-six-lamps/README.id.md) tetap utuh.

- Saat mulai RUN, semua lampu padam pada scan pertama. Setelah itu urutan berjalan otomatis, tanpa tombol Start.
- Dari lampu 01, urutan `02 → 03 → 04 → 05 → 06 → 05 → 04 → 03 → 02 → 01` diulang lima kali. Total 51 langkah menyala, termasuk 01 pertama dan 01 saat kembali terakhir. Lampu di titik balik tidak didobel.
- Hanya satu lampu menyala per langkah, nominal 1 detik (`TIM 0000 #0010`, BCD). Setelah langkah terakhir, semua lampu tetap padam sampai PLC mulai RUN lagi. Durasi ini bukan hasil ukur relay.

Lampu 01–06 memakai CIO `100.00`–`100.05` berurutan. `W0.00`–`W0.09` menyimpan satu fase aktif; `W1` menyimpan salinan fase sebelumnya agar satu pulsa timer `W2.00` hanya memajukan satu fase. `CNT 0001 #0005` menghitung kedatangan kembali di lampu 01. Seusai lampu 01 kelima pada arah balik, pulsa berikutnya mengakhiri urutan.

## Kontrak HMI baca-saja

[signals.csv](signals.csv) berisi enam perintah keluaran BOOL, bukan umpan balik. [hmi-contract.json](hmi-contract.json) mencatat hash ladder, CXP tersimpan, bukti verifikasi dan peta sinyal. `model_masks` berisi perubahan selama 701 scan model dengan langkah 100 ms. Bit 0 mewakili lampu 01. Kondisi awal dan akhir padam. Uji model memeriksa setiap transisi dan urutan enam koil OUT. Perubahan hash harus ditinjau, bukan diperbarui otomatis.

Gunakan alamat direktori absolut contoh ini sebagai `--cp2e-source` di [multi-hmi-agent](https://github.com/Wayan123/multi-hmi-agent) untuk membandingkan simulasi lokal Weintek dengan model tanpa koneksi PLC. Trainer ini terpisah dari katalog bernomor `check_sync.py`.

## Pemeriksaan

1. Tinjau [sumber ladder](program.json). Buka salinan [CXP](CP2E_Six_Lamps_Ping_Pong.cxp) secara offline, dengan `CP2E / E → Main (00) → Six_Lamp_Ping_Pong`. Pertahankan mode timer/counter BCD. [Catatan verifikasi](verification.json) memisahkan bukti editor, model, dan PLC fisik.
2. Jalankan `python3 -m pytest tests/test_omron_ping_pong.py -q` dari akar repo. Tes model memeriksa hanya satu output aktif, urutan 51 langkah, padam setelah selesai, dan restart di tengah atau setelah urutan. Ini bukan CX-Simulator atau pembuktian I/O fisik.
3. Uji fisik hanya pada trainer enam lampu terisolasi setelah pemetaan I/O dan backup diperiksa, serta file dan perubahan mode disetujui operator. Ikuti [skill transfer](../../../skills/omron-cx-transfer/SKILL.md) di luar router MCP. Pastikan keenam lampu terlihat di kamera sebelum RUN. Jangan gunakan mouse, keyboard, atau CX-Programmer selama agen mengendalikan sesi.

## Hasil pada trainer

Program lama cocok dengan cadangan sebelum transfer. CX-Programmer mentransfer **Program(s) saja** lewat USB dan melaporkan **Compare successful** saat PLC masih di PROGRAM. Upaya pertama untuk masuk RUN berhenti sebelum mengirim perintah karena ada input dari PC. Saat koneksi berikutnya, PLC sudah di RUN. Webcam merekam urutan lengkap: lima kali maju, lima kali balik, lalu semua lampu padam. Ini satu uji trainer, bukan pengukuran waktu presisi atau uji keselamatan.

Bukan untuk mesin produksi atau fungsi keselamatan.
