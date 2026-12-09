# Omron CX-Programmer examples

**English** · [Bahasa Indonesia](README.id.md) · [All PLC examples](../README.md)

## Physical bench test

[Six pilot lamps on a CP2E-E20DR-A](cp2e-e20dr-a-six-lamps/) includes an original CXP, source ladder, and a webcam clip of three physical cycles. The operator downloaded the program in CX-Programmer, outside MCP.

## Five-pass variant

[Six-lamp ping-pong on a CP2E-E20DR-A](cp2e-e20dr-a-six-lamps-ping-pong/) is a separate CXP that makes five round trips and stops. Its verification receipt distinguishes offline checks from the bench test.

## Numbered training cases

| Example | Topic |
| --- | --- |
| [01: CP1H-X40DT-D](../../contoh/omron/01-cp1h-x40dt-d/) | Digital start/stop with a permissive and prestart horn |
| [02: CP1H-XA40DT-D](../../contoh/omron/02-cp1h-xa40dt-d/) | The digital sequence on the XA CPU |
| [03: CP1H XA analog I/O](../../contoh/omron/03-cp1h-xa-analog/) | Four analog inputs and two outputs |
| [04: Analog scaling](../../contoh/omron/04-analog-scaling/) | Scaling analog inputs and outputs |
| [05: CP1H XY-MD02](../../contoh/omron/05-cp1h-xy-md02/) | Modbus RTU sensor reads on X and XA CPUs |
| [06: CP2E-N30DT-D XY-MD02](../../contoh/omron/06-cp2e-n30dt-d-xy-md02/) | Modbus RTU sensor reads on CP2E-N |
| [07: CP1H traffic light](../../contoh/omron/07-cp1h-x40dt-d-traffic-light/) | Four approaches and a pedestrian phase |

The numbered cases are not hardware-tested. See the [original case files and rebuild procedure](../../contoh/omron/README.md), [original CPU instruction probes](../../contoh/omron/cpu-probes/), and [extended CPU profile package](../../contoh/omron/cpu-probes/extended/) for the scope of the editor checks.
