"""Plant collisions in a copy of the numeric oracle, before Calc can run."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


source = Path(__file__).with_name("diff_vs_calc.py").read_text(encoding="utf-8")
cases = [
    ("CELLS", "CELLS"),
    ("TOL", "TOL"),
    ("NAMES", "NAMES"),
    ("CALC_FORMULA_OVERRIDES", "CALC_FORMULA_OVERRIDES"),
    ("EXPONENT_CELLS", "ISSUE_90_CELLS"),
    ("ISSUE_90_CELLS", "ISSUE_90_CELLS"),
    ("ISSUE_76", "ISSUE_76"),
    ("CELLS", "same line"),
]

with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / "diff_vs_calc.py"
    for table, other in cases:
        lines = source.splitlines()
        for name in (table, other):
            if name == "same line":
                lines[index] += ' "ZZ99": "1",'
            elif name in ("ISSUE_76", "ISSUE_90_CELLS"):
                index = lines.index(name + " = [") + 1
                lines.insert(index, '    ("ZZ99", "0"),')
            else:
                index = lines.index(name + " = {") + 1
                lines.insert(index, '    "ZZ99": "0",')
        first, second = [i for i, line in enumerate(lines, 1)
                         for _ in range(line.count('"ZZ99"'))]
        script.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result = subprocess.run([sys.executable, "-O", str(script)],
                                env={**os.environ, "PATH": tmp},
                                capture_output=True, text=True, timeout=10)
        expected = f"duplicate key 'ZZ99' on lines {first} and {second}"
        if result.returncode != 2 or expected not in result.stderr:
            sys.exit(f"FAIL {table} expected {expected}, got exit {result.returncode} "
                     f"{result.stdout!r} {result.stderr!r}")
        print(f"PASS {expected}")
