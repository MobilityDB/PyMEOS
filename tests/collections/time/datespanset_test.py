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

from datetime import date

import pytest

from pymeos import DateSet, DateSpan, DateSpanSet
from tests.conftest import TestPyMEOS


class TestDateSpanSet(TestPyMEOS):
    date_spanset = DateSpanSet("{[2019-09-08, 2019-09-10], [2019-09-12, 2019-09-14]}")


class TestDateSpanSetTransformations(TestDateSpanSet):
    # The shifts of a date span set and of a date span by a number of days, as
    # #TestDateSetFunctionsFunctions.test_shift_zero shifts a date set
    date_span = DateSpan("[2019-09-08, 2019-09-14]")

    @pytest.mark.parametrize("delta", [0], ids=["int"])
    def test_shift_zero(self, delta):
        assert self.date_spanset.shift(delta) == self.date_spanset
        assert self.date_span.shift(delta) == self.date_span


class TestDateSpanSetConversions(TestDateSpanSet):
    # The span of a date span set, as #TestCollectionConversions.test_to_span of
    # dateset_test.py checks the span of a date set
    def test_to_span(self):
        assert self.date_spanset.to_span() == DateSpan("[2019-09-08, 2019-09-14]")


class TestDateSpanSetAccessors(TestDateSpanSet):
    # The dates of a date span set are the bounds of its spans, answered as the
    # date set MEOS's spanset_dates answers
    def test_num_dates(self):
        assert self.date_spanset.num_dates() == 4

    def test_dates(self):
        assert self.date_spanset.dates() == DateSet(
            values=[
                date(2019, 9, 8),
                date(2019, 9, 11),
                date(2019, 9, 12),
                date(2019, 9, 15),
            ]
        )

    # The n-th date, counted from 1 as MEOS counts, answers what #test_dates
    # holds, as #TestDateSetAccessors.test_element_n checks a date set
    def test_date_n(self):
        assert [self.date_spanset.date_n(i) for i in range(1, 5)] == self.date_spanset.dates().values()
