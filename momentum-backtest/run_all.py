"""
run_all.py: 一键运行 momentum-backtest 完整流程
Usage: python run_all.py
"""

import subprocess
import sys
from pathlib import Path

STEPS = [
    ("src.data.fetch_data", "Fetching HS300 daily data"),
    ("src.factors.momentum", "Computing momentum factor"),
    ("src.backtest.backtest_engine", "Running backtest"),
    ("src.evaluation.metrics", "Evaluating performance"),
]


def run_step(module: str) -> bool:
    """Run a single module and return True on success."""
    cmd = [sys.executable, "-m", module]
    print(f"\n{'#' * 60}")
    print(f"# {module.upper()}")
    print(f"{'#' * 60}")
    result = subprocess.run(cmd, cwd=str(Path(__file__).resolve().parent))
    return result.returncode == 0


def main():
    print("=" * 60)
    print("  momentum-backtest: Full Pipeline")
    print("=" * 60)

    for module, _desc in STEPS:
        ok = run_step(module)
        if not ok:
            print(f"\n[ERROR] Step '{module}' failed. Aborting.")
            sys.exit(1)

    print("\n" + "=" * 60)
    print("  Pipeline complete! Check outputs/ for results.")
    print("=" * 60)


if __name__ == "__main__":
    main()
