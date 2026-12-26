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

import json
import math
from copy import copy
from datetime import datetime, timedelta, timezone
from operator import not_

import numpy as np
import pytest
from pymeos_cffi import (
    MeosException,
    MeosInvalidArgTypeException,
    MeosInvalidArgValueException,
    geo_as_geojson,
    geo_to_gserialized,
)
from shapely import GeometryCollection, LineString, MultiPoint, Point, Polygon

from pymeos import (
    FloatSpan,
    GeometrySet,
    STBox,
    TBoolInst,
    TBoolSeq,
    TBoolSeqSet,
    TFloatInst,
    TFloatSeq,
    TFloatSeqSet,
    TGeo,
    TGeogPoint,
    TGeogPointInst,
    TGeogPointSeq,
    TGeogPointSeqSet,
    TGeomPoint,
    TGeomPointInst,
    TGeomPointSeq,
    TGeomPointSeqSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)
from pymeos.io import to_dataframe
from tests.conftest import TestPyMEOS


class TestTGeomPoint(TestPyMEOS):
    pass


class TestTGeomPointConstructors(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    tpi3d = TGeomPointInst("Point(1 1 1)@2019-09-01")
    tpds3d = TGeomPointSeq("{Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02}")
    tps3d = TGeomPointSeq("[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02]")
    tpss3d = TGeomPointSeqSet(
        "{[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02],[Point(1 1 1)@2019-09-03, Point(1 1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "source, type, interpolation",
        [
            (TFloatInst("1.5@2019-09-01"), TGeomPointInst, "None"),
            (
                TFloatSeq("{1.5@2019-09-01, 0.5@2019-09-02}"),
                TGeomPointSeq,
                "Discrete",
            ),
            (
                TFloatSeq("[1.5@2019-09-01, 0.5@2019-09-02]"),
                TGeomPointSeq,
                "Linear",
            ),
            (
                TFloatSeqSet("{[1.5@2019-09-01, 0.5@2019-09-02],[1.5@2019-09-03, 1.5@2019-09-05]}"),
                TGeomPointSeqSet,
                "Linear",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_base_constructor(self, source, type, interpolation):
        tp = TGeomPoint.from_base_temp(Point(1, 1), source)
        assert isinstance(tp, type)
        assert tp.interp() == interpolation

    @pytest.mark.parametrize(
        "source, type, interpolation",
        [
            (datetime(2000, 1, 1), TGeomPointInst, "None"),
            (
                TsTzSet("{2019-09-01, 2019-09-02}"),
                TGeomPointSeq,
                "Discrete",
            ),
            (
                TsTzSpan("[2019-09-01, 2019-09-02]"),
                TGeomPointSeq,
                "Linear",
            ),
            (
                TsTzSpanSet("{[2019-09-01, 2019-09-02],[2019-09-03, 2019-09-05]}"),
                TGeomPointSeqSet,
                "Linear",
            ),
        ],
        ids=["Instant", "Sequence", "Discrete Sequence", "SequenceSet"],
    )
    def test_from_base_time_constructor(self, source, type, interpolation):
        make = {
            datetime: lambda v, t: TGeomPoint.make(v, t),
            TsTzSet: lambda v, t: TGeomPoint.from_base_tstzset(v, t),
            TsTzSpan: lambda v, t: TGeomPoint.from_base_tstzspan(v, t, interpolation),
            TsTzSpanSet: lambda v, t: TGeomPoint.from_base_tstzspanset(v, t, interpolation),
        }[source.__class__]
        tp = make(Point(1, 1), source)
        assert isinstance(tp, type)
        assert tp.interp() == interpolation

    @pytest.mark.parametrize(
        "source, type, interpolation, expected",
        [
            (
                "Point(1 1)@2019-09-01",
                TGeomPointInst,
                "None",
                "POINT(1 1)@2019-09-01 00:00:00+00",
            ),
            (
                "{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}",
                TGeomPointSeq,
                "Discrete",
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00}",
            ),
            (
                "[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]",
                TGeomPointSeq,
                "Linear",
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]",
            ),
            (
                "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}",
                TGeomPointSeqSet,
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
                "[Point(1 1)@2019-09-01, Point(1.25 1.25)@2019-09-02, Point(1.5 1.5)@2019-09-03, Point(2 2)@2019-09-05]",
                TGeomPointSeq,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-05 00:00:00+00]",
            ),
            (
                "{[Point(1 1)@2019-09-01, Point(1.25 1.25)@2019-09-02, Point(1.5 1.5)@2019-09-03, Point(2 2)@2019-09-05],"
                "[Point(1 1)@2019-09-07, Point(1 1)@2019-09-08, Point(1 1)@2019-09-09]}",
                TGeomPointSeqSet,
                "{[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-05 00:00:00+00], "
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
        # The class makes a geometry, as tgeogpoint_test.py's
        # #test_value_timestamp_instant_constructor checks the geography of TGeogPointInst
        tpi = TGeomPointInst.make(value, timestamp)
        assert str(tpi) == "POINT(1 1)@2019-09-01 00:00:00+00"
        assert isinstance(tpi, TGeomPointInst)
        assert tpi.srid() == 0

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
                    TGeomPointInst("Point(1 1)@2019-09-01"),
                    TGeomPointInst("Point(2 2)@2019-09-03"),
                ],
                "Discrete",
                False,
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00}",
            ),
            (
                [
                    TGeomPointInst("Point(1 1)@2019-09-01"),
                    TGeomPointInst("Point(2 2)@2019-09-03"),
                ],
                "Linear",
                False,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00]",
            ),
            (
                ["Point(1 1)@2019-09-01", TGeomPointInst("Point(2 2)@2019-09-03")],
                "Discrete",
                False,
                "{POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00}",
            ),
            (
                ["Point(1 1)@2019-09-01", TGeomPointInst("Point(2 2)@2019-09-03")],
                "Linear",
                False,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00]",
            ),
            (
                [
                    "Point(1 1)@2019-09-01",
                    "Point(1.5 1.5)@2019-09-02",
                    "Point(2 2)@2019-09-03",
                ],
                "Linear",
                True,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00]",
            ),
            (
                [
                    TGeomPointInst("Point(1 1)@2019-09-01"),
                    TGeomPointInst("Point(1.5 1.5)@2019-09-02"),
                    TGeomPointInst("Point(2 2)@2019-09-03"),
                ],
                "Linear",
                True,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00]",
            ),
            (
                [
                    "Point(1 1)@2019-09-01",
                    "Point(1.5 1.5)@2019-09-02",
                    TGeomPointInst("Point(2 2)@2019-09-03"),
                ],
                "Linear",
                True,
                "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-03 00:00:00+00]",
            ),
        ],
        ids=[
            "String Discrete",
            "String Linear",
            "TGeomPointInst Discrete",
            "TGeomPointInst Linear",
            "Mixed Discrete",
            "Mixed Linear",
            "String Linear Normalized",
            "TGeomPointInst Linear Normalized",
            "Mixed Linear Normalized",
        ],
    )
    def test_instant_list_sequence_constructor(self, list, interpolation, normalize, expected):
        instants = [TGeomPointInst(x) if isinstance(x, str) else x for x in list]
        tps = TGeomPointSeq.make(instants, True, True, interpolation, normalize)
        assert str(tps) == expected
        assert tps.interp() == interpolation

    @pytest.mark.parametrize(
        "params, result",
        [
            (
                (
                    [
                        TGeomPointInst("POINT(1 1)@2000-01-01"),
                        TGeomPointInst("POINT(5 5)@2000-01-02"),
                        TGeomPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Step",
                    None,
                ),
                TGeomPointSeqSet("Interp=Step;{[POINT(1 1)@2000-01-01, POINT(5 5)@2000-01-02, POINT(6 6)@2000-01-05]}"),
            ),
            (
                (
                    [
                        TGeomPointInst("POINT(1 1)@2000-01-01"),
                        TGeomPointInst("POINT(5 5)@2000-01-02"),
                        TGeomPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Step",
                    None,
                    2.0,
                ),
                TGeomPointSeqSet(
                    "Interp=Step;{[POINT(1 1)@2000-01-01], [POINT(5 5)@2000-01-02, POINT(6 6)@2000-01-05]}"
                ),
            ),
            (
                (
                    [
                        TGeomPointInst("POINT(1 1)@2000-01-01"),
                        TGeomPointInst("POINT(5 5)@2000-01-02"),
                        TGeomPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Step",
                    timedelta(days=2),
                ),
                TGeomPointSeqSet(
                    "Interp=Step;{[POINT(1 1)@2000-01-01, POINT(5 5)@2000-01-02], [POINT(6 6)@2000-01-05]}"
                ),
            ),
            (
                (
                    [
                        TGeomPointInst("POINT(1 1)@2000-01-01"),
                        TGeomPointInst("POINT(5 5)@2000-01-02"),
                        TGeomPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Step",
                    timedelta(days=2),
                    2.0,
                ),
                TGeomPointSeqSet(
                    "Interp=Step;{[POINT(1 1)@2000-01-01], [POINT(5 5)@2000-01-02], [POINT(6 6)@2000-01-05]}"
                ),
            ),
            (
                (
                    [
                        TGeomPointInst("POINT(1 1)@2000-01-01"),
                        TGeomPointInst("POINT(5 5)@2000-01-02"),
                        TGeomPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Linear",
                    None,
                ),
                TGeomPointSeqSet("{[POINT(1 1)@2000-01-01, POINT(5 5)@2000-01-02, POINT(6 6)@2000-01-05]}"),
            ),
            (
                (
                    [
                        TGeomPointInst("POINT(1 1)@2000-01-01"),
                        TGeomPointInst("POINT(5 5)@2000-01-02"),
                        TGeomPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Linear",
                    None,
                    2.0,
                ),
                TGeomPointSeqSet("{[POINT(1 1)@2000-01-01], [POINT(5 5)@2000-01-02, POINT(6 6)@2000-01-05]}"),
            ),
            (
                (
                    [
                        TGeomPointInst("POINT(1 1)@2000-01-01"),
                        TGeomPointInst("POINT(5 5)@2000-01-02"),
                        TGeomPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Linear",
                    timedelta(days=2),
                ),
                TGeomPointSeqSet("{[POINT(1 1)@2000-01-01, POINT(5 5)@2000-01-02], [POINT(6 6)@2000-01-05]}"),
            ),
            (
                (
                    [
                        TGeomPointInst("POINT(1 1)@2000-01-01"),
                        TGeomPointInst("POINT(5 5)@2000-01-02"),
                        TGeomPointInst("POINT(6 6)@2000-01-05"),
                    ],
                    "Linear",
                    timedelta(days=2),
                    2.0,
                ),
                TGeomPointSeqSet("{[POINT(1 1)@2000-01-01], [POINT(5 5)@2000-01-02], [POINT(6 6)@2000-01-05]}"),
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
        if len(params) == 3:
            params = (*params, 0.0)
        assert TGeomPointSeqSet.make_gaps(*params) == result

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
            TGeomPointInst.make("POINT(1 1)", "2000-01-01"),
            TGeomPointInst.make("POINT(5 5)", "2000-01-02"),
            TGeomPointInst.make("POINT(6 6)", "2000-01-03"),
        ]
        with pytest.raises(MeosException):
            TGeomPointSeqSet.make_gaps(instants, **params)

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

    # The from_arrays tests check the constructor against the text form, as
    # #test_from_as_constructor checks the other constructors.
    def test_from_arrays_constructor(self):
        tp = TGeomPointSeq.make_coords(
            np.array([0.1, 0.2, 0.3]).tolist(),
            np.array([1, 2, 3]).tolist(),
            None,
            [
                datetime(2019, 9, 1, tzinfo=timezone.utc),
                datetime(2019, 9, 2, tzinfo=timezone.utc),
                datetime(2019, 9, 3, tzinfo=timezone.utc),
            ],
            0,
            False,
            True,
            True,
            "Linear",
            True,
        )
        assert isinstance(tp, TGeomPointSeq)
        assert tp == TGeomPointSeq(
            "[POINT(0.1 1)@2019-09-01 00:00:00+00, POINT(0.2 2)@2019-09-02 00:00:00+00, "
            "POINT(0.3 3)@2019-09-03 00:00:00+00]"
        )

    def test_from_arrays_constructor_3d_stepwise(self):
        tp = TGeomPointSeq.make_coords(
            [1, 2],
            [1, 2],
            [1, 2],
            [datetime(2019, 9, 1, tzinfo=timezone.utc), datetime(2019, 9, 2, tzinfo=timezone.utc)],
            5676,
            False,
            True,
            True,
            "Step",
            True,
        )
        assert tp == TGeomPointSeq(
            "SRID=5676;Interp=Step;[POINT Z(1 1 1)@2019-09-01 00:00:00+00, POINT Z(2 2 2)@2019-09-02 00:00:00+00]"
        )

    def test_from_arrays_constructor_unequal_lengths(self):
        with pytest.raises(ValueError):
            TGeomPointSeq.make_coords(
                [1, 2], [1, 2], None, [datetime(2019, 9, 1, tzinfo=timezone.utc)], 0, False, True, False, "Linear", True
            )


class TestTGeomPointOutputs(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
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
            (tpi, "TGeomPointInst(POINT(1 1)@2019-09-01 00:00:00+00)"),
            (
                tpds,
                "TGeomPointSeq({POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00})",
            ),
            (
                tps,
                "TGeomPointSeq([POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00])",
            ),
            (
                tpss,
                "TGeomPointSeqSet({[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00], "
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
        assert temporal.as_ewkt() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, "01280001000000000000F03F000000000000F03F00A01E4E71340200"),
            (
                tpds,
                "012800060200000003000000000000F03F000000000000F03F00A01E4E71340200"
                "000000000000004000000000000000400000F66B85340200",
            ),
            (
                tps,
                "0128000E0200000003000000000000F03F000000000000F03F00A01E4E71340200"
                "000000000000004000000000000000400000F66B85340200",
            ),
            (
                tpss,
                "0128000F020000000200000003000000000000F03F000"
                "000000000F03F00A01E4E7134020000000000000000400"
                "0000000000000400000F66B853402000200000003000000"
                "000000F03F000000000000F03F0060CD8999340200000000000000F03F000000000000F03F00207CC5C1340200",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_as_hexwkb(self, temporal, expected):
        assert temporal == TGeomPoint.from_hexwkb(temporal.as_hexwkb())

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, '{"type":"Point","bbox":[1,1,1,1],"coordinates":[1,1]}'),
            (
                tpds,
                '{"type":"MultiPoint","bbox":[1,1,2,2],"coordinates":[[1,1],[2,2]]}',
            ),
            (
                tps,
                '{"type":"LineString","bbox":[1,1,2,2],"coordinates":[[1,1],[2,2]]}',
            ),
            (
                tpss,
                '{"type":"GeometryCollection","bbox":[1,1,2,2],'
                '"geometries":[{"type":"Point","coordinates":[1,1]},{"type":"LineString","coordinates":[[1,1],[2,2]]}]}',
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_as_geojson(self, temporal, expected):
        # Compared as JSON, as the tests of MobilityDB compare it as jsonb: the box reads [1,1,1,1]
        # in a MEOS that writes it as PostGIS 3.6.5 does and [1.00,1.00,1.00,1.00] in one before
        geojson = geo_as_geojson(geo_to_gserialized(temporal.trajectory(), False), 1, 2, None)
        assert json.loads(geojson) == json.loads(expected)

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (
                tpi,
                "{\n"
                '  "type": "MovingPoint",\n'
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
        assert temporal.as_mfjson(option=1, flags=3, maxdd=6) == expected


class TestTGeomPointTemporalAccessors(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )
    tpi3d = TGeomPointInst("Point(1 1 1)@2019-09-01")
    tpds3d = TGeomPointSeq("{Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02}")
    tps3d = TGeomPointSeq("[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02]")
    tpss3d = TGeomPointSeqSet(
        "{[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02],[Point(1 1 1)@2019-09-03, Point(1 1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, STBox("STBOX XT(((1,1),(1,1)),[2019-09-01, 2019-09-01])")),
            (tpds, STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")),
            (tps, STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")),
            (tpss, STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-05])")),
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
            (tpds, TGeomPointInst("Point(2 2)@2019-09-02")),
            (tps, TGeomPointInst("Point(2 2)@2019-09-02")),
            (tpss, TGeomPointInst("Point(1 1)@2019-09-05")),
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
            (tpds, TGeomPointInst("Point(2 2)@2019-09-02")),
            (tps, TGeomPointInst("Point(2 2)@2019-09-02")),
            (tpss, TGeomPointInst("Point(2 2)@2019-09-02")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_max_instant(self, temporal, expected):
        assert temporal.max_instant() == expected

    @pytest.mark.parametrize(
        "temporal, n, expected",
        [
            (tpi, 0, tpi),
            (tpds, 1, TGeomPointInst("Point(2 2)@2019-09-02")),
            (tps, 1, TGeomPointInst("Point(2 2)@2019-09-02")),
            (tpss, 2, TGeomPointInst("Point(1 1)@2019-09-03")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_instant_n(self, temporal, n, expected):
        assert temporal.instant_n(n + 1) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [tpi]),
            (tpds, [tpi, TGeomPointInst("Point(2 2)@2019-09-02")]),
            (tps, [tpi, TGeomPointInst("Point(2 2)@2019-09-02")]),
            (
                tpss,
                [
                    tpi,
                    TGeomPointInst("Point(2 2)@2019-09-02"),
                    TGeomPointInst("Point(1 1)@2019-09-03"),
                    TGeomPointInst("Point(1 1)@2019-09-05"),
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
            (tpi, 0, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tpds, 1, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tps, 1, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tpss, 2, datetime(year=2019, month=9, day=3, tzinfo=timezone.utc)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_timestamp_n(self, temporal, n, expected):
        assert temporal.timestamptz_n(n + 1) == expected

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
                    TGeomPointSeq("[Point(1 1)@2019-09-01]"),
                    TGeomPointSeq("[Point(2 2)@2019-09-02]"),
                ],
            ),
            (tps, [TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")]),
            (
                tpss,
                [
                    TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                    TGeomPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]"),
                ],
            ),
        ],
        ids=["Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_segments(self, temporal, expected):
        assert temporal.segments() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, 1946086145),
            (tpds, 3487914108),
            (tps, 3487914108),
            (tpss, 3231770531),
        ],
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
        tpss1 = TGeomPointSeqSet(
            "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],"
            "[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05], [Point(3 3)@2019-09-06]}"
        )
        assert tpss1.num_sequences() == 3
        assert tpss1.start_sequence() == TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
        assert tpss1.end_sequence() == TGeomPointSeq("[Point(3 3)@2019-09-06]")
        assert tpss1.sequence_n(2) == TGeomPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]")
        assert tpss1.sequences() == [
            TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            TGeomPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]"),
            TGeomPointSeq("[Point(3 3)@2019-09-06]"),
        ]


class TestTGeomPointTPointAccessors(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )
    tpi3d = TGeomPointInst("Point(1 1 1)@2019-09-01")
    tpds3d = TGeomPointSeq("{Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02}")
    tps3d = TGeomPointSeq("[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02]")
    tpss3d = TGeomPointSeqSet(
        "{[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02],[Point(1 1 1)@2019-09-03, Point(1 1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, 0),
            (tpds, 0),
            (tps, math.sqrt(2)),
            (tpss, math.sqrt(2)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_length(self, temporal, expected):
        assert temporal.length() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TFloatInst("0@2019-09-01")),
            (tpds, TFloatSeq("{0@2019-09-01, 0@2019-09-02}")),
            (tps, TFloatSeq("[0@2019-09-01, 1.4142135623730951@2019-09-02]")),
            (
                tpss,
                TFloatSeqSet(
                    "{[0@2019-09-01, 1.4142135623730951@2019-09-02],"
                    "[1.4142135623730951@2019-09-03, 1.4142135623730951@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_cumulative_length(self, temporal, expected):
        # A derived double, compared at 12 decimals, as MobilityDB's tests bound one.
        assert temporal.cumulative_length().round(12) == expected.round(12)

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (
                tps,
                TFloatSeq("Interp=Step;[1.4142135623730951@2019-09-01, 1.4142135623730951@2019-09-02]")
                .t_div(3600)
                .t_div(24),
            ),
            (
                tpss,
                TFloatSeqSet(
                    "Interp=Step;{[1.4142135623730951@2019-09-01, 1.4142135623730951@2019-09-02],"
                    "[0@2019-09-03, 0@2019-09-05]}"
                )
                .t_div(3600)
                .t_div(24),
            ),
        ],
        ids=["Sequence", "SequenceSet"],
    )
    def test_speed(self, temporal, expected):
        # A derived double, compared at 12 decimals, as MobilityDB's tests bound one.
        assert temporal.speed().round(12) == expected.round(12)

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tpds],
        ids=["Instant", "Discrete Sequence"],
    )
    def test_speed_raises(self, temporal):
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
            (tpi, [STBox("STBOX XT(((1,1),(1,1)),[2019-09-01, 2019-09-01])")]),
            (
                tpds,
                [
                    STBox("STBOX XT(((1,1),(1,1)),[2019-09-01, 2019-09-01])"),
                    STBox("STBOX XT(((2,2),(2,2)),[2019-09-02, 2019-09-02])"),
                ],
            ),
            (tps, [STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")]),
            (
                tpss,
                [
                    STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])"),
                    STBox("STBOX XT(((1,1),(1,1)),[2019-09-03, 2019-09-05])"),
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
            (tpi, TFloatInst("45@2019-09-01")),
            (tpds, TFloatSeq("{45@2019-09-01,45@2019-09-02}")),
            (tps, TFloatSeq("[45@2019-09-01,45@2019-09-02]")),
            (
                tpss,
                TFloatSeqSet("{[45@2019-09-01,45@2019-09-02],[45@2019-09-03,45@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_bearing(self, temporal, expected):
        assert temporal.bearing(Point(3, 3)).degrees() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, None),
            (tpds, 45),
            (tps, 45),
            (tpss, None),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_direction(self, temporal, expected):
        res = temporal.direction()
        result = np.rad2deg(res) if res is not None else None
        assert result == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, None),
            (tpds, None),
            (tps, TFloatSeqSet("Interp=Step;{[45@2019-09-01,45@2019-09-02]}")),
            (tpss, TFloatSeqSet("Interp=Step;{[45@2019-09-01,45@2019-09-02]}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_azimuth(self, temporal, expected):
        res = temporal.azimuth()
        result = res.degrees() if res is not None else None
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
        [
            (tpi, Point(1, 1)),
            (tpds, Point(1.5, 1.5)),
            (tps, Point(1.5, 1.5)),
            (tpss, Point(1.166666666666667, 1.166666666666667)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time_weighted_centroid(self, temporal, expected):
        assert temporal.tw_centroid() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, 0),
            (tpds, 0),
            (tps, 0),
            (tpss, 0),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_srid(self, temporal, expected):
        assert temporal.srid() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, 5676),
            (tpds, 5676),
            (tps, 5676),
            (tpss, 5676),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_set_srid(self, temporal, expected):
        assert temporal.set_srid(5676).srid() == expected


class TestTGeomPointConversions(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TGeogPointInst("Point(1 1)@2019-09-01")),
            (tpds, TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")),
            (tps, TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")),
            (
                tpss,
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_geographic(self, temporal, expected):
        assert temporal.to_tgeogpoint() == expected

    @pytest.mark.parametrize(
        "temporal, expected_points",
        [
            (TGeomPointInst("SRID=4326;Point(1 1)@2019-09-01"), [(1, 1)]),
            (TGeomPointSeq("SRID=4326;{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"), [(1, 1), (2, 2)]),
            (TGeomPointSeq("SRID=4326;[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"), [(1, 1), (2, 2)]),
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
        assert temporal.to_dataframe().equals(df)

    def test_to_dataframe_sequence_set(self):
        """A sequence set, which #test_to_dataframe leaves out, indexed by its sequence and the time."""
        gpd = pytest.importorskip("geopandas")
        temporal = TGeomPointSeqSet(
            "SRID=4326;{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
        )
        df = temporal.to_dataframe()
        assert isinstance(df, gpd.GeoDataFrame)
        assert list(df.index.names) == ["sequence", "time"]
        assert list(df.index.get_level_values("sequence")) == [1, 1, 2, 2]
        assert [(p.x, p.y) for p in df.geometry] == [(1, 1), (2, 2), (1, 1), (1, 1)]
        assert df.crs.to_epsg() == 4326

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, Point(1, 1)),
            (tpds, MultiPoint([(1, 1), (2, 2)])),
            (tps, LineString([(1, 1), (2, 2)])),
            (tpss, GeometryCollection([Point(1, 1), LineString([(1, 1), (2, 2)])])),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_shapely_geometry(self, temporal, expected):
        assert temporal.trajectory() == expected


class TestTGeomPointTransformations(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    tps_d = TGeomPointSeq("[Point(1 1)@2019-09-01]")
    tpss_d = TGeomPointSeqSet("{[Point(1 1)@2019-09-01],[Point(2 2)@2019-09-03]}")
    tps_s = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]")
    tpss_s = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],[Point(2 2)@2019-09-03, Point(2 2)@2019-09-05]}"
    )
    tps_l = TGeomPointSeq("Interp=Step;[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss_l = TGeomPointSeqSet(
        "Interp=Step;{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (TGeomPointInst("Point(1 1)@2019-09-01"), tpi),
            (TGeomPointSeq("{Point(1 1)@2019-09-01}"), tpi),
            (TGeomPointSeq("[Point(1 1)@2019-09-01]"), tpi),
            (TGeomPointSeqSet("{[Point(1 1)@2019-09-01]}"), tpi),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_instant(self, temporal, expected):
        temp = temporal.as_tinstant()
        assert isinstance(temp, TGeomPointInst)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (
                TGeomPointInst("Point(1 1)@2019-09-01"),
                "Linear",
                TGeomPointSeq("[Point(1 1)@2019-09-01]"),
            ),
            (
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
                "Discrete",
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                "Linear",
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
            (
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
                "Linear",
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_sequence(self, temporal, interpolation, expected):
        temp = temporal.as_tsequence(interpolation)
        assert isinstance(temp, TGeomPointSeq)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (
                TGeomPointInst("Point(1 1)@2019-09-01"),
                "Linear",
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01]}"),
            ),
            (
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
                "Linear",
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01], [Point(2 2)@2019-09-02]}"),
            ),
            (
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                "Linear",
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
                "Linear",
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_sequenceset(self, temporal, interpolation, expected):
        temp = temporal.as_tsequenceset(interpolation)
        assert isinstance(temp, TGeomPointSeqSet)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (tpi, "Discrete", TGeomPointSeq("{Point(1 1)@2019-09-01}")),
            (tpds, "Discrete", tpds),
            (tps_d, "Discrete", TGeomPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tpss_d,
                "Discrete",
                TGeomPointSeq("{Point(1 1)@2019-09-01,Point(2 2)@2019-09-03}"),
            ),
            (
                tpi,
                "Step",
                TGeomPointSeq("Interp=Step;[Point(1 1)@2019-09-01]"),
            ),
            (
                tpds,
                "Step",
                TGeomPointSeqSet("Interp=Step;{[Point(1 1)@2019-09-01], [Point(2 2)@2019-09-02]}"),
            ),
            (
                tps_s,
                "Step",
                TGeomPointSeq("Interp=Step;[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]"),
            ),
            (
                tpss_s,
                "Step",
                TGeomPointSeqSet(
                    "Interp=Step;{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],"
                    "[Point(2 2)@2019-09-03, Point(2 2)@2019-09-05]}"
                ),
            ),
            (tpi, "Linear", TGeomPointSeq("[Point(1 1)@2019-09-01]")),
            (
                tpds,
                "Linear",
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01], [Point(2 2)@2019-09-02]}"),
            ),
            (
                tps_l,
                "Linear",
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02), [Point(2 2)@2019-09-02]}"),
            ),
            (
                tpss_l,
                "Linear",
                TGeomPointSeqSet(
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
            (tpi, timedelta(days=4), TGeomPointInst("Point(1 1)@2019-09-05")),
            (tpi, timedelta(days=-4), TGeomPointInst("Point(1 1)@2019-08-28")),
            (tpi, timedelta(hours=2), TGeomPointInst("Point(1 1)@2019-09-01 02:00:00")),
            (
                tpi,
                timedelta(hours=-2),
                TGeomPointInst("Point(1 1)@2019-08-31 22:00:00"),
            ),
            (
                tpds,
                timedelta(days=4),
                TGeomPointSeq("{Point(1 1)@2019-09-05, Point(2 2)@2019-09-06}"),
            ),
            (
                tpds,
                timedelta(days=-4),
                TGeomPointSeq("{Point(1 1)@2019-08-28, Point(2 2)@2019-08-29}"),
            ),
            (
                tpds,
                timedelta(hours=2),
                TGeomPointSeq("{Point(1 1)@2019-09-01 02:00:00, Point(2 2)@2019-09-02 02:00:00}"),
            ),
            (
                tpds,
                timedelta(hours=-2),
                TGeomPointSeq("{Point(1 1)@2019-08-31 22:00:00, Point(2 2)@2019-09-01 22:00:00}"),
            ),
            (
                tps,
                timedelta(days=4),
                TGeomPointSeq("[Point(1 1)@2019-09-05, Point(2 2)@2019-09-06]"),
            ),
            (
                tps,
                timedelta(days=-4),
                TGeomPointSeq("[Point(1 1)@2019-08-28, Point(2 2)@2019-08-29]"),
            ),
            (
                tps,
                timedelta(hours=2),
                TGeomPointSeq("[Point(1 1)@2019-09-01 02:00:00, Point(2 2)@2019-09-02 02:00:00]"),
            ),
            (
                tps,
                timedelta(hours=-2),
                TGeomPointSeq("[Point(1 1)@2019-08-31 22:00:00, Point(2 2)@2019-09-01 22:00:00]"),
            ),
            (
                tpss,
                timedelta(days=4),
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-05, Point(2 2)@2019-09-06],[Point(1 1)@2019-09-07, Point(1 1)@2019-09-09]}"
                ),
            ),
            (
                tpss,
                timedelta(days=-4),
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-08-28, Point(2 2)@2019-08-29],[Point(1 1)@2019-08-30, Point(1 1)@2019-09-01]}"
                ),
            ),
            (
                tpss,
                timedelta(hours=2),
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-01 02:00:00, Point(2 2)@2019-09-02 02:00:00],"
                    "[Point(1 1)@2019-09-03 02:00:00, Point(1 1)@2019-09-05 02:00:00]}"
                ),
            ),
            (
                tpss,
                timedelta(hours=-2),
                TGeomPointSeqSet(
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
            (tpi, timedelta(days=4), TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpi, timedelta(hours=2), TGeomPointInst("Point(1 1)@2019-09-01")),
            (
                tpds,
                timedelta(days=4),
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-05}"),
            ),
            (
                tpds,
                timedelta(hours=2),
                TGeomPointSeq("{Point(1 1)@2019-09-01 00:00:00, Point(2 2)@2019-09-01 02:00:00}"),
            ),
            (
                tps,
                timedelta(days=4),
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-05]"),
            ),
            (
                tps,
                timedelta(hours=2),
                TGeomPointSeq("[Point(1 1)@2019-09-01 00:00:00, Point(2 2)@2019-09-01 02:00:00]"),
            ),
            (
                tpss,
                timedelta(days=4),
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
            (
                tpss,
                timedelta(hours=2),
                TGeomPointSeqSet(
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
        assert self.tpss.shift_scale_time(timedelta(days=4), timedelta(hours=2)) == TGeomPointSeqSet(
            "{[Point(1 1)@2019-09-05 00:00:00, Point(2 2)@2019-09-05 00:30:00],"
            "[Point(1 1)@2019-09-05 01:00:00, Point(1 1)@2019-09-05 02:00:00]}"
        )

    @pytest.mark.parametrize(
        "tpoint, delta, expected",
        [
            (tpi, timedelta(days=4), TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpi, timedelta(hours=12), TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpds, timedelta(days=4), TGeomPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tpds,
                timedelta(hours=12),
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (tps, timedelta(days=4), TGeomPointSeq("[Point(1 1)@2019-09-01]")),
            (
                tps,
                timedelta(hours=12),
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
            (
                tpss,
                timedelta(days=4),
                TGeomPointSeq("{Point(1 1)@2019-09-01,Point(1 1)@2019-09-05}"),
            ),
            (
                tpss,
                timedelta(hours=12),
                TGeomPointSeqSet(
                    "{[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00], "
                    "[POINT(1 1)@2019-09-03 00:00:00+00, POINT(1 1)@2019-09-05 00:00:00+00]}"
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
        assert tpoint.tsample(delta, "2019-09-01", tpoint.interp()) == expected

    @pytest.mark.parametrize(
        "tpoint, delta, expected",
        [
            (tps, timedelta(days=4), None),
            (tps, timedelta(hours=12), None),
            (tpss, timedelta(days=4), None),
            (
                tpss,
                timedelta(hours=12),
                TGeomPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]"),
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
                TGeomPointInst("Point(1.123456789 1.123456789)@2019-09-01"),
                TGeomPointInst("Point(1.12 1.12)@2019-09-01"),
            ),
            (
                TGeomPointSeq("{Point(1.123456789 1.123456789)@2019-09-01,Point(2.123456789 2.123456789)@2019-09-02}"),
                TGeomPointSeq("{Point(1.12 1.12)@2019-09-01,Point(2.12 2.12)@2019-09-02}"),
            ),
            (
                TGeomPointSeq("[Point(1.123456789 1.123456789)@2019-09-01,Point(2.123456789 2.123456789)@2019-09-02]"),
                TGeomPointSeq("[Point(1.12 1.12)@2019-09-01,Point(2.12 2.12)@2019-09-02]"),
            ),
            (
                TGeomPointSeqSet(
                    "{[Point(1.123456789 1.123456789)@2019-09-01,"
                    "Point(2.123456789 2.123456789)@2019-09-02],"
                    "[Point(1.123456789 1.123456789)@2019-09-03,"
                    "Point(1.123456789 1.123456789)@2019-09-05]}"
                ),
                TGeomPointSeqSet(
                    "{[Point(1.12 1.12)@2019-09-01,Point(2.12 2.12)@2019-09-02],"
                    "[Point(1.12 1.12)@2019-09-03,Point(1.12 1.12)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_round(self, temporal, expected):
        assert temporal.round(maxdd=2)

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [tpi]),
            (tpds, [tpds]),
            (tps, [tps]),
            (
                tpss,
                [
                    TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                    TGeomPointSeq("[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_make_simple(self, temporal, expected):
        assert temporal.make_simple() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (
                TGeomPointInst("SRID=4326;Point(2.05455 41.62840)@2019-09-01"),
                TGeomPointInst("SRID=2062;Point(1077794.3091235077 796037.0089003219)@2019-09-01"),
            ),
            (
                TGeomPointSeq("SRID=4326;{Point(2.05455 41.62840)@2019-09-01,Point(1.63164 41.41622)@2019-09-02}"),
                TGeomPointSeq(
                    "SRID=2062;{Point(1077794.3091235077 796037.0089003219)@2019-09-01,Point(1044050.9767668848 770349.6009306419)@2019-09-02}"
                ),
            ),
            (
                TGeomPointSeq("SRID=4326;[Point(2.05455 41.62840)@2019-09-01,Point(1.63164 41.41622)@2019-09-02]"),
                TGeomPointSeq(
                    "SRID=2062;[Point(1077794.3091235077 796037.0089003219)@2019-09-01,Point(1044050.9767668848 770349.6009306419)@2019-09-02]"
                ),
            ),
            (
                TGeomPointSeqSet(
                    "SRID=4326;{[Point(2.05455 41.62840)@2019-09-01,"
                    "Point(1.63164 41.41622)@2019-09-02],"
                    "[Point(1.74064 41.48158)@2019-09-03,"
                    "Point(2.54287 41.70331)@2019-09-05]}"
                ),
                TGeomPointSeqSet(
                    "SRID=2062;{[Point(1077794.3091235077 796037.0089003219)@2019-09-01,Point(1044050.9767668848 770349.6009306419)@2019-09-02],"
                    "[Point(1052698.1755408798 778137.4310070301)@2019-09-03,Point(1117783.9536644723 807058.9808454381)@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_transform(self, temporal, expected):
        srid = 2062
        transformed = temporal.transform(srid)

        assert transformed.round(5) == expected.round(5)
        assert transformed.srid() == srid


class TestTGeomPointModifications(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, sequence, expected",
        [
            (
                tpi,
                TGeomPointSeq("{Point(1 1)@2019-09-03}"),
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-03}"),
            ),
            (
                tpds,
                TGeomPointSeq("{Point(1 1)@2019-09-03}"),
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03}"),
            ),
            (
                tps,
                TGeomPointSeq("[Point(1 1)@2019-09-03]"),
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03]}"),
            ),
            (
                tpss,
                TGeomPointSeq("[Point(1 1)@2019-09-06]"),
                TGeomPointSeqSet(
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
                TGeomPointInst("Point(2 2)@2019-09-01"),
                TGeomPointInst("Point(2 2)@2019-09-01"),
            ),
            (
                tpds,
                TGeomPointInst("Point(2 2)@2019-09-01"),
                TGeomPointSeq("{Point(2 2)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (
                tps,
                TGeomPointInst("Point(2 2)@2019-09-01"),
                TGeomPointSeqSet("{[Point(2 2)@2019-09-01], (Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tpss,
                TGeomPointInst("Point(2 2)@2019-09-01"),
                TGeomPointSeqSet(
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
                TGeomPointSeq("{Point(2 2)@2019-09-02}"),
            ),
            (
                tps,
                datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                TGeomPointSeq("[Point(2 2)@2019-09-02]"),
            ),
            (
                tpss,
                datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                TGeomPointSeqSet("{[Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"),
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
                TGeomPointInst("Point(1 1)@2019-09-02"),
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]"),
            ),
            (
                tpds,
                TGeomPointInst("Point(1 1)@2019-09-03"),
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03}"),
            ),
            (
                tps,
                TGeomPointInst("Point(1 1)@2019-09-03"),
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03]"),
            ),
            (
                tpss,
                TGeomPointInst("Point(1 1)@2019-09-06"),
                TGeomPointSeqSet(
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
                TGeomPointSeq("{Point(1 1)@2019-09-03}"),
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02, Point(1 1)@2019-09-03}"),
            ),
            (
                tps,
                TGeomPointSeq("[Point(1 1)@2019-09-03]"),
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02], [Point(1 1)@2019-09-03]}"),
            ),
            (
                tpss,
                TGeomPointSeq("[Point(1 1)@2019-09-06]"),
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05],[Point(1 1)@2019-09-06]}"
                ),
            ),
        ],
        ids=["Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_append_sequence(self, temporal, sequence, expected):
        assert temporal.append_tsequence(sequence) == expected


class TestTGeomPointRestrictors(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    timestamp = datetime(2019, 9, 1)
    timestamp_set = TsTzSet("{2019-09-01, 2019-09-03}")
    tstzspan = TsTzSpan("[2019-09-01, 2019-09-02]")
    tstzspan_set = TsTzSpanSet("{[2019-09-01, 2019-09-02],[2019-09-03, 2019-09-05]}")

    @staticmethod
    def _at(temporal, restrictor):
        return {
            datetime: temporal.at_timestamptz,
            TsTzSet: temporal.at_tstzset,
            TsTzSpan: temporal.at_tstzspan,
            TsTzSpanSet: temporal.at_tstzspanset,
            Point: temporal.at_value,
        }[type(restrictor)](restrictor)

    @staticmethod
    def _minus(temporal, restrictor):
        return {
            datetime: temporal.minus_timestamptz,
            TsTzSet: temporal.minus_tstzset,
            TsTzSpan: temporal.minus_tstzspan,
            TsTzSpanSet: temporal.minus_tstzspanset,
            Point: temporal.minus_value,
        }[type(restrictor)](restrictor)

    @pytest.mark.parametrize(
        "temporal, restrictor, expected",
        [
            (tpi, timestamp, TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpi, timestamp_set, TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpi, tstzspan, TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpi, tstzspan_set, TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpi, Point(1, 1), TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpi, Point(2, 2), None),
            (tpds, timestamp, TGeomPointSeq("{Point(1 1)@2019-09-01}")),
            (tpds, timestamp_set, TGeomPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tpds,
                tstzspan,
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (
                tpds,
                tstzspan_set,
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
            ),
            (tpds, Point(1, 1), TGeomPointSeq("{Point(1 1)@2019-09-01}")),
            (tpds, Point(2, 2), TGeomPointSeq("{Point(2 2)@2019-09-02}")),
            (tps, timestamp, TGeomPointSeq("[Point(1 1)@2019-09-01]")),
            (tps, timestamp_set, TGeomPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tps,
                tstzspan,
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
            (
                tps,
                tstzspan_set,
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
            ),
            (tps, Point(1, 1), TGeomPointSeq("[Point(1 1)@2019-09-01]")),
            (tps, Point(2, 2), TGeomPointSeq("[Point(2 2)@2019-09-02]")),
            (tpss, timestamp, TGeomPointSeq("[Point(1 1)@2019-09-01]")),
            (
                tpss,
                timestamp_set,
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-03}"),
            ),
            (
                tpss,
                tstzspan,
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tpss,
                tstzspan_set,
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
            (
                tpss,
                Point(1, 1),
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"),
            ),
            (tpss, Point(2, 2), TGeomPointSeqSet("{[Point(2 2)@2019-09-02]}")),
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
        assert self._at(temporal, restrictor) == expected

    @pytest.mark.parametrize(
        "temporal, restrictor, expected",
        [
            (tpi, timestamp, None),
            (tpi, timestamp_set, None),
            (tpi, tstzspan, None),
            (tpi, tstzspan_set, None),
            (tpi, Point(1, 1), None),
            (tpi, Point(2, 2), TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpds, timestamp, TGeomPointSeq("{Point(2 2)@2019-09-02}")),
            (tpds, timestamp_set, TGeomPointSeq("{Point(2 2)@2019-09-02}")),
            (tpds, tstzspan, None),
            (tpds, tstzspan_set, None),
            (tpds, Point(1, 1), TGeomPointSeq("{Point(2 2)@2019-09-02}")),
            (tpds, Point(2, 2), TGeomPointSeq("{Point(1 1)@2019-09-01}")),
            (
                tps,
                timestamp,
                TGeomPointSeqSet("{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tps,
                timestamp_set,
                TGeomPointSeqSet("{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (tps, tstzspan, None),
            (tps, tstzspan_set, None),
            (
                tps,
                Point(1, 1),
                TGeomPointSeqSet("{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tps,
                Point(2, 2),
                TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02)}"),
            ),
            (
                tpss,
                timestamp,
                TGeomPointSeqSet(
                    "{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
            (
                tpss,
                timestamp_set,
                TGeomPointSeqSet(
                    "{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],(Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
            ),
            (
                tpss,
                tstzspan,
                TGeomPointSeqSet("{[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"),
            ),
            (tpss, tstzspan_set, None),
            (
                tpss,
                Point(1, 1),
                TGeomPointSeqSet("{(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]}"),
            ),
            (
                tpss,
                Point(2, 2),
                TGeomPointSeqSet(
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
        assert self._minus(temporal, restrictor) == expected

    @pytest.mark.parametrize(
        "temporal, restrictor",
        [
            (tpi, timestamp),
            (tpi, timestamp_set),
            (tpi, tstzspan),
            (tpi, tstzspan_set),
            (tpi, Point(1, 1)),
            (tpi, Point(2, 2)),
            (tpds, timestamp),
            (tpds, timestamp_set),
            (tpds, tstzspan),
            (tpds, tstzspan_set),
            (tpds, Point(1, 1)),
            (tpds, Point(2, 2)),
            (tps, timestamp),
            (tps, timestamp_set),
            (tps, tstzspan),
            (tps, tstzspan_set),
            (tps, Point(1, 1)),
            (tps, Point(2, 2)),
            (tpss, timestamp),
            (tpss, timestamp_set),
            (tpss, tstzspan),
            (tpss, tstzspan_set),
            (tpss, Point(1, 1)),
            (tpss, Point(2, 2)),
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
        at, minus = self._at(temporal, restrictor), self._minus(temporal, restrictor)
        merged = at.merge(minus) if at is not None else minus.merge(None)
        assert merged == temporal

    @pytest.mark.parametrize(
        "temporal",
        [tpi, tpds, tps, tpss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_min_max_restrictors_raise(self, temporal):
        for restrict in (temporal.at_min, temporal.at_max, temporal.minus_min, temporal.minus_max):
            with pytest.raises(MeosInvalidArgTypeException):
                restrict()


class TestTGeomPointTopologicalFunctions(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02], [Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (
                tpi,
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                True,
            ),
            (tpds, TGeomPointInst("Point(1 1)@2019-09-03"), False),
            (tpds, TGeomPointSeq("{Point(1 1)@2019-09-01}"), True),
            (tps, TGeomPointInst("Point(1 1)@2019-09-03"), False),
            (tps, TGeomPointSeq("{Point(1 1)@2019-09-01}"), True),
            (tpss, TGeomPointInst("Point(1 1)@2019-09-08"), False),
            (tpss, TGeomPointSeq("{Point(1 1)@2019-09-01}"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_adjacent(self, temporal, argument, expected):
        assert temporal.adjacent(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (
                tpi,
                TGeomPointSeq("(Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                True,
            ),
            (tpds, TGeomPointInst("Point(1 1)@2019-09-03"), False),
            (
                tpds,
                TGeomPointSeq("(Point(1 1)@2019-09-02, Point(2 2)@2019-09-03]"),
                True,
            ),
            (tps, TGeomPointInst("Point(1 1)@2019-09-03"), False),
            (
                tps,
                TGeomPointSeq("(Point(1 1)@2019-09-02, Point(2 2)@2019-09-03]"),
                True,
            ),
            (tpss, TGeomPointInst("Point(1 1)@2019-09-08"), False),
            (
                tpss,
                TGeomPointSeq("(Point(1 1)@2019-09-05, Point(2 2)@2019-09-06]"),
                True,
            ),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_temporally_adjacent(self, temporal, argument, expected):
        assert temporal.adjacent(argument.to_tstzspan()) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (tpi, TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-02]"), True),
            (tpds, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (
                tpds,
                TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-02]"),
                True,
            ),
            (tps, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (tps, TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-05]"), True),
            (tpss, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (
                tpss,
                TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-05]"),
                True,
            ),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_contained_in_contains(self, temporal, argument, expected):
        assert temporal.contained(argument) == expected
        assert argument.contains(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (tpi, TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-02]"), True),
            (tpds, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (
                tpds,
                TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-02]"),
                True,
            ),
            (tps, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (tps, TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-05]"), True),
            (tpss, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (
                tpss,
                TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-05]"),
                True,
            ),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_temporally_contained_in_contains(self, temporal, argument, expected):
        assert temporal.contained(argument.to_tstzspan()) == expected
        assert argument.contains(temporal.to_tstzspan()) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(1 1)@2019-09-02"), False),
            (tpi, TGeomPointSeq("[Point(1 1)@2019-09-01]"), True),
            (tpds, TGeomPointInst("Point(3 3)@2019-09-02"), False),
            (
                tpds,
                TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-02]"),
                True,
            ),
            (tps, TGeomPointInst("Point(3 3)@2019-09-02"), False),
            (tps, TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-02]"), True),
            (tpss, TGeomPointInst("Point(3 3)@2019-09-02"), False),
            (
                tpss,
                TGeomPointSeq("[Point(1 1)@2019-09-01,Point(2 2)@2019-09-05]"),
                True,
            ),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_overlaps_is_same(self, temporal, argument, expected):
        assert temporal.overlaps(argument) == expected
        assert temporal.same(argument) == expected


class TestTGeomPointPositionFunctions(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02], [Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    tpi3d = TGeomPointInst("Point(1 1 1)@2019-09-01")
    tpds3d = TGeomPointSeq("{Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02}")
    tps3d = TGeomPointSeq("[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02]")
    tpss3d = TGeomPointSeqSet(
        "{[Point(1 1 1)@2019-09-01, Point(2 2 2)@2019-09-02],[Point(1 1 1)@2019-09-03, Point(1 1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(1 1)@2019-09-01"), False),
            (tpi, TGeomPointInst("Point(1 1)@2019-10-01"), True),
            (tpds, TGeomPointInst("Point(1 1)@2019-09-01"), False),
            (tpds, TGeomPointInst("Point(1 1)@2019-10-01"), True),
            (tps, TGeomPointInst("Point(1 1)@2019-09-01"), False),
            (tps, TGeomPointInst("Point(1 1)@2019-10-01"), True),
            (tpss, TGeomPointInst("Point(1 1)@2019-09-01"), False),
            (tpss, TGeomPointInst("Point(1 1)@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_before_after(self, temporal, argument, expected):
        assert temporal.before(argument) == expected
        assert argument.after(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(1 1)@2019-08-01"), False),
            (tpi, TGeomPointInst("Point(1 1)@2019-10-01"), True),
            (tpds, TGeomPointInst("Point(1 1)@2019-08-01"), False),
            (tpds, TGeomPointInst("Point(1 1)@2019-10-01"), True),
            (tps, TGeomPointInst("Point(1 1)@2019-08-01"), False),
            (tps, TGeomPointInst("Point(1 1)@2019-10-01"), True),
            (tpss, TGeomPointInst("Point(1 1)@2019-08-01"), False),
            (tpss, TGeomPointInst("Point(1 1)@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_over_or_before(self, temporal, argument, expected):
        assert temporal.overbefore(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(1 1)@2019-10-01"), False),
            (tpi, TGeomPointInst("Point(1 1)@2019-09-01"), True),
            (tpds, TGeomPointInst("Point(1 1)@2019-10-01"), False),
            (tpds, TGeomPointInst("Point(1 1)@2019-09-01"), True),
            (tps, TGeomPointInst("Point(1 1)@2019-10-01"), False),
            (tps, TGeomPointInst("Point(1 1)@2019-09-01"), True),
            (tpss, TGeomPointInst("Point(1 1)@2019-10-01"), False),
            (tpss, TGeomPointInst("Point(1 1)@2019-09-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_over_or_after(self, temporal, argument, expected):
        assert temporal.overafter(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi3d, TGeomPointInst("Point(1 1 1)@2019-09-01"), False),
            (tpi3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tpds3d, TGeomPointInst("Point(1 1 1)@2019-09-01"), False),
            (tpds3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tps3d, TGeomPointInst("Point(1 1 1)@2019-09-01"), False),
            (tps3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tpss3d, TGeomPointInst("Point(1 1 1)@2019-09-01"), False),
            (tpss3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_left_right_below_above_front_behind(self, temporal, argument, expected):
        assert temporal.left(argument) == expected
        assert argument.right(temporal) == expected
        assert temporal.below(argument) == expected
        assert argument.above(temporal) == expected
        assert temporal.front(argument) == expected
        assert argument.back(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi3d, TGeomPointInst("Point(0 0 0)@2019-09-01"), False),
            (tpi3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tpds3d, TGeomPointInst("Point(1 1 1)@2019-09-01"), False),
            (tpds3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tps3d, TGeomPointInst("Point(1 1 1)@2019-09-01"), False),
            (tps3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tpss3d, TGeomPointInst("Point(1 1 1)@2019-09-01"), False),
            (tpss3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_over_or_left_below_front(self, temporal, argument, expected):
        assert temporal.overleft(argument) == expected
        assert temporal.overbelow(argument) == expected
        assert temporal.overfront(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi3d, TGeomPointInst("Point(0 0 0)@2019-09-01"), False),
            (tpi3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tpds3d, TGeomPointInst("Point(0 0 0)@2019-09-01"), False),
            (tpds3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tps3d, TGeomPointInst("Point(0 0 0)@2019-09-01"), False),
            (tps3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
            (tpss3d, TGeomPointInst("Point(0 0 0)@2019-09-01"), False),
            (tpss3d, TGeomPointInst("Point(3 3 3)@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_over_or_right_above_behind(self, temporal, argument, expected):
        assert argument.overright(temporal) == expected
        assert argument.overabove(temporal) == expected
        assert argument.overback(temporal) == expected


class TestTGeomPointSimilarityFunctions(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02], [Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(2 1)@2019-09-02"), 1.0),
            (tpds, TGeomPointInst("Point(2 1)@2019-09-03"), 1.0),
            (tps, TGeomPointInst("Point(2 1)@2019-09-03"), 1.0),
            (tpss, TGeomPointInst("Point(2 1)@2019-09-08"), 1.0),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_frechet_distance(self, temporal, argument, expected):
        assert temporal.frechet_distance(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(2 1)@2019-09-02"), 1.0),
            (tpds, TGeomPointInst("Point(2 1)@2019-09-03"), 2.0),
            (tps, TGeomPointInst("Point(2 1)@2019-09-03"), 2.0),
            (tpss, TGeomPointInst("Point(2 1)@2019-09-08"), 4.0),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_dyntimewarp_distance(self, temporal, argument, expected):
        assert temporal.dyn_time_warp_distance(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(2 1)@2019-09-02"), 1.0),
            (tpds, TGeomPointInst("Point(2 1)@2019-09-03"), 1.0),
            (tps, TGeomPointInst("Point(2 1)@2019-09-03"), 1.0),
            (tpss, TGeomPointInst("Point(2 1)@2019-09-08"), 1.0),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_hausdorff_distance(self, temporal, argument, expected):
        assert temporal.hausdorff_distance(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(3 3)@2019-09-02"), 2.83),
            (tpds, TGeomPointInst("Point(3 3)@2019-09-03"), 2.83),
            (tps, TGeomPointInst("Point(3 3)@2019-09-03"), 2.83),
            (tpss, TGeomPointInst("Point(3 3)@2019-09-08"), 2.83),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_frechet_distance_round(self, temporal, argument, expected):
        assert round(temporal.frechet_distance(argument), 2) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(3 3)@2019-09-02"), 2.83),
            (tpds, TGeomPointInst("Point(3 3)@2019-09-03"), 4.24),
            (tps, TGeomPointInst("Point(3 3)@2019-09-03"), 4.24),
            (tpss, TGeomPointInst("Point(3 3)@2019-09-08"), 9.9),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_dyntimewarp_distance_round(self, temporal, argument, expected):
        assert round(temporal.dyn_time_warp_distance(argument), 2) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, TGeomPointInst("Point(3 3)@2019-09-02"), 2.83),
            (tpds, TGeomPointInst("Point(3 3)@2019-09-03"), 2.83),
            (tps, TGeomPointInst("Point(3 3)@2019-09-03"), 2.83),
            (tpss, TGeomPointInst("Point(3 3)@2019-09-08"), 2.83),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_hausdorff_distance_round(self, temporal, argument, expected):
        assert round(temporal.hausdorff_distance(argument), 2) == expected


class TestTGeomPointEverSpatialOperations(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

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
    def test_temporal_ever_contained_withindist_intersects(self, temporal, expected):
        assert TGeo.e_contains(Polygon([(0, 0), (0, 2), (2, 2), (2, 0), (0, 0)]), temporal) == expected
        assert TGeo.e_contains(STBox("STBOX X((0,0),(2,2))").to_geo(), temporal) == expected
        assert temporal.e_dwithin(Point(1, 1), 1) == expected
        assert temporal.e_dwithin(TGeomPointInst("Point(1 1)@2019-09-01"), 1) == expected
        assert temporal.ever_intersects(Point(1, 1)) == expected
        assert temporal.ever_intersects(TGeomPointInst("Point(1 1)@2019-09-01")) == expected

    # etouches_tpoint_geo, the function of eTouches(tgeompoint, geometry): a
    # point touches a geometry where it lies on the boundary of the geometry,
    # and Point(1 1) has an empty boundary, so no temporal point touches it,
    # while every value below stands at Point(1 1), a corner of the unit square;
    # two geometries per value, as #test_temporal_ever_contained_withindist_intersects
    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, False),
            (tpds, False),
            (tps, False),
            (tpss, False),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_ever_touches(self, temporal, expected):
        assert temporal.ever_touches(Point(1, 1)) == expected
        assert temporal.ever_touches(Polygon([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)])) is True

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
    def test_temporal_ever_disjoint(self, temporal, expected):
        assert temporal.e_disjoint(Point(3, 3)) == expected
        assert temporal.e_disjoint(TGeomPointInst("Point(3 3)@2019-09-01")) == expected


class TestTGeomPointTemporalSpatialOperations(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TBoolInst("True@2019-09-01")),
            (tpds, TBoolSeq("{True@2019-09-01, False@2019-09-02}")),
            (
                tps,
                TBoolSeqSet("{[True@2019-09-01], (False@2019-09-01, False@2019-09-02]}"),
            ),
            (
                tpss,
                TBoolSeqSet(
                    "{[True@2019-09-01], (False@2019-09-01, False@2019-09-02],[True@2019-09-03, True@2019-09-05]}"
                ),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_intersects_disjoint(self, temporal, expected):
        assert temporal.t_intersects(Point(1, 1)) == expected
        assert temporal.t_disjoint(Point(1, 1)) == expected.t_not()

    # Verify that these results are correct wrt lifting the 9DEM definition of touches
    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TBoolInst("False@2019-09-01")),
            (tpds, TBoolSeq("{False@2019-09-01, False@2019-09-02}")),
            (tps, TBoolSeq("[False@2019-09-01, False@2019-09-02]")),
            (
                tpss,
                TBoolSeqSet("{[False@2019-09-01, False@2019-09-02],[False@2019-09-03, False@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_touches(self, temporal, expected):
        assert temporal.t_touches(Point(1, 1)) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, Point(1, 1), TBoolInst("True@2019-09-01")),
            (tpds, Point(1, 1), TBoolSeq("{True@2019-09-01, True@2019-09-02}")),
            (tps, Point(1, 1), TBoolSeqSet("{[True@2019-09-01, True@2019-09-02]}")),
            (
                tpss,
                Point(1, 1),
                TBoolSeqSet("{[True@2019-09-01, True@2019-09-02],[True@2019-09-03, True@2019-09-05]}"),
            ),
            (
                tpi,
                TGeomPointInst("Point(1 1)@2019-09-01"),
                TBoolInst("True@2019-09-01"),
            ),
            (
                tpds,
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-02}"),
                TBoolSeq("{True@2019-09-01, True@2019-09-02}"),
            ),
            (
                tps,
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]"),
                TBoolSeqSet("{[True@2019-09-01, True@2019-09-02]}"),
            ),
            (
                tpss,
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
                TBoolSeqSet("{[True@2019-09-01, True@2019-09-02],[True@2019-09-03, True@2019-09-05]}"),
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
    def test_temporal_withindist(self, temporal, argument, expected):
        assert temporal.t_dwithin(argument, 2) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, TBoolInst("True@2019-09-01")),
            (tpds, TBoolSeq("{True@2019-09-01, True@2019-09-02}")),
            (tps, TBoolSeqSet("{[True@2019-09-01, True@2019-09-02]}")),
            (
                tpss,
                TBoolSeqSet("{[True@2019-09-01, True@2019-09-02],[True@2019-09-03, True@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_contained(self, temporal, expected):
        assert TGeo.t_contains(Polygon([(0, 0), (0, 3), (3, 3), (3, 0), (0, 0)]), temporal) == expected
        assert TGeo.t_contains(STBox("STBOX X((0,0),(3,3))").to_geo(), temporal) == expected


class TestTGeomPointDistanceOperations(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, Point(1, 1), TFloatInst("0@2019-09-01")),
            (tpds, Point(1, 1), TFloatSeq("{0@2019-09-01, 1.414@2019-09-02}")),
            (tps, Point(1, 1), TFloatSeq("[0@2019-09-01, 1.414@2019-09-02]")),
            (
                tpss,
                Point(1, 1),
                TFloatSeqSet("{[0@2019-09-01, 1.414@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
            ),
            (tpi, STBox("STBOX X((1,1),(1,1))").to_geometry(), TFloatInst("0@2019-09-01")),
            (
                tpds,
                STBox("STBOX X((1,1),(1,1))").to_geometry(),
                TFloatSeq("{0@2019-09-01, 1.414@2019-09-02}"),
            ),
            (
                tps,
                STBox("STBOX X((1,1),(1,1))").to_geometry(),
                TFloatSeq("[0@2019-09-01, 1.414@2019-09-02]"),
            ),
            (
                tpss,
                STBox("STBOX X((1,1),(1,1))").to_geometry(),
                TFloatSeqSet("{[0@2019-09-01, 1.414@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
            ),
            (tpi, TGeomPointInst("Point(1 1)@2019-09-01"), TFloatInst("0@2019-09-01")),
            (
                tpds,
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-02}"),
                TFloatSeq("{0@2019-09-01, 1.414@2019-09-02}"),
            ),
            (
                tps,
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]"),
                TFloatSeq("[0@2019-09-01, 1.414@2019-09-02]"),
            ),
            (
                tpss,
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
                TFloatSeqSet("{[0@2019-09-01, 1.414@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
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
        assert temporal.nad(argument) == 0.0

    @pytest.mark.parametrize(
        "temporal, argument",
        [
            (tpi, Point(1, 1)),
            (tpds, Point(1, 1)),
            (tps, Point(1, 1)),
            (tpss, Point(1, 1)),
            (tpi, TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpds, TGeomPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-02}")),
            (tps, TGeomPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]")),
            (
                tpss,
                TGeomPointSeqSet(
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
        assert temporal.nai(argument) == TGeomPointInst("Point(1 1)@2019-09-01")

    @pytest.mark.parametrize(
        "temporal, argument",
        [
            (tpi, Point(1, 1)),
            (tpds, Point(1, 1)),
            (tps, Point(1, 1)),
            (tpss, Point(1, 1)),
            (tpi, TGeomPointInst("Point(1 1)@2019-09-01")),
            (tpds, TGeomPointSeq("{Point(1 1)@2019-09-01, Point(1 1)@2019-09-02}")),
            (tps, TGeomPointSeq("[Point(1 1)@2019-09-01, Point(1 1)@2019-09-02]")),
            (
                tpss,
                TGeomPointSeqSet(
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


class TestTGeomPointSplitOperations(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [TGeomPointInst("Point(1 1)@2019-09-01")]),
            (tpds, [TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")]),
            (tps, [TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")]),
            (
                tpss,
                [
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02]}"),
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-03, POINT(1 1)@2019-09-05)}"),
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-05]}"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time_split(self, temporal, expected):
        fragments = [row.temp for row in temporal.time_split(timedelta(days=2), "2019-09-01")]
        assert fragments == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [TGeomPointInst("Point(1 1)@2019-09-01")]),
            (
                tpds,
                [
                    TGeomPointSeq("{Point(1 1)@2019-09-01}"),
                    TGeomPointSeq("{Point(2 2)@2019-09-02}"),
                ],
            ),
            (
                tps,
                [
                    TGeomPointSeq("[POINT(1 1)@2019-09-01, POINT(1.5 1.5)@2019-09-01 12:00)"),
                    TGeomPointSeq("[POINT(1.5 1.5)@2019-09-01 12:00, POINT(2 2)@2019-09-02)"),
                    TGeomPointSeq("[POINT(2 2)@2019-09-02]"),
                ],
            ),
            (
                tpss,
                [
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02]}"),
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-03, POINT(1 1)@2019-09-05)}"),
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-05]}"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time_split_n(self, temporal, expected):
        start, end = temporal.start_timestamptz(), temporal.end_timestamptz()
        fragments = [temporal] if start == end else [row.temp for row in temporal.time_split((end - start) / 2, start)]
        assert fragments == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [TGeomPointInst("Point(1 1)@2019-09-01")]),
            (
                tpds,
                [
                    TGeomPointSeq("{Point(1 1)@2019-09-01}"),
                    TGeomPointSeq("{Point(2 2)@2019-09-02}"),
                ],
            ),
            (
                tps,
                [
                    TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02)"),
                    TGeomPointSeq("[Point(2 2)@2019-09-02]"),
                ],
            ),
            (
                tpss,
                [
                    TGeomPointSeqSet(
                        "{[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02),"
                        "[POINT(1 1)@2019-09-03, POINT(1 1)@2019-09-05]}"
                    ),
                    TGeomPointSeqSet("{[POINT(2 2)@2019-09-02]}"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_space_split(self, temporal, expected):
        fragments = [row.tpoint for row in temporal.space_split(1.0, 1.0, 1.0)]
        assert fragments == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tpi, [TGeomPointInst("Point(1 1)@2019-09-01")]),
            (
                tpds,
                [
                    TGeomPointSeq("{Point(1 1)@2019-09-01}"),
                    TGeomPointSeq("{Point(2 2)@2019-09-02}"),
                ],
            ),
            (
                tps,
                [
                    TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02)"),
                    TGeomPointSeq("[Point(2 2)@2019-09-02]"),
                ],
            ),
            (
                tpss,
                [
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02)}"),
                    TGeomPointSeqSet("{[POINT(2 2)@2019-09-02]}"),
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-03, POINT(1 1)@2019-09-05)}"),
                    TGeomPointSeqSet("{[POINT(1 1)@2019-09-05]}"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_space_time_split(self, temporal, expected):
        fragments = [
            row.tpoint for row in temporal.space_time_split(1.0, 1.0, 1.0, timedelta(days=2), torigin="2019-09-01")
        ]
        assert fragments == expected


class TestTGeomPointComparisons(TestTGeomPoint):
    tp = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    other = TGeomPointSeqSet(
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


class TestTGeomPointEverAlwaysComparisons(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02], [Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tpi, Point(1, 1), True),
            (tpi, Point(2, 2), False),
            (tpds, Point(1, 1), False),
            (tpds, Point(2, 2), False),
            (tps, Point(1, 1), False),
            (tps, Point(2, 2), False),
            (tpss, Point(1, 1), False),
            (tpss, Point(2, 2), False),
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
            (tpi, Point(1, 1), True),
            (tpi, Point(2, 2), False),
            (tpds, Point(1, 1), True),
            (tpds, Point(2, 2), True),
            (tps, Point(1, 1), True),
            (tps, Point(2, 2), True),
            (tpss, Point(1, 1), True),
            (tpss, Point(2, 2), True),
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


class TestTGeomPointTemporalComparisons(TestTGeomPoint):
    tpi = TGeomPointInst("Point(1 1)@2019-09-01")
    tpds = TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}")
    tps = TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]")
    tpss = TGeomPointSeqSet(
        "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
    )
    argument = TGeomPointSeq("[Point(2 2)@2019-09-01, Point(1 1)@2019-09-02, Point(1 1)@2019-09-03]")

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
            (tpi, Point(1, 1), TBoolInst("True@2019-09-01")),
            (tpds, Point(1, 1), TBoolSeq("{True@2019-09-01, False@2019-09-02}")),
            (
                tps,
                Point(1, 1),
                TBoolSeqSet("{[True@2019-09-01], (False@2019-09-01, False@2019-09-02]}"),
            ),
            (
                tpss,
                Point(1, 1),
                TBoolSeqSet(
                    "{[True@2019-09-01], (False@2019-09-01, False@2019-09-02],[True@2019-09-03, True@2019-09-05]}"
                ),
            ),
            (tpi, Point(2, 2), TBoolInst("False@2019-09-01")),
            (tpds, Point(2, 2), TBoolSeq("{False@2019-09-01, True@2019-09-02}")),
            (tps, Point(2, 2), TBoolSeq("[False@2019-09-01, True@2019-09-02]")),
            (
                tpss,
                Point(2, 2),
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


class TestTGeomPointGeneratedSurface(TestTGeomPoint):
    tps3d = TGeomPointSeq("[Point(1 1 1)@2019-09-01, Point(1 1 3)@2019-09-03]")

    def test_at_minus_elevation(self):
        assert self.tps3d.at_elevation(FloatSpan("[1.5, 2]")) == TGeomPointSeqSet(
            "{[Point(1 1 1.5)@2019-09-01 12:00:00+00, Point(1 1 2)@2019-09-02]}"
        )
        assert self.tps3d.minus_elevation(FloatSpan("[1.5, 2]")) == TGeomPointSeqSet(
            "{[Point(1 1 1)@2019-09-01, Point(1 1 1.5)@2019-09-01 12:00:00+00),"
            "(Point(1 1 2)@2019-09-02, Point(1 1 3)@2019-09-03]}"
        )

    def test_at_minus_geometry_set(self):
        assert self.tps3d.at_values(GeometrySet("{Point(1 1 2)}")) == TGeomPointSeqSet("{[Point(1 1 2)@2019-09-02]}")
        assert self.tps3d.minus_values(GeometrySet("{Point(1 1 2)}")) == TGeomPointSeqSet(
            "{[Point(1 1 1)@2019-09-01, Point(1 1 2)@2019-09-02), (Point(1 1 2)@2019-09-02, Point(1 1 3)@2019-09-03]}"
        )

    @pytest.mark.parametrize(
        "method",
        ["is_ever_contains", "is_always_contains", "is_ever_covers", "is_always_covers", "covers"],
    )
    def test_no_containment_or_covering_on_points(self, method):
        assert not hasattr(TGeomPoint, method)
        assert not hasattr(TGeogPoint, method)

    def test_geography_point_has_touches(self):
        # The members the catalog admits for a temporal geography point, as
        # #test_no_containment_or_covering_on_points reads the ones it does not
        assert hasattr(TGeogPoint, "t_touches")
        assert hasattr(TGeogPoint, "ever_touches")
        assert hasattr(TGeogPoint, "always_touches")
