"""predict_capacity.py
Type an input (file or test condition, and a cycle number) and read the output
(predicted capacity in mAh/g). Uses outputs/fitted_curves.json from train_model.py.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "outputs", "fitted_curves.json")) as fh:
    CURVES = json.load(fh)["files"]


def predict(key, cycle):
    r = CURVES[key]
    if r["better"] == "exponential":
        e = r["exponential"]
        return e["a"] * math.exp(-e["b"] * cycle) + e["c"]
    s = r["straight_line"]
    return s["m"] * cycle + s["k"]


def pick_file(text):
    text = text.strip().lower()
    for k, r in CURVES.items():
        if text == k.lower() or text in r["test_condition"].lower():
            return k
    return None


def main():
    print("Files you can choose:")
    for k, r in CURVES.items():
        print(f"  {k}: {r['test_condition']}")
    key = None
    while key is None:
        key = pick_file(input("Which file or test condition? "))
        if key is None:
            print("Not found. Type for example Fig4a.")
    cycle = int(input("Which cycle number? "))
    p = predict(key, cycle)
    print(f"\nInput: cycle {cycle}, file {key} ({CURVES[key]['test_condition']})")
    print(f"Output: predicted capacity {p:.0f} mAh/g")
    m = CURVES[key]["measured"].get(str(cycle))
    if m is not None:
        print(f"Measured in the file: {m:.0f} mAh/g")
    else:
        print("This cycle is not in the file, so there is no measured value to compare.")
    if cycle > CURVES[key]["cycles"]:
        print("Careful: this cycle is beyond the measured cycles, so treat it as a rough guess.")


if __name__ == "__main__":
    main()
