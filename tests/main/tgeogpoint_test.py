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
from datetime import datetime, timedelta, timezone
from operator import not_

import numpy as np
import pytest
import shapely.geometry
from pymeos_cffi import MeosException, MeosInvalidArgTypeException, MeosInvalidArgValueException
from shapely import LineString, Point

from pymeos import (
    STBox,
    TBoolInst,
    TBoolSeq,
    TBoolSeqSet,
    TFloatInst,
    TFloatSeq,
    TFloatSeqSet,
    TGeogPoint,
    TGeogPointInst,
    TGeogPointSeq,
    TGeogPointSeqSet,
    TGeomPointInst,
    TGeomPointSeq,
    TGeomPointSeqSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)
from pymeos.io import to_dataframe
from tests.conftest import TestPyMEOS


class TestTGeogPoint(TestPyMEOS):
    pass


def _restrict(temporal, kind, restrictor):
    """The at_/minus_ member typed by the restrictor, as the hand at/minus dispatched."""
    if isinstance(restrictor, datetime):
        suffix = "timestamptz"
    elif isinstance(restrictor, TsTzSet):
        suffix = "tstzset"
    elif isinstance(restrictor, TsTzSpan):
        suffix = "tstzspan"
    elif isinstance(restrictor, TsTzSpanSet):
        suffix = "tstzspanset"
    else:
        suffix = "value"
    return getattr(temporal, f"{kind}_{suffix}")(restrictor)


class TestTGeogPointConstructors(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )
    tpi3d = TGeogPointInst("Point(1 1 1)@2019-09-01")
    tpds3d = TGeogPointSeq("{Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02}")
    tps3d = TGeogPointSeq("[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02]")
    tpss3d = TGeogPointSeqSet(
        "{[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02],[Point(1 1 1)@2019-09-03, Point(1 1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "source, type, interpolation",
        [
            (
                TGeogPointInst("Point(1.5 1.5)@2019-09-01"),
                TGeogPointInst,
                "None",
            ),
            (
                TGeogPointSeq("{Point(1.5 1.5)@2019-09-01, Point(2.5 2.5)@2019-09-02}"),
                TGeogPointSeq,
                "Discrete",
            ),
            (
                TGeogPointSeq("[Point(1.5 1.5)@2019-09-01, Point(2.5 2.5)@2019-09-02]"),
                TGeogPointSeq,
                "Linear",
            ),
            (
                TGeogPointSeqSet(
                    "{[Point(1.5 1.5)@2019-09-01, Point(2.5 2.5)@2019-09-02],"
                    "[Point(1.5 1.5)@2019-09-03, Point(1.5 1.5)@2019-09-05]}"
                ),
                TGeogPointSeqSet,
                "Linear",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_base_constructor(self, source, type, interpolation):
        tp = TGeogPoint.from_base_temp(shapely.set_srid(shapely.Point(1, 1), 4326), source, geodetic=True)
        assert isinstance(tp, type)
        assert tp.interp() == interpolation

    @pytest.mark.parametrize(
        "source, type, interpolation",
        [
            (lambda p: TGeogPoint.make(p, datetime(2000, 1, 1), geodetic=True), TGeogPointInst, "None"),
            (
                lambda p: TGeogPoint.from_base_tstzset(p, TsTzSet("{2019-09-01, 2019-09-02}"), True),
                TGeogPointSeq,
                "Discrete",
            ),
            (
                lambda p: TGeogPoint.from_base_tstzspan(p, TsTzSpan("[2019-09-01, 2019-09-02]"), "Linear", True),
                TGeogPointSeq,
                "Linear",
            ),
            (
                lambda p: TGeogPoint.from_base_tstzspanset(
                    p, TsTzSpanSet("{[2019-09-01, 2019-09-02],[2019-09-03, 2019-09-05]}"), "Linear", True
                ),
                TGeogPointSeqSet,
                "Linear",
            ),
        ],
        ids=["Instant", "Sequence", "Discrete Sequence", "SequenceSet"],
    )
    def test_from_base_time_constructor(self, source, type, interpolation):
        tp = source(shapely.set_srid(shapely.Point(1, 1), 4326))
        assert isinstance(tp, type)
        assert tp.interp() == interpolation

    @pytest.mark.parametrize(
        "source, type, interpolation, expected",
        [
            (
                "Point(1 1)@2019-09-01",
                TGeogPointInst,
                "None",
                "POINT(1 1)@2019-09-01 00:00:00+00",
            ),
            (
                "{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}",
                TGeogPointSeq,
                "Discrete",
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00}",
            ),
            (
                "[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]",
                TGeogPointSeq,
                "Linear",
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]",
            ),
            (
                "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}",
                TGeogPointSeqSet,
                "Linear",
                "{[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00], "
                "[POINT(1 1)@2019-09-03 00:00:00+00, POINT(1 1)@2019-09-05 00:00:00+00]}",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_string_constructor(self, source, type, interpolation, expected):
        tp = type(source)
        assert isinstance(tp, type)
        assert tp.interp() == interpolation
        assert str(tp) == expected

    @pytest.mark.parametrize(
        "source, type, expected",
        [
            (
                "[Point(0 0)@2019-09-01, Point(0.25 0)@2019-09-02, Point(1 0)@2019-09-05]",
                TGeogPointSeq,
                "[POINT(0 0)@2019-09-01 00:00:00+00, POINT(1 0)@2019-09-05 00:00:00+00]",
            ),
            (
                "{[Point(0 0)@2019-09-01, Point(0.25 0)@2019-09-02, Point(1 0)@2019-09-05],"
                "[Point(1 1)@2019-09-07, Point(1 1)@2019-09-08, Point(1 1)@2019-09-09]}",
                TGeogPointSeqSet,
                "{[POINT(0 0)@2019-09-01 00:00:00+00, POINT(1 0)@2019-09-05 00:00:00+00], "
                "[POINT(1 1)@2019-09-07 00:00:00+00, POINT(1 1)@2019-09-09 00:00:00+00]}",
            ),
        ],
        ids=["Sequence", "SequenceSet"],
    )
    def test_string_constructor_normalization(self, source, type, expected):
        tp = type(source)
        assert isinstance(tp, type)
        assert str(tp) == expected

    @pytest.mark.parametrize(
        "value, timestamp",
        [
            (Point(1, 1), datetime(2019, 9, 1, tzinfo=timezone.utc)),
            ("POINT(1 1)", datetime(2019, 9, 1, tzinfo=timezone.utc)),
            (Point(1, 1), "2019-09-01"),
            ("POINT(1 1)", "2019-09-01"),
        ],
        ids=["point-datetime", "string-datetime", "point-string", "string-string"],
    )
    def test_value_timestamp_instant_constructor(self, value, timestamp):
        # The class makes a geography, the instant its text reads, as PyMEOS 1.3.0's
        # TGeogPointInst(point=..., timestamp=...) made it; tgeompoint_test.py's
        # #test_value_timestamp_instant_constructor checks the geometry of TGeomPointInst
        tpi = TGeogPointInst.make(value, timestamp)
        assert str(tpi) == "POINT(1 1)@2019-09-01 00:00:00+00"
        assert isinstance(tpi, TGeogPointInst)
        assert tpi.srid() == 4326
        assert tpi == TGeogPointInst("POINT(1 1)@2019-09-01")

    def test_instant_constructor_geodetic_flag(self):
        # A flag the caller states overrides the class's, as in
        # #test_value_timestamp_instant_constructor the class's answer holds
        tpi = TGeogPointInst.make(Point(1, 1), "2019-09-01", False)
        assert isinstance(tpi, TGeomPointInst)
        assert tpi.srid() == 0

    def test_base_time_constructor_geodetic_class(self):
        # A constructor from a base value and a time answers the class's kind, as
        # #test_value_timestamp_instant_constructor checks for make
        tps = TGeogPointSeq.from_base_tstzset(Point(1, 1), TsTzSet("{2019-09-01, 2019-09-02}"))
        assert isinstance(tps, TGeogPointSeq)
        assert tps.srid() == 4326

    @pytest.mark.parametrize(
        "list, interpolation, normalize, expected",
        [
            (
                ["Point(1 1)@2019-09-01", "Point(2 2)@2019-09-03"],
                "Discrete",
                False,
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00}",
            ),
            (
                ["Point(1 1)@2019-09-01", "Point(2 2)@2019-09-03"],
                "Linear",
                False,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00]",
            ),
            (
                [
                    TGeogPointInst("Point(1 1)@2019-09-01"),
                    TGeogPointInst("Point(2 2)@2019-09-03"),
                ],
                "Discrete",
                False,
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00}",
            ),
            (
                [
                    TGeogPointInst("Point(1 1)@2019-09-01"),
                    TGeogPointInst("Point(2 2)@2019-09-03"),
                ],
                "Linear",
                False,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00]",
            ),
            (
                ["Point(1 1)@2019-09-01", TGeogPointInst("Point(2 2)@2019-09-03")],
                "Discrete",
                False,
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00}",
            ),
            (
                ["Point(1 1)@2019-09-01", TGeogPointInst("Point(2 2)@2019-09-03")],
                "Linear",
                False,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00]",
            ),
            (
                [
                    "Point(0 0)@2019-09-01",
                    "Point(0.5 0)@2019-09-02",
                    "Point(1 0)@2019-09-03",
                ],
                "Linear",
                True,
                "[POINT(0 0)@2019-09-01 00:00:00+00, POINT(1 0)@2019-09-03 00:00:00+00]",
            ),
            (
                [
                    TGeogPointInst("Point(0 0)@2019-09-01"),
                    TGeogPointInst("Point(0.5 0)@2019-09-02"),
                    TGeogPointInst("Point(1 0)@2019-09-03"),
                ],
                "Linear",
                True,
                "[POINT(0 0)@2019-09-01 00:00:00+00, POINT(1 0)@2019-09-03 00:00:00+00]",
            ),
            (
                [
                    "Point(0 0)@2019-09-01",
                    "Point(0.5 0)@2019-09-02",
                    TGeogPointInst("Point(1 0)@2019-09-03"),
                ],
                "Linear",
                True,
                "[POINT(0 0)@2019-09-01 00:00:00+00, POINT(1 0)@2019-09-03 00:00:00+00]",
            ),
        ],
        ids=[
            "String Discrete",
            "String Linear",
            "TGeogPointInst Discrete",
            "TGeogPointInst Linear",
            "Mixed Discrete",
            "Mixed Linear",
            "String Linear Normalized",
            "TGeogPointInst Linear Normalized",
            "Mixed Linear Normalized",
        ],
    )
    def test_instant_list_sequence_constructor(self, list, interpolation, normalize, expected):
        instants = [TGeogPointInst(x) if isinstance(x, str) else x for x in list]
        tps = TGeogPointSeq.make(instants, True, True, interpolation, normalize)
        assert str(tps) == expected
        assert tps.interp() == interpolation

    @pytest.mark.parametrize(
        "params, result",
        [
            (
                (
                    [
                        TGeogPointInst("POINT(1 1)@2000-01-01"),
                        TGeogPointInst("POINT(5 5)@2000-01-02"),
                        TGeogPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Step",
                    None,
                ),
                TGeogPointSeqSet("Interp=Step;{[POINT(1 1)@2000-01-01, POINT(5 5)@2000-01-02, POINT(6 6)@2000-01-05]}"),
            ),
            (
                (
                    [
                        TGeogPointInst("POINT(1 1)@2000-01-01"),
                        TGeogPointInst("POINT(5 5)@2000-01-02"),
                        TGeogPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Step",
                    None,
                    200000.0,
                ),
                TGeogPointSeqSet(
                    "Interp=Step;{[POINT(1 1)@2000-01-01], [POINT(5 5)@2000-01-02, POINT(6 6)@2000-01-05]}"
                ),
            ),
            (
                (
                    [
                        TGeogPointInst("POINT(1 1)@2000-01-01"),
                        TGeogPointInst("POINT(5 5)@2000-01-02"),
                        TGeogPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Step",
                    timedelta(days=2),
                ),
                TGeogPointSeqSet(
                    "Interp=Step;{[POINT(1 1)@2000-01-01, POINT(5 5)@2000-01-02], [POINT(6 6)@2000-01-05]}"
                ),
            ),
            (
                (
                    [
                        TGeogPointInst("POINT(1 1)@2000-01-01"),
                        TGeogPointInst("POINT(5 5)@2000-01-02"),
                        TGeogPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Step",
                    timedelta(days=2),
                    200000.0,
                ),
                TGeogPointSeqSet(
                    "Interp=Step;{[POINT(1 1)@2000-01-01], [POINT(5 5)@2000-01-02], [POINT(6 6)@2000-01-05]}"
                ),
            ),
            (
                (
                    [
                        TGeogPointInst("POINT(1 1)@2000-01-01"),
                        TGeogPointInst("POINT(5 5)@2000-01-02"),
                        TGeogPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Linear",
                    None,
                ),
                TGeogPointSeqSet("{[POINT(1 1)@2000-01-01, POINT(5 5)@2000-01-02, POINT(6 6)@2000-01-05]}"),
            ),
            (
                (
                    [
                        TGeogPointInst("POINT(1 1)@2000-01-01"),
                        TGeogPointInst("POINT(5 5)@2000-01-02"),
                        TGeogPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Linear",
                    None,
                    200000.0,
                ),
                TGeogPointSeqSet("{[POINT(1 1)@2000-01-01], [POINT(5 5)@2000-01-02, POINT(6 6)@2000-01-05]}"),
            ),
            (
                (
                    [
                        TGeogPointInst("POINT(1 1)@2000-01-01"),
                        TGeogPointInst("POINT(5 5)@2000-01-02"),
                        TGeogPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Linear",
                    timedelta(days=2),
                ),
                TGeogPointSeqSet("{[POINT(1 1)@2000-01-01, POINT(5 5)@2000-01-02], [POINT(6 6)@2000-01-05]}"),
            ),
            (
                (
                    [
                        TGeogPointInst("POINT(1 1)@2000-01-01"),
                        TGeogPointInst("POINT(5 5)@2000-01-02"),
                        TGeogPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Linear",
                    timedelta(days=2),
                    200000.0,
                ),
                TGeogPointSeqSet("{[POINT(1 1)@2000-01-01], [POINT(5 5)@2000-01-02], [POINT(6 6)@2000-01-05]}"),
            ),
        ],
        ids=[
            "No Gaps Stepwise",
            "Value Gaps Stepwise",
            "Time Gaps Stepwise",
            "Value and Time Gaps Stepwise",
            "No Gaps Linear",
            "Value Gaps Linear",
            "Time Gaps Linear",
            "Value and Time Gaps Linear",
        ],
    )
    def test_gaps_constructor(self, params, result):
        instants, interp, maxt, *maxdist = params
        assert TGeogPointSeqSet.make_gaps(instants, interp, maxt, maxdist[0] if maxdist else 0.0) == result

    @pytest.mark.parametrize(
        "params",
        [
            {"interp": "Discrete", "maxt": None, "maxdist": 0.0},
        ],
        ids=[
            "Discrete Interpolation",
        ],
    )
    def test_gaps_constructor_with_invalid_parameters_raises(self, params):
        instants = [
            TGeogPointInst("POINT(1 1)@2000-01-01"),
            TGeogPointInst("POINT(5 5)@2000-01-02"),
            TGeogPointInst("POINT(6 6)@2000-01-03"),
        ]
        with pytest.raises(MeosException):
            TGeogPointSeqSet.make_gaps(instants, **params)

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tpds, tps, tpss, tpi3d, tpds3d, tps3d, tpss3d],
        ids=[
            "Instant",
            "Discrete Sequence",
            "Sequence",
            "SequenceSet",
            "Instant 3D",
            "Discrete Sequence 3D",
            "Sequence 3D",
            "SequenceSet 3D",
        ],
    )
    def test_from_as_constructor(self, temporal):
        assert temporal == temporal.__class__(str(temporal))
        assert temporal == temporal.from_binary(temporal.as_binary())
        assert temporal == temporal.from_hexwkb(temporal.as_hexwkb())
        assert temporal == temporal.from_mfjson(temporal.as_mfjson())

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tpds, tps, tpss, tpi3d, tpds3d, tps3d, tpss3d],
        ids=[
            "Instant",
            "Discrete Sequence",
            "Sequence",
            "SequenceSet",
            "Instant 3D",
            "Discrete Sequence 3D",
            "Sequence 3D",
            "SequenceSet 3D",
        ],
    )
    def test_copy_constructor(self, temporal):
        other = copy(temporal)
        assert temporal == other
        assert temporal is not other

    # Called on the geography class, from_arrays builds a geodetic sequence, the
    # sibling of #test_from_arrays_constructor in tgeompoint_test.py.
    def test_from_arrays_constructor(self):
        tp = TGeogPointSeq.make_coords(
            [1, 2],
            [1, 2],
            None,
            [datetime(2019, 9, 1, tzinfo=timezone.utc), datetime(2019, 9, 2, tzinfo=timezone.utc)],
            4326,
            True,
            True,
            False,
            "Linear",
            True,
        )
        assert isinstance(tp, TGeogPointSeq)
        assert tp == TGeogPointSeq("[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00)")


class TestTGeogPointOutputs(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, "POINT(1 1)@2019-09-01 00:00:00+00"),
            (
                tpds,
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00}",
            ),
            (
                tps,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]",
            ),
            (
                tpss,
                "{[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00], "
                "[POINT(1 1)@2019-09-03 00:00:00+00, POINT(1 1)@2019-09-05 00:00:00+00]}",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_str(self, temporal, expected):
        assert str(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, "TGeogPointInst(POINT(1 1)@2019-09-01 00:00:00+00)"),
            (
                tpds,
                "TGeogPointSeq({POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00})",
            ),
            (
                tps,
                "TGeogPointSeq([POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00])",
            ),
            (
                tpss,
                "TGeogPointSeqSet({[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00], "
                "[POINT(1 1)@2019-09-03 00:00:00+00, POINT(1 1)@2019-09-05 00:00:00+00]})",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_repr(self, temporal, expected):
        assert repr(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, "POINT(1 1)@2019-09-01 00:00:00+00"),
            (
                tpds,
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00}",
            ),
            (
                tps,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]",
            ),
            (
                tpss,
                "{[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00], "
                "[POINT(1 1)@2019-09-03 00:00:00+00, POINT(1 1)@2019-09-05 00:00:00+00]}",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_as_wkt(self, temporal, expected):
        assert temporal.as_text() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, "01290061E6100000000000000000F03F000000000000F03F00A01E4E71340200"),
            (
                tpds,
                "01290066E61000000200000003000000000000F03F000000000000F03F00A01E4E71340200"
                "000000000000004000000000000000400000F66B85340200",
            ),
            (
                tps,
                "0129006EE61000000200000003000000000000F03F000000000000F03F00A01E4E71340200"
                "000000000000004000000000000000400000F66B85340200",
            ),
            (
                tpss,
                "0129006FE6100000020000000200000003000000000000F03F000000000000F03F00A01E4E71340200"
                "000000000000004000000000000000400000F66B853402000200000003000000000000F03F000000000"
                "000F03F0060CD8999340200000000000000F03F000000000000F03F00207CC5C1340200",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_as_hexwkb(self, temporal, expected):
        assert temporal == TGeogPoint.from_hexwkb(temporal.as_hexwkb())

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (
                tpi,
                "{\n"
                '  "type": "MovingPoint",\n'
                '  "crs": {\n'
                '    "type": "Name",\n'
                '    "properties": {\n'
                '      "name": "EPSG:4326"\n'
                "    }\n"
                "  },\n"
                '  "bbox": [\n'
                "    [\n"
                "      1,\n"
                "      1\n"
                "    ],\n"
                "    [\n"
                "      1,\n"
                "      1\n"
                "    ]\n"
                "  ],\n"
                '  "period": {\n'
                '    "begin": "2019-09-01T00:00:00+00:00",\n'
                '    "end": "2019-09-01T00:00:00+00:00",\n'
                '    "lower_inc": true,\n'
                '    "upper_inc": true\n'
                "  },\n"
                '  "coordinates": [\n'
                "    [\n"
                "      1,\n"
                "      1\n"
                "    ]\n"
                "  ],\n"
                '  "datetimes": [\n'
                '    "2019-09-01T00:00:00+00:00"\n'
                "  ],\n"
                '  "interpolation": "None"\n'
                "}",
            ),
            (
                tpds,
                "{\n"
                '  "type": "MovingPoint",\n'
                '  "crs": {\n'
                '    "type": "Name",\n'
                '    "properties": {\n'
                '      "name": "EPSG:4326"\n'
                "    }\n"
                "  },\n"
                '  "bbox": [\n'
                "    [\n"
                "      1,\n"
                "      1\n"
                "    ],\n"
                "    [\n"
                "      2,\n"
                "      2\n"
                "    ]\n"
                "  ],\n"
                '  "period": {\n'
                '    "begin": "2019-09-01T00:00:00+00:00",\n'
                '    "end": "2019-09-02T00:00:00+00:00",\n'
                '    "lower_inc": true,\n'
                '    "upper_inc": true\n'
                "  },\n"
                '  "coordinates": [\n'
                "    [\n"
                "      1,\n"
                "      1\n"
                "    ],\n"
                "    [\n"
                "      2,\n"
                "      2\n"
                "    ]\n"
                "  ],\n"
                '  "datetimes": [\n'
                '    "2019-09-01T00:00:00+00:00",\n'
                '    "2019-09-02T00:00:00+00:00"\n'
                "  ],\n"
                '  "lower_inc": true,\n'
                '  "upper_inc": true,\n'
                '  "interpolation": "Discrete"\n'
                "}",
            ),
            (
                tps,
                "{\n"
                '  "type": "MovingPoint",\n'
                '  "crs": {\n'
                '    "type": "Name",\n'
                '    "properties": {\n'
                '      "name": "EPSG:4326"\n'
                "    }\n"
                "  },\n"
                '  "bbox": [\n'
                "    [\n"
                "      1,\n"
                "      1\n"
                "    ],\n"
                "    [\n"
                "      2,\n"
                "      2\n"
                "    ]\n"
                "  ],\n"
                '  "period": {\n'
                '    "begin": "2019-09-01T00:00:00+00:00",\n'
                '    "end": "2019-09-02T00:00:00+00:00",\n'
                '    "lower_inc": true,\n'
                '    "upper_inc": true\n'
                "  },\n"
                '  "coordinates": [\n'
                "    [\n"
                "      1,\n"
                "      1\n"
                "    ],\n"
                "    [\n"
                "      2,\n"
                "      2\n"
                "    ]\n"
                "  ],\n"
                '  "datetimes": [\n'
                '    "2019-09-01T00:00:00+00:00",\n'
                '    "2019-09-02T00:00:00+00:00"\n'
                "  ],\n"
                '  "lower_inc": true,\n'
                '  "upper_inc": true,\n'
                '  "interpolation": "Linear"\n'
                "}",
            ),
            (
                tpss,
                "{\n"
                '  "type": "MovingPoint",\n'
                '  "crs": {\n'
                '    "type": "Name",\n'
                '    "properties": {\n'
                '      "name": "EPSG:4326"\n'
                "    }\n"
                "  },\n"
                '  "bbox": [\n'
                "    [\n"
                "      1,\n"
                "      1\n"
                "    ],\n"
                "    [\n"
                "      2,\n"
                "      2\n"
                "    ]\n"
                "  ],\n"
                '  "period": {\n'
                '    "begin": "2019-09-01T00:00:00+00:00",\n'
                '    "end": "2019-09-05T00:00:00+00:00",\n'
                '    "lower_inc": true,\n'
                '    "upper_inc": true\n'
                "  },\n"
                '  "sequences": [\n'
                "    {\n"
                '      "coordinates": [\n'
                "        [\n"
                "          1,\n"
                "          1\n"
                "        ],\n"
                "        [\n"
                "          2,\n"
                "          2\n"
                "        ]\n"
                "      ],\n"
                '      "datetimes": [\n'
                '        "2019-09-01T00:00:00+00:00",\n'
                '        "2019-09-02T00:00:00+00:00"\n'
                "      ],\n"
                '      "lower_inc": true,\n'
                '      "upper_inc": true\n'
                "    },\n"
                "    {\n"
                '      "coordinates": [\n'
                "        [\n"
                "          1,\n"
                "          1\n"
                "        ],\n"
                "        [\n"
                "          1,\n"
                "          1\n"
                "        ]\n"
                "      ],\n"
                '      "datetimes": [\n'
                '        "2019-09-03T00:00:00+00:00",\n'
                '        "2019-09-05T00:00:00+00:00"\n'
                "      ],\n"
                '      "lower_inc": true,\n'
                '      "upper_inc": true\n'
                "    }\n"
                "  ],\n"
                '  "interpolation": "Linear"\n'
                "}",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_as_mfjson(self, temporal, expected):
        assert temporal.as_mfjson(1, 3, 6) == expected


class TestTGeogPointAccessors(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, STBox("GEODSTBOX XT(((1,1),(1,1)),[2019-09-01, 2019-09-01])")),
            (tpds, STBox("GEODSTBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")),
            (tps, STBox("GEODSTBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")),
            (tpss, STBox("GEODSTBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-05])")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_bounding_box(self, temporal, expected):
        assert temporal.to_stbox() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, "None"),
            (tpds, "Discrete"),
            (tps, "Linear"),
            (tpss, "Linear"),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_interpolation(self, temporal, expected):
        assert temporal.interp() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [Point(1, 1)]),
            (tpds, [Point(1, 1), Point(2, 2)]),
            (tps, [Point(1, 1), Point(2, 2)]),
            (tpss, [Point(1, 1), Point(2, 2)]),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_values(self, temporal, expected):
        assert temporal.values() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, Point(1, 1)),
            (tpds, Point(1, 1)),
            (tps, Point(1, 1)),
            (tpss, Point(1, 1)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_start_value(self, temporal, expected):
        assert temporal.start_value() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, Point(1, 1)),
            (tpds, Point(2, 2)),
            (tps, Point(2, 2)),
            (tpss, Point(1, 1)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_end_value(self, temporal, expected):
        assert temporal.end_value() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, Point(1, 1)),
            (tpds, Point(1, 1)),
            (tps, Point(1, 1)),
            (tpss, Point(1, 1)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_value_at_timestamp(self, temporal, expected):
        assert temporal.value_at_timestamp(datetime(2019, 9, 1)) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TsTzSpanSet("{[2019-09-01, 2019-09-01]}")),
            (tpds, TsTzSpanSet("{[2019-09-01, 2019-09-01], [2019-09-02, 2019-09-02]}")),
            (tps, TsTzSpanSet("{[2019-09-01, 2019-09-02]}")),
            (tpss, TsTzSpanSet("{[2019-09-01, 2019-09-02], [2019-09-03, 2019-09-05]}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time(self, temporal, expected):
        assert temporal.time() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, timedelta()),
            (tpds, timedelta()),
            (tps, timedelta(days=1)),
            (tpss, timedelta(days=3)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_duration(self, temporal, expected):
        assert temporal.duration() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, timedelta()),
            (tpds, timedelta(days=1)),
            (tps, timedelta(days=1)),
            (tpss, timedelta(days=4)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_duration_ignoring_gaps(self, temporal, expected):
        assert temporal.duration(boundspan=True) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TsTzSpan("[2019-09-01, 2019-09-01]")),
            (tpds, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tps, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tpss, TsTzSpan("[2019-09-01, 2019-09-05]")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_tstzspan(self, temporal, expected):
        assert temporal.to_tstzspan() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TsTzSpan("[2019-09-01, 2019-09-01]")),
            (tpds, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tps, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tpss, TsTzSpan("[2019-09-01, 2019-09-05]")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_timespan(self, temporal, expected):
        assert temporal.to_tstzspan() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, 1),
            (tpds, 2),
            (tps, 2),
            (tpss, 4),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_num_instants(self, temporal, expected):
        assert temporal.num_instants() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, tpi),
            (tpds, tpi),
            (tps, tpi),
            (tpss, tpi),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_start_instant(self, temporal, expected):
        assert temporal.start_instant() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, tpi),
            (tpds, TGeogPointInst("Point(2 2)@2019-09-02")),
            (tps, TGeogPointInst("Point(2 2)@2019-09-02")),
            (tpss, TGeogPointInst("Point(1 1)@2019-09-05")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_end_instant(self, temporal, expected):
        assert temporal.end_instant() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, tpi),
            (tpds, tpi),
            (tps, tpi),
            (tpss, tpi),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_min_instant(self, temporal, expected):
        assert temporal.min_instant() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, tpi),
            (tpds, TGeogPointInst("Point(2 2)@2019-09-02")),
            (tps, TGeogPointInst("Point(2 2)@2019-09-02")),
            (tpss, TGeogPointInst("Point(2 2)@2019-09-02")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_max_instant(self, temporal, expected):
        assert temporal.max_instant() == expected

    @pytest.mark.parametrize(
        "temporal, n, expected",
        [
            (tpi, 1, tpi),
            (tpds, 2, TGeogPointInst("Point(2 2)@2019-09-02")),
            (tps, 2, TGeogPointInst("Point(2 2)@2019-09-02")),
            (tpss, 3, TGeogPointInst("Point(1 1)@2019-09-03")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_instant_n(self, temporal, n, expected):
        assert temporal.instant_n(n) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [tpi]),
            (tpds, [tpi, TGeogPointInst("Point(2 2)@2019-09-02")]),
            (tps, [tpi, TGeogPointInst("Point(2 2)@2019-09-02")]),
            (
                tpss,
                [
                    tpi,
                    TGeogPointInst("Point(2 2)@2019-09-02"),
                    TGeogPointInst("Point(1 1)@2019-09-03"),
                    TGeogPointInst("Point(1 1)@2019-09-05"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_instants(self, temporal, expected):
        assert temporal.instants() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, 1),
            (tpds, 2),
            (tps, 2),
            (tpss, 4),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_num_timestamps(self, temporal, expected):
        assert temporal.num_timestamps() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tpds, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tps, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tpss, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_start_timestamp(self, temporal, expected):
        assert temporal.start_timestamptz() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tpds, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tps, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tpss, datetime(year=2019, month=9, day=5, tzinfo=timezone.utc)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_end_timestamp(self, temporal, expected):
        assert temporal.end_timestamptz() == expected

    @pytest.mark.parametrize(
        "temporal, n, expected",
        [
            (tpi, 1, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tpds, 2, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tps, 2, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tpss, 3, datetime(year=2019, month=9, day=3, tzinfo=timezone.utc)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_timestamp_n(self, temporal, n, expected):
        assert temporal.timestamptz_n(n) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)]),
            (
                tpds,
                [
                    datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=2, tzinfo=timezone.utc),
                ],
            ),
            (
                tps,
                [
                    datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=2, tzinfo=timezone.utc),
                ],
            ),
            (
                tpss,
                [
                    datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=2, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=3, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=5, tzinfo=timezone.utc),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_timestamps(self, temporal, expected):
        assert temporal.timestamps() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (
                tpds,
                [
                    TGeogPointSeq("[Point(1 1)@2019-09-01]"),
                    TGeogPointSeq("[Point(2 2)@2019-09-02]"),
                ],
            ),
            (tps, [TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")]),
            (
                tpss,
                [
                    TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                    TGeogPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]"),
                ],
            ),
        ],
        ids=["Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_segments(self, temporal, expected):
        assert temporal.segments() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tpi, 1946086145), (tpds, 3487914108), (tps, 3487914108), (tpss, 3231770531)],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_hash(self, temporal, expected):
        assert hash(temporal) == expected

    def test_value_timestamp(self):
        assert self.tpi.value() == Point(1, 1)
        assert self.tpi.timestamptz() == datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpds, True),
            (tps, True),
        ],
        ids=["Discrete Sequence", "Sequence"],
    )
    def test_lower_upper_inc(self, temporal, expected):
        assert temporal.lower_inc() == expected
        assert temporal.upper_inc() == expected

    def test_sequenceset_sequence_functions(self):
        tpss1 = TGeogPointSeqSet(
            "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],"
            "[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05], [Point(3 3)@2019-09-06]}"
        )
        assert tpss1.num_sequences() == 3
        assert tpss1.start_sequence() == TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
        assert tpss1.end_sequence() == TGeogPointSeq("[Point(3 3)@2019-09-06]")
        assert tpss1.sequence_n(2) == TGeogPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]")
        assert tpss1.sequences() == [
            TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            TGeogPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]"),
            TGeogPointSeq("[Point(3 3)@2019-09-06]"),
        ]


class TestTGeogPointTPointAccessors(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )
    tpi3d = TGeogPointInst("Point(1 1 1)@2019-09-01")
    tpds3d = TGeogPointSeq("{Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02}")
    tps3d = TGeogPointSeq("[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02]")
    tpss3d = TGeogPointSeqSet(
        "{[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02],[Point(1 1 1)@2019-09-03, Point(1 1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, 0),
            (tpds, 0),
            (tps, 156876.1494),
            (tpss, 156876.1494),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_length(self, temporal, expected):
        assert round(temporal.length(), 4) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TFloatInst("0@2019-09-01")),
            (tpds, TFloatSeq("{0@2019-09-01, 0@2019-09-02}")),
            (tps, TFloatSeq("[0@2019-09-01, 156876.1494@2019-09-02]")),
            (
                tpss,
                TFloatSeqSet(
                    "{[0@2019-09-01, 156876.1494@2019-09-02],[156876.1494@2019-09-03, 156876.1494@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_cumulative_length(self, temporal, expected):
        assert temporal.cumulative_length().round(4) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tps, TFloatSeq("Interp=Step;[1.8157@2019-09-01, 1.8157@2019-09-02]")),
            (
                tpss,
                TFloatSeqSet("Interp=Step;{[1.8157@2019-09-01, 1.8157@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
            ),
        ],
        ids=["Sequence", "SequenceSet"],
    )
    def test_speed(self, temporal, expected):
        if expected is None:
            assert temporal.speed() is None
        else:
            assert temporal.speed().round(4) == expected

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tpds],
        ids=["Instant", "Discrete Sequence"],
    )
    def test_speed_without_linear_interpolation_throws(self, temporal):
        with pytest.raises(MeosInvalidArgValueException):
            temporal.speed()

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TFloatInst("1@2019-09-01")),
            (tpds, TFloatSeq("{1@2019-09-01, 2@2019-09-02}")),
            (tps, TFloatSeq("[1@2019-09-01, 2@2019-09-02]")),
            (
                tpss,
                TFloatSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_x_y(self, temporal, expected):
        assert temporal.get_x() == expected
        assert temporal.get_y() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi3d, TFloatInst("1@2019-09-01")),
            (tpds3d, TFloatSeq("{1@2019-09-01, 2@2019-09-02}")),
            (tps3d, TFloatSeq("[1@2019-09-01, 2@2019-09-02]")),
            (
                tpss3d,
                TFloatSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_x_y_z(self, temporal, expected):
        assert temporal.get_x() == expected
        assert temporal.get_y() == expected
        assert temporal.get_z() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, False),
            (tpds, False),
            (tps, False),
            (tpss, False),
            (tpi3d, True),
            (tpds3d, True),
            (tps3d, True),
            (tpss3d, True),
        ],
        ids=[
            "Instant 2D",
            "Discrete Sequence 2D",
            "Sequence 2D",
            "SequenceSet 2D",
            "Instant 3D",
            "Discrete Sequence 3D",
            "Sequence 3D",
            "SequenceSet 3D",
        ],
    )
    def test_has_z(self, temporal, expected):
        assert temporal.to_stbox().has_z() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [STBox("GEODSTBOX XT(((1,1),(1,1)),[2019-09-01, 2019-09-01])")]),
            (
                tpds,
                [
                    STBox("GEODSTBOX XT(((1,1),(1,1)),[2019-09-01, 2019-09-01])"),
                    STBox("GEODSTBOX XT(((2,2),(2,2)),[2019-09-02, 2019-09-02])"),
                ],
            ),
            (tps, [STBox("GEODSTBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")]),
            (
                tpss,
                [
                    STBox("GEODSTBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])"),
                    STBox("GEODSTBOX XT(((1,1),(1,1)),[2019-09-03, 2019-09-05])"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_stboxes(self, temporal, expected):
        assert temporal.stboxes() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, True),
            (tpds, True),
            (tps, True),
            (tpss, True),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_is_simple(self, temporal, expected):
        assert temporal.is_simple() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TFloatInst("0.7846@2019-09-01")),
            (tpds, TFloatSeq("{0.7846@2019-09-01,0.7846@2019-09-02}")),
            (tps, TFloatSeq("[0.7846@2019-09-01,0.7846@2019-09-02]")),
            (
                tpss,
                TFloatSeqSet("{[0.7846@2019-09-01,0.7846@2019-09-02],[0.7846@2019-09-03,0.7846@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_bearing(self, temporal, expected):
        assert temporal.bearing(shapely.set_srid(shapely.Point(3, 3), 4326)).round(4) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, None),
            (tpds, 45.1705),
            (tps, 45.1705),
            (tpss, None),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_direction(self, temporal, expected):
        res = temporal.direction()
        result = round(np.rad2deg(res), 4) if res is not None else None
        assert result == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, None),
            (tpds, None),
            (tps, TFloatSeqSet("Interp=Step;{[0.7884@2019-09-01,0.7884@2019-09-02]}")),
            (tpss, TFloatSeqSet("Interp=Step;{[0.7884@2019-09-01,0.7884@2019-09-02]}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_azimuth(self, temporal, expected):
        res = temporal.azimuth()
        result = res.round(4) if res is not None else None
        assert result == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, None),
            (tpds, None),
            (tps, TFloatSeq("{0@2019-09-01,0@2019-09-02}")),
            (tpss, TFloatSeq("{0@2019-09-01,0@2019-09-02}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_angular_difference(self, temporal, expected):
        res = temporal.angular_difference()
        result = res.degrees() if res is not None else None
        assert result == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tpi, 4326), (tpds, 4326), (tps, 4326), (tpss, 4326)],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_srid(self, temporal, expected):
        assert temporal.srid() == expected


class TestTGeogPointConversions(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TGeomPointInst("SRID=4326;Point(1 1)@2019-09-01")),
            (
                tpds,
                TGeomPointSeq("SRID=4326;{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (
                tps,
                TGeomPointSeq("SRID=4326;[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
            (
                tpss,
                TGeomPointSeqSet(
                    "SRID=4326;{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],"
                    "[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_geometric(self, temporal, expected):
        assert temporal.to_tgeompoint() == expected

    @pytest.mark.parametrize(
        "temporal, expected_points",
        [
            (tpi, [(1, 1)]),
            (tpds, [(1, 1), (2, 2)]),
            (tps, [(1, 1), (2, 2)]),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence"],
    )
    def test_to_dataframe(self, temporal, expected_points):
        gpd = pytest.importorskip("geopandas")
        df = to_dataframe(temporal)
        assert isinstance(df, gpd.GeoDataFrame)
        assert df.index.name == "time"
        assert list(df.index) == temporal.timestamps()
        assert [(p.x, p.y) for p in df.geometry] == expected_points
        assert df.crs.to_epsg() == 4326

    def test_to_dataframe_sequence_set(self):
        gpd = pytest.importorskip("geopandas")
        df = to_dataframe(self.tpss)
        assert isinstance(df, gpd.GeoDataFrame)
        assert list(df.index.names) == ["sequence", "time"]
        assert [s for s, _ in df.index] == [1, 1, 2, 2]
        assert [(p.x, p.y) for p in df.geometry] == [(1, 1), (2, 2), (1, 1), (1, 1)]
        assert df.crs.to_epsg() == 4326


class TestTGeogPointTransformations(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    tps_d = TGeogPointSeq("[Point(1 1)@2019-09-01]")
    tpss_d = TGeogPointSeqSet("{[Point(1 1)@2019-09-01],[Point(2 2)@2019-09-03]}")
    tps_s = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]")
    tpss_s = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],[Point(2 2)@2019-09-03, Point(2 2)@2019-09-05]}"
    )
    tps_l = TGeogPointSeq("Interp=Step;[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss_l = TGeogPointSeqSet(
        "Interp=Step;{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (TGeogPointInst("Point(1 1)@2019-09-01"), tpi),
            (TGeogPointSeq("{Point(1 1)@2019-09-01}"), tpi),
            (TGeogPointSeq("[Point(1 1)@2019-09-01]"), tpi),
            (TGeogPointSeqSet("{[Point(1 1)@2019-09-01]}"), tpi),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_instant(self, temporal, expected):
        temp = temporal.as_tinstant()
        assert isinstance(temp, TGeogPointInst)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (
                TGeogPointInst("Point(1 1)@2019-09-01"),
                "Linear",
                TGeogPointSeq("[Point(1 1)@2019-09-01]"),
            ),
            (
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
                "Discrete",
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                "Linear",
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
            (
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
                "Linear",
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_sequence(self, temporal, interpolation, expected):
        temp = temporal.as_tsequence(interpolation)
        assert isinstance(temp, TGeogPointSeq)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (
                TGeogPointInst("Point(1 1)@2019-09-01"),
                "Linear",
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01]}"),
            ),
            (
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
                "Linear",
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01], [Point(2 2)@2019-09-02]}"),
            ),
            (
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                "Linear",
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
                "Linear",
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_sequenceset(self, temporal, interpolation, expected):
        temp = temporal.as_tsequenceset(interpolation)
        assert isinstance(temp, TGeogPointSeqSet)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (tpi, "Discrete", TGeogPointSeq("{Point(1 1)@2019-09-01}")),
            (tpds, "Discrete", tpds),
            (tps_d, "Discrete", TGeogPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tpss_d,
                "Discrete",
                TGeogPointSeq("{Point(1 1)@2019-09-01,Point(2 2)@2019-09-03}"),
            ),
            (
                tpi,
                "Step",
                TGeogPointSeq("Interp=Step;[Point(1 1)@2019-09-01]"),
            ),
            (
                tpds,
                "Step",
                TGeogPointSeqSet("Interp=Step;{[Point(1 1)@2019-09-01], [Point(2 2)@2019-09-02]}"),
            ),
            (
                tps_s,
                "Step",
                TGeogPointSeq("Interp=Step;[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]"),
            ),
            (
                tpss_s,
                "Step",
                TGeogPointSeqSet(
                    "Interp=Step;{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],"
                    "[Point(2 2)@2019-09-03, Point(2 2)@2019-09-05]}"
                ),
            ),
            (tpi, "Linear", TGeogPointSeq("[Point(1 1)@2019-09-01]")),
            (
                tpds,
                "Linear",
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01], [Point(2 2)@2019-09-02]}"),
            ),
            (
                tps_l,
                "Linear",
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02), [Point(2 2)@2019-09-02]}"),
            ),
            (
                tpss_l,
                "Linear",
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02),"
                    "[Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
        ],
        ids=[
            "Instant to discrete",
            "Discrete Sequence to discrete",
            "Sequence to discrete",
            "SequenceSet to discrete",
            "Instant to step",
            "Discrete Sequence to step",
            "Sequence to step",
            "SequenceSet to step",
            "Instant to linear",
            "Discrete Sequence to linear",
            "Sequence to linear",
            "SequenceSet to linear",
        ],
    )
    def test_set_interpolation(self, temporal, interpolation, expected):
        assert temporal.set_interp(interpolation) == expected

    @pytest.mark.parametrize(
        "tpoint, delta, expected",
        [
            (tpi, timedelta(days=4), TGeogPointInst("Point(1 1)@2019-09-05")),
            (tpi, timedelta(days=-4), TGeogPointInst("Point(1 1)@2019-08-28")),
            (tpi, timedelta(hours=2), TGeogPointInst("Point(1 1)@2019-09-01 02:00:00")),
            (
                tpi,
                timedelta(hours=-2),
                TGeogPointInst("Point(1 1)@2019-08-31 22:00:00"),
            ),
            (
                tpds,
                timedelta(days=4),
                TGeogPointSeq("{Point(1 1)@2019-09-05, Point(2 2)@2019-09-06}"),
            ),
            (
                tpds,
                timedelta(days=-4),
                TGeogPointSeq("{Point(1 1)@2019-08-28, Point(2 2)@2019-08-29}"),
            ),
            (
                tpds,
                timedelta(hours=2),
                TGeogPointSeq("{Point(1 1)@2019-09-01 02:00:00, Point(2 2)@2019-09-02 02:00:00}"),
            ),
            (
                tpds,
                timedelta(hours=-2),
                TGeogPointSeq("{Point(1 1)@2019-08-31 22:00:00, Point(2 2)@2019-09-01 22:00:00}"),
            ),
            (
                tps,
                timedelta(days=4),
                TGeogPointSeq("[Point(1 1)@2019-09-05, Point(2 2)@2019-09-06]"),
            ),
            (
                tps,
                timedelta(days=-4),
                TGeogPointSeq("[Point(1 1)@2019-08-28, Point(2 2)@2019-08-29]"),
            ),
            (
                tps,
                timedelta(hours=2),
                TGeogPointSeq("[Point(1 1)@2019-09-01 02:00:00, Point(2 2)@2019-09-02 02:00:00]"),
            ),
            (
                tps,
                timedelta(hours=-2),
                TGeogPointSeq("[Point(1 1)@2019-08-31 22:00:00, Point(2 2)@2019-09-01 22:00:00]"),
            ),
            (
                tpss,
                timedelta(days=4),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-05, Point(2 2)@2019-09-06],[Point(1 1)@2019-09-07, Point(1 1)@2019-09-09]}"
                ),
            ),
            (
                tpss,
                timedelta(days=-4),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-08-28, Point(2 2)@2019-08-29],[Point(1 1)@2019-08-30, Point(1 1)@2019-09-01]}"
                ),
            ),
            (
                tpss,
                timedelta(hours=2),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01 02:00:00, Point(2 2)@2019-09-02 02:00:00],"
                    "[Point(1 1)@2019-09-03 02:00:00, Point(1 1)@2019-09-05 02:00:00]}"
                ),
            ),
            (
                tpss,
                timedelta(hours=-2),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-08-31 22:00:00, Point(2 2)@2019-09-01 22:00:00],"
                    "[Point(1 1)@2019-09-02 22:00:00, Point(1 1)@2019-09-04 22:00:00]}"
                ),
            ),
        ],
        ids=[
            "Instant posi(tpve days",
            "Instant nega(tpve days",
            "Instant posi(tpve hours",
            "Instant nega(tpve hours",
            "Discrete Sequence posi(tpve days",
            "Discrete Sequence nega(tpve days",
            "Discrete Sequence posi(tpve hours",
            "Discrete Sequence nega(tpve hours",
            "Sequence posi(tpve days",
            "Sequence nega(tpve days",
            "Sequence posi(tpve hours",
            "Sequence nega(tpve hours",
            "Sequence Set posi(tpve days",
            "Sequence Set nega(tpve days",
            "Sequence Set posi(tpve hours",
            "Sequence Set nega(tpve hours",
        ],
    )
    def test_shift_time(self, tpoint, delta, expected):
        assert tpoint.shift_time(delta) == expected

    @pytest.mark.parametrize(
        "tpoint, delta, expected",
        [
            (tpi, timedelta(days=4), TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpi, timedelta(hours=2), TGeogPointInst("Point(1 1)@2019-09-01")),
            (
                tpds,
                timedelta(days=4),
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-05}"),
            ),
            (
                tpds,
                timedelta(hours=2),
                TGeogPointSeq("{Point(1 1)@2019-09-01 00:00:00, Point(2 2)@2019-09-01 02:00:00}"),
            ),
            (
                tps,
                timedelta(days=4),
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-05]"),
            ),
            (
                tps,
                timedelta(hours=2),
                TGeogPointSeq("[Point(1 1)@2019-09-01 00:00:00, Point(2 2)@2019-09-01 02:00:00]"),
            ),
            (
                tpss,
                timedelta(days=4),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
            (
                tpss,
                timedelta(hours=2),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01 00:00:00, Point(2 2)@2019-09-01 00:30:00],"
                    "[Point(1 1)@2019-09-01 01:00:00, Point(1 1)@2019-09-01 02:00:00]}"
                ),
            ),
        ],
        ids=[
            "Instant posi(tpve days",
            "Instant posi(tpve hours",
            "Discrete Sequence posi(tpve days",
            "Discrete Sequence posi(tpve hours",
            "Sequence posi(tpve days",
            "Sequence posi(tpve hours",
            "Sequence Set posi(tpve days",
            "Sequence Set posi(tpve hours",
        ],
    )
    def test_scale_time(self, tpoint, delta, expected):
        assert tpoint.scale_time(delta) == expected

    def test_shift_scale_time(self):
        assert self.tpss.shift_scale_time(timedelta(days=4), timedelta(hours=2)) == TGeogPointSeqSet(
            "{[Point(1 1)@2019-09-05 00:00:00, Point(2 2)@2019-09-05 00:30:00],"
            "[Point(1 1)@2019-09-05 01:00:00, Point(1 1)@2019-09-05 02:00:00]}"
        )

    @pytest.mark.parametrize(
        "tpoint, delta, expected",
        [
            (tpi, timedelta(days=4), TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpi, timedelta(hours=12), TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpds, timedelta(days=4), TGeogPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tpds,
                timedelta(hours=12),
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (tps, timedelta(days=4), TGeogPointSeq("[Point(1 1)@2019-09-01]")),
            (
                tps,
                timedelta(hours=12),
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(1.5 1.5)@2019-09-01 12:00:00, Point(2 2)@2019-09-02]"),
            ),
            (
                tpss,
                timedelta(days=4),
                TGeogPointSeq("{Point(1 1)@2019-09-01,Point(1 1)@2019-09-05}"),
            ),
            (
                tpss,
                timedelta(hours=12),
                TGeogPointSeqSet(
                    "{[POINT(1 1)@2019-09-01, POINT(1.5 1.5)@2019-09-01 12:00:00, POINT(2 2)@2019-09-02], "
                    "[POINT(1 1)@2019-09-03, POINT(1 1)@2019-09-05]}"
                ),
            ),
        ],
        ids=[
            "Instant days",
            "Instant hours",
            "Discrete Sequence days",
            "Discrete Sequence hours",
            "Sequence days",
            "Sequence hours",
            "Sequence Set days",
            "Sequence Set hours",
        ],
    )
    def test_temporal_sample(self, tpoint, delta, expected):
        assert tpoint.tsample(delta, "2019-09-01", tpoint.interp()).round(1) == expected

    @pytest.mark.parametrize(
        "tpoint, delta, expected",
        [
            (tps, timedelta(days=4), None),
            (tps, timedelta(hours=12), None),
            (tpss, timedelta(days=4), None),
            (
                tpss,
                timedelta(hours=12),
                TGeogPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]"),
            ),
        ],
        ids=[
            "Sequence days",
            "Sequence hours",
            "Sequence Set days",
            "Sequence Set hours",
        ],
    )
    def test_stops(self, tpoint, delta, expected):
        assert tpoint.stops(0.1, delta) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (
                TGeogPointInst("Point(1.123456789 1.123456789)@2019-09-01"),
                TGeogPointInst("Point(1.12 1.12)@2019-09-01"),
            ),
            (
                TGeogPointSeq("{Point(1.123456789 1.123456789)@2019-09-01,Point(2.123456789 2.123456789)@2019-09-02}"),
                TGeogPointSeq("{Point(1.12 1.12)@2019-09-01,Point(2.12 2.12)@2019-09-02}"),
            ),
            (
                TGeogPointSeq("[Point(1.123456789 1.123456789)@2019-09-01,Point(2.123456789 2.123456789)@2019-09-02]"),
                TGeogPointSeq("[Point(1.12 1.12)@2019-09-01,Point(2.12 2.12)@2019-09-02]"),
            ),
            (
                TGeogPointSeqSet(
                    "{[Point(1.123456789 1.123456789)@2019-09-01,"
                    "Point(2.123456789 2.123456789)@2019-09-02],"
                    "[Point(1.123456789 1.123456789)@2019-09-03,"
                    "Point(1.123456789 1.123456789)@2019-09-05]}"
                ),
                TGeogPointSeqSet(
                    "{[Point(1.12 1.12)@2019-09-01,Point(2.12 2.12)@2019-09-02],"
                    "[Point(1.12 1.12)@2019-09-03,Point(1.12 1.12)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_round(self, temporal, expected):
        assert temporal.round(maxdd=2) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (
                TGeogPointInst("Point(42.84979 42.38153)@2019-09-01"),
                TGeogPointInst("SRID=8426;Point(42.84979 42.38153)@2019-09-01"),
            ),
            (
                TGeogPointSeq("{Point(42.84979 42.38153)@2019-09-01,Point(44.31646 41.77403)@2019-09-02}"),
                TGeogPointSeq("SRID=8426;{Point(42.84979 42.38153)@2019-09-01,Point(44.31646 41.77403)@2019-09-02}"),
            ),
            (
                TGeogPointSeq("[Point(42.84979 42.38153)@2019-09-01,Point(44.31646 41.77403)@2019-09-02]"),
                TGeogPointSeq("SRID=8426;[Point(42.84979 42.38153)@2019-09-01,Point(44.31646 41.77403)@2019-09-02]"),
            ),
            (
                TGeogPointSeqSet(
                    "{[Point(42.84979 42.38153)@2019-09-01,"
                    "Point(44.31646 41.77403)@2019-09-02],"
                    "[Point(42.28948 41.83545)@2019-09-03,"
                    "Point(44.24505 41.53187)@2019-09-05]}"
                ),
                TGeogPointSeqSet(
                    "SRID=8426;"
                    "{[Point(42.84979 42.38153)@2019-09-01,"
                    "Point(44.31646 41.77403)@2019-09-02],"
                    "[Point(42.28948 41.83545)@2019-09-03,"
                    "Point(44.24505 41.53187)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_transform(self, temporal, expected):
        srid = 8426
        transformed = temporal.transform(srid)

        assert transformed.round(5) == expected.round(5)
        assert transformed.srid() == srid


class TestTGeogPointModifications(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, sequence, expected",
        [
            (
                tpi,
                TGeogPointSeq("{Point(1 1)@2019-09-03}"),
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-03}"),
            ),
            (
                tpds,
                TGeogPointSeq("{Point(1 1)@2019-09-03}"),
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03}"),
            ),
            (
                tps,
                TGeogPointSeq("[Point(1 1)@2019-09-03]"),
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03]}"),
            ),
            (
                tpss,
                TGeogPointSeq("[Point(1 1)@2019-09-06]"),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-06]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_insert(self, temporal, sequence, expected):
        assert temporal.insert(sequence) == expected

    @pytest.mark.parametrize(
        "temporal, instant, expected",
        [
            (
                tpi,
                TGeogPointInst("Point(2 2)@2019-09-01"),
                TGeogPointInst("Point(2 2)@2019-09-01"),
            ),
            (
                tpds,
                TGeogPointInst("Point(2 2)@2019-09-01"),
                TGeogPointSeq("{Point(2 2)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (
                tps,
                TGeogPointInst("Point(2 2)@2019-09-01"),
                TGeogPointSeqSet("{[Point(2 2)@2019-09-01], (Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tpss,
                TGeogPointInst("Point(2 2)@2019-09-01"),
                TGeogPointSeqSet(
                    "{[Point(2 2)@2019-09-01], (Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_update(self, temporal, instant, expected):
        assert temporal.update(instant) == expected

    @pytest.mark.parametrize(
        "temporal, time, expected",
        [
            (tpi, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc), None),
            (tpi, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc), tpi),
            (
                tpds,
                datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                TGeogPointSeq("{Point(2 2)@2019-09-02}"),
            ),
            (
                tps,
                datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                TGeogPointSeq("[Point(2 2)@2019-09-02]"),
            ),
            (
                tpss,
                datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                TGeogPointSeqSet("{[Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant intersection",
            "Instant disjoint",
            "Discrete Sequence",
            "Sequence",
            "SequenceSet",
        ],
    )
    def test_delete(self, temporal, time, expected):
        assert temporal.delete_timestamptz(time) == expected

    @pytest.mark.parametrize(
        "temporal, instant, expected",
        [
            (
                tpi,
                TGeogPointInst("Point(1 1)@2019-09-02"),
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]"),
            ),
            (
                tpds,
                TGeogPointInst("Point(1 1)@2019-09-03"),
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03}"),
            ),
            (
                tps,
                TGeogPointInst("Point(1 1)@2019-09-03"),
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03]"),
            ),
            (
                tpss,
                TGeogPointInst("Point(1 1)@2019-09-06"),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-06]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_append_instant(self, temporal, instant, expected):
        interp = "Linear" if temporal.interp() == "None" else temporal.interp()
        assert temporal.append_tinstant(instant, interp) == expected

    @pytest.mark.parametrize(
        "temporal, sequence, expected",
        [
            (
                tpds,
                TGeogPointSeq("{Point(1 1)@2019-09-03}"),
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03}"),
            ),
            (
                tps,
                TGeogPointSeq("[Point(1 1)@2019-09-03]"),
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02], [Point(1 1)@2019-09-03]}"),
            ),
            (
                tpss,
                TGeogPointSeq("[Point(1 1)@2019-09-06]"),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05],[Point(1 1)@2019-09-06]}"
                ),
            ),
        ],
        ids=["Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_append_sequence(self, temporal, sequence, expected):
        assert temporal.append_tsequence(sequence) == expected


class TestTGeogPointRestrictors(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    timestamp = datetime(2019, 9, 1)
    timestamp_set = TsTzSet("{2019-09-01, 2019-09-03}")
    tstzspan = TsTzSpan("[2019-09-01, 2019-09-02]")
    tstzspan_set = TsTzSpanSet("{[2019-09-01, 2019-09-02],[2019-09-03, 2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, restrictor, expected",
        [
            (tpi, timestamp, TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpi, timestamp_set, TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpi, tstzspan, TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpi, tstzspan_set, TGeogPointInst("Point(1 1)@2019-09-01")),
            (
                tpi,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TGeogPointInst("Point(1 1)@2019-09-01"),
            ),
            (tpi, shapely.set_srid(shapely.Point(2, 2), 4326), None),
            (tpds, timestamp, TGeogPointSeq("{Point(1 1)@2019-09-01}")),
            (tpds, timestamp_set, TGeogPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tpds,
                tstzspan,
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (
                tpds,
                tstzspan_set,
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (
                tpds,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TGeogPointSeq("{Point(1 1)@2019-09-01}"),
            ),
            (
                tpds,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TGeogPointSeq("{Point(2 2)@2019-09-02}"),
            ),
            (tps, timestamp, TGeogPointSeq("[Point(1 1)@2019-09-01]")),
            (tps, timestamp_set, TGeogPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tps,
                tstzspan,
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
            (
                tps,
                tstzspan_set,
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
            (
                tps,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TGeogPointSeq("[Point(1 1)@2019-09-01]"),
            ),
            (
                tps,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TGeogPointSeq("[Point(2 2)@2019-09-02]"),
            ),
            (tpss, timestamp, TGeogPointSeq("[Point(1 1)@2019-09-01]")),
            (
                tpss,
                timestamp_set,
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-03}"),
            ),
            (
                tpss,
                tstzspan,
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tpss,
                tstzspan_set,
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03,Point(1 1)@2019-09-05]}"
                ),
            ),
            (
                tpss,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"),
            ),
            (
                tpss,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TGeogPointSeqSet("{[Point(2 2)@2019-09-02]}"),
            ),
        ],
        ids=[
            "Instant-Timestamp",
            "Instant-TsTzSet",
            "Instant-TsTzSpan",
            "Instant-TsTzSpanSet",
            "Instant-True",
            "Instant-Point(2,2)",
            "Discrete Sequence-Timestamp",
            "Discrete Sequence-TsTzSet",
            "Discrete Sequence-TsTzSpan",
            "Discrete Sequence-TsTzSpanSet",
            "Discrete Sequence-True",
            "Discrete Sequence-Point(2,2)",
            "Sequence-Timestamp",
            "Sequence-TsTzSet",
            "Sequence-TsTzSpan",
            "Sequence-TsTzSpanSet",
            "Sequence-True",
            "Sequence-Point(2,2)",
            "SequenceSet-Timestamp",
            "SequenceSet-TsTzSet",
            "SequenceSet-TsTzSpan",
            "SequenceSet-TsTzSpanSet",
            "SequenceSet-True",
            "SequenceSet-Point(2,2)",
        ],
    )
    def test_at(self, temporal, restrictor, expected):
        assert _restrict(temporal, "at", restrictor) == expected

    @pytest.mark.parametrize(
        "temporal, restrictor, expected",
        [
            (tpi, timestamp, None),
            (tpi, timestamp_set, None),
            (tpi, tstzspan, None),
            (tpi, tstzspan_set, None),
            (tpi, shapely.set_srid(shapely.Point(1, 1), 4326), None),
            (
                tpi,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TGeogPointInst("Point(1 1)@2019-09-01"),
            ),
            (tpds, timestamp, TGeogPointSeq("{Point(2 2)@2019-09-02}")),
            (tpds, timestamp_set, TGeogPointSeq("{Point(2 2)@2019-09-02}")),
            (tpds, tstzspan, None),
            (tpds, tstzspan_set, None),
            (
                tpds,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TGeogPointSeq("{Point(2 2)@2019-09-02}"),
            ),
            (
                tpds,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TGeogPointSeq("{Point(1 1)@2019-09-01}"),
            ),
            (
                tps,
                timestamp,
                TGeogPointSeqSet("{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tps,
                timestamp_set,
                TGeogPointSeqSet("{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (tps, tstzspan, None),
            (tps, tstzspan_set, None),
            (
                tps,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TGeogPointSeqSet("{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tps,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TGeogPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02)}"),
            ),
            (
                tpss,
                timestamp,
                TGeogPointSeqSet(
                    "{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
            (
                tpss,
                timestamp_set,
                TGeogPointSeqSet(
                    "{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],(Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
            (
                tpss,
                tstzspan,
                TGeogPointSeqSet("{[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"),
            ),
            (tpss, tstzspan_set, None),
            (
                tpss,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TGeogPointSeqSet("{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tpss,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02),[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
        ],
        ids=[
            "Instant-Timestamp",
            "Instant-TsTzSet",
            "Instant-TsTzSpan",
            "Instant-TsTzSpanSet",
            "Instant-Point(1,1)",
            "Instant-Point(2,2)",
            "Discrete Sequence-Timestamp",
            "Discrete Sequence-TsTzSet",
            "Discrete Sequence-TsTzSpan",
            "Discrete Sequence-TsTzSpanSet",
            "Discrete Sequence-Point(1,1)",
            "Discrete Sequence-Point(2,2)",
            "Sequence-Timestamp",
            "Sequence-TsTzSet",
            "Sequence-TsTzSpan",
            "Sequence-TsTzSpanSet",
            "Sequence-Point(1,1)",
            "Sequence-Point(2,2)",
            "SequenceSet-Timestamp",
            "SequenceSet-TsTzSet",
            "SequenceSet-TsTzSpan",
            "SequenceSet-TsTzSpanSet",
            "SequenceSet-Point(1,1)",
            "SequenceSet-Point(2,2)",
        ],
    )
    def test_minus(self, temporal, restrictor, expected):
        assert _restrict(temporal, "minus", restrictor) == expected

    @pytest.mark.parametrize(
        "temporal, restrictor",
        [
            (tpi, timestamp),
            (tpi, timestamp_set),
            (tpi, tstzspan),
            (tpi, tstzspan_set),
            (tpi, shapely.set_srid(shapely.Point(1, 1), 4326)),
            (tpi, shapely.set_srid(shapely.Point(2, 2), 4326)),
            (tpds, timestamp),
            (tpds, timestamp_set),
            (tpds, tstzspan),
            (tpds, tstzspan_set),
            (tpds, shapely.set_srid(shapely.Point(1, 1), 4326)),
            (tpds, shapely.set_srid(shapely.Point(2, 2), 4326)),
            (tps, timestamp),
            (tps, timestamp_set),
            (tps, tstzspan),
            (tps, tstzspan_set),
            (tps, shapely.set_srid(shapely.Point(1, 1), 4326)),
            (tps, shapely.set_srid(shapely.Point(2, 2), 4326)),
            (tpss, timestamp),
            (tpss, timestamp_set),
            (tpss, tstzspan),
            (tpss, tstzspan_set),
            (tpss, shapely.set_srid(shapely.Point(1, 1), 4326)),
            (tpss, shapely.set_srid(shapely.Point(2, 2), 4326)),
        ],
        ids=[
            "Instant-Timestamp",
            "Instant-TsTzSet",
            "Instant-TsTzSpan",
            "Instant-TsTzSpanSet",
            "Instant-Point(1,1)",
            "Instant-Point(2,2)",
            "Discrete Sequence-Timestamp",
            "Discrete Sequence-TsTzSet",
            "Discrete Sequence-TsTzSpan",
            "Discrete Sequence-TsTzSpanSet",
            "Discrete Sequence-Point(1,1)",
            "Discrete Sequence-Point(2,2)",
            "Sequence-Timestamp",
            "Sequence-TsTzSet",
            "Sequence-TsTzSpan",
            "Sequence-TsTzSpanSet",
            "Sequence-Point(1,1)",
            "Sequence-Point(2,2)",
            "SequenceSet-Timestamp",
            "SequenceSet-TsTzSet",
            "SequenceSet-TsTzSpan",
            "SequenceSet-TsTzSpanSet",
            "SequenceSet-Point(1,1)",
            "SequenceSet-Point(2,2)",
        ],
    )
    def test_at_minus(self, temporal, restrictor):
        assert (
            TGeogPoint.merge_array(
                [
                    r
                    for r in (_restrict(temporal, "at", restrictor), _restrict(temporal, "minus", restrictor))
                    if r is not None
                ]
            )
            == temporal
        )

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tpds, tps, tpss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_min_max_restrictors_raise(self, temporal):
        for restrict in (temporal.at_min, temporal.at_max, temporal.minus_min, temporal.minus_max):
            with pytest.raises(MeosInvalidArgTypeException):
                restrict()


class TestTGeogPointEverSpatialOperations(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal",
        [
            tpi,
            tpds,
            tps,
            tpss,
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_ever_withindist_intersects(self, temporal):
        assert temporal.e_dwithin(Point(1, 1), 1)
        print("Hey")
        assert temporal.e_dwithin(TGeogPointInst("Point(1 1)@2019-09-01"), 1)
        print("Hey")
        assert temporal.ever_intersects(Point(1, 1))
        print("Hey")
        assert temporal.ever_intersects(TGeogPointInst("Point(1 1)@2019-09-01"))
        print("Hey")


class TestTGeogPointDistanceOperations(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, Point(1, 1), TFloatInst("0@2019-09-01")),
            (tpds, Point(1, 1), TFloatSeq("{0@2019-09-01, 156876.149@2019-09-02}")),
            (tps, Point(1, 1), TFloatSeq("[0@2019-09-01, 156876.149@2019-09-02]")),
            (
                tpss,
                Point(1, 1),
                TFloatSeqSet("{[0@2019-09-01, 156876.149@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
            ),
            (tpi, STBox("GEODSTBOX X((1,1),(1,1))").to_geometry(), TFloatInst("0@2019-09-01")),
            (
                tpds,
                STBox("GEODSTBOX X((1,1),(1,1))").to_geometry(),
                TFloatSeq("{0@2019-09-01, 156876.149@2019-09-02}"),
            ),
            (
                tps,
                STBox("GEODSTBOX X((1,1),(1,1))").to_geometry(),
                TFloatSeq("[0@2019-09-01, 156876.149@2019-09-02]"),
            ),
            (
                tpss,
                STBox("GEODSTBOX X((1,1),(1,1))").to_geometry(),
                TFloatSeqSet("{[0@2019-09-01, 156876.149@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
            ),
            (tpi, TGeogPointInst("Point(1 1)@2019-09-01"), TFloatInst("0@2019-09-01")),
            (
                tpds,
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-02}"),
                TFloatSeq("{0@2019-09-01, 156876.149@2019-09-02}"),
            ),
            (
                tps,
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]"),
                TFloatSeq("[0@2019-09-01, 156876.149@2019-09-02]"),
            ),
            (
                tpss,
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
                TFloatSeqSet("{[0@2019-09-01, 156876.149@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant Geo",
            "Discrete Sequence Geo",
            "Sequence Geo",
            "SequenceSet Geo",
            "Instant STBox",
            "Discrete Sequence STBox",
            "Sequence STBox",
            "SequenceSet STBox",
            "Instant TPoint",
            "Discrete Sequence TPoint",
            "Sequence TPoint",
            "SequenceSet TPoint",
        ],
    )
    def test_distance(self, temporal, argument, expected):
        assert temporal.t_distance(argument).round(3) == expected
        assert round(temporal.nad(argument), 3) == 0.0

    @pytest.mark.parametrize(
        "temporal, argument",
        [
            (tpi, Point(1, 1)),
            (tpds, Point(1, 1)),
            (tps, Point(1, 1)),
            (tpss, Point(1, 1)),
            (tpi, TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpds, TGeogPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-02}")),
            (tps, TGeogPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]")),
            (
                tpss,
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
        ],
        ids=[
            "Instant Geo",
            "Discrete Sequence Geo",
            "Sequence Geo",
            "SequenceSet Geo",
            "Instant TPoint",
            "Discrete Sequence TPoint",
            "Sequence TPoint",
            "SequenceSet TPoint",
        ],
    )
    def test_nearest_approach_instant(self, temporal, argument):
        assert temporal.nai(argument) == TGeogPointInst("Point(1 1)@2019-09-01")

    @pytest.mark.parametrize(
        "temporal, argument",
        [
            (tpi, Point(1, 1)),
            (tpds, Point(1, 1)),
            (tps, Point(1, 1)),
            (tpss, Point(1, 1)),
            (tpi, TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpds, TGeogPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-02}")),
            (tps, TGeogPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]")),
            (
                tpss,
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
        ],
        ids=[
            "Instant Geo",
            "Discrete Sequence Geo",
            "Sequence Geo",
            "SequenceSet Geo",
            "Instant TPoint",
            "Discrete Sequence TPoint",
            "Sequence TPoint",
            "SequenceSet TPoint",
        ],
    )
    def test_shortest_line(self, temporal, argument):
        assert temporal.shortest_line(argument) == LineString([(1, 1), (1, 1)])


class TestTGeogPointSimilarityFunctions(TestTGeogPoint):
    tfi = TGeogPointInst("Point(1 1)@2019-09-01")
    tfds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tfs = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tfss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tfi, TGeogPointInst("Point(3 3)@2019-09-02"), 313705.45),
            (tfds, TGeogPointInst("Point(3 3)@2019-09-03"), 313705.45),
            (tfs, TGeogPointInst("Point(3 3)@2019-09-03"), 313705.45),
            (tfss, TGeogPointInst("Point(3 3)@2019-09-08"), 313705.45),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_frechet_distance(self, temporal, argument, expected):
        assert round(temporal.frechet_distance(argument), 2) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tfi, TGeogPointInst("Point(3 3)@2019-09-02"), 313705.45),
            (tfds, TGeogPointInst("Point(3 3)@2019-09-03"), 470534.77),
            (tfs, TGeogPointInst("Point(3 3)@2019-09-03"), 470534.77),
            (tfss, TGeogPointInst("Point(3 3)@2019-09-08"), 1097945.67),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_dyntimewarp_distance(self, temporal, argument, expected):
        assert round(temporal.dyn_time_warp_distance(argument), 2) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tfi, TGeogPointInst("Point(3 3)@2019-09-02"), 313705.45),
            (tfds, TGeogPointInst("Point(3 3)@2019-09-03"), 313705.45),
            (tfs, TGeogPointInst("Point(3 3)@2019-09-03"), 313705.45),
            (tfss, TGeogPointInst("Point(3 3)@2019-09-08"), 313705.45),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_hausdorff_distance(self, temporal, argument, expected):
        assert round(temporal.hausdorff_distance(argument), 2) == expected


class TestTGeogPointSplitOperations(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [TGeogPointInst("Point(1 1)@2019-09-01")]),
            (tpds, [TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")]),
            (tps, [TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")]),
            (
                tpss,
                [
                    TGeogPointSeqSet("{[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02]}"),
                    TGeogPointSeqSet("{[POINT(1 1)@2019-09-03, POINT(1 1)@2019-09-05)}"),
                    TGeogPointSeqSet("{[POINT(1 1)@2019-09-05]}"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time_split(self, temporal, expected):
        fragments = [row.temp for row in temporal.time_split(timedelta(days=2), "2019-09-01")]
        assert fragments == expected

    @pytest.mark.parametrize(
        "temporal, duration, expected",
        [
            (tpi, timedelta(days=1), [TGeogPointInst("Point(1 1)@2019-09-01")]),
            (
                tpds,
                timedelta(hours=12),
                [
                    TGeogPointSeq("{Point(1 1)@2019-09-01}"),
                    TGeogPointSeq("{Point(2 2)@2019-09-02}"),
                ],
            ),
            (
                tps,
                timedelta(hours=12),
                [
                    TGeogPointSeq("[POINT(1 1)@2019-09-01, POINT(1.5 1.5)@2019-09-01 12:00)"),
                    TGeogPointSeq("[POINT(1.5 1.5)@2019-09-01 12:00, POINT(2 2)@2019-09-02)"),
                    TGeogPointSeq("[POINT(2 2)@2019-09-02]"),
                ],
            ),
            (
                tpss,
                timedelta(days=2),
                [
                    TGeogPointSeqSet("{[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02]}"),
                    TGeogPointSeqSet("{[POINT(1 1)@2019-09-03, POINT(1 1)@2019-09-05)}"),
                    TGeogPointSeqSet("{[POINT(1 1)@2019-09-05]}"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time_split_n(self, temporal, duration, expected):
        fragments = [row.temp for row in temporal.time_split(duration, temporal.start_timestamptz())]
        rounded = [frag.round(1) for frag in fragments]
        assert rounded == expected


class TestTGeogPointComparisons(TestTGeogPoint):
    tp = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    other = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    def test_eq(self):
        _ = self.tp == self.other

    def test_ne(self):
        _ = self.tp != self.other

    def test_lt(self):
        _ = self.tp < self.other

    def test_le(self):
        _ = self.tp <= self.other

    def test_gt(self):
        _ = self.tp > self.other

    def test_ge(self):
        _ = self.tp >= self.other


class TestTGeogPointEverAlwaysComparisons(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02], [Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, shapely.set_srid(shapely.Point(1, 1), 4326), True),
            (tpi, shapely.set_srid(shapely.Point(2, 2), 4326), False),
            (tpds, shapely.set_srid(shapely.Point(1, 1), 4326), False),
            (tpds, shapely.set_srid(shapely.Point(2, 2), 4326), False),
            (tps, shapely.set_srid(shapely.Point(1, 1), 4326), False),
            (tps, shapely.set_srid(shapely.Point(2, 2), 4326), False),
            (tpss, shapely.set_srid(shapely.Point(1, 1), 4326), False),
            (tpss, shapely.set_srid(shapely.Point(2, 2), 4326), False),
        ],
        ids=[
            "Instant Point(1,1)",
            "Instant Point(2,2)",
            "Discrete Sequence Point(1,1)",
            "Discrete Sequence Point(2,2)",
            "Sequence Point(1,1)",
            "Sequence Point(2,2)",
            "SequenceSet Point(1,1)",
            "SequenceSet Point(2,2)",
        ],
    )
    def test_always_equal_ever_not_equal(self, temporal, argument, expected):
        assert temporal.a_equal(argument) == expected
        assert temporal.e_not_equal(argument) == not_(expected)

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, shapely.set_srid(shapely.Point(1, 1), 4326), True),
            (tpi, shapely.set_srid(shapely.Point(2, 2), 4326), False),
            (tpds, shapely.set_srid(shapely.Point(1, 1), 4326), True),
            (tpds, shapely.set_srid(shapely.Point(2, 2), 4326), True),
            (tps, shapely.set_srid(shapely.Point(1, 1), 4326), True),
            (tps, shapely.set_srid(shapely.Point(2, 2), 4326), True),
            (tpss, shapely.set_srid(shapely.Point(1, 1), 4326), True),
            (tpss, shapely.set_srid(shapely.Point(2, 2), 4326), True),
        ],
        ids=[
            "Instant Point(1,1)",
            "Instant Point(2,2)",
            "Discrete Sequence Point(1,1)",
            "Discrete Sequence Point(2,2)",
            "Sequence Point(1,1)",
            "Sequence Point(2,2)",
            "SequenceSet Point(1,1)",
            "SequenceSet Point(2,2)",
        ],
    )
    def test_ever_equal_always_not_equal(self, temporal, argument, expected):
        assert temporal.e_equal(argument) == expected
        assert temporal.a_not_equal(argument) == not_(expected)


class TestTGeogPointTemporalComparisons(TestTGeogPoint):
    tpi = TGeogPointInst("Point(1 1)@2019-09-01")
    tpds = TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeogPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )
    argument = TGeogPointSeq("[Point(2 2)@2019-09-01, Point(1 1)@2019-09-02, Point(1 1)@2019-09-03]")

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TBoolInst("False@2019-09-01")),
            (tpds, TBoolSeq("{False@2019-09-01, False@2019-09-02}")),
            (
                tps,
                TBoolSeqSet(
                    "{[False@2019-09-01, True@2019-09-01 12:00:00+00],(False@2019-09-01 12:00:00+00, False@2019-09-02]}"
                ),
            ),
            (
                tpss,
                TBoolSeqSet(
                    "{[False@2019-09-01, True@2019-09-01 12:00:00+00],"
                    "(False@2019-09-01 12:00:00+00, False@2019-09-02],[True@2019-09-03]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_equal_temporal(self, temporal, expected):
        assert temporal.t_equal(self.argument) == expected
        assert temporal.t_not_equal(self.argument) == expected.t_not()

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (
                tpi,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TBoolInst("True@2019-09-01"),
            ),
            (
                tpds,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TBoolSeq("{True@2019-09-01, False@2019-09-02}"),
            ),
            (
                tps,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TBoolSeqSet("{[True@2019-09-01], (False@2019-09-01, False@2019-09-02]}"),
            ),
            (
                tpss,
                shapely.set_srid(shapely.Point(1, 1), 4326),
                TBoolSeqSet(
                    "{[True@2019-09-01], (False@2019-09-01, False@2019-09-02],[True@2019-09-03, True@2019-09-05]}"
                ),
            ),
            (
                tpi,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TBoolInst("False@2019-09-01"),
            ),
            (
                tpds,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TBoolSeq("{False@2019-09-01, True@2019-09-02}"),
            ),
            (
                tps,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TBoolSeq("[False@2019-09-01, True@2019-09-02]"),
            ),
            (
                tpss,
                shapely.set_srid(shapely.Point(2, 2), 4326),
                TBoolSeqSet("{[False@2019-09-01, True@2019-09-02],[False@2019-09-03, False@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant Point(1,1)",
            "Discrete Sequence Point(1,1)",
            "Sequence Point(1,1)",
            "SequenceSet Point(1,1)",
            "Instant Point(2,2)",
            "Discrete Sequence Point(2,2)",
            "Sequence Point(2,2)",
            "SequenceSet Point(2,2)",
        ],
    )
    def test_temporal_equal_point(self, temporal, argument, expected):
        assert temporal.t_equal(argument) == expected
        assert temporal.t_not_equal(argument) == expected.t_not()
