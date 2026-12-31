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

import datetime
import re
import warnings
from enum import IntEnum

import pytest
from shapely.geometry import Point, Polygon

from pymeos import *  # noqa: F403
from pymeos._released import TInterpolation
from tests.conftest import TestPyMEOS

UTC = datetime.timezone.utc
# A number of an answer, compared at 6 significant digits: two builds of MEOS, on two platforms,
# may answer the last digits of a float differently
NUMBER = re.compile(r"-?\d+\.\d+(?:e[-+]?\d+)?")
timedelta = datetime.timedelta
datetime = datetime.datetime


def answer_text(answer):
    """The answer as text: a datetime as its instant in UTC, a PyMEOS value as its type and its
    EWKT (its text where it has none), a set as its sorted texts and a list or a tuple as its
    texts in order, the text in which the answer of PyMEOS 1.3.0 is stated below."""
    if isinstance(answer, (set, frozenset)):
        return "set:" + ",".join(sorted(map(answer_text, answer)))
    if isinstance(answer, (list, tuple)):
        return type(answer).__name__ + ":" + ",".join(map(answer_text, answer))
    if isinstance(answer, datetime):
        return "datetime:" + answer.astimezone(UTC).isoformat()
    if isinstance(answer, IntEnum):
        # An enumeration as its value, which Python 3.10 does not print as Python 3.11 does
        return f"{type(answer).__name__}:{int(answer)}"
    if type(answer).__module__.startswith("pymeos"):
        return f"{type(answer).__name__}:" + (answer.as_ewkt() if hasattr(answer, "as_ewkt") else str(answer))
    return f"{type(answer).__name__}:{answer}"


def bounded(text):
    """The text with each number written at 6 significant digits."""
    return NUMBER.sub(lambda m: format(float(m.group()), ".6g"), text)


# Each call of a name PyMEOS 1.3.0 gave a member, a constructor keyword or a class, and the
# answer PyMEOS 1.3.0 gave it in the time zone of the tests, UTC
CALLS = [
    (
        "at",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").at(*[datetime(2019, 9, 2)]),
        "TFloatInst:2@2019-09-02 00:00:00+00",
    ),
    (
        "at",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").at(*[TsTzSpan("[2019-09-01, 2019-09-02]")]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00]",
    ),
    (
        "minus",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").minus(*[datetime(2019, 9, 2)]),
        "TFloatSeqSet:{[1.5@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00), (2@2019-09-02 00:00:00+00, 2.5@2019-09-03 00:00:00+00]}",
    ),
    (
        "minus",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").minus(*[TsTzSpan("[2019-09-01, 2019-09-02]")]),
        "TFloatSeqSet:{(2@2019-09-02 00:00:00+00, 2.5@2019-09-03 00:00:00+00]}",
    ),
    (
        "at",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").at(*[1]),
        "TIntSeqSet:{[1@2019-09-01 00:00:00+00, 1@2019-09-03 00:00:00+00)}",
    ),
    (
        "at",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").at(*[IntSpan("[1, 2)")]),
        "TIntSeqSet:{[1@2019-09-01 00:00:00+00, 1@2019-09-03 00:00:00+00)}",
    ),
    ("minus", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").minus(*[1]), "TIntSeqSet:{[2@2019-09-03 00:00:00+00]}"),
    (
        "at",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").at(*[True]),
        "TBoolSeqSet:{[t@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00)}",
    ),
    (
        "at",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").at(*[TsTzSpan("[2019-09-01, 2019-09-02]")]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, t@2019-09-02 00:00:00+00]",
    ),
    (
        "minus",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").minus(*[True]),
        "TBoolSeqSet:{[f@2019-09-03 00:00:00+00]}",
    ),
    (
        "at",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").at(*["AAA"]),
        'TTextSeqSet:{["AAA"@2019-09-01 00:00:00+00, "AAA"@2019-09-03 00:00:00+00)}',
    ),
    (
        "minus",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").minus(*["AAA"]),
        'TTextSeqSet:{["BBB"@2019-09-03 00:00:00+00]}',
    ),
    (
        "at",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").at(*[Point(2, 2)]),
        "TGeomPointSeqSet:{[POINT(2 2)@2019-09-02 00:00:00+00]}",
    ),
    (
        "at",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").at(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)])]
        ),
        "TGeomPointSeqSet:{[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]}",
    ),
    (
        "minus",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").minus(*[Point(2, 2)]),
        "TGeomPointSeqSet:{[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00), (POINT(2 2)@2019-09-02 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]}",
    ),
    (
        "minus",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").minus(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)])]
        ),
        "TGeomPointSeqSet:{(POINT(2 2)@2019-09-02 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]}",
    ),
    (
        "at",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").at(*[Point(1, 1)]),
        "TGeogPointSeqSet:SRID=4326;{[POINT(1 1)@2019-09-01 00:00:00+00]}",
    ),
    (
        "delete",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").delete(*[TsTzSpan("[2019-09-01, 2019-09-02]")]),
        "TFloatSeq:[2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "delete",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").delete(*[TsTzSpan("[2019-09-01, 2019-09-02]"), False]),
        "TFloatSeqSet:{(2@2019-09-02 00:00:00+00, 2.5@2019-09-03 00:00:00+00]}",
    ),
    (
        "minus",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").minus(*[Point(1, 1)]),
        "TGeogPointSeqSet:SRID=4326;{(POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]}",
    ),
    (
        "as_wkt",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").as_wkt(*[]),
        "str:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "as_wkt",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").as_wkt(*[3]),
        "str:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "as_wkt",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").as_wkt(*[]),
        "str:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "as_wkt",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").as_wkt(*[3]),
        "str:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "tstzspan",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").tstzspan(*[]),
        "TsTzSpan:[2019-09-01 00:00:00+00, 2019-09-03 00:00:00+00]",
    ),
    (
        "dyntimewarp_distance",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").dyntimewarp_distance(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "float:2.0",
    ),
    (
        "dyntimewarp_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").dyntimewarp_distance(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "float:4.0",
    ),
    (
        "from_merge_array",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").from_merge_array(
            *[[TFloatSeq("[1@2019-09-01, 2@2019-09-02]"), TFloatSeq("[3@2019-09-05, 4@2019-09-06]")]]
        ),
        "TFloatSeqSet:{[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], [3@2019-09-05 00:00:00+00, 4@2019-09-06 00:00:00+00]}",
    ),
    (
        "append_sequence",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").append_sequence(
            *[TFloatSeq("[3@2019-09-05, 4@2019-09-06]")]
        ),
        "TFloatSeqSet:{[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00], [3@2019-09-05 00:00:00+00, 4@2019-09-06 00:00:00+00]}",
    ),
    ("to_instant", lambda: TFloatInst("1.5@2019-09-01").to_instant(*[]), "TFloatInst:1.5@2019-09-01 00:00:00+00"),
    (
        "is_after",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_after(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:False",
    ),
    (
        "is_after",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_after(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_after",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_after(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:False",
    ),
    (
        "is_after",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_after(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_after",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_after(
            *[TsTzSpan("[2019-09-04, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "is_after",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_after(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_before",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_before(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:True",
    ),
    (
        "is_before",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_before(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_before",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_before(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:True",
    ),
    (
        "is_before",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_before(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_before",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_before(
            *[TsTzSpan("[2019-09-04, 2019-09-05]")]
        ),
        "bool:True",
    ),
    (
        "is_before",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_before(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_after",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_over_or_after(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:False",
    ),
    (
        "is_over_or_after",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_over_or_after(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_after",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_over_or_after(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:False",
    ),
    (
        "is_over_or_after",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_over_or_after(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:True",
    ),
    (
        "is_over_or_after",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_after(
            *[TsTzSpan("[2019-09-04, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_after",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_after(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_before",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_over_or_before(
            *[TsTzSpan("[2019-09-04, 2019-09-05]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_over_or_before(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_over_or_before(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_over_or_before(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_before(
            *[TsTzSpan("[2019-09-04, 2019-09-05]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_before(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_adjacent",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_adjacent(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_adjacent",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_adjacent(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_adjacent",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_adjacent(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:False",
    ),
    (
        "is_adjacent",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_adjacent(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_adjacent",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_adjacent(
            *[TsTzSpan("[2019-09-04, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "is_adjacent",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_adjacent(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_contained_in",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_contained_in(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_contained_in",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_contained_in(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_contained_in",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_contained_in(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:False",
    ),
    (
        "is_contained_in",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_contained_in(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:True",
    ),
    (
        "is_contained_in",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_contained_in(
            *[TsTzSpan("[2019-09-04, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "is_contained_in",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_contained_in(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_same",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_same(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_same",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_same(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_same",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_same(*[TsTzSpan("[2019-09-04, 2019-09-05]")]),
        "bool:False",
    ),
    (
        "is_same",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").is_same(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:True",
    ),
    (
        "is_same",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_same(
            *[TsTzSpan("[2019-09-04, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "is_same",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_same(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    ("ever_eq", lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").ever_eq(*[True]), "bool:True"),
    (
        "ever_eq",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").ever_eq(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:True",
    ),
    ("always_eq", lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").always_eq(*[True]), "bool:False"),
    (
        "temporal_and",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").temporal_and(*[True]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_and",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").temporal_and(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_or",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").temporal_or(*[False]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_or",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").temporal_or(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "from_base_temporal",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").from_base_temporal(
            *[True, TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "from_base_temporal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").from_base_temporal(
            *[3, TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "TIntSeq:[3@2019-09-01 00:00:00+00, 3@2019-09-03 00:00:00+00]",
    ),
    (
        "from_base_temporal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").from_base_temporal(
            *[3.5, TBoolSeq("[f@2019-09-01, f@2019-09-03]")]
        ),
        "TFloatSeq:[3.5@2019-09-01 00:00:00+00, 3.5@2019-09-03 00:00:00+00]",
    ),
    (
        "from_base_temporal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").from_base_temporal(
            *["A", TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        'TTextSeq:["A"@2019-09-01 00:00:00+00, "A"@2019-09-03 00:00:00+00]',
    ),
    (
        "from_base_temporal",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").from_base_temporal(
            *[Point(1, 1), TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "TGeomPointSeq:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(1 1)@2019-09-03 00:00:00+00]",
    ),
    (
        "from_base_temporal",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").from_base_temporal(
            *[Point(1, 1), TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "TGeogPointSeq:SRID=4326;[POINT(1 1)@2019-09-01 00:00:00+00, POINT(1 1)@2019-09-03 00:00:00+00]",
    ),
    ("value_span", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").value_span(*[]), "IntSpan:[1, 3)"),
    ("value_span", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").value_span(*[]), "FloatSpan:[1.5, 2.5]"),
    (
        "nearest_approach_distance",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").nearest_approach_distance(*[0]),
        "int:1",
    ),
    (
        "nearest_approach_distance",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").nearest_approach_distance(
            *[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "int:1",
    ),
    (
        "nearest_approach_distance",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").nearest_approach_distance(*[0.5]),
        "float:1.0",
    ),
    (
        "nearest_approach_distance",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").nearest_approach_distance(*[0]),
        "float:1.5",
    ),
    (
        "add",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").add(*[2.0]),
        "TFloatSeq:[3.5@2019-09-01 00:00:00+00, 4.5@2019-09-03 00:00:00+00]",
    ),
    (
        "add",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").add(*[2]),
        "TFloatSeq:[3.5@2019-09-01 00:00:00+00, 4.5@2019-09-03 00:00:00+00]",
    ),
    (
        "add",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").add(*[2]),
        "TIntSeq:[3@2019-09-01 00:00:00+00, 4@2019-09-03 00:00:00+00]",
    ),
    (
        "add",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").add(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "TIntSeq:[3@2019-09-01 00:00:00+00, 3@2019-09-03 00:00:00+00]",
    ),
    (
        "sub",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").sub(*[2.0]),
        "TFloatSeq:[-0.5@2019-09-01 00:00:00+00, 0.5@2019-09-03 00:00:00+00]",
    ),
    (
        "sub",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").sub(*[2]),
        "TFloatSeq:[-0.5@2019-09-01 00:00:00+00, 0.5@2019-09-03 00:00:00+00]",
    ),
    (
        "sub",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").sub(*[2]),
        "TIntSeq:[-1@2019-09-01 00:00:00+00, 0@2019-09-03 00:00:00+00]",
    ),
    (
        "sub",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").sub(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "TIntSeq:[-1@2019-09-01 00:00:00+00, 1@2019-09-03 00:00:00+00]",
    ),
    (
        "mul",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").mul(*[2.0]),
        "TFloatSeq:[3@2019-09-01 00:00:00+00, 5@2019-09-03 00:00:00+00]",
    ),
    (
        "mul",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").mul(*[2]),
        "TFloatSeq:[3@2019-09-01 00:00:00+00, 5@2019-09-03 00:00:00+00]",
    ),
    (
        "mul",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").mul(*[2]),
        "TIntSeq:[2@2019-09-01 00:00:00+00, 4@2019-09-03 00:00:00+00]",
    ),
    (
        "mul",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").mul(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "TIntSeq:[2@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00]",
    ),
    (
        "div",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").div(*[2.0]),
        "TFloatSeq:[0.75@2019-09-01 00:00:00+00, 1.25@2019-09-03 00:00:00+00]",
    ),
    (
        "div",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").div(*[2]),
        "TFloatSeq:[0.75@2019-09-01 00:00:00+00, 1.25@2019-09-03 00:00:00+00]",
    ),
    (
        "div",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").div(*[2]),
        "TIntSeq:[0@2019-09-01 00:00:00+00, 1@2019-09-03 00:00:00+00]",
    ),
    (
        "div",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").div(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "TIntSeq:[0@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00]",
    ),
    (
        "is_left",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_left(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_left",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_left(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_left",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_left(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_left",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_left(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_right",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_right(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_right",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_right(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    (
        "is_right",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_right(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_right",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_right(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_left",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_over_or_left(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_left",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_over_or_left(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_left",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_left(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_left",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_left(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_right",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_over_or_right(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_right",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_over_or_right(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_right",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_right(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_right",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_right(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    ("ever_greater", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").ever_greater(*[1]), "bool:True"),
    (
        "ever_greater",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").ever_greater(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:True",
    ),
    ("ever_greater", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").ever_greater(*[2.0]), "bool:True"),
    (
        "ever_greater",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").ever_greater(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    ("ever_greater", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").ever_greater(*["AAB"]), "bool:True"),
    (
        "ever_greater",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").ever_greater(
            *[TTextSeq("[BBB@2019-09-01, AAA@2019-09-03]")]
        ),
        "bool:True",
    ),
    ("ever_greater_or_equal", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").ever_greater_or_equal(*[1]), "bool:True"),
    (
        "ever_greater_or_equal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").ever_greater_or_equal(
            *[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "ever_greater_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").ever_greater_or_equal(*[2.0]),
        "bool:True",
    ),
    (
        "ever_greater_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").ever_greater_or_equal(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "ever_greater_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").ever_greater_or_equal(*["AAB"]),
        "bool:True",
    ),
    (
        "ever_greater_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").ever_greater_or_equal(
            *[TTextSeq("[BBB@2019-09-01, AAA@2019-09-03]")]
        ),
        "bool:True",
    ),
    ("ever_less", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").ever_less(*[1]), "bool:False"),
    (
        "ever_less",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").ever_less(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:True",
    ),
    ("ever_less", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").ever_less(*[2.0]), "bool:True"),
    (
        "ever_less",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").ever_less(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:True",
    ),
    ("ever_less", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").ever_less(*["AAB"]), "bool:True"),
    (
        "ever_less",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").ever_less(*[TTextSeq("[BBB@2019-09-01, AAA@2019-09-03]")]),
        "bool:True",
    ),
    ("ever_less_or_equal", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").ever_less_or_equal(*[1]), "bool:True"),
    (
        "ever_less_or_equal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").ever_less_or_equal(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:True",
    ),
    (
        "ever_less_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").ever_less_or_equal(*[2.0]),
        "bool:True",
    ),
    (
        "ever_less_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").ever_less_or_equal(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "ever_less_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").ever_less_or_equal(*["AAB"]),
        "bool:True",
    ),
    (
        "ever_less_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").ever_less_or_equal(
            *[TTextSeq("[BBB@2019-09-01, AAA@2019-09-03]")]
        ),
        "bool:True",
    ),
    ("always_greater", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").always_greater(*[1]), "bool:False"),
    ("always_greater", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").always_greater(*[2.0]), "bool:False"),
    (
        "always_greater",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").always_greater(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    ("always_greater", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").always_greater(*["AAB"]), "bool:False"),
    (
        "always_greater_or_equal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").always_greater_or_equal(*[1]),
        "bool:True",
    ),
    (
        "always_greater_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").always_greater_or_equal(*[2.0]),
        "bool:False",
    ),
    (
        "always_greater_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").always_greater_or_equal(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "always_greater_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").always_greater_or_equal(*["AAB"]),
        "bool:False",
    ),
    ("always_less", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").always_less(*[1]), "bool:False"),
    ("always_less", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").always_less(*[2.0]), "bool:False"),
    (
        "always_less",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").always_less(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    ("always_less", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").always_less(*["AAB"]), "bool:False"),
    ("always_less_or_equal", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").always_less_or_equal(*[1]), "bool:False"),
    (
        "always_less_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").always_less_or_equal(*[2.0]),
        "bool:False",
    ),
    (
        "always_less_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").always_less_or_equal(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "always_less_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").always_less_or_equal(*["AAB"]),
        "bool:False",
    ),
    (
        "temporal_greater",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").temporal_greater(*[1]),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_greater",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").temporal_greater(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_greater",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_greater(*[2.0]),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, f@2019-09-02 00:00:00+00], (t@2019-09-02 00:00:00+00, t@2019-09-03 00:00:00+00]}",
    ),
    (
        "temporal_greater",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_greater(*[2]),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, f@2019-09-02 00:00:00+00], (t@2019-09-02 00:00:00+00, t@2019-09-03 00:00:00+00]}",
    ),
    (
        "temporal_greater",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").temporal_greater(*["AAB"]),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_greater",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").temporal_greater(
            *[TTextSeq("[BBB@2019-09-01, AAA@2019-09-03]")]
        ),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_greater_or_equal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").temporal_greater_or_equal(*[1]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_greater_or_equal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").temporal_greater_or_equal(
            *[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_greater_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_greater_or_equal(*[2.0]),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, t@2019-09-02 00:00:00+00, t@2019-09-03 00:00:00+00]}",
    ),
    (
        "temporal_greater_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_greater_or_equal(*[2]),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, t@2019-09-02 00:00:00+00, t@2019-09-03 00:00:00+00]}",
    ),
    (
        "temporal_greater_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").temporal_greater_or_equal(*["AAB"]),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_greater_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").temporal_greater_or_equal(
            *[TTextSeq("[BBB@2019-09-01, AAA@2019-09-03]")]
        ),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_less",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").temporal_less(*[1]),
        "TBoolSeq:[f@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_less",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").temporal_less(*[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_less",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_less(*[2.0]),
        "TBoolSeqSet:{[t@2019-09-01 00:00:00+00, f@2019-09-02 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "temporal_less",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_less(*[2]),
        "TBoolSeqSet:{[t@2019-09-01 00:00:00+00, f@2019-09-02 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "temporal_less",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").temporal_less(*["AAB"]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_less",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").temporal_less(
            *[TTextSeq("[BBB@2019-09-01, AAA@2019-09-03]")]
        ),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_less_or_equal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").temporal_less_or_equal(*[1]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_less_or_equal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").temporal_less_or_equal(
            *[TIntSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_less_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_less_or_equal(*[2.0]),
        "TBoolSeqSet:{[t@2019-09-01 00:00:00+00, t@2019-09-02 00:00:00+00], (f@2019-09-02 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "temporal_less_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_less_or_equal(*[2]),
        "TBoolSeqSet:{[t@2019-09-01 00:00:00+00, t@2019-09-02 00:00:00+00], (f@2019-09-02 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "temporal_less_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").temporal_less_or_equal(*["AAB"]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_less_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").temporal_less_or_equal(
            *[TTextSeq("[BBB@2019-09-01, AAA@2019-09-03]")]
        ),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]",
    ),
    (
        "to_geographic",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").to_geographic(*[]),
        "TGeogPointSeq:SRID=4326;[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "to_geometric",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").to_geometric(*[]),
        "TGeomPointSeq:SRID=4326;[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "intersects",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").intersects(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)])]
        ),
        "TBoolSeqSet:{[t@2019-09-01 00:00:00+00, t@2019-09-02 00:00:00+00], (f@2019-09-02 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "intersects",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").intersects(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "disjoint",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").disjoint(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)])]
        ),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, f@2019-09-02 00:00:00+00], (t@2019-09-02 00:00:00+00, t@2019-09-03 00:00:00+00]}",
    ),
    (
        "disjoint",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").disjoint(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "TBoolSeqSet:{[t@2019-09-01 00:00:00+00, t@2019-09-03 00:00:00+00]}",
    ),
    (
        "touches",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").touches(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)])]
        ),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, t@2019-09-02 00:00:00+00], (f@2019-09-02 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "touches",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").touches(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "within_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").within_distance(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]"), 1.0]
        ),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, t@2019-09-01 12:00:00+00, t@2019-09-02 12:00:00+00], (f@2019-09-02 12:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "is_ever_disjoint",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_ever_disjoint(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)])]
        ),
        "bool:True",
    ),
    (
        "is_ever_disjoint",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_ever_disjoint(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_ever_within_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_ever_within_distance(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)]), 1.0]
        ),
        "bool:True",
    ),
    (
        "is_ever_within_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_ever_within_distance(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])"), 1.0]
        ),
        "bool:True",
    ),
    (
        "is_ever_within_distance",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_ever_within_distance(
            *[Point(1, 1.5), 100000.0]
        ),
        "bool:True",
    ),
    (
        "is_ever_within_distance",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_ever_within_distance(
            *[TGeogPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]"), 100000.0]
        ),
        "bool:True",
    ),
    (
        "nearest_approach_instant",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").nearest_approach_instant(
            *[Point(5, 5)]
        ),
        "TGeomPointInst:POINT(3 3)@2019-09-03 00:00:00+00",
    ),
    (
        "nearest_approach_instant",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").nearest_approach_instant(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "TGeomPointInst:POINT(2 2)@2019-09-02 00:00:00+00",
    ),
    (
        "nearest_approach_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").nearest_approach_distance(
            *[Point(5, 5)]
        ),
        "float:2.8284271247461903",
    ),
    (
        "nearest_approach_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").nearest_approach_distance(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "float:0.0",
    ),
    (
        "nearest_approach_distance",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").nearest_approach_distance(
            *[Point(5, 5)]
        ),
        "float:313424.65220079315",
    ),
    # The two points meet at 00:00:52.675318: PyMEOS 1.3.0 answers their distance 0.0107 seconds
    # before, 0.0275 meters
    (
        "nearest_approach_distance",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").nearest_approach_distance(
            *[TGeogPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "float:0",
    ),
    (
        "distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").distance(*[Point(5, 5)]),
        "TFloatSeq:[5.656854249492381@2019-09-01 00:00:00+00, 2.82842712474619@2019-09-03 00:00:00+00]",
    ),
    (
        "distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").distance(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "TFloatSeq:[2@2019-09-01 00:00:00+00, 0@2019-09-02 00:00:00+00, 2@2019-09-03 00:00:00+00]",
    ),
    (
        "distance",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").distance(*[Point(5, 5)]),
        "TFloatSeq:[627129.5026107536@2019-09-01 00:00:00+00, 313424.65220079315@2019-09-03 00:00:00+00]",
    ),
    (
        "distance",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").distance(
            *[TGeogPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "TFloatSeq:[222605.29609673537@2019-09-01 00:00:00+00, 0@2019-09-02 00:00:52.675318+00, 222335.87009153757@2019-09-03 00:00:00+00]",
    ),
    (
        "is_above",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_above(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_above",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_above(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_above",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_above(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_above",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_above(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_below",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_below(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_below",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_below(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_below",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_below(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_below",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_below(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_above",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_above(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_above",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_above(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_above",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_above(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_above",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_above(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_below",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_below(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_below",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_over_or_below(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_below",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_below(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_below",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_below(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "nearest_approach_distance",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").nearest_approach_distance(*[Point(5, 5)]),
        "float:4.242640687119285",
    ),
    (
        "is_adjacent",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_adjacent(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_adjacent",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_adjacent(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_adjacent",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_adjacent(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_adjacent",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_adjacent(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_contained_in",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_contained_in(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_contained_in",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_contained_in(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_contained_in",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_contained_in(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_contained_in",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_contained_in(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_same",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_same(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_same",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_same(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_same",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_same(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_same",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_same(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_left",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_left(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_left",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_left(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_left",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_left(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_left",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_left(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_right",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_right(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_right",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_right(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_right",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_right(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_right",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_right(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_left",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_left(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_left",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_left(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_left",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_over_or_left(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_left",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_over_or_left(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_right",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_right(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_right",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_right(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_right",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_over_or_right(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_right",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_over_or_right(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_after",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_after(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_after",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_after(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_after",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_after(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_after",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_after(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_before",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_before(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_before",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_before(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_before",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_before(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_before",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_before(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_after",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_after(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_after",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_after(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_after",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_over_or_after(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_over_or_after",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_over_or_after(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_before(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").is_over_or_before(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_over_or_before(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "is_over_or_before",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").is_over_or_before(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "nearest_approach_distance",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").nearest_approach_distance(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "float:0.0",
    ),
    (
        "value",
        lambda: TFloatInst(**{"value": 1.5, "timestamp": datetime(2019, 9, 1)}),
        "TFloatInst:1.5@2019-09-01 00:00:00+00",
    ),
    (
        "value",
        lambda: TFloatInst(**{"value": "1.5", "timestamp": "2019-09-01"}),
        "TFloatInst:1.5@2019-09-01 00:00:00+00",
    ),
    ("value", lambda: TIntInst(**{"value": 3, "timestamp": "2019-09-01 08:00"}), "TIntInst:3@2019-09-01 08:00:00+00"),
    ("value", lambda: TBoolInst(**{"value": True, "timestamp": "2019-09-01"}), "TBoolInst:t@2019-09-01 00:00:00+00"),
    (
        "value",
        lambda: TTextInst(**{"value": "A, b", "timestamp": "2019-09-01"}),
        'TTextInst:"A, b"@2019-09-01 00:00:00+00',
    ),
    (
        "point",
        lambda: TGeomPointInst(**{"point": (1, 2), "timestamp": "2019-09-01"}),
        "TGeomPointInst:POINT(1 2)@2019-09-01 00:00:00+00",
    ),
    (
        "point",
        lambda: TGeomPointInst(**{"point": "POINT(1 2)", "timestamp": "2019-09-01", "srid": 3857}),
        "TGeomPointInst:SRID=3857;POINT(1 2)@2019-09-01 00:00:00+00",
    ),
    (
        "point",
        lambda: TGeogPointInst(**{"point": (4.35, 50.85), "timestamp": "2019-09-01"}),
        "TGeogPointInst:SRID=4326;POINT(4.35 50.85)@2019-09-01 00:00:00+00",
    ),
    (
        "instant_list",
        lambda: TFloatSeq(**{"instant_list": ["1@2019-09-01", "2@2019-09-02"]}),
        "TFloatSeq:[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00)",
    ),
    (
        "instant_list",
        lambda: TFloatSeq(
            **{"instant_list": [TFloatInst("1@2019-09-01"), TFloatInst("2@2019-09-02")], "upper_inc": True}
        ),
        "TFloatSeq:[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00]",
    ),
    (
        "instant_list",
        lambda: TBoolSeq(**{"instant_list": ["t@2019-09-01", "f@2019-09-02"], "upper_inc": True}),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-02 00:00:00+00]",
    ),
    (
        "instant_list",
        lambda: TIntSeq(**{"instant_list": ["1@2019-09-01", "2@2019-09-02"], "upper_inc": True}),
        "TIntSeq:[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00]",
    ),
    (
        "instant_list",
        lambda: TTextSeq(**{"instant_list": ["A@2019-09-01", "B@2019-09-02"], "upper_inc": True}),
        'TTextSeq:["A"@2019-09-01 00:00:00+00, "B"@2019-09-02 00:00:00+00]',
    ),
    (
        "instant_list",
        lambda: TGeogPointSeq(
            **{"instant_list": ["Point(1 1)@2019-09-01", "Point(2 2)@2019-09-02"], "upper_inc": True}
        ),
        "TGeogPointSeq:SRID=4326;[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]",
    ),
    (
        "instant_list",
        lambda: TGeogPointSeq(
            **{
                "instant_list": ["Point(1 1)@2019-09-01", "Point(1.5 1.5)@2019-09-01 12:00", "Point(2 2)@2019-09-02"],
                "normalize": False,
                "upper_inc": True,
            }
        ),
        "TGeogPointSeq:SRID=4326;[POINT(1 1)@2019-09-01 00:00:00+00, POINT(1.5 1.5)@2019-09-01 12:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]",
    ),
    (
        "instant_list",
        lambda: TGeomPointSeq(
            **{"instant_list": ["Point(1 1)@2019-09-01", "Point(2 2)@2019-09-02"], "upper_inc": True}
        ),
        "TGeomPointSeq:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]",
    ),
    (
        "sequence_list",
        lambda: TFloatSeqSet(**{"sequence_list": ["[1@2019-09-01, 2@2019-09-02]", "[3@2019-09-05, 3@2019-09-06]"]}),
        "TFloatSeqSet:{[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], [3@2019-09-05 00:00:00+00, 3@2019-09-06 00:00:00+00]}",
    ),
    (
        "sequence_list",
        lambda: TGeomPointSeqSet(
            **{"sequence_list": [TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")]}
        ),
        "TGeomPointSeqSet:{[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]}",
    ),
    (
        "from_instants",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").from_instants(*[["1@2019-09-01", "2@2019-09-02"]]),
        "TFloatSeq:[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00)",
    ),
    (
        "from_instants",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").from_instants(
            *[["1@2019-09-01", "2@2019-09-02"], True, True]
        ),
        "TFloatSeq:[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00]",
    ),
    (
        "from_instants",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").from_instants(
            *[["Point(1 1)@2019-09-01", "Point(2 2)@2019-09-02"], True, True]
        ),
        "TGeogPointSeq:SRID=4326;[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]",
    ),
    (
        "from_sequences",
        lambda: TFloatSeqSet("{[1.5@2019-09-01, 2.5@2019-09-03],[3@2019-09-05, 3@2019-09-06]}").from_sequences(
            *[["[1@2019-09-01, 2@2019-09-02]", "[3@2019-09-05, 3@2019-09-06]"]]
        ),
        "TFloatSeqSet:{[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], [3@2019-09-05 00:00:00+00, 3@2019-09-06 00:00:00+00]}",
    ),
    (
        "from_merge",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").from_merge(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "TFloatSeq:[2@2019-09-01 00:00:00+00, 1@2019-09-03 00:00:00+00]",
    ),
    (
        "from_merge",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").from_merge(
            *[TFloatSeq("[1@2019-09-01, 2@2019-09-02]"), TFloatSeq("[3@2019-09-05, 4@2019-09-06]")]
        ),
        "TFloatSeqSet:{[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], [3@2019-09-05 00:00:00+00, 4@2019-09-06 00:00:00+00]}",
    ),
    (
        "from_base_time",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").from_base_time(*[1.5, datetime(2019, 9, 1)]),
        "TFloatInst:1.5@2019-09-01 00:00:00+00",
    ),
    (
        "from_base_time",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").from_base_time(
            *[1.5, TsTzSet("{2019-09-01, 2019-09-02}")]
        ),
        "TFloatSeq:{1.5@2019-09-01 00:00:00+00, 1.5@2019-09-02 00:00:00+00}",
    ),
    (
        "from_base_time",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").from_base_time(*[2, datetime(2019, 9, 1)]),
        "TIntInst:2@2019-09-01 00:00:00+00",
    ),
    (
        "from_base_time",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").from_base_time(*[2, TsTzSet("{2019-09-01, 2019-09-02}")]),
        "TIntSeq:{2@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00}",
    ),
    (
        "from_base_time",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").from_base_time(*[True, datetime(2019, 9, 1)]),
        "TBoolInst:t@2019-09-01 00:00:00+00",
    ),
    (
        "from_base_time",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").from_base_time(*[True, TsTzSet("{2019-09-01, 2019-09-02}")]),
        "TBoolSeq:{t@2019-09-01 00:00:00+00, t@2019-09-02 00:00:00+00}",
    ),
    (
        "from_base_time",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").from_base_time(*["A", datetime(2019, 9, 1)]),
        'TTextInst:"A"@2019-09-01 00:00:00+00',
    ),
    (
        "from_base_time",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").from_base_time(
            *["A", TsTzSet("{2019-09-01, 2019-09-02}")]
        ),
        'TTextSeq:{"A"@2019-09-01 00:00:00+00, "A"@2019-09-02 00:00:00+00}',
    ),
    (
        "from_base_time",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").from_base_time(
            *[Point(1, 1), datetime(2019, 9, 1)]
        ),
        "TGeomPointInst:POINT(1 1)@2019-09-01 00:00:00+00",
    ),
    (
        "from_base_time",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").from_base_time(
            *[Point(1, 1), TsTzSet("{2019-09-01, 2019-09-02}")]
        ),
        "TGeomPointSeq:{POINT(1 1)@2019-09-01 00:00:00+00, POINT(1 1)@2019-09-02 00:00:00+00}",
    ),
    (
        "from_base_time",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").from_base_time(
            *[Point(1, 1), datetime(2019, 9, 1)]
        ),
        "TGeogPointInst:SRID=4326;POINT(1 1)@2019-09-01 00:00:00+00",
    ),
    (
        "from_base_time",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").from_base_time(
            *[Point(1, 1), TsTzSet("{2019-09-01, 2019-09-02}")]
        ),
        "TGeogPointSeq:SRID=4326;{POINT(1 1)@2019-09-01 00:00:00+00, POINT(1 1)@2019-09-02 00:00:00+00}",
    ),
    (
        "from_base_temporal",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").from_base_temporal(
            *[Point(1, 1), TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "TGeogPointSeq:SRID=4326;[POINT(1 1)@2019-09-01 00:00:00+00, POINT(1 1)@2019-09-03 00:00:00+00]",
    ),
    ("interpolation", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").interpolation(*[]), "TInterpolation:3"),
    (
        "interpolation",
        lambda: TFloatSeqSet("{[1.5@2019-09-01, 2.5@2019-09-03],[3@2019-09-05, 3@2019-09-06]}").interpolation(*[]),
        "TInterpolation:3",
    ),
    ("interpolation", lambda: TFloatInst("1.5@2019-09-01").interpolation(*[]), "TInterpolation:0"),
    ("interpolation", lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").interpolation(*[]), "TInterpolation:2"),
    (
        "interpolation",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").interpolation(*[]),
        "TInterpolation:3",
    ),
    (
        "to_sequence",
        lambda: TFloatInst("1.5@2019-09-01").to_sequence(*[TInterpolation.LINEAR]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00]",
    ),
    (
        "to_sequence",
        lambda: TFloatInst("1.5@2019-09-01").to_sequence(*[TInterpolation.DISCRETE]),
        "TFloatSeq:{1.5@2019-09-01 00:00:00+00}",
    ),
    (
        "to_sequenceset",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").to_sequenceset(*[TInterpolation.LINEAR]),
        "TFloatSeqSet:{[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]}",
    ),
    (
        "append_instant",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").append_instant(*[TFloatInst("3@2019-09-05")]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00, 3@2019-09-05 00:00:00+00]",
    ),
    (
        "append_instant",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").append_instant(
            *[TFloatInst("3@2019-09-05"), 0.0, timedelta(days=1)]
        ),
        "TFloatSeqSet:{[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00], [3@2019-09-05 00:00:00+00]}",
    ),
    (
        "append_instant",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").append_instant(*[TBoolInst("t@2019-09-05")]),
        "TBoolSeq:[t@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00, t@2019-09-05 00:00:00+00]",
    ),
    (
        "append_instant",
        lambda: TFloatInst("1.5@2019-09-01").append_instant(*[TFloatInst("3@2019-09-05")]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 3@2019-09-05 00:00:00+00]",
    ),
    (
        "temporal_precision",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_precision(*[timedelta(hours=6)]),
        "TFloatSeq:[1.5625@2019-09-01 00:00:00+00, 2.4375@2019-09-02 18:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_precision",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_precision(*["6 hours"]),
        "TFloatSeq:[1.5625@2019-09-01 00:00:00+00, 2.4375@2019-09-02 18:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_sample",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_sample(*[timedelta(hours=12)]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "temporal_sample",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporal_sample(
            *[timedelta(hours=12), None, TInterpolation.STEPWISE]
        ),
        "TFloatSeq:Interp=Step;[1.5@2019-09-01 00:00:00+00, 1.75@2019-09-01 12:00:00+00, 2@2019-09-02 00:00:00+00, 2.25@2019-09-02 12:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "time_split_n",
        lambda: TFloatInst("1.5@2019-09-01").time_split_n(*[2]),
        "list:TFloatInst:1.5@2019-09-01 00:00:00+00",
    ),
    ("value_set", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").value_set(*[]), "set:float:1.5,float:2.5"),
    (
        "timestamp_n",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").timestamp_n(*[0]),
        "datetime:2019-09-01T00:00:00+00:00",
    ),
    (
        "timestamp_n",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").timestamp_n(*[1]),
        "datetime:2019-09-03T00:00:00+00:00",
    ),
    (
        "value_at_timestamp",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").value_at_timestamp(*[datetime(2019, 9, 2)]),
        "float:2.0",
    ),
    (
        "value_at_timestamp",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").value_at_timestamp(*[datetime(2019, 9, 10)]),
        "NoneType:None",
    ),
    (
        "value_set",
        lambda: TFloatSeqSet("{[1.5@2019-09-01, 2.5@2019-09-03],[3@2019-09-05, 3@2019-09-06]}").value_set(*[]),
        "set:float:1.5,float:2.5,float:3.0",
    ),
    (
        "timestamp_n",
        lambda: TFloatSeqSet("{[1.5@2019-09-01, 2.5@2019-09-03],[3@2019-09-05, 3@2019-09-06]}").timestamp_n(*[0]),
        "datetime:2019-09-01T00:00:00+00:00",
    ),
    (
        "timestamp_n",
        lambda: TFloatSeqSet("{[1.5@2019-09-01, 2.5@2019-09-03],[3@2019-09-05, 3@2019-09-06]}").timestamp_n(*[1]),
        "datetime:2019-09-03T00:00:00+00:00",
    ),
    (
        "value_at_timestamp",
        lambda: TFloatSeqSet("{[1.5@2019-09-01, 2.5@2019-09-03],[3@2019-09-05, 3@2019-09-06]}").value_at_timestamp(
            *[datetime(2019, 9, 2)]
        ),
        "float:2.0",
    ),
    (
        "value_at_timestamp",
        lambda: TFloatSeqSet("{[1.5@2019-09-01, 2.5@2019-09-03],[3@2019-09-05, 3@2019-09-06]}").value_at_timestamp(
            *[datetime(2019, 9, 10)]
        ),
        "NoneType:None",
    ),
    ("value_set", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").value_set(*[]), "set:int:1,int:2"),
    (
        "timestamp_n",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").timestamp_n(*[0]),
        "datetime:2019-09-01T00:00:00+00:00",
    ),
    (
        "timestamp_n",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").timestamp_n(*[1]),
        "datetime:2019-09-03T00:00:00+00:00",
    ),
    (
        "value_at_timestamp",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").value_at_timestamp(*[datetime(2019, 9, 2)]),
        "int:1",
    ),
    (
        "value_at_timestamp",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").value_at_timestamp(*[datetime(2019, 9, 10)]),
        "NoneType:None",
    ),
    ("value_set", lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").value_set(*[]), "set:bool:False,bool:True"),
    (
        "timestamp_n",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").timestamp_n(*[0]),
        "datetime:2019-09-01T00:00:00+00:00",
    ),
    (
        "timestamp_n",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").timestamp_n(*[1]),
        "datetime:2019-09-03T00:00:00+00:00",
    ),
    (
        "value_at_timestamp",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").value_at_timestamp(*[datetime(2019, 9, 2)]),
        "bool:True",
    ),
    (
        "value_at_timestamp",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").value_at_timestamp(*[datetime(2019, 9, 10)]),
        "NoneType:None",
    ),
    ("value_set", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").value_set(*[]), "set:str:AAA,str:BBB"),
    (
        "timestamp_n",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").timestamp_n(*[0]),
        "datetime:2019-09-01T00:00:00+00:00",
    ),
    (
        "timestamp_n",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").timestamp_n(*[1]),
        "datetime:2019-09-03T00:00:00+00:00",
    ),
    (
        "value_at_timestamp",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").value_at_timestamp(*[datetime(2019, 9, 2)]),
        "str:AAA",
    ),
    (
        "value_set",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").value_set(*[]),
        "set:Point:POINT (1 1),Point:POINT (3 3)",
    ),
    (
        "timestamp_n",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").timestamp_n(*[0]),
        "datetime:2019-09-01T00:00:00+00:00",
    ),
    (
        "timestamp_n",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").timestamp_n(*[1]),
        "datetime:2019-09-03T00:00:00+00:00",
    ),
    (
        "value_at_timestamp",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").value_at_timestamp(
            *[datetime(2019, 9, 2)]
        ),
        "Point:POINT (2 2)",
    ),
    ("timestamp", lambda: TFloatInst("1.5@2019-09-01").timestamp(*[]), "datetime:2019-09-01T00:00:00+00:00"),
    ("timestamp", lambda: TGeomPointInst("Point(1 1)@2019-09-01").timestamp(*[]), "datetime:2019-09-01T00:00:00+00:00"),
    ("min_value", lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").min_value(*[]), "bool:False"),
    ("max_value", lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").max_value(*[]), "bool:True"),
    (
        "when_false",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").when_false(*[]),
        "TsTzSpanSet:{[2019-09-03 00:00:00+00, 2019-09-03 00:00:00+00]}",
    ),
    (
        "temporally_contains",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporally_contains(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "temporally_contains",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporally_contains(*[datetime(2019, 9, 2)]),
        "bool:True",
    ),
    (
        "temporally_contains",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").temporally_contains(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "temporally_contains",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").temporally_contains(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "temporally_overlaps",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporally_overlaps(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "bool:True",
    ),
    (
        "temporally_overlaps",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").temporally_overlaps(*[datetime(2019, 9, 2)]),
        "bool:True",
    ),
    (
        "temporally_overlaps",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").temporally_overlaps(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:True",
    ),
    (
        "temporally_overlaps",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").temporally_overlaps(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "bool:True",
    ),
    (
        "is_temporally_adjacent",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_temporally_adjacent(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "is_temporally_adjacent",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_temporally_adjacent(*[datetime(2019, 9, 2)]),
        "bool:False",
    ),
    (
        "is_temporally_adjacent",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_temporally_adjacent(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "is_temporally_contained_in",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_temporally_contained_in(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "bool:False",
    ),
    (
        "is_temporally_contained_in",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").is_temporally_contained_in(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:True",
    ),
    (
        "is_temporally_contained_in",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_temporally_contained_in(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_temporally_contained_in",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_temporally_contained_in(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "bool:False",
    ),
    ("never_eq", lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").never_eq(*[True]), "bool:False"),
    (
        "never_eq",
        lambda: TBoolSeq("[t@2019-09-01, f@2019-09-03]").never_eq(*[TBoolSeq("[f@2019-09-01, f@2019-09-03]")]),
        "bool:False",
    ),
    ("never_equal", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_equal(*[2.0]), "bool:False"),
    (
        "never_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_equal(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    ("never_equal", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").never_equal(*["AAA"]), "bool:False"),
    (
        "never_equal",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").never_equal(*[Point(1, 1)]),
        "bool:False",
    ),
    ("never_not_equal", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_not_equal(*[2.0]), "bool:False"),
    (
        "never_not_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_not_equal(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    ("never_not_equal", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").never_not_equal(*["AAA"]), "bool:False"),
    (
        "never_not_equal",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").never_not_equal(*[Point(1, 1)]),
        "bool:False",
    ),
    ("never_greater", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_greater(*[2.0]), "bool:False"),
    (
        "never_greater",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_greater(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    ("never_greater", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").never_greater(*[1]), "bool:False"),
    ("never_greater", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").never_greater(*["AAB"]), "bool:False"),
    (
        "never_greater_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_greater_or_equal(*[2.0]),
        "bool:False",
    ),
    (
        "never_greater_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_greater_or_equal(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    (
        "never_greater_or_equal",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").never_greater_or_equal(*[1]),
        "bool:False",
    ),
    (
        "never_greater_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").never_greater_or_equal(*["AAB"]),
        "bool:False",
    ),
    ("never_less", lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_less(*[2.0]), "bool:False"),
    (
        "never_less",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_less(*[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]),
        "bool:False",
    ),
    ("never_less", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").never_less(*[1]), "bool:True"),
    ("never_less", lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").never_less(*["AAB"]), "bool:False"),
    (
        "never_less_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_less_or_equal(*[2.0]),
        "bool:False",
    ),
    (
        "never_less_or_equal",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").never_less_or_equal(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "bool:False",
    ),
    ("never_less_or_equal", lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").never_less_or_equal(*[1]), "bool:False"),
    (
        "never_less_or_equal",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").never_less_or_equal(*["AAB"]),
        "bool:False",
    ),
    (
        "radd",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").radd(*[2.0]),
        "TFloatSeq:[3.5@2019-09-01 00:00:00+00, 4.5@2019-09-03 00:00:00+00]",
    ),
    (
        "radd",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").radd(*[2]),
        "TFloatSeq:[3.5@2019-09-01 00:00:00+00, 4.5@2019-09-03 00:00:00+00]",
    ),
    (
        "radd",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").radd(*[2]),
        "TIntSeq:[3@2019-09-01 00:00:00+00, 4@2019-09-03 00:00:00+00]",
    ),
    (
        "rsub",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").rsub(*[2.0]),
        "TFloatSeq:[0.5@2019-09-01 00:00:00+00, -0.5@2019-09-03 00:00:00+00]",
    ),
    (
        "rsub",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").rsub(*[2]),
        "TFloatSeq:[0.5@2019-09-01 00:00:00+00, -0.5@2019-09-03 00:00:00+00]",
    ),
    (
        "rsub",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").rsub(*[2]),
        "TIntSeq:[1@2019-09-01 00:00:00+00, 0@2019-09-03 00:00:00+00]",
    ),
    (
        "rmul",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").rmul(*[2.0]),
        "TFloatSeq:[3@2019-09-01 00:00:00+00, 5@2019-09-03 00:00:00+00]",
    ),
    (
        "rmul",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").rmul(*[2]),
        "TFloatSeq:[3@2019-09-01 00:00:00+00, 5@2019-09-03 00:00:00+00]",
    ),
    (
        "rmul",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").rmul(*[2]),
        "TIntSeq:[2@2019-09-01 00:00:00+00, 4@2019-09-03 00:00:00+00]",
    ),
    (
        "rdiv",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").rdiv(*[2.0]),
        "TFloatSeq:[1.333333333333333@2019-09-01 00:00:00+00, 0.8@2019-09-03 00:00:00+00]",
    ),
    (
        "rdiv",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").rdiv(*[2]),
        "TFloatSeq:[1.333333333333333@2019-09-01 00:00:00+00, 0.8@2019-09-03 00:00:00+00]",
    ),
    (
        "rdiv",
        lambda: TIntSeq("[1@2019-09-01, 2@2019-09-03]").rdiv(*[2]),
        "TIntSeq:[2@2019-09-01 00:00:00+00, 1@2019-09-03 00:00:00+00]",
    ),
    (
        "concatenate",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").concatenate(*["X"]),
        'TTextSeq:["AAAX"@2019-09-01 00:00:00+00, "BBBX"@2019-09-03 00:00:00+00]',
    ),
    (
        "concatenate",
        lambda: TTextSeq("[AAA@2019-09-01, BBB@2019-09-03]").concatenate(*["X", True]),
        'TTextSeq:["XAAA"@2019-09-01 00:00:00+00, "XBBB"@2019-09-03 00:00:00+00]',
    ),
    (
        "simplify_douglas_peucker",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").simplify_douglas_peucker(*[0.5]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_douglas_peucker",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").simplify_douglas_peucker(*[0.5, True]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_max_distance",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").simplify_max_distance(*[0.5]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_max_distance",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").simplify_max_distance(*[0.5, True]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_min_distance",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").simplify_min_distance(*[0.5]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_min_tdelta",
        lambda: TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]").simplify_min_tdelta(*[timedelta(days=1)]),
        "TFloatSeq:[1.5@2019-09-01 00:00:00+00, 2.5@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_douglas_peucker",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").simplify_douglas_peucker(*[0.5]),
        "TGeomPointSeq:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_douglas_peucker",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").simplify_douglas_peucker(*[0.5, True]),
        "TGeomPointSeq:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_max_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").simplify_max_distance(*[0.5]),
        "TGeomPointSeq:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_max_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").simplify_max_distance(*[0.5, True]),
        "TGeomPointSeq:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_min_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").simplify_min_distance(*[0.5]),
        "TGeomPointSeq:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "simplify_min_tdelta",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").simplify_min_tdelta(
            *[timedelta(days=1)]
        ),
        "TGeomPointSeq:[POINT(1 1)@2019-09-01 00:00:00+00, POINT(3 3)@2019-09-03 00:00:00+00]",
    ),
    (
        "to_shapely_geometry",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").to_shapely_geometry(*[]),
        "LineString:LINESTRING (1 1, 3 3)",
    ),
    (
        "to_shapely_geometry",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").to_shapely_geometry(*[3]),
        "LineString:LINESTRING (1 1, 3 3)",
    ),
    (
        "time_weighted_centroid",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").time_weighted_centroid(*[]),
        "Point:POINT (2 2)",
    ),
    (
        "time_weighted_centroid",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").time_weighted_centroid(*[3]),
        "Point:POINT (2 2)",
    ),
    (
        "as_geojson",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").as_geojson(*[]),
        'str:{"type":"LineString","bbox":[1.000000000000000,1.000000000000000,3.000000000000000,3.000000000000000],"coordinates":[[1,1],[3,3]]}',
    ),
    (
        "as_geojson",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").as_geojson(*[False, 1, 3]),
        'str:{"type":"LineString","bbox":[1.000,1.000,3.000,3.000],"coordinates":[[1,1],[3,3]]}',
    ),
    ("has_z", lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").has_z(*[]), "bool:False"),
    (
        "to_shapely_geometry",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").to_shapely_geometry(*[]),
        "LineString:LINESTRING (1 1, 3 3)",
    ),
    (
        "to_shapely_geometry",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").to_shapely_geometry(*[3]),
        "LineString:LINESTRING (1 1, 3 3)",
    ),
    (
        "time_weighted_centroid",
        # The centroid of a geography is on the sphere, where PyMEOS 1.3.0 averaged its degrees
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").time_weighted_centroid(*[]),
        "Point:POINT (1.99939 2.0003)",
    ),
    (
        "time_weighted_centroid",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").time_weighted_centroid(*[3]),
        "Point:POINT (1.999 2)",
    ),
    (
        "as_geojson",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").as_geojson(*[]),
        'str:{"type":"LineString","bbox":[1.000000000000000,1.000000000000000,3.000000000000000,3.000000000000000],"coordinates":[[1,1],[3,3]]}',
    ),
    (
        "as_geojson",
        lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").as_geojson(*[False, 1, 3]),
        'str:{"type":"LineString","bbox":[1.000,1.000,3.000,3.000],"coordinates":[[1,1],[3,3]]}',
    ),
    ("has_z", lambda: TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").has_z(*[]), "bool:False"),
    ("has_z", lambda: TGeomPointSeq("[Point(1 1 1)@2019-09-01, Point(3 3 3)@2019-09-03]").has_z(*[]), "bool:True"),
    (
        "within_distance",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").within_distance(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]"), 1.0]
        ),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, t@2019-09-01 12:00:00+00, t@2019-09-02 12:00:00+00], (f@2019-09-02 12:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "is_ever_contained_in",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_ever_contained_in(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)])]
        ),
        "bool:True",
    ),
    (
        "is_ever_contained_in",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_ever_contained_in(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "bool:False",
    ),
    (
        "is_spatially_contained_in",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_spatially_contained_in(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)])]
        ),
        "TBoolSeqSet:{[t@2019-09-01 00:00:00+00, f@2019-09-02 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "is_spatially_contained_in",
        lambda: TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]").is_spatially_contained_in(
            *[STBox("STBOX XT(((3,1),(4,2)),[2019-09-03, 2019-09-04])")]
        ),
        "TBoolSeqSet:{[f@2019-09-01 00:00:00+00, f@2019-09-03 00:00:00+00]}",
    ),
    (
        "expand",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").expand(*[1.0]),
        "STBox:STBOX XT(((0,0),(3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "expand",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").expand(*[1]),
        "STBox:STBOX XT(((0,0),(3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "expand",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").expand(*[1.0]),
        "TBox:TBOXFLOAT XT([0.5, 3.5],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "expand",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").expand(*[1]),
        "TBox:TBOXFLOAT XT([0.5, 3.5],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "shift_value",
        lambda: TBox("TBOXINT XT([1, 3),[2019-09-01, 2019-09-02])").shift_value(*[2]),
        "TBox:TBOXINT XT([3, 5),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "scale_value",
        lambda: TBox("TBOXINT XT([1, 3),[2019-09-01, 2019-09-02])").scale_value(*[4]),
        "TBox:TBOXINT XT([1, 6),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "shift_scale_value",
        lambda: TBox("TBOXINT XT([1, 3),[2019-09-01, 2019-09-02])").shift_scale_value(*[2, 4]),
        "TBox:TBOXINT XT([3, 8),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "shift_scale_value",
        lambda: TBox("TBOXINT XT([1, 3),[2019-09-01, 2019-09-02])").shift_scale_value(*[None, 4]),
        "TBox:TBOXINT XT([1, 6),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "shift_value",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").shift_value(*[2.0]),
        "TBox:TBOXFLOAT XT([3.5, 4.5],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "scale_value",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").scale_value(*[4.0]),
        "TBox:TBOXFLOAT XT([1.5, 5.5],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
    ),
    (
        "nearest_approach_distance",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").nearest_approach_distance(
            *[TBox("TBOXFLOAT XT([3, 4],[2019-09-01, 2019-09-04])")]
        ),
        "float:0.5",
    ),
    (
        "from_time",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").from_time(*[datetime(2019, 9, 1)]),
        "TBox:TBOX T([2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
    ),
    (
        "from_time",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").from_time(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "TBox:TBOX T([2019-09-02 00:00:00+00, 2019-09-05 00:00:00+00])",
    ),
    (
        "from_time",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").from_time(*[datetime(2019, 9, 1)]),
        "STBox:STBOX T([2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
    ),
    (
        "from_time",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").from_time(
            *[TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "STBox:STBOX T([2019-09-02 00:00:00+00, 2019-09-05 00:00:00+00])",
    ),
    (
        "from_value",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").from_value(*[1]),
        "TBox:TBOXINT X([1, 2))",
    ),
    (
        "from_value",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").from_value(*[1.5]),
        "TBox:TBOXFLOAT X([1.5, 1.5])",
    ),
    (
        "from_value_time",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").from_value_time(*[1, datetime(2019, 9, 1)]),
        "TBox:TBOXINT XT([1, 2),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
    ),
    (
        "from_value_time",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").from_value_time(
            *[1.5, TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "TBox:TBOXFLOAT XT([1.5, 1.5],[2019-09-02 00:00:00+00, 2019-09-05 00:00:00+00])",
    ),
    (
        "from_tnumber",
        lambda: TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])").from_tnumber(
            *[TFloatSeq("[2@2019-09-01, 1@2019-09-03]")]
        ),
        "TBox:TBOXFLOAT XT([1, 2],[2019-09-01 00:00:00+00, 2019-09-03 00:00:00+00])",
    ),
    (
        "from_tpoint",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").from_tpoint(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]")]
        ),
        "STBox:STBOX XT(((1,1),(3,3)),[2019-09-01 00:00:00+00, 2019-09-03 00:00:00+00])",
    ),
    (
        "from_geometry_time",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").from_geometry_time(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)]), datetime(2019, 9, 1)]
        ),
        "STBox:STBOX XT(((0,0),(2,2)),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
    ),
    (
        "from_geometry_time",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").from_geometry_time(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)]), TsTzSpan("[2019-09-02, 2019-09-05]")]
        ),
        "STBox:STBOX XT(((0,0),(2,2)),[2019-09-02 00:00:00+00, 2019-09-05 00:00:00+00])",
    ),
    (
        "from_expanding_bounding_box",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").from_expanding_bounding_box(
            *[Polygon([(0, 0), (0, 2), (2, 2), (2, 0)]), 1.0]
        ),
        "STBox:STBOX X((-1,-1),(3,3))",
    ),
    (
        "from_expanding_bounding_box",
        lambda: STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])").from_expanding_bounding_box(
            *[TGeomPointSeq("[Point(3 1)@2019-09-01, Point(1 3)@2019-09-03]"), 1.0]
        ),
        "STBox:STBOX XT(((0,0),(4,4)),[2019-09-01 00:00:00+00, 2019-09-03 00:00:00+00])",
    ),
    ("duration", lambda: TsTzSet("{2019-09-01, 2019-09-03}").duration(*[]), "timedelta:2 days, 0:00:00"),
    ("duration", lambda: DateSet("{2019-09-01, 2019-09-05}").duration(*[]), "timedelta:5 days, 0:00:00"),
    ("is_same", lambda: FloatSpanSet("{[1, 2], [3, 4]}").is_same(*[FloatSpan("[1, 4]")]), "bool:True"),
    ("is_same", lambda: FloatSpanSet("{[1, 2], [3, 4]}").is_same(*[FloatSpanSet("{[1, 4]}")]), "bool:True"),
    ("is_same", lambda: IntSpanSet("{[1, 2], [3, 4]}").is_same(*[IntSpan("[1, 5)")]), "bool:True"),
    (
        "is_same",
        lambda: TsTzSet("{2019-09-01, 2019-09-03}").is_same(*[TsTzSpan("[2019-09-01, 2019-09-03]")]),
        "bool:True",
    ),
]


# The released names a generated member bears again, the name of the SQL function it deploys:
# a call of one answers what PyMEOS 1.3.0 answered and warns nothing
RELEASED_AGAIN = {"value_at_timestamp"}


class TestReleasedCalls(TestPyMEOS):
    @pytest.mark.parametrize("old, call, released", CALLS, ids=[f"{c[0]}-{i}" for i, c in enumerate(CALLS)])
    def test_released_call(self, old, call, released):
        # The released name warns that it is deprecated and answers what PyMEOS 1.3.0 answered
        if old in RELEASED_AGAIN:
            with warnings.catch_warnings():
                warnings.simplefilter("error", DeprecationWarning)
                answer = call()
        else:
            with pytest.warns(DeprecationWarning, match=f"{old} is deprecated"):
                answer = call()
        assert bounded(answer_text(answer)) == bounded(released)
