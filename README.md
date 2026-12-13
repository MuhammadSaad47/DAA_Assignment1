# DAA Assignment 1 – Empirical Analysis of Comparison-Based Sorting Algorithms

Group: Muhammad Saad (2023499) · Zoraiz Arshad (2023788) · Sajeel Ali (2023632)

| Part | Language | File(s) |
|---|---|---|
| Six sorting algorithms + `is_sorted` | C++17 | `cpp/sorts.hpp`, `cpp/sorts.cpp` |
| Input generation (random / sorted / reverse) | C++17 | `cpp/input_gen.hpp` |
| Task 2 – timing experiments | C++17 | `cpp/benchmark.cpp` |
| Screenshot demo (input/output, `is_sorted`) | C++17 | `cpp/demo.cpp` |
| Task 2 tables + growth analysis | Python 3 | `python/make_tables.py` |
| Task 3 plots | Python 3 + matplotlib | `python/plot_results.py` |
| Bonus GUI visualizer | Python 3 + Tkinter | `python/gui_visualizer.py`, `python/sorting_steps.py` |
| Report | LaTeX | `report/main.tex` |

## 1. Setup (Ubuntu / Linux, one time)

```bash
sudo apt install g++ make python3 python3-venv python3-tk
python3 -m venv .venv
.venv/bin/pip install matplotlib
# optional, to build the report locally instead of on Overleaf:
sudo apt install texlive-latex-extra texlive-fonts-recommended latexmk
```

## 2. Run everything

```bash
./run_all.sh            # build → benchmark (~10–15 min) → tables → plots → report PDF
./run_all.sh --quick    # sizes up to 10 000 only (about 5 seconds) – for the live demo
```

> Close other heavy programs (browsers, other Python jobs) before the full run:
> background load adds noise to the timings.

## 3. Run parts individually

```bash
make                                   # compile benchmark and demo (g++ -O2)
./demo                                 # sample input/output + is_sorted for all algorithms
./demo 9 4 7 1 3                       # sort your own numbers with all six algorithms
./benchmark                            # writes results/results.csv
.venv/bin/python python/make_tables.py # writes results/tables/*.tex
.venv/bin/python python/plot_results.py# writes results/plots/*.png
.venv/bin/python python/gui_visualizer.py   # bonus GUI
.venv/bin/python python/sorting_steps.py    # self-test of the GUI's algorithm versions
```

## 4. Files

```
DAA_Assignment1_Report.pdf  final report
cpp/                        sorting algorithms, benchmark and demo (C++)
python/                     tables, plots and the GUI (Python)
results/results.csv         all measurements (3 runs, average, status, is_sorted)
results/machine_info.txt    machine used for the experiment
results/tables/             the tables used in the report
results/plots/              plot_random.png, plot_sorted.png, plot_reverse.png
report/                     LaTeX source of the report (main.tex, images)
```
