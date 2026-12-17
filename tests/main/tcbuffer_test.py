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
from datetime import datetime, timezone

import pytest
from shapely import Point

from pymeos import (
    CBuffer,
    CBufferSet,
    TBool,
    TCBuffer,
    TCBufferInst,
    TCBufferSeq,
    TCBufferSeqSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)
from tests.conftest import TestPyMEOS


class TestTCbuffer(TestPyMEOS):
    pass


class TestTCbufferConstructors(TestTCbuffer):
    tci = TCBufferInst("Cbuffer(Point(1 1), 0.5)@2019-09-01")
    tcds = TCBufferSeq("{Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02}")
    tcs = TCBufferSeq("[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02]")
    tcss = TCBufferSeqSet(
        "{[Cbuffer(Point(1 1), 0.5)@2019-09-01,"
        " Cbuffer(Point(2 2), 0.3)@2019-09-02],"
        "[Cbuffer(Point(1 1), 0.5)@2019-09-03,"
        " Cbuffer(Point(1 1), 0.5)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected_type",
        [
            (tci, TCBufferInst),
            (tcds, TCBufferSeq),
            (tcs, TCBufferSeq),
            (tcss, TCBufferSeqSet),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_string_constructor(self, temporal, expected_type):
        assert isinstance(temporal, expected_type)

    @pytest.mark.parametrize(
        "temporal",
        [tci, tcds, tcs, tcss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_as_hexwkb_constructor(self, temporal):
        assert temporal == temporal.__class__.from_hexwkb(temporal.as_hexwkb())

    @pytest.mark.parametrize(
        "temporal",
        [tci, tcds, tcs, tcss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_copy_constructor(self, temporal):
        other = copy(temporal)
        assert temporal == other
        assert temporal is not other


class TestTCbufferOutputs(TestTCbuffer):
    tci = TCBufferInst("Cbuffer(Point(1 1), 0.5)@2019-09-01")
    tcs = TCBufferSeq("[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02]")

    def test_repr(self):
        assert isinstance(repr(self.tci), str)

    def test_as_wkt(self):
        assert isinstance(self.tcs.as_text(), str)


class TestTCbufferAccessors(TestTCbuffer):
    tcs = TCBufferSeq("[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02]")

    def test_interpolation(self):
        assert self.tcs.interp() == "Linear"

    def test_srid(self):
        assert isinstance(self.tcs.srid(), int)

    def test_to_tfloat(self):
        assert self.tcs.to_tfloat() is not None

    def test_to_tgeompoint(self):
        assert self.tcs.to_tgeompoint() is not None


class TestTCbufferEverAlways(TestTCbuffer):
    tcs = TCBufferSeq("[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02]")

    def test_ever_equal(self):
        assert isinstance(self.tcs.e_equal(CBuffer("Cbuffer(Point(1 1), 0.5)")), bool)

    def test_always_equal(self):
        assert isinstance(self.tcs.a_equal(CBuffer("Cbuffer(Point(1 1), 0.5)")), bool)


class TestTCbufferDistance(TestTCbuffer):
    tcs = TCBufferSeq("[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02]")

    def test_nearest_approach_distance(self):
        assert isinstance(
            self.tcs.nad(CBuffer("Cbuffer(Point(0 0), 0.0)")),
            float,
        )


class TestTCbufferSpatialRelationships(TestTCbuffer):
    tcs = TCBufferSeq("[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02]")
    other = CBuffer("Cbuffer(Point(1 1), 0.5)")

    def test_ever_relationships(self):
        assert isinstance(self.tcs.ever_intersects(self.other), bool)
        assert isinstance(self.tcs.e_disjoint(self.other), bool)
        assert isinstance(self.tcs.ever_intersects(Point(1, 1)), bool)
        assert isinstance(self.tcs.e_dwithin(self.other, 1.0), bool)

    def test_always_relationships(self):
        assert isinstance(self.tcs.always_intersects(self.other), bool)
        assert isinstance(self.tcs.a_disjoint(self.other), bool)

    # As #TestTRgeometrySpatialRelationships.test_ever_relationships, values
    # decided by a buffer around the whole motion and a motion far from it.
    def test_containment_and_temporal_arms(self):
        around = CBuffer("Cbuffer(Point(1.5 1.5), 10)")
        far = TCBufferSeq("[Cbuffer(Point(100 100), 0.5)@2019-09-01, Cbuffer(Point(101 101), 0.5)@2019-09-02]")
        assert around.e_contains(self.tcs) is True
        assert around.a_contains(self.tcs) is True
        assert around.e_covers(self.tcs) is True
        assert around.a_covers(self.tcs) is True
        assert self.tcs.e_contains(far) is False
        assert self.tcs.a_contains(far) is False
        assert self.tcs.a_covers(far) is False
        assert self.tcs.e_disjoint(far) is True

    # The arms of #test_containment_and_temporal_arms whose container is a geometry:
    # econtains_geo_tcbuffer, acontains_geo_tcbuffer, ecovers_geo_tcbuffer, acovers_geo_tcbuffer.
    def test_containment_by_geometry(self):
        assert TCBuffer.e_contains(Point(100, 100), self.tcs) is False
        assert TCBuffer.a_contains(Point(100, 100), self.tcs) is False
        assert TCBuffer.e_covers(Point(100, 100), self.tcs) is False
        assert TCBuffer.a_covers(Point(100, 100), self.tcs) is False

    def test_temporal_relationships(self):
        r = self.tcs.t_intersects(self.other)
        assert r is None or isinstance(r, TBool)
        r = self.tcs.t_dwithin(self.other, 1.0)
        assert r is None or isinstance(r, TBool)
        r = self.tcs.t_disjoint(Point(1, 1))
        assert r is None or isinstance(r, TBool)


class TestCbuffer(TestPyMEOS):
    c = CBuffer("Cbuffer(Point(1 1), 0.5)")

    def test_string_constructor(self):
        assert isinstance(self.c, CBuffer)

    def test_str(self):
        assert str(self.c) == "Cbuffer(POINT(1 1),0.5)"

    def test_from_as_hexwkb(self):
        assert self.c == CBuffer.from_hexwkb(self.c.as_hexwkb())

    def test_copy(self):
        other = copy(self.c)
        assert self.c == other
        assert self.c is not other


class TestCbufferSet(TestPyMEOS):
    cs = CBufferSet('{"Cbuffer(Point(1 1),0.5)", "Cbuffer(Point(2 2),0.3)"}')
    cs_srid = CBufferSet('SRID=4326;{"Cbuffer(Point(1 1),0.5)"}')

    def test_str(self):
        assert str(self.cs) == '{"Cbuffer(POINT(1 1),0.5)", "Cbuffer(POINT(2 2),0.3)"}'

    def test_as_text(self):
        assert self.cs.as_text() == '{"Cbuffer(POINT(1 1),0.5)", "Cbuffer(POINT(2 2),0.3)"}'

    def test_as_ewkt(self):
        assert self.cs_srid.as_ewkt() == 'SRID=4326;{"Cbuffer(POINT(1 1),0.5)"}'
        assert self.cs_srid.as_text() == '{"Cbuffer(POINT(1 1),0.5)"}'


class TestTCbufferValueFunctions(TestTCbuffer):
    value = CBuffer("Cbuffer(Point(1 1), 0.5)")
    other = CBuffer("Cbuffer(Point(2 2), 0.3)")
    ti = TCBufferInst("Cbuffer(Point(1 1), 0.5)@2019-09-01")
    ts = TCBufferSeq("[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02]")
    tss = TCBufferSeqSet(
        "{[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(2 2), 0.3)@2019-09-02], [Cbuffer(Point(1 1), 0.5)@2019-09-03, Cbuffer(Point(1 1), 0.5)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "base, expected",
        [
            (datetime(2019, 9, 1, tzinfo=timezone.utc), TCBufferInst("Cbuffer(Point(1 1), 0.5)@2019-09-01")),
            (
                TsTzSet("{2019-09-01, 2019-09-02}"),
                TCBufferSeq("{Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(1 1), 0.5)@2019-09-02}"),
            ),
            (
                TsTzSpan("[2019-09-01, 2019-09-02]"),
                TCBufferSeq("[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(1 1), 0.5)@2019-09-02]"),
            ),
            (
                TsTzSpanSet("{[2019-09-01, 2019-09-02], [2019-09-03, 2019-09-05]}"),
                TCBufferSeqSet(
                    "{[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(1 1), 0.5)@2019-09-02], [Cbuffer(Point(1 1), 0.5)@2019-09-03, Cbuffer(Point(1 1), 0.5)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_base_time_constructor(self, base, expected):
        make = {
            datetime: lambda v, t: TCBufferInst.make(v, t),
            TsTzSet: lambda v, t: TCBufferSeq.from_base_tstzset(v, t),
            TsTzSpan: lambda v, t: TCBufferSeq.from_base_tstzspan(v, t, "Linear"),
            TsTzSpanSet: lambda v, t: TCBufferSeqSet.from_base_tstzspanset(v, t, "Linear"),
        }[type(base)]
        assert make(self.value, base) == expected

    def test_from_base_temporal_constructor(self):
        assert TCBuffer.from_base_temp(self.value, self.tss) == TCBufferSeqSet(
            "{[Cbuffer(Point(1 1), 0.5)@2019-09-01, Cbuffer(Point(1 1), 0.5)@2019-09-02], [Cbuffer(Point(1 1), 0.5)@2019-09-03, Cbuffer(Point(1 1), 0.5)@2019-09-05]}"
        )

    @pytest.mark.parametrize("temporal", [ti, ts, tss], ids=["Instant", "Sequence", "SequenceSet"])
    def test_from_as_mfjson_constructor(self, temporal):
        assert temporal.__class__.from_mfjson(temporal.as_mfjson()) == temporal

    def test_start_value(self):
        assert self.tss.start_value() == self.value

    def test_end_value(self):
        assert self.tss.end_value() == self.value

    def test_valueset(self):
        assert self.tss.valueset() == CBufferSet(values=[self.value, self.other])

    def test_value_at_timestamp(self):
        assert self.ts.value_at_timestamptz(datetime(2019, 9, 2, tzinfo=timezone.utc)) == self.other
