# Contoh Omron CX-Programmer

[English](README.md) · **Bahasa Indonesia** · [Semua contoh PLC](../README.id.md)

## Uji pada trainer fisik

[Enam lampu indikator pada CP2E-E20DR-A](cp2e-e20dr-a-six-lamps/README.id.md) menyertakan proyek CXP asli, sumber ladder, dan rekaman webcam tiga siklus fisik. Operator mengunduh program melalui CX-Programmer, bukan melalui MCP.

## Varian lima putaran

[Enam lampu bolak-balik pada CP2E-E20DR-A](cp2e-e20dr-a-six-lamps-ping-pong/README.id.md) adalah proyek CXP terpisah yang berjalan lima kali bolak-balik lalu berhenti. Catatan verifikasinya membedakan pemeriksaan offline dari uji trainer.

## Contoh latihan bernomor

Panduan lengkap untuk contoh bernomor tersedia dalam bahasa Inggris.

| Contoh | Topik |
| --- | --- |
| [01: CP1H-X40DT-D](../../contoh/omron/01-cp1h-x40dt-d/) | Start/stop digital dengan sinyal izin dan klakson pra-start |
| [02: CP1H-XA40DT-D](../../contoh/omron/02-cp1h-xa40dt-d/) | Urutan digital yang sama pada CPU XA |
| [03: I/O analog CP1H XA](../../contoh/omron/03-cp1h-xa-analog/) | Empat input analog dan dua output |
| [04: Penskalaan analog](../../contoh/omron/04-analog-scaling/) | Penskalaan input dan output analog |
| [05: XY-MD02 pada CP1H](../../contoh/omron/05-cp1h-xy-md02/) | Pembacaan sensor lewat Modbus RTU pada CPU X dan XA |
| [06: XY-MD02 pada CP2E-N30DT-D](../../contoh/omron/06-cp2e-n30dt-d-xy-md02/) | Pembacaan sensor lewat Modbus RTU pada CP2E-N |
| [07: Lampu lalu lintas CP1H](../../contoh/omron/07-cp1h-x40dt-d-traffic-light/) | Empat arah dan fase pejalan kaki |

Contoh bernomor belum diuji pada PLC fisik. Rincian pengujian editor ada di [berkas asli dan prosedur build ulang](../../contoh/omron/README.md), [probe instruksi CPU awal](../../contoh/omron/cpu-probes/), dan [paket profil CPU tambahan](../../contoh/omron/cpu-probes/extended/).
