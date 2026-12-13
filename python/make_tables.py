"""make_tables.py - turns results/results.csv into the report tables.

Writes LaTeX tables into results/tables/ (included directly by the report, so
no number is ever copied by hand) and prints the same tables to the console.

  table_<type>.tex   Task 2: average time (ms), one table per input type
  ratios.tex         growth ratio T(10n) / T(n)       (evidence for Analysis Q1)
  slopes.tex         slope of the log-log line          (evidence for Analysis Q1)

Why the ratio works: if T(n) = c*n^2      then T(10n)/T(n) = 100
                     if T(n) = c*n log n  then T(10n)/T(n) = 10*log(10n)/log(n), about 12-13
                     if T(n) = c*n        then T(10n)/T(n) = 10
Why the slope works: log T = log c + k*log n, so on a log-log plot the slope is k.

Usage: python python/make_tables.py
"""
import math
import os

from common import ALGORITHMS, INPUT_TYPES, RESULTS_DIR, TYPE_TITLES, load_results

TABLES_DIR = os.path.join(RESULTS_DIR, "tables")
SLOPE_MIN_N = 1000   # very small sizes are dominated by fixed overhead/noise


def fmt_ms(v):
    if isinstance(v, str):
        return v                      # "DNF" or "CRASH"
    if v < 1:
        return f"{v:.4f}"
    if v < 100:
        return f"{v:.3f}"
    return f"{v:,.2f}"


def growth_ratios(series, sizes):
    rows = []
    for n in sizes:
        if 10 * n in series and n in series:
            a, b = series[n], series[10 * n]
            ratio = b / a if isinstance(a, float) and isinstance(b, float) and a > 0 else None
            rows.append((n, 10 * n, ratio))
    return rows


def loglog_slope(series):
    """Least-squares slope of log10(time) against log10(n), for n >= SLOPE_MIN_N."""
    pts = [(math.log10(n), math.log10(t)) for n, t in series.items()
           if isinstance(t, float) and t > 0 and n >= SLOPE_MIN_N]
    if len(pts) < 2:
        return None
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    num = sum((x - mx) * (y - my) for x, y in pts)
    den = sum((x - mx) ** 2 for x, _ in pts)
    return num / den


def latex_tabular(header, rows, caption, label):
    cols = "r" * len(header)
    lines = [r"\begin{table}[H]", r"\centering", r"\small",
             rf"\begin{{tabular}}{{{cols}}}", r"\toprule",
             " & ".join(rf"\textbf{{{h}}}" for h in header) + r" \\", r"\midrule"]
    lines += [" & ".join(r) + r" \\" for r in rows]
    lines += [r"\bottomrule", r"\end{tabular}", rf"\caption{{{caption}}}",
              rf"\label{{{label}}}", r"\end{table}", ""]
    return "\n".join(lines)


def print_console(title, header, rows):
    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    print("\n" + title)
    print("  ".join(h.rjust(w) for h, w in zip(header, widths)))
    for r in rows:
        print("  ".join(str(c).rjust(w) for c, w in zip(r, widths)))


def main():
    os.makedirs(TABLES_DIR, exist_ok=True)
    data, sizes = load_results()
    header = ["Array Size"] + ALGORITHMS

    # ---- Task 2: three timing tables ----
    for t in INPUT_TYPES:
        rows = [[f"{n:,}"] + [fmt_ms(data[t][a].get(n, "-")) for a in ALGORITHMS] for n in sizes]
        print_console(f"Average time (ms) - {TYPE_TITLES[t]} input", header, rows)
        tex_rows = [[c.replace("DNF", r"\textbf{DNF}").replace("CRASH", r"\textbf{CRASH}")
                     for c in r] for r in rows]
        with open(os.path.join(TABLES_DIR, f"table_{t}.tex"), "w") as f:
            f.write(latex_tabular(header, tex_rows,
                                  f"Average time in ms (3 runs), {TYPE_TITLES[t].lower()} input.", f"tab:{t}"))

    # ---- Growth ratios T(10n)/T(n) ----
    ratio_tex = []
    for t in INPUT_TYPES:
        pairs = growth_ratios(data[t][ALGORITHMS[0]], sizes)
        rows = []
        for (n, n10, _) in pairs:
            row = [f"{n:,} $\\rightarrow$ {n10:,}"]
            for a in ALGORITHMS:
                r = dict(((p[0], p[2]) for p in growth_ratios(data[t][a], sizes))).get(n)
                row.append(f"{r:.1f}" if r is not None else "--")
            rows.append(row)
        print_console(f"Growth ratio T(10n)/T(n) - {TYPE_TITLES[t]} input",
                      ["n -> 10n"] + ALGORITHMS, [[r[0].replace(" $\\rightarrow$ ", "->")] + r[1:] for r in rows])
        one = latex_tabular(["$n \\rightarrow 10n$"] + ALGORITHMS, rows,
                            f"Growth ratio $T(10n)/T(n)$, {TYPE_TITLES[t].lower()} input.", f"tab:ratio_{t}")
        ratio_tex.append(one)
        with open(os.path.join(TABLES_DIR, f"ratios_{t}.tex"), "w") as f:
            f.write(one)
    with open(os.path.join(TABLES_DIR, "ratios.tex"), "w") as f:
        f.write("\n".join(ratio_tex))

    # ---- Log-log slopes ----
    rows = []
    for a in ALGORITHMS:
        row = [a]
        for t in INPUT_TYPES:
            s = loglog_slope(data[t][a])
            row.append(f"{s:.2f}" if s is not None else "--")
        rows.append(row)
    print_console(f"Log-log slope (fit over n >= {SLOPE_MIN_N}); ~2 = n^2, ~1.1 = n log n, ~1 = n",
                  ["Algorithm"] + [TYPE_TITLES[t] for t in INPUT_TYPES], rows)
    with open(os.path.join(TABLES_DIR, "slopes.tex"), "w") as f:
        f.write(latex_tabular(["Algorithm"] + [TYPE_TITLES[t] for t in INPUT_TYPES], rows,
                              f"Slope of the log-log curve ($n \\ge {SLOPE_MIN_N}$).",
                              "tab:slopes"))
    # ---- Key numbers as LaTeX macros, used inside the analysis text ----
    # e.g. \tRandomBubble = time at the largest n, \rRandomBubble = T(n_max)/T(n_max/10),
    #      \sRandomBubble = log-log slope.   So re-running updates the report text too.
    n_max = sizes[-1]
    macros = [f"% generated by make_tables.py - do not edit\n\\newcommand{{\\nMax}}{{{n_max:,}}}".replace(",", "{,}")]
    for t in INPUT_TYPES:
        for a in ALGORITHMS:
            name = {"random": "Random", "sorted": "Sorted", "reverse": "Reverse"}[t] + a
            v = data[t][a].get(n_max)
            prev = data[t][a].get(n_max // 10)
            ratio = (v / prev) if isinstance(v, float) and isinstance(prev, float) and prev > 0 else None
            s = loglog_slope(data[t][a])
            macros.append(f"\\newcommand{{\\t{name}}}{{{fmt_ms(v) if v is not None else '--'}}}")
            macros.append(f"\\newcommand{{\\r{name}}}{{{f'{ratio:.1f}' if ratio else '--'}}}")
            macros.append(f"\\newcommand{{\\s{name}}}{{{f'{s:.2f}' if s is not None else '--'}}}")
    # how many times slower/faster the input order makes an algorithm at n_max
    def times(a, t1, t2):
        x, y = data[t1][a].get(n_max), data[t2][a].get(n_max)
        return f"{x / y:,.0f}" if isinstance(x, float) and isinstance(y, float) and y > 0 else "--"
    macros.append(f"\\newcommand{{\\quickSlowdown}}{{{times('Quick', 'sorted', 'random')}}}")
    macros.append(f"\\newcommand{{\\insertionSpeedup}}{{{times('Insertion', 'random', 'sorted')}}}")
    q100, q50 = data["sorted"]["Quick"].get(n_max), data["sorted"]["Quick"].get(n_max // 2)
    qd = f"{q100 / q50:.1f}" if isinstance(q100, float) and isinstance(q50, float) else "--"
    macros.append(f"\\newcommand{{\\quickDouble}}{{{qd}}}")
    macros.append(f"\\newcommand{{\\bubbleSpeedup}}{{{times('Bubble', 'random', 'sorted')}}}")
    with open(os.path.join(TABLES_DIR, "numbers.tex"), "w") as f:
        f.write("\n".join(macros) + "\n")

    print(f"\nLaTeX tables written to {TABLES_DIR}")


if __name__ == "__main__":
    main()
