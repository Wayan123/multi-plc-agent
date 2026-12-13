; SECTION Six_Lamp_Sequence
; RUNG 1: End timer for lamp 06. Timers run in reverse order so the next timer starts on the following scan.
LD T004
ANDNOT P_First_Cycle
TIM 005 #0010

; RUNG 2: End timer for lamp 05.
LD T003
ANDNOT P_First_Cycle
TIM 004 #0010

; RUNG 3: End timer for lamp 04.
LD T002
ANDNOT P_First_Cycle
TIM 003 #0010

; RUNG 4: End timer for lamp 03.
LD T001
ANDNOT P_First_Cycle
TIM 002 #0010

; RUNG 5: End timer for lamp 02.
LD T000
ANDNOT P_First_Cycle
TIM 001 #0010

; RUNG 6: Start the one-shot sequence after the initialization scan. BCD 0010 is nominally one second.
LDNOT P_First_Cycle
TIM 000 #0010

; RUNG 7: Pilot lamp 01. Suppress on the initialization scan.
LDNOT P_First_Cycle
ANDNOT T000
OUT 100.00

; RUNG 8: Pilot lamp 02.
LD T000
ANDNOT T001
OUT 100.01

; RUNG 9: Pilot lamp 03.
LD T001
ANDNOT T002
OUT 100.02

; RUNG 10: Pilot lamp 04.
LD T002
ANDNOT T003
OUT 100.03

; RUNG 11: Pilot lamp 05.
LD T003
ANDNOT T004
OUT 100.04

; RUNG 12: Pilot lamp 06. Completion leaves all six coils off until a new first cycle.
LD T004
ANDNOT T005
OUT 100.05
