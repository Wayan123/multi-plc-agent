# 07 · Lampu lalu lintas empat arah dan penyeberang

[English](README.md) · **Bahasa Indonesia** · [Panduan offline](../README.id.md)

Dari memori kosong, M11–M18 memilih delapan fase: semua merah (2 dtk), utara/selatan hijau (10 dtk), kuning (3 dtk), semua merah (2 dtk), timur/barat hijau (10 dtk), kuning (3 dtk), semua merah (2 dtk), penyeberang hijau (5 dtk). T0–T7 memakai basis 100 ms. M19–M34 merekam syarat bertahan dan berpindah sebelum pembaruan fase. M35–M39 hanya memberi izin ketika satu fase valid. Keempat belas lampu memakai M100–M113, bukan keluaran fisik.

M10 di-SET satu kali untuk menandai inisialisasi. Pemeriksa statis memberi catatan informasional `LATCH_WITHOUT_RESET`. Mulai ulang latihan dengan memori kosong. Model scan memadamkan hijau dan kuning saat fase bertumpuk. Uji itu tidak membuktikan pemulihan gangguan atau keselamatan lalu lintas.

GX Simulator2 memperlihatkan M18 → M11 → M12 → M13 → M14 → M15 → M16 → M17 → M18 dalam 132 sampel layar. Pengamatan dimulai di tengah fase. Waktu sampel bukan durasi satu periode penuh, waktu scan atau bukti semua kondisi lampu. GX Works2 menampilkan 182 step. Semua 41 network, 166 instruksi termasuk END dan 52 komentar cocok.

[Masukan Ladder](request.json) · [Ekspor MAIN](native/MAIN.csv) · [Baca balik](native/readback.json) · [Sinyal](signals.csv) · [Hasil pengujian](native-evidence.json) · [SHA-256](source-files.json)
