"""plot_results.py - Task 3: Visualization

Creates one log-log line plot per input type (random, sorted, reverse):
  x-axis = array size n, y-axis = average time in ms,
  one line per algorithm, with axis labels, legend and title.

Faint grey reference lines proportional to n^2 and n log n are drawn so the
growth rate of every algorithm can be compared with theory by eye
(on a log-log plot, a function c*n^k is a straight line with slope k).

Also produces:
  * all_inputs.png      - the three plots side by side
  * by_algorithm.png    - one panel per algorithm comparing the 3 input orders

Usage: python python/plot_results.py
"""
import math
import os

import matplotlib
matplotlib.use("Agg")                      # write image files, no window needed
import matplotlib.pyplot as plt

from common import ALGORITHMS, INPUT_TYPES, RESULTS_DIR, TYPE_TITLES, load_results

PLOTS_DIR = os.path.join(RESULTS_DIR, "plots")

# Colour-blind-checked categorical palette + a distinct marker per algorithm,
# so lines are distinguishable even when printed in black and white.
STYLE = {
    "Insertion": dict(color="#257de0", marker="o"),
    "Bubble":    dict(color="#f47230", marker="s"),
    "Selection": dict(color="#00b894", marker="^"),
    "Merge":     dict(color="#f2a600", marker="D"),
    "Quick":     dict(color="#ee7fac", marker="v"),
    "Heap":      dict(color="#008a17", marker="P"),
}
TYPE_STYLE = {
    "random":  dict(color="#257de0", marker="o"),
    "sorted":  dict(color="#f47230", marker="s"),
    "reverse": dict(color="#6a4ce2", marker="^"),
}


def finished_points(series):
    """Keep only sizes with a numeric time (skip DNF / CRASH)."""
    xs = [n for n in series if isinstance(series[n], float)]   # sizes are stored in increasing order
    return xs, [series[n] for n in xs]


def draw_reference_lines(ax, sizes, all_times, linear=False):
    """Grey guide lines c*n^2 and c*n*log2(n) (and c*n), anchored at the average time at n=1000."""
    anchor_n = 1000
    times_at_anchor = [t for t in all_times.get(anchor_n, []) if t > 0]
    if not times_at_anchor:
        return
    t0 = sum(times_at_anchor) / len(times_at_anchor)     # average time of all algorithms at n = 1000
    n2 = [t0 * (n / anchor_n) ** 2 for n in sizes]
    nlogn = [t0 * (n * math.log2(n)) / (anchor_n * math.log2(anchor_n)) for n in sizes]
    ax.plot(sizes, n2, color="#9c9c9c", linestyle=":", linewidth=1.2, label=r"reference $\propto n^2$")
    ax.plot(sizes, nlogn, color="#9c9c9c", linestyle="--", linewidth=1.2,
            label=r"reference $\propto n \log n$")
    if linear:   # on sorted input Insertion and Bubble sort are O(n)
        ax.plot(sizes, [t0 * n / anchor_n for n in sizes], color="#9c9c9c", linestyle="-.",
                linewidth=1.2, label=r"reference $\propto n$")


def style_axes(ax, title):
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Array size n (log scale)")
    ax.set_ylabel("Average time (ms, log scale)")
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.grid(True, which="major", color="#e4e4e4", linewidth=0.8)
    ax.grid(True, which="minor", color="#f2f2f2", linewidth=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def plot_input_type(ax, data, sizes, input_type, with_reference=True):
    all_times = {}
    for algo in ALGORITHMS:
        xs, ys = finished_points(data[input_type][algo])
        for x, y in zip(xs, ys):
            all_times.setdefault(x, []).append(y)
        ax.plot(xs, ys, label=algo, linewidth=2, markersize=7,
                markeredgecolor="white", markeredgewidth=1, **STYLE[algo])
        # Mark experiments that did not finish (DNF / CRASH) with an annotation
        for n, v in data[input_type][algo].items():
            if isinstance(v, str):
                ax.annotate(f"{algo}: {v}", xy=(n, max(ys) if ys else 1), fontsize=8,
                            color="#666666", ha="right")
    if with_reference:
        draw_reference_lines(ax, sizes, all_times, linear=(input_type == "sorted"))
    style_axes(ax, f"Sorting time vs. array size - {TYPE_TITLES[input_type]} input")


def main():
    os.makedirs(PLOTS_DIR, exist_ok=True)
    data, sizes = load_results()

    # 1) The three required plots, one file each
    for t in INPUT_TYPES:
        fig, ax = plt.subplots(figsize=(8, 5.5))
        plot_input_type(ax, data, sizes, t)
        ax.legend(loc="upper left", fontsize=9, frameon=False)
        fig.tight_layout()
        out = os.path.join(PLOTS_DIR, f"plot_{t}.png")
        fig.savefig(out, dpi=200)
        plt.close(fig)
        print("saved", out)

    # 2) All three side by side (overview figure)
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5), sharey=True)
    for ax, t in zip(axes, INPUT_TYPES):
        plot_input_type(ax, data, sizes, t)
        ax.set_title(TYPE_TITLES[t] + " input", fontsize=12, fontweight="bold")
    axes[0].legend(loc="upper left", fontsize=9, frameon=False)
    fig.suptitle("Average sorting time (ms) vs. array size", fontsize=14, fontweight="bold")
    fig.tight_layout()
    out = os.path.join(PLOTS_DIR, "all_inputs.png")
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print("saved", out)

    # 3) One panel per algorithm: how does input order affect it? (Analysis Q2)
    fig, axes = plt.subplots(2, 3, figsize=(16, 9.5), sharex=True, sharey=True)
    for ax, algo in zip(axes.flat, ALGORITHMS):
        for t in INPUT_TYPES:
            xs, ys = finished_points(data[t][algo])
            ax.plot(xs, ys, label=TYPE_TITLES[t], linewidth=2, markersize=6,
                    markeredgecolor="white", markeredgewidth=1, **TYPE_STYLE[t])
        style_axes(ax, f"{algo} Sort")
        ax.label_outer()
    axes[0][0].legend(loc="upper left", fontsize=9, frameon=False)
    fig.suptitle("Effect of input order on each algorithm", fontsize=14, fontweight="bold")
    fig.tight_layout()
    out = os.path.join(PLOTS_DIR, "by_algorithm.png")
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print("saved", out)


if __name__ == "__main__":
    main()
