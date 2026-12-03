# Summary: how silicon anode capacity changes with cycle number

## The data
The data comes from Zenodo record 10356037 (DOI 10.5281/zenodo.10356037), licence CC BY 4.0. It is the source data of Huo et al., Nature Materials, "Chemo-Mechanical Failure Mechanisms of the Silicon Anode in Solid-State Batteries".
There are four Excel files. Each has cycle number, discharge capacity, charge capacity and coulombic efficiency.
The Zenodo record has no written description, so the test conditions below come only from the file names.

| File | Test condition (from file name) | Cycles | First capacity | Last capacity |
|---|---|---|---|---|
| Fig4a | Si composite, half cell | 101 | 2075 mAh/g | 449 mAh/g |
| Fig4b | SE free Si, half cell | 101 | 2977 mAh/g | 881 mAh/g |
| Fig5a | SE free Si, full cell | 101 | 186 mAh/g | 107 mAh/g |
| Fig5b | SE free Si, full cell, capped capacity | 100 | 2175 mAh/g | 770 mAh/g |

SE free means no solid electrolyte mixed into the silicon layer.
I used the discharge capacity column in every file, because it gives the same retention as the paper.
The files do not state the unit or whether capacity is per gram of silicon or per gram of composite. I show it as mAh/g. The Fig5a numbers are much smaller, so they are probably on a different basis (for example per gram of cathode). This is not stated, so I did not assume it.

## How fast capacity falls
Capacity falls fastest in the first 20 cycles, then the loss per cycle slows down.
Capacity kept at cycle 100 (ours, from the files): Fig4a 21.8%, Fig4b 29.8%, Fig5b 35.4%, Fig5a 57.7%.
The paper claims 21.9%, 29.3%, 35.4% and 58.1%. Ours are all within 0.5 points. The small gaps are likely rounding or a slightly different reference cycle.

## How good the fit is
For every file the exponential decay beat the straight line on the hidden last 20 percent of cycles.
Average miss on the hidden cycles: Fig5a 0.7 mAh/g (0.6%), Fig4a 31 mAh/g (6.4%), Fig4b 62 mAh/g (6.6%), Fig5b 76 mAh/g (9.3%).
R squared on the hidden part is 0.82 for Fig5a but negative for the other three. This is because the hidden cycles cover a narrow range, so even a small steady offset gives a negative R squared. The error in mAh/g is the better guide here.
At cycle 100 the curve predicts 504 (measured 453) for Fig4a, 965 (886) for Fig4b, 106 (107) for Fig5a and 671 (770) for Fig5b mAh/g.

## Extra inputs that would help
Current density, silicon percentage, binder type, electrolyte additive and temperature.

## Other rows of my Excel to add next (rows I checked)
Row 2: Zenodo 17781750, SiOx/C with Al2O3 coating, liquid cells with NMC811.
Row 3: Zenodo 15834627, Si nanoparticles in PPy hydrogel binder, liquid electrolyte.
I only read their entries in the Excel list. I did not download them.

## Warning
This data is from solid state silicon cells. The tool must not be used to predict my liquid electrolyte coin cells.
