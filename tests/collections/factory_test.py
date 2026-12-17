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

from pymeos import BigIntSet, BigIntSpan, BigIntSpanSet, IntSet, JsonbSet, PoseSet, TsTzSpanSet
from tests.conftest import TestPyMEOS


class TestCollectionFactory(TestPyMEOS):
    """A set, span or span set a MEOS function answers is of the class of its MEOS type,
    as the constructors of #TestFloatSet read their values."""

    @pytest.mark.parametrize(
        "cls, text",
        [
            (BigIntSet, "{1, 2}"),
            (BigIntSpan, "[1, 3)"),
            (BigIntSpanSet, "{[1, 3), [5, 7)}"),
            (JsonbSet, '{"[1]", "{\\"a\\": 1}"}'),
            (PoseSet, '{"Pose(Point(1 1), 0.5)"}'),
            (IntSet, "{1, 2}"),
            (TsTzSpanSet, "{[2019-09-01, 2019-09-02]}"),
        ],
        ids=["BigIntSet", "BigIntSpan", "BigIntSpanSet", "JsonbSet", "PoseSet", "IntSet", "TsTzSpanSet"],
    )
    def test_answer_is_of_its_class(self, cls, text):
        value = cls(text)
        answer = value.copy()
        assert type(answer) is cls
        assert answer == value
