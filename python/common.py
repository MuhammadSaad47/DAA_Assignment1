"""common.py - shared helpers for reading the benchmark CSV.

The CSV (written by the C++ benchmark) has one row per
(input_type, size, algorithm) with the 3 run times, the average and a status.
"""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(ROOT, "results")

ALGORITHMS = ["Insertion", "Bubble", "Selection", "Merge", "Quick", "Heap"]
INPUT_TYPES = ["random", "sorted", "reverse"]
TYPE_TITLES = {"random": "Random", "sorted": "Sorted", "reverse": "Reverse-Sorted"}


def load_results(path=None):
    """Return data[input_type][algorithm][size] = avg_ms (float) or a status
    string such as 'DNF' / 'CRASH' for experiments that did not finish."""
    path = path or os.path.join(RESULTS_DIR, "results.csv")
    data = {t: {a: {} for a in ALGORITHMS} for t in INPUT_TYPES}
    sizes = []                      # in CSV order, which is already increasing
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            n = int(row["size"])
            if n not in sizes:
                sizes.append(n)
            if row["status"] == "OK":
                value = float(row["avg_ms"])
            else:
                value = row["status"].split()[0]    # "DNF" or "CRASH"
            data[row["input_type"]][row["algorithm"]][n] = value
    return data, sizes
