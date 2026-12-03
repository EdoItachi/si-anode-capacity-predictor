# Si/C compared with plain silicon: what the measured data show

This is measured data from other groups, not my own cells.

## What was used
- Si/C: Zenodo 17746470 (CC BY 4.0). The record title says "Silicon-Carbon Composite Anodes" and lists "cycling stability test for coin cells". I read two files from its zip with range requests: "PAN composite cell 1.xlsx" and "PFA composite cell 1.xlsx". I did not read the other 18 cycling files, so these are two single cells only.
- Plain silicon: Zenodo 15834627 (CC BY 4.0). Silicon nanocrystals in a polypyrrole (PPy) hydrogel binder, four files: PPy/SiNC100, SiNC55, SiNC20 and SiNC6, as named inside the files. This is liquid electrolyte half cell data, 500 cycles.
- Capacity used for both: the charge capacity column (the delithiation step in a half cell).

## What is different
- Both Si/C cells lost most of their capacity between cycle 1 and cycle 2: they kept 20.9 percent (PAN) and 31.8 percent (PFA) at the last cycle when cycle 1 is 100. Cycle 1 in these files was run at a slower rate than later cycles, so I also give numbers from cycle 2.
- From cycle 2, the Si/C cells kept 47.3 percent (PAN, last cycle 197) and 72.8 percent (PFA, last cycle 186).
- At the same cycle (186, counted from cycle 2), plain silicon kept 13.7 percent (SiNC100), 37.5 percent (SiNC55), 47.5 percent (SiNC20) and 64.3 percent (SiNC6). PFA Si/C (72.8) is above all four. PAN Si/C (56.3) is above three and below SiNC6.
- The plain silicon curves fall steadily from the start (the 80 percent point from cycle 2 is cycle 13 to 112). The Si/C cells fall slowly at first (80 percent point at cycle 44 for PAN and 168 for PFA). The PAN cell drops faster after about cycle 155. PFA never reached 50 percent of cycle 2.
- Best curve: the exponential for all four plain silicon files, the straight line for both Si/C files. The Si/C fits cover only about 190 cycles and the fit check part is short.

## What is NOT comparable
- Capacity basis: plain silicon is in mAh per gram of Si (readme). The Si/C files give whole cell capacity in Ah. The Si/C file lists an active material mass of "6391mg" and a nominal capacity of "0.04mAh/g", which do not match the measured capacity, so I did not convert to mAh/g. Capacity heights cannot be compared, only percent kept.
- Cell type and electrolyte: the Si/C record says coin cells. Half cell or full cell is not stated. Electrolyte is not stated for either record in the files I read. Plain silicon is a half cell (readme).
- Current: plain silicon used 0.1C (0.4 A/g) and 0.05 to 1 V. The Si/C file shows 0.0101C then 0.0501C and 0.01 to 1.5 or 1.2 V, but its current values do not match its capacity, so current density is not stated reliably.
- Number of cycles: 500 for plain silicon, 186 and 197 for Si/C. I cut the Si/C data where the coulombic efficiency left 95 to 110 percent (PAN from cycle 198) and removed the empty last cycle.
- The PAN and PFA names are not explained in the record text I read, so they are "not stated".
- The theoretical capacity of silicon at room temperature is 3579 mAh/g (Li15Si4). Neither record's files gave a different number that I used.
