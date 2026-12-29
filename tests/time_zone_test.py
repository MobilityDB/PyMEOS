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

"""The zone in which the bins and tiles of time start, the last argument of their members."""

from datetime import timedelta

from pymeos import TFloatSeq, TsTzSpan
from tests.conftest import TestPyMEOS

SEQ = TFloatSeq("[1@2025-03-15, 27@2025-04-10]")


class TestTimeZone(TestPyMEOS):
    """The months of Brussels start at 23:00 UTC in winter and at 22:00 UTC in summer."""

    def test_months_in_a_zone(self):
        bins = TsTzSpan("[2025-03-15, 2025-04-10]").bins("1 month", zone="Europe/Brussels")
        assert [str(b) for b in bins] == [
            str(TsTzSpan("[2025-02-28 23:00:00+00, 2025-03-31 22:00:00+00)")),
            str(TsTzSpan("[2025-03-31 22:00:00+00, 2025-04-30 22:00:00+00)")),
        ]

    def test_split_by_months_in_a_zone(self):
        rows = SEQ.time_split("1 month", zone="Europe/Brussels")
        assert [r.time.isoformat() for r in rows] == ["2025-02-28T23:00:00+00:00", "2025-03-31T22:00:00+00:00"]

    # The zone is UTC when not given, as in SQL
    def test_default_zone(self):
        day = timedelta(days=1)
        for call in (
            lambda **zone: SEQ.time_split(day, **zone),
            lambda **zone: SEQ.to_tbox().time_tiles(day, **zone),
            lambda **zone: [SEQ.tprecision(day, **zone)],
            lambda **zone: [SEQ.tsample(day, "2025-03-15", "linear", **zone)],
        ):
            assert [str(answer) for answer in call()] == [str(answer) for answer in call(zone="UTC")]
