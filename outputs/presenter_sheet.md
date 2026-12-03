# Presenter sheet

## 30 second explanation of input and output
"I tell the tool two things: the cycle number, and which cell, for example Fig4a. That is the input. The tool gives back one number: the capacity in mAh/g. That is the output. Between them is a curve that best matches the measured points. For example, I type cycle 50 and Fig4a, and it says 721 mAh/g. The real cell gave 736 mAh/g at cycle 50."

## Questions a professor may ask

1. **What is the input here?**
Cycle number and test condition (which of the four cells). Nothing about the material itself.

2. **What is the output?**
Discharge capacity in mAh/g at that cycle.

3. **Why only a curve and not a physical law?**
The curve describes the measured fade; it does not explain why silicon cracks. A physical model would need particle size, stress and SEI data, which these files do not have.

4. **Why are the last 20 percent hidden?**
To check honestly. The curve is found from cycles 1 to 81, then we see if it predicts cycles 82 to 101, which it never saw.

5. **How good is it?**
The average miss on hidden cycles is 0.7 mAh/g for Fig5a and 31 to 76 mAh/g for the others, all under 10 percent of the measured value.

6. **Can I trust the prediction beyond the measured cycles?**
Only as a rough guess. The curve slightly overpredicts Fig4a and Fig4b and underpredicts Fig5b at cycle 100, so errors will grow further out.

7. **Do your numbers agree with the paper?**
Yes. Capacity kept after 100 cycles is within 0.5 points of the paper's claims for all four files (for example 35.4 against 35.4 percent for Fig5b).

8. **Can you use this for your own coin cells?**
No. This data is from solid state cells. My cells use a liquid electrolyte. I would need to fit the curve again on my own coin cell data.

9. **Why is the Fig5a capacity so small (186 mAh/g)?**
It is a full cell. The file does not say what the capacity is divided by, so I do not compare its mAh/g directly with the half cells. Percent kept is a fair comparison.
