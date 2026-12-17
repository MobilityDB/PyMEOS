# This MobilityDB code is provided under The PostgreSQL License.
# Copyright (c) 2020-2026, Université libre de Bruxelles and MobilityDB
# contributors
#
# Permission to use, copy, modify, and distribute this software and its
# documentation for any purpose, without fee, and without a written
# agreement is hereby granted, provided that the above copyright notice and
# this paragraph and the following two paragraphs appear in all copies.
#
# IN NO EVENT SHALL UNIVERSITE LIBRE DE BRUXELLES BE LIABLE TO ANY PARTY FOR
# DIRECT, INDIRECT, SPECIAL, INCIDENTAL, OR CONSEQUENTIAL DAMAGES, INCLUDING
# LOST PROFITS, ARISING OUT OF THE USE OF THIS SOFTWARE AND ITS DOCUMENTATION,
# EVEN IF UNIVERSITE LIBRE DE BRUXELLES HAS BEEN ADVISED OF THE POSSIBILITY
# OF SUCH DAMAGE.
#
# UNIVERSITE LIBRE DE BRUXELLES SPECIFICALLY DISCLAIMS ANY WARRANTIES,
# INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
# AND FITNESS FOR A PARTICULAR PURPOSE. THE SOFTWARE PROVIDED HEREUNDER IS ON
# AN "AS IS" BASIS, AND UNIVERSITE LIBRE DE BRUXELLES HAS NO OBLIGATIONS TO
# PROVIDE MAINTENANCE, SUPPORT, UPDATES, ENHANCEMENTS, OR MODIFICATIONS.

"""
Hold each port under examples/meos to the output of the C program it ports.

examples/meos/<name>.py ports MobilityDB's meos/examples/<name>.c. For each port this builds
the C program against the installed libmeos (found through pkg-config, as PyMEOS-CFFI finds
it), runs it and the port in UTC from one copy of meos/examples (the directory whose data/
both read and write), and fails when the two print anything different, the C program's
elapsed-time line aside, since no two runs share it.

Its driver is laid out as tools/oo_codegen/classgen.py's #main, and it runs a program as that
file's #format_mixin runs ruff. It is the twin of GoMEOS's tools/compare-examples.sh, which
holds the Go ports to the same C programs.

Usage: python tools/compare_examples.py <MobilityDB checkout>
"""

import argparse
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ELAPSED = re.compile(r"^The program took .* seconds to execute$")


def printed(cmd: list[str], cwd: Path) -> list[str] | None:
    """The lines a program prints in UTC from cwd, its elapsed-time line aside, or None when
    it fails, its error output then printed, a program run as classgen.py's #format_mixin
    runs ruff. A port imports the pymeos of this checkout, as pytest tests it."""
    pythonpath = os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH")]))
    env = dict(os.environ, TZ="UTC", PYTHONPATH=pythonpath)
    run = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if run.returncode != 0:
        print(f"::error::{' '.join(cmd)} exited with {run.returncode}:\n{run.stderr}")
        return None
    return [line for line in run.stdout.splitlines() if not ELAPSED.match(line)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mobilitydb", type=Path, help="the MobilityDB checkout whose meos/examples the ports port")
    mdb = ap.parse_args().mobilitydb.resolve()
    meos_flags = subprocess.run(
        ["pkg-config", "--cflags", "--libs", "meos"], capture_output=True, text=True, check=True
    ).stdout.split()

    failed = False
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "examples"
        shutil.copytree(mdb / "meos" / "examples", work)
        for port in sorted((ROOT / "examples" / "meos").glob("*.py")):
            name = port.stem
            program = Path(tmp) / name
            subprocess.run(
                ["cc", "-o", str(program), str(mdb / "meos" / "examples" / f"{name}.c"), *meos_flags, "-lm"],
                check=True,
            )
            c_lines = printed([str(program)], work)
            py_lines = printed([sys.executable, str(port)], work)
            if c_lines is None or py_lines is None:
                failed = True
            elif c_lines == py_lines:
                print(f"same output: examples/meos/{name}.py and meos/examples/{name}.c ({len(c_lines)} lines)")
            else:
                failed = True
                print(f"::error::examples/meos/{name}.py prints what meos/examples/{name}.c does not:")
                diff = difflib.unified_diff(c_lines, py_lines, f"{name}.c", f"{name}.py", lineterm="")
                print("\n".join(list(diff)[:40]))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
