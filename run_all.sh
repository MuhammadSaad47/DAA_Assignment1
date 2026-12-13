#!/usr/bin/env bash
# run_all.sh - complete pipeline: build -> benchmark -> tables -> plots -> report PDF
# Usage:  ./run_all.sh            full experiment (~10-15 min)
#         ./run_all.sh --quick    sizes up to 10000 only (for a fast demo)
set -e
cd "$(dirname "$0")"

PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python

echo "==> 1/5 Building C++ programs"
make

echo "==> 2/5 Recording machine information"
mkdir -p results
{
  echo "Date:     $(date)"
  echo "CPU:      $(lscpu | grep 'Model name' | sed 's/Model name:\s*//')"
  echo "Cores:    $(nproc)"
  echo "RAM:      $(free -h | awk '/Mem:/ {print $2}')"
  echo "OS:       $(. /etc/os-release && echo "$PRETTY_NAME"), kernel $(uname -r)"
  echo "Compiler: $(g++ --version | head -1), flags -std=c++17 -O2"
  echo "Python:   $($PY --version 2>&1), matplotlib $($PY -c 'import matplotlib; print(matplotlib.__version__)')"
} | tee results/machine_info.txt

echo "==> 3/5 Running benchmark (only the sort call is timed)"
./benchmark "$@" | tee results/benchmark_log.txt

if [ "$1" == "--quick" ]; then
  echo "Quick run finished: results/results_quick.csv (tables/plots use the full results.csv)"
  exit 0
fi

echo "==> 4/5 Generating tables and plots"
$PY python/make_tables.py
$PY python/plot_results.py

mkdir -p report/generated
cp results/tables/*.tex results/plots/*.png results/machine_info.txt report/generated/

echo "==> 5/5 Building report PDF (if LaTeX is installed)"
if command -v latexmk >/dev/null; then
  (cd report && latexmk -pdf -interaction=nonstopmode -quiet main.tex) && echo "report/main.pdf ready"
else
  echo "latexmk not found - upload the report/ folder to Overleaf to build the PDF."
fi
