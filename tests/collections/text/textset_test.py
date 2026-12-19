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

from copy import copy

import pytest
from pymeos_cffi import MeosInvalidArgTypeException

from pymeos import TextSet
from tests.conftest import TestPyMEOS


class TestTextSet(TestPyMEOS):
    tset = TextSet("{A, BB, ccc}")

    @staticmethod
    def assert_textset_equality(tset: TextSet, elements: list[str]):
        assert tset.num_elements() == len(elements)
        assert tset.elements() == elements


class TestTextSetConstructors(TestTextSet):
    def test_string_constructor(self):
        self.assert_textset_equality(self.tset, ["A", "BB", "ccc"])

    def test_list_constructor(self):
        ts_set = TextSet(elements=["A", "BB", "ccc"])
        self.assert_textset_equality(ts_set, ["A", "BB", "ccc"])

    def test_hexwkb_constructor(self):
        ts_set = TextSet.from_hexwkb(TextSet(elements=["A", "BB", "ccc"]).as_hexwkb())
        self.assert_textset_equality(ts_set, ["A", "BB", "ccc"])

    def test_from_as_constructor(self):
        assert self.tset == TextSet(str(self.tset))
        assert self.tset == TextSet.from_binary(self.tset.as_binary())
        assert self.tset == TextSet.from_hexwkb(self.tset.as_hexwkb())

    def test_copy_constructor(self):
        ts_set_copy = copy(self.tset)
        assert self.tset == ts_set_copy
        assert self.tset is not ts_set_copy


class TestTextSetOutputs(TestTextSet):
    def test_str(self):
        assert str(self.tset) == '{"A", "BB", "ccc"}'

    def test_repr(self):
        assert repr(self.tset) == 'TextSet({"A", "BB", "ccc"})'

    def test_as_hexwkb(self):
        assert self.tset == TextSet.from_hexwkb(self.tset.as_hexwkb())


class TestTimestampConversions(TestTextSet):
    # A set of text has no span: MEOS refuses set_to_span and set_to_spanset on it, which a
    # TextSet inherits from #Set.to_span as MEOS.NET's TextSet inherits Set.ToSpan
    def test_to_spanset(self):
        with pytest.raises(MeosInvalidArgTypeException):
            self.tset.to_spanset()

    def test_to_span(self):
        with pytest.raises(MeosInvalidArgTypeException):
            self.tset.to_span()


class TestTextSetAccessors(TestTextSet):
    def test_num_elements(self):
        assert self.tset.num_elements() == 3
        assert len(self.tset) == 3

    def test_start_element(self):
        assert self.tset.start_element() == "A"

    def test_end_element(self):
        assert self.tset.end_element() == "ccc"

    def test_element_n(self):
        assert self.tset.value_n(2) == "BB"

    def test_element_n_out_of_range(self):
        assert self.tset.value_n(4) is None

    def test_elements(self):
        assert self.tset.elements() == [
            "A",
            "BB",
            "ccc",
        ]

    def test_hash(self):
        assert hash(self.tset) == 3145376687


class TestTextSetSetFunctions(TestTextSet):
    string = "A"
    other = TextSet("{a, BB, ccc}")

    @pytest.mark.parametrize(
        "other, expected",
        [(string, TextSet("{A}")), (other, TextSet("{BB, ccc}"))],
        ids=["string", "TextSet"],
    )
    def test_intersection(self, other, expected):
        assert self.tset.intersection(other) == expected
        assert self.tset * other == expected

    @pytest.mark.parametrize(
        "other, expected",
        [(string, TextSet("{A, BB, ccc}")), (other, TextSet("{A, a, BB, ccc}"))],
        ids=["string", "TextSet"],
    )
    def test_union(self, other, expected):
        assert self.tset.union(other) == expected
        assert self.tset + other == expected

    @pytest.mark.parametrize(
        "other, expected",
        [(string, TextSet("{BB, ccc}")), (other, TextSet("{A}"))],
        ids=["string", "TextSet"],
    )
    def test_minus(self, other, expected):
        assert self.tset.minus(other) == expected
        assert self.tset - other == expected


class TestTextSetComparisons(TestTextSet):
    other = TextSet("{2020-01-02 00:00:00+0, 2020-03-31 00:00:00+0}")

    def test_eq(self):
        _ = self.tset == self.other

    def test_ne(self):
        _ = self.tset != self.other

    def test_lt(self):
        _ = self.tset < self.other

    def test_le(self):
        _ = self.tset <= self.other

    def test_gt(self):
        _ = self.tset > self.other

    def test_ge(self):
        _ = self.tset >= self.other


class TestTextSetMiscFunctions(TestTextSet):
    def test_hash(self):
        hash(self.tset)
