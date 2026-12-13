; SECTION Six_Lamp_Sequence
; RUNG 1: End timer for lamp 06. Timers run in reverse order so the next timer starts on the following scan.
LD T0004
ANDNOT A200.11
TIM 0005 #0010

; RUNG 2: End timer for lamp 05.
LD T0003
ANDNOT A200.11
TIM 0004 #0010

; RUNG 3: End timer for lamp 04.
LD T0002
ANDNOT A200.11
TIM 0003 #0010

; RUNG 4: End timer for lamp 03.
LD T0001
ANDNOT A200.11
TIM 0002 #0010

; RUNG 5: End timer for lamp 02.
LD T0000
ANDNOT A200.11
TIM 0001 #0010

; RUNG 6: Start the one-shot sequence after the initialization scan. BCD 0010 is nominally one second.
LDNOT A200.11
TIM 0000 #0010

; RUNG 7: Pilot lamp 01. Suppress on the initialization scan.
LDNOT A200.11
ANDNOT T0000
OUT 100.00

; RUNG 8: Pilot lamp 02.
LD T0000
ANDNOT T0001
OUT 100.01

; RUNG 9: Pilot lamp 03.
LD T0001
ANDNOT T0002
OUT 100.02

; RUNG 10: Pilot lamp 04.
LD T0002
ANDNOT T0003
OUT 100.03

; RUNG 11: Pilot lamp 05.
LD T0003
ANDNOT T0004
OUT 100.04

; RUNG 12: Pilot lamp 06. Completion leaves all six coils off until a new first cycle.
LD T0004
ANDNOT T0005
OUT 100.05
