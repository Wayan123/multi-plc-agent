# multi-plc-agent

[English](README.md) · **Bahasa Indonesia**

Satu server MCP yang membuat agen AI bisa menulis program ladder di banyak software engineering PLC: Mitsubishi GX Works2, Siemens TIA Portal, Omron CX-Programmer dan Sysmac Studio, CODESYS, Schneider Machine Expert - Basic, Delta WPLSoft dan DIADesigner, Beckhoff TwinCAT, Outseal Studio, dan Haiwell Happy.

multi-plc-agent menjalankan satu server MCP per software, memberi setiap tool awalan vendor (`mitsubishi_`, `siemens_`, `omron_`, `sysmac_`, `codesys_`, `schneider_`, `delta_`, `delta_dia_`, `beckhoff_`, `outseal_`, `haiwell_`), lalu menyajikannya sebagai satu server. Setiap backend tetap memakai alur persetujuan dan pemeriksaan keamanannya sendiri. Router menambahkan satu aturan bersama: tool yang bekerja pada PLC yang sedang berjalan atau menghapus isi proyek tidak disajikan. Backend GX Works2, TIA Portal, dan CX-Programmer adalah proyek pihak ketiga; backend lainnya ada di [`backends/`](backends).

Lihat [panduan kontribusi](CONTRIBUTING.id.md).

## Software yang didukung

### Status

Kotak dicentang hanya setelah software benar-benar dijalankan: program ditulis, compile/build 0 error, dan read-back cocok. Kotak yang belum dicentang adalah rencana; kotak itu dicentang di PR yang menambahkan dan memverifikasi backend-nya.

**Sudah didukung (11 software, 9 vendor/platform)**

- [x] Mitsubishi GX Works2 (FX3U)
- [x] Siemens TIA Portal V20 (S7-1200)
- [x] Omron CX-Programmer (CP1E; [tujuh probe awal](examples/omron/cpu-probes/) dan [28 profil CP1H/CP2E/CP1L/CJ2 tambahan](examples/omron/cpu-probes/extended/) diverifikasi di editor dengan koreksi backend lokal; [contoh terpisah CP2E-E20DR-A](examples/omron/cp2e-e20dr-a-six-lamps/README.id.md) diuji pada trainer fisik dan menyertakan video)
  - [x] CP1L M/L/L10 dan CP1L-E EM/EL; CJ2M CPU11–15/31–35; CJ2H CPU64–68 dengan atau tanpa EIP: ladder dan hasil baca balik di editor telah diverifikasi.
- [x] Omron Sysmac Studio (NX/NJ)
- [x] CODESYS V3.5
- [x] Schneider EcoStruxure Machine Expert - Basic (M221)
- [x] Delta WPLSoft (DVP)
- [x] Delta DIADesigner (DVP28SV3, LD offline dengan operator di Windows)
- [x] Outseal Studio (Nano / Mega)
- [x] Haiwell Happy (C/T/N/H)
- [x] Beckhoff TwinCAT 3 (ladder offline RT x64 dan [CX7000 ARMV7-M](examples/beckhoff/03-cx7000-conveyor/README.id.md); uji OIP/OpenPLC/ADS terpisah pada x64)

**Direncanakan**

- [ ] Mitsubishi GX Works3 (iQ-F / iQ-R): terblokir, GX Works3 crash di mesin pengembang
- [ ] Siemens TIA Portal V21: didukung backend, belum dijalankan di sini
- [ ] Omron: cakupan runtime, komunikasi, pengalamatan tidak langsung, FB, interrupt, dan varian kelistrikan masih perlu diperluas. Percobaan CX-Simulator pada CP1L M dan CJ2M CPU31 terhalang galat komunikasi CX-Server sebelum program ditransfer.
- [ ] Verifikasi perangkat CX7000 terpasang, pengawatan dan perilaku I/O pada perangkat keras
- [ ] Delta ISPSoft: target terpisah, instalasi dan verifikasi belum dikonfirmasi
- [ ] Schneider EcoStruxure Machine Expert (M241/M251/M262)
- [ ] Rockwell Connected Components Workbench (Micro800)
- [ ] Rockwell Studio 5000 (ControlLogix/CompactLogix)
- [ ] Inovance AutoShop / InoProShop
- [ ] LS Electric XG5000
- [ ] Keyence KV Studio
- [ ] Xinje XDPPro
- [ ] Panasonic FPWIN GR7
- [ ] Schneider Control Expert (M340/M580)
- [ ] ABB Automation Builder
- [ ] B&R Automation Studio

[Rencana integrasi HMI](docs/superpowers/plans/2026-12-10-hmi-labview-plc.md) berfokus pada pemantauan enam lampu trainer Omron CP2E tanpa menulis ke PLC. Keduanya bukan backend pemrograman PLC.

- [ ] **Haiwell Cloud SCADA Develop**: operator melaporkan impor layar secara manual berhasil, tetapi belum semua berkas diperiksa di editor. Ikuti [panduan impornya](https://github.com/Wayan123/multi-hmi-agent/blob/main/examples/haiwell/README.id.md). Berikutnya, kompilasi, buka ulang, dan bandingkan layar yang tersimpan, lalu uji urutan lampu lewat simulasi offline. Koneksi serial ke PLC masih ditunda.
- [ ] **NI LabVIEW sebagai HMI PLC**: buat VI untuk memutar ulang urutan enam lampu secara offline dan menandai data yang kedaluwarsa atau tidak tersedia. Pengerjaan ditunda hingga lingkungan pengembangan LabVIEW tersedia.

### Rincian

| Vendor | Software | Backend | Cara menulis | Diverifikasi di |
| --- | --- | --- | --- | --- |
| Mitsubishi | GX Works2 1.580 dan 1.635 | [Wayan123/gxworks-agent](https://github.com/Wayan123/gxworks-agent) (fork dari [Arienax/gxworks-agent](https://github.com/Arienax/gxworks-agent)) | Mengendalikan UI GX Works2: import CSV program dan komentar device | 1.580.0.1 UI Inggris, FX3U: program dan komentar masuk, Check Program "No error found" |
| Siemens | TIA Portal V20 / V21 | [bulaofen0036-coder/TIA_Portal_Openness_MCP](https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP) v2.7.8 | API resmi TIA Openness: LAD sebagai teks S7DCL, timer/counter sebagai SCL external source | V20, S7-1200 1212C: FB + FC + OB1 + tag masuk, compile 0 error / 0 warning |
| Omron | CX-Programmer 9.x, CP1E / CP1H / CP2E / CP1L / CJ2M / CJ2H | [BlackUppsss/Cx-Proggrammer-MCP](https://github.com/BlackUppsss/Cx-Proggrammer-MCP); koreksi lokal tidak disertakan | Menyunting `.cxt`/`.cxp` melalui [loader MCP](examples/omron/REBUILD.md#rebuilding-through-the-installed-mcp) | Tujuh probe awal: 0 error / 0 warning. [28 profil tambahan](examples/omron/cpu-probes/extended/): 0 error / 2 warning SET/RSET yang terdokumentasi, dengan simpan/buka ulang, kompilasi, dan baca balik CXP yang cocok. Model Python lulus 56 skenario / 784 pemeriksaan; ini bukan CX-Simulator. [Contoh fisik CP2E-E20DR-A](examples/omron/cp2e-e20dr-a-six-lamps/README.id.md) terpisah: perbandingan program dan tiga siklus lampu lulus; transfer dilakukan di luar MCP. |
| Omron | Sysmac Studio 1.47 (NX/NJ) | [`backends/sysmac`](backends/sysmac) | Impor XML IEC 61131-10, penugasan ke PrimaryTask, simpan, buka ulang, build dan verifikasi ladder beserta task | 1.47.0.64008, NX1P2-1040DT: [lima rung interlock](examples/sysmac/01-digital-interlock/README.id.md) cocok, Program0 di urutan pertama dengan status awal Run, build dan build ulang 0 error / 0 warning. Hanya offline. |
| CODESYS | CODESYS V3.5 SP21 | [`backends/codesys`](backends/codesys) | ScriptEngine resmi tanpa jendela (`--noUI --runscript`): proyek baru, import LD PLCopen XML, build, ekspor balik | 3.5.21.0, Control Win V3 x64: 6 rung, "Compile complete -- 0 errors, 0 warnings", logika hasil ekspor cocok |
| Schneider | EcoStruxure Machine Expert - Basic 1.3 (M221) | [`backends/schneider`](backends/schneider) | Menulis IL ke `.smbp`, compile offline dan konversi opsional ke LD di editor | 1.3.0.215: TM221M16R/G (6 rung) dan [TM221C24R](examples/schneider/08-batch-progress/README.id.md) (7 rung), "No error", logika tersimpan cocok |
| Delta | WPLSoft 2.52 (DVP-ES2/SS2) | [`backends/delta`](backends/delta) | Menulis program `.dvp`, lalu menyusun komentar, mengompilasi, dan menyimpan melalui WPLSoft | [Batch ES2](examples/delta/08-es2-batch-progress/README.id.md) dan [konveyor SS2](examples/delta/01-dvp-ss2-conveyor/): proyek baru dibuka dan dikompilasi ulang, IL, alias, dan komentar rung cocok, 0 kesalahan tata bahasa. Jumlah peringatan tidak tersedia. Tanpa simulasi atau perangkat keras. |
| Delta | DIADesigner 1.15 (DVP28SV3) | [`backends/diadesigner`](backends/diadesigner/) | `delta_dia_`: menulis LD pada salinan proyek kosong lokal, lalu membaca ekspor teks compiler | Versi Inggris 1.15.0.334: [konveyor 7 rung](examples/diadesigner/01-dvp28sv3-conveyor/), build ulang 0 error / 0 warning, task aktif dan 23 baris IL cocok. Belum diuji pada simulator atau PLC. |
| Beckhoff | TwinCAT XAE 4026.27 / PLC integration 7.1.3 | [`backends/beckhoff`](backends/beckhoff) | Automation Interface publik: impor LD PLCopen, simpan/buka ulang, kompilasi, dan ekspor independen | [RT x64](examples/beckhoff/01-twincat-rt-x64-conveyor/) dan [CX7000 ARMV7-M](examples/beckhoff/03-cx7000-conveyor/README.id.md): 6 rung, 11 deklarasi dan tugas 10 ms cocok, 0 error / 0 warning. [CX7028 revisi 0121](examples/beckhoff/04-cx7028-digital-conveyor/README.id.md): delapan tautan digital tersimpan, tanpa uji fisik. |
| Outseal | Outseal Studio 3.6 (board Nano / Mega) | [`backends/outseal`](backends/outseal) | Menulis file proyek `.plc` langsung, lalu menjalankan Test lewat UI Automation | V.3.6 Beta5, Nano V5: 7 rung, Test 0 error, file hex terbentuk; codec round-trip 18 contoh bawaan |
| Haiwell | Haiwell Happy 2.2.13 (seri C/T/N/H) | [Backend dan konfigurasi](backends/haiwell) | Impor `.hwb` ke proyek AT16S0T/P baru atau ketik rung pada salinan proyek | V2.2.13.240603, AT16S0T/P: konveyor 7 rung, IL identik, 0 error / 0 warning |
| Mitsubishi | GX Works3 | belum ada | Rencana: editor ladder [Edit] → [Import File] CSV | Belum didukung. Di mesin pengembang GX Works3 1.055H crash saat [Project] > [New]; lihat [ROADMAP.md](ROADMAP.md) |

Kolom "Diverifikasi di" hanya berisi yang benar-benar sudah dijalankan. CPU, versi, dan bahasa UI lain mungkin juga jalan, tetapi belum diuji. Software yang direncanakan (Delta ISPSoft, Rockwell, Keyence, Inovance, LS, dan lainnya) ada di [ROADMAP.md](ROADMAP.md).

Tujuh probe CPU tersebut menyertakan proyek CXP siap dibuka, output compiler,
hash sumber dan GIF dari dua tangkapan langkah native yang benar-benar dijalankan.
GIF bukan rekaman simulasi. Rebuild lewat MCP membutuhkan koreksi backend lokal
yang didokumentasikan; membuka CXP yang disertakan tidak membutuhkan backend itu.

## Contoh siap pakai

Buka [katalog contoh bahasa Indonesia](examples/README.id.md), [panduan Omron](examples/omron/README.id.md), atau [demo enam lampu CP2E-E20DR-A](examples/omron/cp2e-e20dr-a-six-lamps/README.id.md). Panduan bahasa Inggris tetap menjadi halaman default; kedua bahasa memakai berkas PLC dan rekaman yang sama.

[Contoh Beckhoff x64](examples/beckhoff/01-twincat-rt-x64-conveyor/) dan [contoh Delta SS2](examples/delta/01-dvp-ss2-conveyor/) menyertakan sumber, bukti editor, dan GIF dua tangkapan langkah. Bukti tersebut tidak menunjukkan operasi perangkat keras atau simulasi. [Contoh SV3](examples/diadesigner/) memakai backend DIADesigner terpisah yang nonaktif secara bawaan. Gunakan `delta_dia_new_template` untuk membuat proyek kosong, lalu periksa dan tetapkan lokasi serta SHA-256 templat di konfigurasi lokal. Jangan gunakan PC, mouse, atau keyboard selama proses native berjalan.



## Demo

Agen menulis spesifikasi conveyor yang sama ke setiap software lewat router ini:

- start/stop dengan E-stop
- horn peringatan 3 detik sebelum motor jalan
- berhenti setelah satu batch berisi 10 produk

Rekaman demo lama merupakan proses berkelanjutan; GIF-nya diputar 1,5× lebih cepat dan path pengembang disamarkan. Contoh Beckhoff dan Delta SS2 yang baru memakai dua tangkapan langkah native, bukan rekaman berkelanjutan atau simulasi. Pratinjau ada di [README bahasa Inggris](README.md#demo); video MP4 tetap di luar GitHub, lihat [docs/media.md](docs/media.md).

Prasyarat SDK publik dan penyiapan Beckhoff tersedia di [panduan backend](backends/beckhoff/).


## Instalasi (Windows)

Pasang setiap backend pihak ketiga yang Anda perlukan sesuai README-nya masing-masing, lalu:

```powershell
git clone https://github.com/Wayan123/multi-plc-agent.git
cd multi-plc-agent
py -3 -m pip install .
copy config.example.json config.json
```

Router tidak butuh paket di luar pustaka standar Python (3.10+). Backend di repo ini yang mengendalikan program desktop butuh Python Windows dengan `pywinauto` dan `pywin32` (`py -3 -m pip install pywinauto pywin32`). Backend CODESYS tidak butuh paket tambahan.

Edit `config.json`, atau isi variabel yang dipakainya:

| Variabel | Menunjuk ke |
| --- | --- |
| `GXWORKS_AGENT_DIR` | checkout gxworks-agent beserta `.venv-mcp` |
| `TIA_MCP_DIR` | folder `TIA_MCP_Delivery_v*` hasil ekstrak |
| `CX_MCP_DIR` | checkout Cx-Proggrammer-MCP beserta `.venv` |
| `CX_PROJECT` | file `.cxt` yang diedit backend CX-Programmer |
| `MULTIPLC_DIR` | checkout repo ini (untuk backend di dalam repo) |
| `GUI_PYTHON` | `python.exe` Windows yang sudah terpasang `pywinauto` dan `pywin32` |

Isi `"enabled": false` untuk backend yang tidak dipakai. Cek bahwa setiap backend bisa berjalan:

```powershell
multi-plc-agent --config config.json --check
```

Kode keluar 0 berarti minimal satu backend diaktifkan dan semua backend yang aktif berstatus `running`. Hasil `backends` kosong berarti tidak ada yang diaktifkan. Pemeriksaan ini hanya mencakup penemuan tool MCP, bukan kompilasi vendor atau koneksi PLC.

Router menggunakan MCP `2025-06-18` melalui stdio. Tiap backend memiliki satu batas waktu `start_timeout_s` (bawaan 180 detik) untuk inisialisasi dan seluruh halaman `tools/list`. Halaman rusak atau cursor berulang membatalkan seluruh katalog backend tersebut. Jika nama akhir tool sama setelah penambahan prefix, kedua backend diisolasi. Periksa `list_plc_backends`, perbaiki prefix atau nama tool yang sama, lalu mulai ulang.

`timeout_s` (bawaan 600 detik) membatasi waktu tunggu respons tool. Saat batas tercapai, router meminta pembatalan dan melaporkan bahwa hasil operasi belum diketahui. Jika klien membatalkan panggilan yang sedang berjalan, router meneruskan `notifications/cancelled` hanya untuk panggilan tersebut dan mengabaikan balasan yang terlambat. Software vendor bisa tetap menyelesaikan penulisan. Periksa proyek yang tersimpan sebelum mencoba lagi. Router tidak mengulangi panggilan secara otomatis.

## Menghubungkan client MCP

Router bisa menulis konfigurasi untuk client Anda. Satu entri berlaku untuk versi IDE, CLI, dan desktop dari setiap produk: VS Code (GitHub Copilot), GitHub Copilot CLI, OpenAI Codex (CLI, ekstensi IDE, aplikasi desktop), Cursor (IDE dan CLI), Devin (Desktop dan CLI), ZCode, Claude Desktop, Claude Code (CLI dan ekstensi IDE), Google Antigravity (aplikasi, IDE, dan CLI), dan Gemini CLI.

```powershell
multi-plc-agent --config config.json --client list                        # client mana yang terpasang
multi-plc-agent --config config.json --client all --client-write          # daftarkan di semua client yang terpasang, menyimpan .bak
multi-plc-agent --config config.json --client claude-code                 # hanya menampilkan satu entri
multi-plc-agent --config config.json --client cursor --scope project --project C:\work\line1 --client-write
multi-plc-agent --config config.json --client status                      # di mana sudah terdaftar; kode keluar 1 jika entri usang
```

Timeout tool diatur 15 menit pada client yang mendukungnya. File, timeout, dan batasan setiap client ada di [docs/clients.md](docs/clients.md) (bahasa Inggris). Dokumen itu juga menjelaskan mengapa agen cloud tidak bisa dipakai, dan pemeriksaan bulanan bahwa format konfigurasi vendor belum berubah. Untuk client lain, sesuaikan konfigurasi `mcpServers` di [README bahasa Inggris](README.md#connect-an-mcp-client).

Minta agen memanggil `list_plc_backends` lebih dulu. Tool ini mengembalikan status setiap backend, identitas server, jumlah tool yang disajikan, dan tool yang ditahan.

## Yang tidak disajikan

| Backend | Ditahan secara default | Alasan |
| --- | --- | --- |
| Siemens | `DownloadToPlc`, `GoOnline`, `GoOffline`, `SetWatchTableModifyValue`, semua `Delete*`, `ClearExports`, `EnsureOpennessUserGroup`, `Doctor` | Mengubah koneksi PLC, menulis ke PLC, menghapus, dan mengubah grup user lewat UAC |
| Siemens | Nama yang sama lewat `CallTool` | `CallTool` bisa memanggil tool yang tidak terdaftar, jadi router memeriksa nama di dalamnya |
| Omron CX-Programmer | `delete_rung` | Menghapus |
| Backend di repo ini | (tidak ada yang perlu ditahan) | Tidak punya tool untuk online, download, atau upload |

Untuk membuka tool yang ditahan di satu backend, tambahkan `"allow": ["NamaTool"]`. Untuk menahan tool lain, pakai `"deny"`.

Download ke PLC Omron fisik memakai tool Windows terpisah yang harus diaktifkan sendiri, [`tools/omron-cx-transfer`](tools/omron-cx-transfer/), di luar router. Tool ini hanya mentransfer Program(s) setelah CPU dan hash proyek dicek, lalu membandingkan hasilnya dengan PLC. Jangan memakai keyboard, mouse, atau CX-Programmer di PC tersebut selama proses berjalan. Prosedur: [skill `omron-cx-transfer`](skills/omron-cx-transfer/SKILL.md).

## Catatan per backend

- **GX Works2.** Adaptor kompilasi native dan sesi live ST/FBD perlu 1.635.0.1. Dengan [fork 1.580](https://github.com/Wayan123/gxworks-agent), lakukan build dan simpan proyek Ladder baru di editor. Parser snapshot sesi menolak header CSV Inggris 1.580E. Gunakan `mitsubishi_inspect_gxw_project` pada berkas tersimpan dan cocokkan MAIN beserta komentarnya. [Tiga contoh FX3U](examples/mitsubishi/README.id.md) menyertakan ekspor editor, hasil baca balik MCP dan pengamatan GX Simulator2.
- **TIA Portal.** Masukkan user Windows Anda ke grup `Siemens TIA Openness` sendiri, lalu login ulang sebelum pertama kali dijalankan. Kalau tidak, server mencoba lewat UAC dan berhenti jika gagal. TIA Portal menanyakan izin Openness setiap kali terhubung, kecuali Anda memilih "Yes to all".
- **CX-Programmer.** Backend menyunting proyek yang dipilih lewat `--project`. Tutup proyek sebelum MCP menulis, lalu buka kembali hasil yang disimpan. Backend upstream berawal dari CP1E. Probe CP1H/CP2E/CP1L/CJ2 memerlukan koreksi lokal untuk profil CPU, bank EM, dan operand multiword. Implementasi koreksi tidak disertakan tanpa izin redistribusi. Hasil ini tidak mencakup semua instruksi atau seri CS.
- **Sysmac Studio.** Mulai dengan Sysmac tertutup. Panggilan pertama `sysmac_write_program` membuka editor baru tanpa hak administrator dan membuat proyek. Gunakan sesi MCP yang sama untuk penulisan berikutnya, `sysmac_build`, dan `sysmac_read_program`. Berikan `project_name` yang unik atau biarkan backend membuat nama. Penggantian program memerlukan `overwrite: true` dan cadangan baru, kecuali Program0 kosong pada proyek baru. Backend menolak perubahan yang menggeser urutan program lain. Jangan gunakan desktop selama otomasi. Editor tetap terbuka untuk diperiksa. Pemetaan I/O dilakukan terpisah.
- **CODESYS.** CODESYS dijalankan tanpa jendela dengan profile yang terpasang (`--profile`, default `CODESYS V3.5 SP21`). Setiap penulisan membuat `.project` baru (file lama hanya diganti dengan `overwrite=true`, dengan cadangan `.bak`). Variabel berupa variabel IEC bernama, opsional dengan alamat `%IX`/`%QX`. Sekitar 30 detik per penulisan. CODESYS 3.5 SP22+ juga punya add-on MCP Server resmi berlisensi; backend ini tidak membutuhkannya.
- **Machine Expert - Basic.** Mengganti semua rung di POU pertama `.smbp`. Pilih `TM221M16R` (default, 8 input/8 output) atau `TM221C24R` (14/10). Untuk model M221 lain, gunakan proyek kosong dari editor. Lihat `schneider_instructions` untuk operasi `%MW`, pembanding dan pencacah. Sertakan path proyek saat validasi: kedua template mengalokasikan `%MW0`–`%MW1999`. `to_ladder` menyimpan hasil konversi. Sertakan `rungs` untuk memeriksa IL, ekspresi LD dan preset tersimpan secara terpisah dari tampilan editor.
- **WPLSoft.** Tutup WPLSoft sebelum mulai. Gunakan versi 2.52 berbahasa Inggris dengan skala 100% atau 125%. Jangan gunakan desktop, mouse, atau keyboard selama proses. Samakan `model` di `delta_validate` dengan `template` di `delta_new_project`: `SS2` (bawaan) atau `ES2`. `delta_write_ladder` memeriksa model, IL, komentar perangkat, dan posisi komentar rung sebelum mengganti berkas. Proyek yang sudah berisi program memerlukan `overwrite: true` dan dibuat ulang dari template, bukan digabung. Berkas lama dicadangkan ke `.bak` unik. Gunakan komentar ASCII cetak hingga 60 karakter. `MUL` dan `DIV` memerlukan dua register berurutan. Pembagi berupa register harus diperiksa dengan `NE`, `GT`, atau `LT` terhadap `K0` dalam rangkaian seri. Lihat [contoh batch ES2](examples/delta/08-es2-batch-progress/README.id.md).
- **Outseal Studio.** `outseal_write_project` menulis file tanpa GUI; `outseal_compile` membukanya di Outseal Studio lalu menekan Test. Alamat dicek terhadap jumlah I/O board. Backend tidak pernah upload ke board.
- **Haiwell Happy.** [Impor blok](backends/haiwell) (`method: "hwb"`) membuat proyek AT16S0T/P baru di dalam `--workspace`. Mendukung dua tingkat cabang dan TON dengan basis 10 ms, 100 ms, atau 1 detik. Happy membuka ulang proyek, mengekspor blok dan IL, lalu melakukan kompilasi sebelum menyerahkan file. Metode keyboard bawaan memerlukan salinan proyek, `overwrite: true`, dan nama cadangan `.bak` yang belum terpakai. Tutup Happy terlebih dahulu dan jangan gunakan mouse atau keyboard selama kedua metode berjalan.

Backend yang mengendalikan program desktop menjalankan satu panggilan dalam satu waktu. Jangan menjalankan dua backend GUI bersamaan di desktop yang sama.

## Keselamatan

Program ladder hasil AI adalah draf. Review dan uji di simulator (GX Simulator2, PLCSIM, CX-Simulator, CODESYS Control Win, simulator M221, simulator offline Haiwell Happy) sebelum dipakai di mesin. Emergency stop, pengaman (guarding), two-hand control, dan proteksi beban lebih harus ditangani perangkat safety terpisah, bukan oleh logika buatan AI.

## Pengembangan

```powershell
py -3 -m pip install pytest
py -3 -m pytest tests backends tools -q
```

Test router menjalankan backend stdio tiruan. Test backend memeriksa format file, validasi, pembuatan kode, dan perbandingan read-back. Tidak ada yang membutuhkan software PLC.

## Berkontribusi

Backend baru, verifikasi di versi lain, dan terjemahan sangat diterima. Baca [CONTRIBUTING.md](CONTRIBUTING.md) lebih dulu: commit harus diberi sign-off DCO (`git commit -s`), dan manual vendor, DLL, contoh proyek, serta data pelanggan tidak boleh di-commit. Laporkan masalah keamanan secara privat ([SECURITY.md](SECURITY.md)).

## Dukung proyek ini

multi-plc-agent gratis dan dikelola oleh satu pengembang di Indonesia. Setiap backend baru butuh waktu dengan software vendor dan CPU asli. Kalau proyek ini membantu pekerjaan Anda, Anda bisa mendukungnya:

- [Ko-fi: ko-fi.com/wayan123](https://ko-fi.com/wayan123)
- Beri bintang di repo dan ceritakan ke engineer otomasi lain
- Laporkan hasil uji di PLC, versi, atau bahasa UI yang belum diverifikasi

Kontak: Wayan Dadang · [wayandadangunsri@gmail.com](mailto:wayandadangunsri@gmail.com) · [wayan123.github.io](https://wayan123.github.io/) · [LinkedIn](https://www.linkedin.com/in/wayan-dadang-801757116/) · [X @wayandadang](https://x.com/wayandadang) · [Medium](https://medium.com/@wayandadangunsri)

## Lisensi

Apache-2.0, lihat [LICENSE](LICENSE). Backend GX Works2, TIA Portal, dan CX-Programmer adalah proyek terpisah dengan lisensinya sendiri, lihat [NOTICE](NOTICE); repo ini tidak menyertakan atau mendistribusikan kodenya. Backend di `backends/` adalah bagian dari repo ini dan memakai lisensinya. Template bawaan adalah proyek kosong yang disimpan kontributor, dengan teks preset vendor dihapus. Nama produk vendor adalah merek dagang pemiliknya; proyek ini tidak berafiliasi dengan vendor mana pun, dan Anda butuh instalasi berlisensi sendiri untuk setiap software.
