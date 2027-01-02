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

import pytest

from pymeos import TFloat, TGeomPoint
from pymeos.cbuffer import CBuffer
from pymeos.npoint import NPoint
from pymeos.pose import Pose
from tests.conftest import TestPyMEOS


class TestArrayWriters(TestPyMEOS):
    """The writers of a list of values, which answer for each the text of its own writer."""

    def test_temporal_values(self):
        points = [
            TGeomPoint("SRID=5676;Point(1.123456 2)@2001-01-01"),
            TGeomPoint("SRID=5676;[Point(0 0)@2001-01-01, Point(1 1)@2001-01-02]"),
        ]
        assert TGeomPoint.as_text_array(points, 3) == [p.as_text(3) for p in points]
        assert TGeomPoint.as_ewkt_array(points, 3) == [p.as_ewkt(3) for p in points]
        floats = [TFloat("1.5@2001-01-01"), TFloat("[1@2001-01-01, 2@2001-01-02]")]
        assert TFloat.as_text_array(floats) == [str(f) for f in floats]

    @pytest.mark.parametrize(
        "cls, text",
        [
            (CBuffer, "Cbuffer(Point(1 1),0.5)"),
            (NPoint, "Npoint(1,0.5)"),
            (Pose, "Pose(Point(1 1),0.5)"),
        ],
    )
    def test_companion_values(self, cls, text):
        values = [cls(text), cls(text)]
        assert cls.as_text_array(values, 6) == [v.as_text(6) for v in values]
        assert cls.as_ewkt_array(values, 6) == [v.as_ewkt(6) for v in values]
