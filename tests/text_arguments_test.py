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

from datetime import date, datetime, timedelta, timezone

import pytest
from shapely import Point

from pymeos import DateSet, GeometrySet, TFloatSeq, TsTzSet
from tests.conftest import TestPyMEOS

SEQ = TFloatSeq("[1@2020-06-01, 25@2020-06-03, 4@2020-06-04]")
DAY = timedelta(days=1)
T0 = datetime(2020, 6, 1, tzinfo=timezone.utc)

# Each call with its arguments as text and as values: an interval, each element of a time
# array and each geometry of a geometry array
CALLS = [
    (lambda: SEQ.tprecision("1 day", "2020-06-01"), lambda: SEQ.tprecision(DAY, T0)),
    (lambda: SEQ.shift_time("2 hours"), lambda: SEQ.shift_time(timedelta(hours=2))),
    (
        lambda: [r.temp for r in SEQ.time_split("1 day", "2020-06-01")],
        lambda: [r.temp for r in SEQ.time_split(DAY, T0)],
    ),
    (
        lambda: [r.tnumber for r in SEQ.value_time_split(10, "1 day", 0, "2020-06-01")],
        lambda: [r.tnumber for r in SEQ.value_time_split(10, DAY, 0, T0)],
    ),
    (lambda: TsTzSet.make(["2020-06-01", "2020-06-02"]), lambda: TsTzSet.make([T0, T0 + DAY])),
    (
        lambda: DateSet.make(["2020-06-01", "2020-06-02"]),
        lambda: DateSet.make([date(2020, 6, 1), date(2020, 6, 2)]),
    ),
    (
        lambda: GeometrySet.make(["Point(1 1)", "Point(2 2)"]),
        lambda: GeometrySet.make([Point(1, 1), Point(2, 2)]),
    ),
]
IDS = ["tprecision", "shift_time", "time_split", "value_time_split", "tstzset", "dateset", "geometryset"]


class TestTextArguments(TestPyMEOS):
    """Every value argument of a generated member is also taken as its text, read by the text
    decoder the catalog states for its C type, as #TestIOForms.test_from_text reads a value
    from the text its as_text writes."""

    @pytest.mark.parametrize("text, value", CALLS, ids=IDS)
    def test_text_argument(self, text, value):
        assert str(text()) == str(value())
