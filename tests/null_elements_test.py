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

"""A None element of a list is a NULL element of an array, which MobilityDB refuses, a None
value of an aggregate is a NULL row, which MobilityDB skips, and a None argument is a NULL
argument, for which MEOS answers its error."""

from datetime import date

import pytest
from pymeos_cffi import MeosInvalidArgException
from shapely import Point

from pymeos import DateSet, FloatSet, GeometrySet, IntSpan, Jsonb, SpanSet, TextSet, TFloat, TFloatInst
from tests.conftest import TestPyMEOS


class TestNullElements(TestPyMEOS):
    """The error of a None element and the answers of an aggregate over None values, laid out
    as #TestAggregators of tests/aggregators/aggregators_test.py is."""

    @pytest.mark.parametrize(
        "make, values",
        [
            (FloatSet.make, [1.5, None, 4.0]),
            (TextSet.make, ["a", None]),
            (lambda keys: Jsonb.make_two_arg(keys, ["1", "2"]), ["a", None]),
            (GeometrySet.make, [Point(1, 1), None]),
            (DateSet.make, [date(2000, 1, 1), None]),
            (SpanSet.make, [IntSpan("[0, 1)"), None]),
        ],
        ids=["numbers", "texts", "jsonb", "geometries", "dates", "spans"],
    )
    def test_a_null_element_is_refused(self, make, values):
        with pytest.raises(TypeError, match="^null array element not allowed in this context$"):
            make(values)

    def test_a_null_value_of_an_object_is_the_json_null(self):
        assert Jsonb.make_two_arg(["a", "b"], ["1", None]).as_text() == '{"a": "1", "b": null}'
        assert Jsonb.make(["a", "1", "b", None]).as_text() == '{"a": "1", "b": null}'

    def test_a_null_row_is_skipped(self):
        values = [TFloatInst("1@2000-01-01"), None, TFloatInst("3@2000-01-01")]
        assert TFloat.t_max_agg(values).max_value() == 3
        assert TFloat.t_min_agg(values).min_value() == 1

    def test_a_null_row_is_skipped_by_an_overloaded_aggregate(self):
        assert FloatSet.extent([1.5, None, 4.0]) == FloatSet.extent([1.5, 4.0])

    @pytest.mark.parametrize(
        "call",
        [lambda value: value.eq(None), lambda value: value.shift_time(None)],
        ids=["value", "interval"],
    )
    def test_a_null_argument_answers_the_error_of_meos(self, call):
        with pytest.raises(MeosInvalidArgException, match="Null pointer not allowed"):
            call(TFloatInst("1@2000-01-01"))

    def test_a_null_argument_meos_reads(self):
        value = TFloatInst("1@2000-01-01")
        assert value.merge(None).eq(value)
