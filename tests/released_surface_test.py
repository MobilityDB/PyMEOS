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

import csv
import importlib
import pathlib
import subprocess
import sys
import warnings
from datetime import date, datetime, timezone

import pytest
import shapely

from pymeos import (
    DateSet,
    FloatSet,
    GeometrySet,
    IntSet,
    TBoolSeq,
    TBox,
    TextSet,
    TFloatInst,
    TGeogPointSeq,
    TGeomPointSeq,
    TIntSeq,
    TsTzSet,
)
from tests.conftest import TestPyMEOS

# The public surface of PyMEOS 1.3.0, which tools/released_surface.py reads from its source
with open(pathlib.Path(__file__).with_name("released_surface.tsv"), newline="") as f:
    SURFACE = list(csv.DictReader(f, delimiter="\t"))


def _resolve(package: str, name: str):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        return getattr(importlib.import_module(package), name)


class TestReleasedSurface(TestPyMEOS):
    @pytest.mark.parametrize(
        "row",
        [r for r in SURFACE if not r["member"]],
        ids=lambda r: f"{r['package']}.{r['name']}",
    )
    def test_released_name(self, row):
        """Each name a package of PyMEOS 1.3.0 exported is a name of that package."""
        _resolve(row["package"], row["name"])

    @pytest.mark.parametrize(
        "row",
        [r for r in SURFACE if r["member"] and not r["unanswered"]],
        ids=lambda r: f"{r['name']}.{r['member']}",
    )
    def test_released_member(self, row):
        """Each member PyMEOS 1.3.0 answered on a class a user instantiates is a member of the
        class of that name, as #test_released_name finds the class."""
        cls = _resolve(row["package"], row["name"])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            assert hasattr(cls, row["member"])

    def test_released_members_on_import(self):
        """The import of pymeos alone gives its classes the members #test_released_member
        reads, in an interpreter where no other test names a class pymeos/_released.py
        answers."""
        members = {
            (r["name"], r["member"])
            for r in SURFACE
            if r["package"] == "pymeos" and r["member"] and not r["unanswered"]
        }
        code = (
            "import pymeos, sys\n"
            "for name, member in map(str.split, sys.stdin):\n"
            "    if name in vars(pymeos) and not hasattr(vars(pymeos)[name], member):\n"
            "        print(name, member)\n"
        )
        run = subprocess.run(
            [sys.executable, "-W", "ignore", "-c", code],
            input="\n".join(f"{name} {member}" for name, member in sorted(members)),
            capture_output=True,
            text=True,
            check=True,
        )
        assert members and run.stdout == ""


# A call of a member pymeos/_released.py answers for #test_released_member, the name it
# warns with, and the answer PyMEOS 1.3.0 gives the call in UTC, the time zone of the tests
TILES_FLOAT = [
    f"TBOXFLOAT XT([{v}, {v + 10}),[2020-01-0{d} 00:00:00+00, 2020-01-0{d + 1} 00:00:00+00))"
    for d in (1, 2, 3)
    for v in (0, 10, 20)
]
TILES_INT = [
    f"TBOXINT XT([{v}, {v + 10}),[2020-01-0{d} 00:00:00+00, 2020-01-0{d + 1} 00:00:00+00))"
    for d in (1, 2)
    for v in (0, 10)
]
CALLS = [
    (
        lambda: [
            str(b) for b in TBox("TBOXFLOAT XT([0,20],[2020-01-01,2020-01-03])").tile(10, "1 day", 0.0, "2020-01-01")
        ],
        "tile",
        TILES_FLOAT,
    ),
    (lambda: [str(b) for b in TBox("TBOXINT XT([1,15],[2020-01-01,2020-01-02])").tile(10, "1 day")], "tile", TILES_INT),
    (lambda: GeometrySet("{POINT(1.123456789 1), POINT(2 2)}").as_wkt(3), "as_wkt", '{"POINT(1.123 1)", "POINT(2 2)"}'),
    (lambda: IntSet("{1, 2}").subtract_from(1), "subtract_from", None),
    (lambda: TextSet("{a}").subtract_from("a"), "subtract_from", None),
    (lambda: TFloatInst("1.5@2020-01-01").ComponentClass, "ComponentClass", None),
]


class TestReleasedSurfaceAnswers(TestPyMEOS):
    @pytest.mark.parametrize("call, name, answer", CALLS, ids=[f"{n}-{i}" for i, (_, n, _) in enumerate(CALLS)])
    def test_released_answer(self, call, name, answer):
        with pytest.warns(DeprecationWarning, match=f"{name} is deprecated"):
            assert call() == answer

    @pytest.mark.parametrize(
        "value, member, answer",
        [
            (IntSet("{1, 2}"), 3, IntSet("{3}")),
            (FloatSet("{1.5}"), 2.5, FloatSet("{2.5}")),
            (TextSet("{a}"), "b", TextSet("{b}")),
            (DateSet("{2020-01-01}"), date(2020, 1, 2), DateSet("{2020-01-02}")),
            (TsTzSet("{2020-01-01}"), datetime(2020, 1, 2, tzinfo=timezone.utc), TsTzSet("{2020-01-02}")),
            (GeometrySet("{POINT(1 1)}"), shapely.Point(5, 5), GeometrySet("{POINT(5 5)}")),
        ],
        ids=lambda v: type(v).__name__,
    )
    def test_subtract_from_outside(self, value, member, answer):
        """The difference of a value outside a set and the set, which PyMEOS 1.3.0 answered as
        the bare MEOS set (and refused for a geometry), is the set of the value."""
        with pytest.warns(DeprecationWarning, match="subtract_from is deprecated, use minus"):
            assert value.subtract_from(member) == answer

    @pytest.mark.parametrize(
        "mixin, int_seq, point_seq, bool_seq",
        [
            ("TComparable", True, True, True),
            ("TSimplifiable", False, True, False),
            ("TTemporallyComparable", True, False, False),
            ("TTemporallyEquatable", True, True, True),
        ],
    )
    def test_released_mixin(self, mixin, int_seq, point_seq, bool_seq):
        """A mixin of pymeos.mixins marks the classes that took it in PyMEOS 1.3.0, as
        #test_released_point_class checks the abstract temporal points."""
        import pymeos.mixins

        with pytest.warns(DeprecationWarning, match=f"{mixin} is deprecated"):
            cls = getattr(pymeos.mixins, mixin)
        assert isinstance(TIntSeq("[1@2020-01-01]"), cls) is int_seq
        assert isinstance(TGeomPointSeq("[POINT(1 1)@2020-01-01]"), cls) is point_seq
        assert isinstance(TBoolSeq("[t@2020-01-01]"), cls) is bool_seq

    def test_released_package_class(self):
        """pymeos.temporal answers TInterpolation and pymeos.main the abstract temporal points,
        as the pymeos package answers them, and neither answers the other's."""
        import pymeos.main
        import pymeos.temporal

        with pytest.warns(DeprecationWarning, match="TInterpolation is deprecated"):
            assert pymeos.temporal.TInterpolation is pymeos._released.TInterpolation
        with pytest.warns(DeprecationWarning, match="TPointSeq is deprecated"):
            assert isinstance(TGeogPointSeq("[POINT(1 1)@2020-01-01]"), pymeos.main.TPointSeq)
        with pytest.raises(AttributeError):
            pymeos.main.TInterpolation  # noqa: B018
