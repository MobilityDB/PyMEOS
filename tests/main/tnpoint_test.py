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

from pymeos import (
    NPoint,
    NPointSet,
    NSegment,
    TFloat,
    TNPoint,
    TNPointInst,
    TNPointSeq,
    TNPointSeqSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)
from tests.conftest import TestPyMEOS


class TestTNpoint(TestPyMEOS):
    pass


class TestTNpointConstructors(TestTNpoint):
    tpi = TNPointInst("NPoint(1, 0.5)@2019-09-01")
    tpds = TNPointSeq("{NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02}")
    tps = TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02]")
    tpss = TNPointSeqSet(
        "{[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02],"
        "[NPoint(1, 0.5)@2019-09-03, NPoint(1, 0.5)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "source, type, interpolation",
        [
            (tpi, TNPointInst, "None"),
            (tpds, TNPointSeq, "Discrete"),
            (tps, TNPointSeq, "Linear"),
            (tpss, TNPointSeqSet, "Linear"),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_string_constructor(self, source, type, interpolation):
        assert isinstance(source, type)
        assert source.interp() == interpolation

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tpds, tps, tpss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_as_constructor(self, temporal):
        assert temporal == temporal.from_binary(temporal.as_binary())
        assert temporal == temporal.from_hexwkb(temporal.as_hexwkb())

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tpds, tps, tpss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_copy_constructor(self, temporal):
        other = copy(temporal)
        assert temporal == other
        assert temporal is not other

    def test_instant_value_timestamp_constructor(self):
        tpi = TNPointInst.make(NPoint(rid=1, pos=0.5), "2019-09-01")
        assert isinstance(tpi, TNPointInst)
        assert tpi.route() == 1


class TestTNpointOutputs(TestTNpoint):
    tpi = TNPointInst("NPoint(1, 0.5)@2019-09-01")
    tps = TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02]")

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tps],
        ids=["Instant", "Sequence"],
    )
    def test_str_round_trip(self, temporal):
        assert isinstance(str(temporal), str)
        assert temporal == temporal.__class__(str(temporal))

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tps],
        ids=["Instant", "Sequence"],
    )
    def test_as_wkt(self, temporal):
        assert isinstance(temporal.as_text(), str)

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, "TNPointInst(NPoint(1,0.5)@2019-09-01 00:00:00+00)"),
            (tps, "TNPointSeq([NPoint(1,0.5)@2019-09-01 00:00:00+00, NPoint(1,0.7)@2019-09-02 00:00:00+00])"),
        ],
        ids=["Instant", "Sequence"],
    )
    def test_repr(self, temporal, expected):
        assert repr(temporal) == expected


class TestTNpointAccessors(TestTNpoint):
    tpi = TNPointInst("NPoint(1, 0.5)@2019-09-01")
    tps = TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02]")

    def test_route(self):
        assert self.tpi.route() == 1
        assert self.tps.route() == 1

    def test_srid(self):
        assert isinstance(self.tps.srid(), int)

    def test_length(self):
        assert isinstance(self.tps.length(), float)

    def test_cumulative_length(self):
        assert isinstance(self.tps.cumulative_length(), TFloat)

    def test_speed(self):
        assert isinstance(self.tps.speed(), TFloat)

    def test_bounding_box(self):
        from pymeos import STBox

        assert isinstance(self.tps.to_stbox(), STBox)

    def test_to_tgeompoint(self):
        from pymeos import TGeomPoint

        assert isinstance(self.tps.to_tgeompoint(), TGeomPoint)


class TestTNpointComparisons(TestTNpoint):
    tps = TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02]")
    other = TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02]")

    def test_eq(self):
        assert self.tps == self.other

    def test_ever_equal(self):
        assert self.tps.e_equal(NPoint(rid=1, pos=0.5))

    def test_always_equal(self):
        assert isinstance(self.tps.a_equal(NPoint(rid=1, pos=0.5)), bool)

    def test_temporal_equal(self):
        from pymeos import TBool

        assert isinstance(self.tps.t_equal(NPoint(rid=1, pos=0.5)), TBool)

    def test_distance(self):
        assert isinstance(self.tps.t_distance(self.other), TFloat)

    def test_nearest_approach_distance(self):
        assert isinstance(self.tps.nad(self.other), float)

    def test_nearest_approach_instant(self):
        assert isinstance(self.tps.nai(self.other), TNPointInst)


class TestTNpointRestrictions(TestTNpoint):
    tps = TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02]")

    def test_at_timestamp(self):
        result = self.tps.at_timestamptz(datetime(2019, 9, 1, tzinfo=timezone.utc))
        assert isinstance(result, TNPoint)

    def test_minus_timestamp(self):
        result = self.tps.minus_timestamptz(datetime(2019, 9, 1, tzinfo=timezone.utc))
        assert isinstance(result, TNPoint)


class TestNpoint(TestTNpoint):
    np = NPoint("NPoint(1, 0.5)")

    def test_string_constructor(self):
        assert isinstance(self.np, NPoint)

    def test_str(self):
        assert str(self.np) == "NPoint(1,0.5)"

    def test_route_position(self):
        assert self.np.route() == 1
        assert self.np.position() == 0.5

    def test_make_constructor(self):
        assert NPoint(rid=1, pos=0.5) == self.np

    def test_from_as_wkb(self):
        assert self.np == NPoint.from_binary(self.np.as_binary())
        assert self.np == NPoint.from_hexwkb(self.np.as_hexwkb())

    def test_str_round_trip(self):
        assert self.np == NPoint(str(self.np))

    def test_hash(self):
        assert isinstance(hash(self.np), int)

    def test_from_geometry(self):
        """Mirrors #test_from_geometry_constructor of the STBox tests; the position is
        computed by projecting the point on its route, so it is compared as a computed
        length is in the tgeogpoint tests, rounded."""
        np = NPoint.from_geometry(self.np.to_geometry())
        assert np.route() == self.np.route()
        assert round(np.position(), 6) == self.np.position()

    def test_from_geompoint_tolerance(self):
        """Mirrors #test_from_geometry, with the tolerance form."""
        for np in (
            NPoint.from_geompoint_tolerance(self.np.to_geometry(), 1.0),
            NPoint(gs=self.np.to_geometry(), tolerance=1.0),
        ):
            assert np.route() == self.np.route()
            assert round(np.position(), 6) == self.np.position()

    def test_to_stbox(self):
        from pymeos import STBox

        assert isinstance(self.np.to_stbox(), STBox)


class TestNpointSet(TestTNpoint):
    nps = NPointSet('{"NPoint(1, 0.5)", "NPoint(2, 0.3)"}')

    def test_string_constructor(self):
        assert isinstance(self.nps, NPointSet)

    def test_elements_constructor(self):
        other = NPointSet(values=[NPoint(rid=1, pos=0.5), NPoint(rid=2, pos=0.3)])
        assert other == self.nps

    def test_start_end_element(self):
        assert isinstance(self.nps.start_value(), NPoint)
        assert isinstance(self.nps.end_value(), NPoint)

    def test_element_n(self):
        assert isinstance(self.nps.value_n(1), NPoint)

    def test_elements(self):
        elems = self.nps.values()
        assert all(isinstance(e, NPoint) for e in elems)

    def test_str_round_trip(self):
        assert self.nps == NPointSet(str(self.nps))

    def test_str(self):
        assert str(self.nps) == '{"NPoint(1,0.5)", "NPoint(2,0.3)"}'

    def test_as_text(self):
        assert self.nps.as_text() == '{"NPoint(1,0.5)", "NPoint(2,0.3)"}'

    def test_as_ewkt(self):
        assert self.nps.as_ewkt() == 'SRID=5676;{"NPoint(1,0.5)", "NPoint(2,0.3)"}'


class TestTNpointPositions(TestTNpoint):
    tps = TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02]")

    def test_positions(self):
        pos = self.tps.positions()
        assert all(isinstance(p, NSegment) for p in pos)


class TestNsegment(TestPyMEOS):
    ns = NSegment("NSegment(1, 0.2, 0.6)")

    def test_constructors(self):
        assert isinstance(self.ns, NSegment)
        assert isinstance(NSegment(rid=1, pos1=0.2, pos2=0.6), NSegment)

    def test_accessors(self):
        assert isinstance(self.ns.route(), int)
        assert isinstance(self.ns.start_position(), float)
        assert isinstance(self.ns.end_position(), float)
        assert isinstance(self.ns.srid(), int)

    def test_copy_eq(self):
        other = copy(self.ns)
        assert self.ns == other

    def test_round(self):
        assert isinstance(self.ns.round(2), NSegment)

    def test_hash(self):
        """Mirrors #test_comparisons of the Quadbin tests: equal segments hash alike."""
        assert hash(self.ns) == self.ns.hash()
        assert hash(self.ns) == hash(NSegment(rid=1, pos1=0.2, pos2=0.6))
        assert hash(self.ns) != hash(NSegment(rid=1, pos1=0.2, pos2=0.7))
        assert self.ns.hash_extended(1) == NSegment(str(self.ns)).hash_extended(1)


class TestTNpointValueFunctions(TestTNpoint):
    value = NPoint("NPoint(1, 0.5)")
    other = NPoint("NPoint(1, 0.7)")
    ti = TNPointInst("NPoint(1, 0.5)@2019-09-01")
    ts = TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02]")
    tss = TNPointSeqSet(
        "{[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.7)@2019-09-02], [NPoint(1, 0.5)@2019-09-03, NPoint(1, 0.5)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "base, expected",
        [
            (datetime(2019, 9, 1, tzinfo=timezone.utc), TNPointInst("NPoint(1, 0.5)@2019-09-01")),
            (TsTzSet("{2019-09-01, 2019-09-02}"), TNPointSeq("{NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.5)@2019-09-02}")),
            (
                TsTzSpan("[2019-09-01, 2019-09-02]"),
                TNPointSeq("[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.5)@2019-09-02]"),
            ),
            (
                TsTzSpanSet("{[2019-09-01, 2019-09-02], [2019-09-03, 2019-09-05]}"),
                TNPointSeqSet(
                    "{[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.5)@2019-09-02], [NPoint(1, 0.5)@2019-09-03, NPoint(1, 0.5)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_base_time_constructor(self, base, expected):
        make = {
            datetime: lambda v, t: TNPointInst.make(v, t),
            TsTzSet: lambda v, t: TNPointSeq.from_base_tstzset(v, t),
            TsTzSpan: lambda v, t: TNPointSeq.from_base_tstzspan(v, t, "Linear"),
            TsTzSpanSet: lambda v, t: TNPointSeqSet.from_base_tstzspanset(v, t, "Linear"),
        }[type(base)]
        assert make(self.value, base) == expected

    def test_from_base_temporal_constructor(self):
        assert TNPoint.from_base_temp(self.value, self.tss) == TNPointSeqSet(
            "{[NPoint(1, 0.5)@2019-09-01, NPoint(1, 0.5)@2019-09-02], [NPoint(1, 0.5)@2019-09-03, NPoint(1, 0.5)@2019-09-05]}"
        )

    @pytest.mark.parametrize("temporal", [ti, ts, tss], ids=["Instant", "Sequence", "SequenceSet"])
    def test_from_as_mfjson_constructor(self, temporal):
        assert temporal.__class__.from_mfjson(temporal.as_mfjson()) == temporal

    def test_start_value(self):
        assert self.tss.start_value() == self.value

    def test_end_value(self):
        assert self.tss.end_value() == self.value

    def test_valueset(self):
        assert self.tss.valueset() == NPointSet(values=[self.value, self.other])

    def test_value_at_timestamp(self):
        assert self.ts.value_at_timestamptz(datetime(2019, 9, 2, tzinfo=timezone.utc)) == self.other
