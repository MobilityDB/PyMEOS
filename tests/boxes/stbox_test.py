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

import math
from copy import copy
from datetime import datetime, timedelta, timezone

import pytest
import shapely.geometry
from shapely import LineString, Point, Polygon

from pymeos import (
    STBox,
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
from tests.conftest import TestPyMEOS


class TestSTBox(TestPyMEOS):
    pass


class TestSTBoxConstructors(TestSTBox):
    stbx = STBox("STBOX X((1,1),(2,2))")
    stbz = STBox("STBOX Z((1,1,1),(2,2,2))")
    stbt = STBox("STBOX T([2019-09-01,2019-09-02])")
    stbxt = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    stbzt = STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "source, type, expected",
        [
            ("STBox X((1,1),(2,2))", STBox, "STBOX X((1,1),(2,2))"),
            (
                "STBox T([2019-09-01,2019-09-02])",
                STBox,
                "STBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                "STBox XT(((1,1),(2,2)),[2019-09-01,2019-09-02])",
                STBox,
                "STBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
        ],
        ids=["STBox X", "STBox T", "STBox XT"],
    )
    def test_string_constructor(self, source, type, expected):
        stb = type(source)
        assert isinstance(stb, type)
        assert str(stb) == expected

    @pytest.mark.parametrize(
        "geometry, expected",
        [
            (Point(1, 1), "STBOX X((1,1),(1,1))"),
            (LineString([(1, 1), (2, 2)]), "STBOX X((1,1),(2,2))"),
            (
                shapely.set_srid(shapely.Point(1, 1), 5676),
                "SRID=5676;STBOX X((1,1),(1,1))",
            ),
            (
                shapely.set_srid(shapely.LineString([(1, 1), (2, 2)]), 5676),
                "SRID=5676;STBOX X((1,1),(2,2))",
            ),
        ],
        ids=["point", "linestring", "srid point", "srid linestring"],
    )
    def test_from_geometry_constructor(self, geometry, expected):
        stb = STBox.from_geometry(geometry)
        assert isinstance(stb, STBox)
        assert stb.as_ewkt() == expected

    @pytest.mark.parametrize(
        "params, expected",
        [
            ((True, False, False, 0, 0, 2, 1, 3, 0, 0, None), "STBOX X((0,1),(2,3))"),
            ((True, True, False, 0, 0, 2, 1, 3, 10, 12, None), "STBOX Z((0,1,10),(2,3,12))"),
            (
                (True, False, False, 0, 0, 2, 1, 3, 0, 0, TsTzSpan("[2000-01-01, 2000-01-03]")),
                "STBOX XT(((0,1),(2,3)),[2000-01-01 00:00:00+00, 2000-01-03 00:00:00+00])",
            ),
            (
                (True, True, False, 0, 0, 2, 1, 3, 10, 12, TsTzSpan("[2000-01-01, 2000-01-03]")),
                "STBOX ZT(((0,1,10),(2,3,12)),[2000-01-01 00:00:00+00, 2000-01-03 00:00:00+00])",
            ),
        ],
        ids=["XY", "XYZ", "XYT", "XYZT"],
    )
    def test_parameters_constructor(self, params, expected):
        stb = STBox.make(*params)
        assert isinstance(stb, STBox)
        assert str(stb) == expected

    @pytest.mark.parametrize(
        "time, expected",
        [
            (
                STBox.from_timestamptz(datetime(2019, 9, 1)),
                "STBOX T([2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                TsTzSet("{2019-09-01, 2019-09-02}").to_stbox(),
                "STBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TsTzSpan("[2019-09-01, 2019-09-02]").to_stbox(),
                "STBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TsTzSpanSet("{[2019-09-01, 2019-09-02],[2019-09-03, 2019-09-05]}").to_stbox(),
                "STBOX T([2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])",
            ),
        ],
        ids=["Timestamp", "TsTzSet", "TsTzSpan", "TsTzSpanSet"],
    )
    def test_from_time_constructor(self, time, expected):
        stb = time
        assert isinstance(stb, STBox)
        assert str(stb) == expected

    @pytest.mark.parametrize(
        "geometry, time, expected",
        [
            (
                Point(1, 1),
                datetime(2019, 9, 1),
                "STBOX XT(((1,1),(1,1)),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                Point(1, 1),
                TsTzSpan("[2019-09-01, 2019-09-02]"),
                "STBOX XT(((1,1),(1,1)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
        ],
        ids=["geometry-Timestamp", "geometry-TsTzSpan"],
    )
    def test_from_geometry_time_constructor(self, geometry, time, expected):
        if isinstance(time, datetime):
            stb = STBox.from_geo_timestamptz(geometry, time)
        else:
            stb = STBox.from_geo_tstzspan(geometry, time)
        assert isinstance(stb, STBox)
        assert str(stb) == expected

    @pytest.mark.parametrize(
        "tpoint, expected",
        [
            (
                TGeomPointInst("Point(1 1)@2019-09-01"),
                "STBOX XT(((1,1),(1,1)),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
                "STBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                "STBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
                "STBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])",
            ),
            (
                TGeogPointInst("Point(1 1)@2019-09-01"),
                "SRID=4326;GEODSTBOX XT(((1,1),(1,1)),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
                "SRID=4326;GEODSTBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                "SRID=4326;GEODSTBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
                "SRID=4326;GEODSTBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])",
            ),
        ],
        ids=[
            "TGeomPoint Instant",
            "TGeomPoint Discrete Sequence",
            "TGeomPoint Sequence",
            "TGeomPoint Sequence Set",
            "TGeogPoint Instant",
            "TGeogPoint Discrete Sequence",
            "TGeogPoint Sequence",
            "TGeogPoint Sequence Set",
        ],
    )
    def test_from_tpoint_constructor(self, tpoint, expected):
        stb = tpoint.to_stbox()
        assert isinstance(stb, STBox)
        assert stb.as_ewkt() == expected

    @pytest.mark.parametrize(
        "geo, expected",
        [
            (Point(1, 1), "STBOX X((0,0),(2,2))"),
            (LineString([(1, 1), (2, 2)]), "STBOX X((0,0),(3,3))"),
            (
                shapely.set_srid(shapely.Point(1, 1), 5676),
                "SRID=5676;STBOX X((0,0),(2,2))",
            ),
            (
                shapely.set_srid(shapely.LineString([(1, 1), (2, 2)]), 5676),
                "SRID=5676;STBOX X((0,0),(3,3))",
            ),
        ],
        ids=["Point", "Line string", "Geodetic Point", "Geodetic line string"],
    )
    def test_from_geo_expand_space_constructor(self, geo, expected):
        stb = STBox.from_geometry(geo).expand_space(1)
        assert isinstance(stb, STBox)
        assert stb.as_ewkt() == expected

    @pytest.mark.parametrize(
        "tpoint, expected",
        [
            (
                TGeomPointInst("Point(1 1)@2019-09-01"),
                "STBOX XT(((0,0),(2,2)),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                TGeomPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
                "STBOX XT(((0,0),(3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                "STBOX XT(((0,0),(3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TGeomPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
                "STBOX XT(((0,0),(3,3)),[2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])",
            ),
            (
                TGeogPointInst("Point(1 1)@2019-09-01"),
                "SRID=4326;GEODSTBOX XT(((0.999990955,0.999990956),(1.000009045,1.000009044)),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                TGeogPointSeq("{Point(1 1)@2019-09-01, Point(2 2)@2019-09-02}"),
                "SRID=4326;GEODSTBOX XT(((0.999990951,0.999990956),(2.000009049,2.000009044)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02]"),
                "SRID=4326;GEODSTBOX XT(((0.999990951,0.999990956),(2.000009049,2.000009044)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TGeogPointSeqSet(
                    "{[Point(1 1)@2019-09-01, Point(2 2)@2019-09-02],[Point(1 1)@2019-09-03, Point(1 1)@2019-09-05]}"
                ),
                "SRID=4326;GEODSTBOX XT(((0.999990951,0.999990956),(2.000009049,2.000009044)),[2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])",
            ),
        ],
        ids=[
            "TGeomPoint Instant",
            "TGeomPoint Discrete Sequence",
            "TGeomPoint Sequence",
            "TGeomPoint Sequence Set",
            "TGeogPoint Instant",
            "TGeogPoint Discrete Sequence",
            "TGeogPoint Sequence",
            "TGeogPoint Sequence Set",
        ],
    )
    def test_from_tpoint_expand_space_constructor(self, tpoint, expected):
        # The box of a geography expands by metres, the one of a geometry by its units
        stb = tpoint.to_stbox().expand_space(1)
        assert isinstance(stb, STBox)
        assert stb.as_ewkt(9) == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (STBox("STBOX X((1,1),(2,2))"), "STBOX X((0,0),(3,3))"),
            (STBox("STBOX Z((1,1,1),(2,2,2))"), "STBOX Z((0,0,0),(3,3,3))"),
            (
                STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])"),
                "STBOX XT(((0,0),(3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])"),
                "STBOX ZT(((0,0,0),(3,3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox XT", "STBox ZT"],
    )
    def test_from_stbox_expand_space_constructor(self, stbox, expected):
        stb = stbox.expand_space(1)
        assert isinstance(stb, STBox)
        assert str(stb) == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (
                STBox("STBOX X((1,1),(3,3))"),
                [
                    STBox("STBOX X((1,1),(2,2))"),
                    STBox("STBOX X((2,1),(3,2))"),
                    STBox("STBOX X((1,2),(2,3))"),
                    STBox("STBOX X((2,2),(3,3))"),
                ],
            ),
            (
                STBox("STBOX Z((1,1,1),(3,3,3))"),
                [
                    STBox("STBOX Z((1,1,1),(2,2,2))"),
                    STBox("STBOX Z((2,1,1),(3,2,2))"),
                    STBox("STBOX Z((1,2,1),(2,3,2))"),
                    STBox("STBOX Z((2,2,1),(3,3,2))"),
                    STBox("STBOX Z((1,1,2),(2,2,3))"),
                    STBox("STBOX Z((2,1,2),(3,2,3))"),
                    STBox("STBOX Z((1,2,2),(2,3,3))"),
                    STBox("STBOX Z((2,2,2),(3,3,3))"),
                ],
            ),
            (
                STBox("STBOX XT(((1,1),(3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                [
                    STBox("STBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX XT(((2,1),(3,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX XT(((1,2),(2,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX XT(((2,2),(3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                ],
            ),
            (
                STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                [
                    STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX ZT(((2,1,1),(3,2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX ZT(((1,2,1),(2,3,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX ZT(((2,2,1),(3,3,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX ZT(((1,1,2),(2,2,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX ZT(((2,1,2),(3,2,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX ZT(((1,2,2),(2,3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                    STBox("STBOX ZT(((2,2,2),(3,3,3)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
                ],
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox XT", "STBox ZT"],
    )
    def test_from_quad_split_flat(self, stbox, expected):
        stblist = stbox.quad_split()
        assert stblist == expected

    @pytest.mark.parametrize(
        "stbox",
        [stbx, stbz, stbt, stbxt, stbzt],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_from_as_constructor(self, stbox):
        assert stbox == STBox(str(stbox))
        assert stbox == stbox.from_binary(stbox.as_binary())
        assert stbox == stbox.from_hexwkb(stbox.as_hexwkb())

    @pytest.mark.parametrize(
        "stbox",
        [stbx, stbz, stbt, stbxt, stbzt],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_copy_constructor(self, stbox):
        other = copy(stbox)
        assert stbox == other
        assert stbox is not other


class TestSTBoxOutputs(TestSTBox):
    stbx = STBox("STBOX X((1,1),(2,2))")
    stbz = STBox("STBOX Z((1,1,1),(2,2,2))")
    stbt = STBox("STBOX T([2019-09-01,2019-09-02])")
    stbxt = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    stbzt = STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, "STBOX X((1,1),(2,2))"),
            (stbz, "STBOX Z((1,1,1),(2,2,2))"),
            (stbt, "STBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
            (
                stbxt,
                "STBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                stbzt,
                "STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_str(self, stbox, expected):
        assert str(stbox) == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, "STBox(STBOX X((1,1),(2,2)))"),
            (stbz, "STBox(STBOX Z((1,1,1),(2,2,2)))"),
            (stbt, "STBox(STBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00]))"),
            (
                stbxt,
                "STBox(STBOX XT(((1,1),(2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00]))",
            ),
            (
                stbzt,
                "STBox(STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00]))",
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_repr(self, stbox, expected):
        assert repr(stbox) == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (
                stbx,
                "01190001000000000000F03F0000000000000040000000000000F03F0000000000000040",
            ),
            (
                stbz,
                "01190011000000000000F03F0000000000000040000000000000F03F0000000000000040000000000000F03F0000000000000040",
            ),
            (stbt, "0119000227000300A01E4E713402000000F66B85340200"),
            (
                stbxt,
                "0119000327000300A01E4E713402000000F66B85340200000000000000F03F0000000000000040000000000000F03F0000000000000040",
            ),
            (
                stbzt,
                "0119001327000300A01E4E713402000000F66B85340200000000000000F03F0000000000000040000000000000F03F0000000000000040000000000000F03F0000000000000040",
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_as_hexwkb(self, stbox, expected):
        assert stbox.as_hexwkb() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, Polygon([(1, 1), (1, 2), (2, 2), (2, 1), (1, 1)])),
            (stbxt, Polygon([(1, 1), (1, 2), (2, 2), (2, 1), (1, 1)])),
        ],
        ids=["STBox X", "STBox XT"],
    )
    def test_to_geometry(self, stbox, expected):
        stb = stbox.to_geometry()
        assert isinstance(stb, Polygon)
        assert stb == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbt, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (stbxt, TsTzSpan("[2019-09-01, 2019-09-02]")),
        ],
        ids=["STBox X", "STBox XT"],
    )
    def test_to_tstzspan(self, stbox, expected):
        stb = stbox.to_tstzspan()
        assert isinstance(stb, TsTzSpan)
        assert stb == expected


class TestSTBoxAccessors(TestSTBox):
    stbx = STBox("STBOX X((1,1),(2,2))")
    stbz = STBox("STBOX Z((1,1,1),(2,2,2))")
    stbt = STBox("STBOX T([2019-09-01,2019-09-02])")
    stbxt = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    stbzt = STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")

    gstbx = STBox("GEODSTBOX X((1,1),(2,2))")
    gstbz = STBox("GEODSTBOX Z((1,1,1),(2,2,2))")
    gstbt = STBox("GEODSTBOX T([2019-09-01,2019-09-02])")
    gstbxt = STBox("GEODSTBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    gstbzt = STBox("GEODSTBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "stbox, expected",
        [(stbx, True), (stbz, True), (stbt, False), (stbxt, True), (stbzt, True)],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_has_xy(self, stbox, expected):
        assert stbox.has_x() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [(stbx, False), (stbz, True), (stbt, False), (stbxt, False), (stbzt, True)],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_has_z(self, stbox, expected):
        assert stbox.has_z() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [(stbx, False), (stbz, False), (stbt, True), (stbxt, True), (stbzt, True)],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_has_t(self, stbox, expected):
        assert stbox.has_t() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, False),
            (stbz, False),
            (stbt, False),
            (stbxt, False),
            (stbzt, False),
            (gstbx, True),
            (gstbz, True),
            (gstbt, True),
            (gstbxt, True),
            (gstbzt, True),
        ],
        ids=[
            "STBox X",
            "STBox Z",
            "STBox T",
            "STBox XT",
            "STBox ZT",
            "Geodetic STBox X",
            "Geodetic STBox Z",
            "Geodetic STBox T",
            "Geodetic STBox XT",
            "Geodetic STBox ZT",
        ],
    )
    def test_geodetic(self, stbox, expected):
        assert stbox.is_geodetic() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [(stbx, 1), (stbz, 1), (stbt, None), (stbxt, 1), (stbzt, 1)],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_xmin_ymin(self, stbox, expected):
        assert stbox.x_min() == expected
        assert stbox.y_min() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [(stbx, None), (stbz, 1), (stbt, None), (stbxt, None), (stbzt, 1)],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_zmin(self, stbox, expected):
        assert stbox.z_min() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [(stbx, 2), (stbz, 2), (stbt, None), (stbxt, 2), (stbzt, 2)],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_xmax_ymax(self, stbox, expected):
        assert stbox.x_max() == expected
        assert stbox.y_max() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [(stbx, None), (stbz, 2), (stbt, None), (stbxt, None), (stbzt, 2)],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_zmax(self, stbox, expected):
        assert stbox.z_max() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, None),
            (stbz, None),
            (stbt, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (stbxt, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (stbzt, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
        ],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_tmin(self, stbox, expected):
        assert stbox.t_min() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, None),
            (stbz, None),
            (stbt, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (stbxt, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (stbzt, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
        ],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_tmax(self, stbox, expected):
        assert stbox.t_max() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [(stbx, None), (stbz, None), (stbt, True), (stbxt, True), (stbzt, True)],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_tmin_tmax_inc(self, stbox, expected):
        assert stbox.t_min_inc() == expected
        assert stbox.t_max_inc() == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, 0),
            (stbz, 0),
            (stbxt, 0),
            (stbzt, 0),
            (gstbx, 4326),
            (gstbz, 4326),
            (gstbxt, 4326),
            (gstbzt, 4326),
        ],
        ids=[
            "STBox X",
            "STBox Z",
            "STBox XT",
            "STBox ZT",
            "Geodetic STBox X",
            "Geodetic STBox Z",
            "Geodetic STBox XT",
            "Geodetic STBox ZT",
        ],
    )
    def test_srid(self, stbox, expected):
        assert stbox.srid() == expected

    @pytest.mark.parametrize(
        "stbox",
        [stbx, stbz, stbxt, stbzt],
        ids=["STBox X", "STBox Z", "STBox XT", "STBox ZT"],
    )
    def test_set_srid(self, stbox):
        assert stbox.set_srid(5676).srid() == 5676


class TestSTBoxTransformations(TestSTBox):
    stbx = STBox("STBOX X((1,1),(2,2))")
    stbz = STBox("STBOX Z((1,1,1),(2,2,2))")
    stbt = STBox("STBOX T([2019-09-01,2019-09-02])")
    stbxt = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    stbzt = STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, STBox("STBOX X((1,1),(2,2))")),
            (stbz, STBox("STBOX Z((1,1,1),(2,2,2))")),
            (stbxt, STBox("STBOX X((1,1),(2,2))")),
            (stbzt, STBox("STBOX Z((1,1,1),(2,2,2))")),
        ],
        ids=["STBox X", "STBox Z", "STBox XT", "STBox ZT"],
    )
    def test_get_space(self, stbox, expected):
        stb = stbox.get_space()
        assert isinstance(stb, STBox)
        assert stb == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbx, STBox("STBOX X((0,0),(3,3))")),
            (stbz, STBox("STBOX Z((0,0,0),(3,3,3))")),
            (stbxt, STBox("STBOX XT(((0,0),(3,3)),[2019-09-01, 2019-09-02])")),
            (stbzt, STBox("STBOX ZT(((0,0,0),(3,3,3)),[2019-09-01, 2019-09-02])")),
        ],
        ids=["STBox X", "STBox Z", "STBox XT", "STBox ZT"],
    )
    def test_expand_float(self, stbox, expected):
        stb = stbox.expand_space(1)
        assert isinstance(stb, STBox)
        assert stb == expected

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (stbt, STBox("STBOX T([2019-08-31, 2019-09-03])")),
            (stbxt, STBox("STBOX XT(((1,1),(2,2)),[2019-08-31, 2019-09-03])")),
            (stbzt, STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-08-31, 2019-09-03])")),
        ],
        ids=["STBox T", "STBox XT", "STBox ZT"],
    )
    def test_expand_time(self, stbox, expected):
        stb = stbox.expand_time(timedelta(days=1))
        assert isinstance(stb, STBox)
        assert stb == expected

    @pytest.mark.parametrize(
        "stbox, delta, expected",
        [
            (stbt, timedelta(days=4), STBox("STBOX T([2019-09-05,2019-09-06])")),
            (stbt, timedelta(days=-4), STBox("STBOX T([2019-08-28,2019-08-29])")),
            (
                stbt,
                timedelta(hours=2),
                STBox("STBOX T([2019-09-01 02:00:00,2019-09-02 02:00:00])"),
            ),
            (
                stbt,
                timedelta(hours=-2),
                STBox("STBOX T([2019-08-31 22:00:00,2019-09-01 22:00:00])"),
            ),
        ],
        ids=["positive days", "negative days", "positive hours", "negative hours"],
    )
    def test_shift_time(self, stbox, delta, expected):
        assert stbox.shift_time(delta) == expected

    @pytest.mark.parametrize(
        "stbox, delta, expected",
        [
            (stbt, timedelta(days=4), STBox("STBOX T([2019-09-01,2019-09-05])")),
            (
                stbt,
                timedelta(hours=2),
                STBox("STBOX T([2019-09-01,2019-09-01 02:00:00])"),
            ),
        ],
        ids=["positive days", "positive hours"],
    )
    def test_scale_time(self, stbox, delta, expected):
        assert stbox.scale_time(delta) == expected

    def test_shift_scale_time(self):
        assert self.stbt.shift_scale_time(timedelta(days=4), timedelta(hours=4)) == STBox(
            "STBOX T([2019-09-05,2019-09-05 04:00:00])"
        )

    @pytest.mark.parametrize(
        "stbox, expected",
        [
            (
                STBox("STBOX X((1.123456789,1.123456789),(2.123456789,2.123456789))"),
                STBox("STBOX X((1.12,1.12),(2.12,2.12))"),
            ),
            (
                STBox("STBOX Z((1.123456789,1.123456789,1.123456789),(2.123456789,2.123456789,2.123456789))"),
                STBox("STBOX Z((1.12,1.12,1.12),(2.12,2.12,2.12))"),
            ),
            (
                STBox("STBOX XT(((1.123456789,1.123456789),(2.123456789,2.123456789)),[2019-09-01, 2019-09-02])"),
                STBox("STBOX XT(((1.12,1.12),(2.12,2.12)),[2019-09-01, 2019-09-03])"),
            ),
            (
                STBox(
                    "STBOX ZT(((1.123456789,1.123456789,1.123456789),(2.123456789,2.123456789,2.123456789)),"
                    "[2019-09-01, 2019-09-02])"
                ),
                STBox("STBOX ZT(((1.12,1.12,1.12),(2.12,2.12,2.12)),[2019-09-01, 2019-09-02])"),
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox XT", "STBox ZT"],
    )
    def test_round(self, stbox, expected):
        assert stbox.round(maxdd=2)


class TestSTBoxTopologicalFunctions(TestSTBox):
    stbx = STBox("STBOX X((1,1),(2,2))")
    stbz = STBox("STBOX Z((1,1,1),(2,2,2))")
    stbt = STBox("STBOX T([2019-09-01,2019-09-02])")
    stbxt = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    stbzt = STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbx, STBox("STBOX X((1,1),(3,3))"), False),
            (stbx, STBox("STBOX X((2,2),(3,3))"), True),
            (stbz, STBox("STBOX Z((1,1,1),(3,3,3))"), False),
            (stbz, STBox("STBOX Z((2,2,2),(3,3,3))"), True),
            (stbt, STBox("STBOX T([2019-09-01,2019-09-03])"), False),
            (stbt, STBox("STBOX T([2019-09-02,2019-09-03])"), True),
            (stbxt, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-03])"), False),
            (stbxt, STBox("STBOX XT(((2,2),(3,3)),[2019-09-02,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((2,2,2),(3,3,3)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "STBox X False",
            "STBox X True",
            "STBox Z False",
            "STBox Z True",
            "STBox T False",
            "STBox T True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_adjacent(self, stbox, argument, expected):
        assert stbox.adjacent(argument) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbx, STBox("STBOX X((2,2),(3,3))"), False),
            (stbx, STBox("STBOX X((1,1),(3,3))"), True),
            (stbz, STBox("STBOX Z((2,2,2),(3,3,3))"), False),
            (stbz, STBox("STBOX Z((1,1,1),(3,3,3))"), True),
            (stbt, STBox("STBOX T([2019-09-02,2019-09-03])"), False),
            (stbt, STBox("STBOX T([2019-09-01,2019-09-03])"), True),
            (stbxt, STBox("STBOX XT(((2,2),(3,3)),[2019-09-02,2019-09-03])"), False),
            (stbxt, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((2,2,2),(3,3,3)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "STBox X False",
            "STBox X True",
            "STBox Z False",
            "STBox Z True",
            "STBox T False",
            "STBox T True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_contained_in_contains(self, stbox, argument, expected):
        assert stbox.contained(argument) == expected
        assert argument.contains(stbox) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbx, STBox("STBOX X((3,3),(3,3))"), False),
            (stbx, STBox("STBOX X((1,1),(3,3))"), True),
            (stbz, STBox("STBOX Z((3,3,3),(3,3,3))"), False),
            (stbz, STBox("STBOX Z((1,1,1),(3,3,3))"), True),
            (stbt, STBox("STBOX T([2019-09-03,2019-09-03])"), False),
            (stbt, STBox("STBOX T([2019-09-01,2019-09-03])"), True),
            (stbxt, STBox("STBOX XT(((3,3),(3,3)),[2019-09-02,2019-09-03])"), False),
            (stbxt, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((3,3,3),(3,3,3)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "STBox X False",
            "STBox X True",
            "STBox Z False",
            "STBox Z True",
            "STBox T False",
            "STBox T True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_overlaps(self, stbox, argument, expected):
        assert stbox.overlaps(argument) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbx, STBox("STBOX X((3,3),(3,3))"), False),
            (stbx, STBox("STBOX X((1,1),(2,2))"), True),
            (stbz, STBox("STBOX Z((3,3,3),(3,3,3))"), False),
            (stbz, STBox("STBOX Z((1,1,1),(2,2,2))"), True),
            (stbt, STBox("STBOX T([2019-09-03,2019-09-03])"), False),
            (stbt, STBox("STBOX T([2019-09-01,2019-09-02])"), True),
            (stbxt, STBox("STBOX X((3,3),(3,3))"), False),
            (stbxt, STBox("STBOX X((1,1),(2,2))"), True),
            (stbzt, STBox("STBOX Z((3,3,3),(3,3,3))"), False),
            (stbzt, STBox("STBOX Z((1,1,1),(2,2,2))"), True),
        ],
        ids=[
            "STBox X False",
            "STBox X True",
            "STBox Z False",
            "STBox Z True",
            "STBox T False",
            "STBox T True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_same(self, stbox, argument, expected):
        assert stbox.same(argument) == expected


class TestSTBoxPositionFunctions(TestSTBox):
    stbx = STBox("STBOX X((1,1),(2,2))")
    stbz = STBox("STBOX Z((1,1,1),(2,2,2))")
    stbt = STBox("STBOX T([2019-09-01,2019-09-02])")
    stbxt = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    stbzt = STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbx, STBox("STBOX X((1,1),(3,3))"), False),
            (stbx, STBox("STBOX X((3,3),(4,4))"), True),
            (stbz, STBox("STBOX Z((1,1,1),(3,3,3))"), False),
            (stbz, STBox("STBOX Z((3,3,3),(4,4,4))"), True),
            (stbxt, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-03])"), False),
            (stbxt, STBox("STBOX XT(((3,3),(4,4)),[2019-09-02,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((3,3,3),(4,4,4)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "STBox X False",
            "STBox X True",
            "STBox Z False",
            "STBox Z True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_left_right(self, stbox, argument, expected):
        assert stbox.left(argument) == expected
        assert argument.right(stbox) == expected
        assert stbox.below(argument) == expected
        assert argument.above(stbox) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbx, STBox("STBOX X((1,1),(1,1))"), False),
            (stbx, STBox("STBOX X((3,3),(4,4))"), True),
            (stbz, STBox("STBOX Z((1,1,1),(1,1,1))"), False),
            (stbz, STBox("STBOX Z((3,3,3),(4,4,4))"), True),
            (stbxt, STBox("STBOX XT(((1,1),(1,1)),[2019-09-01,2019-09-03])"), False),
            (stbxt, STBox("STBOX XT(((3,3),(4,4)),[2019-09-02,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((1,1,1),(1,1,1)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((3,3,3),(4,4,4)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "STBox X False",
            "STBox X True",
            "STBox Z False",
            "STBox Z True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_over_or_left(self, stbox, argument, expected):
        assert stbox.overleft(argument) == expected
        assert stbox.overbelow(argument) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbx, STBox("STBOX X((0,0),(1,1))"), False),
            (stbx, STBox("STBOX X((3,3),(4,4))"), True),
            (stbz, STBox("STBOX Z((0,0,0),(1,1,1))"), False),
            (stbz, STBox("STBOX Z((3,3,3),(4,4,4))"), True),
            (stbxt, STBox("STBOX XT(((0,0),(1,1)),[2019-09-01,2019-09-03])"), False),
            (stbxt, STBox("STBOX XT(((3,3),(4,4)),[2019-09-02,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((0,0,0),(1,1,1)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((3,3,3),(4,4,4)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "STBox X False",
            "STBox X True",
            "STBox Z False",
            "STBox Z True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_over_or_right(self, stbox, argument, expected):
        assert argument.overright(stbox) == expected
        assert argument.overabove(stbox) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbz, STBox("STBOX Z((1,1,1),(1,1,1))"), False),
            (stbz, STBox("STBOX Z((3,3,3),(4,4,4))"), True),
            (
                stbzt,
                STBox("STBOX ZT(((1,1,1),(1,1,1)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((3,3,3),(4,4,4)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=["STBox Z False", "STBox Z True", "STBox ZT False", "STBox ZT True"],
    )
    def test_is_over_or_front(self, stbox, argument, expected):
        assert stbox.overfront(argument) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbz, STBox("STBOX Z((2,2,2),(2,2,2))"), False),
            (stbz, STBox("STBOX Z((1,1,1),(2,2,2))"), True),
            (
                stbzt,
                STBox("STBOX ZT(((2,2,2),(2,2,2)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=["STBox Z False", "STBox Z True", "STBox ZT False", "STBox ZT True"],
    )
    def test_is_over_or_behind(self, stbox, argument, expected):
        assert stbox.overback(argument) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbt, STBox("STBOX T([2019-09-01,2019-09-03])"), False),
            (stbt, STBox("STBOX T([2019-09-03,2019-09-03])"), True),
            (stbxt, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-03])"), False),
            (stbxt, STBox("STBOX XT(((3,3),(4,4)),[2019-09-03,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((3,3,3),(4,4,4)),[2019-09-03,2019-09-03])"), True),
        ],
        ids=[
            "STBox T False",
            "STBox T True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_before_after(self, stbox, argument, expected):
        assert stbox.before(argument) == expected
        assert argument.after(stbox) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbt, STBox("STBOX T([2019-09-01,2019-09-01])"), False),
            (stbt, STBox("STBOX T([2019-09-03,2019-09-03])"), True),
            (stbxt, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-01])"), False),
            (stbxt, STBox("STBOX XT(((3,3),(4,4)),[2019-09-03,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01,2019-09-01])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((3,3,3),(4,4,4)),[2019-09-03,2019-09-03])"), True),
        ],
        ids=[
            "STBox T False",
            "STBox T True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_over_or_before(self, stbox, argument, expected):
        assert stbox.overbefore(argument) == expected

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbt, STBox("STBOX T([2019-09-03,2019-09-03])"), False),
            (stbt, STBox("STBOX T([2019-09-01,2019-09-03])"), True),
            (stbxt, STBox("STBOX XT(((1,1),(3,3)),[2019-09-02,2019-09-03])"), False),
            (stbxt, STBox("STBOX XT(((3,3),(4,4)),[2019-09-01,2019-09-03])"), True),
            (
                stbzt,
                STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-02,2019-09-03])"),
                False,
            ),
            (stbzt, STBox("STBOX ZT(((3,3,3),(4,4,4)),[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "STBox T False",
            "STBox T True",
            "STBox XT False",
            "STBox XT True",
            "STBox ZT False",
            "STBox ZT True",
        ],
    )
    def test_is_over_or_after(self, stbox, argument, expected):
        assert stbox.overafter(argument) == expected


class TestSTBoxSetFunctions(TestSTBox):
    stbx1 = STBox("STBOX X((1,1),(2,2))")
    stbz1 = STBox("STBOX Z((1,1,1),(2,2,2))")
    stbt1 = STBox("STBOX T([2019-09-01,2019-09-02])")
    stbxt1 = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    stbzt1 = STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")
    stbx2 = STBox("STBOX X((2,2),(3,3))")
    stbz2 = STBox("STBOX Z((2,2,2),(3,3,3))")
    stbt2 = STBox("STBOX T([2019-09-02,2019-09-03])")
    stbxt2 = STBox("STBOX XT(((2,2),(3,3)),[2019-09-02,2019-09-03])")
    stbzt2 = STBox("STBOX ZT(((2,2,2),(3,3,3)),[2019-09-02,2019-09-03])")

    @pytest.mark.parametrize(
        "stbox1, argument",
        [
            (stbx1, STBox("STBOX X((1,1),(3,3))")),
            (stbz1, STBox("STBOX Z((1,1,1),(3,3,3))")),
            (stbt1, STBox("STBOX T([2019-09-01,2019-09-03])")),
            (stbxt1, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-03])")),
            (stbzt1, STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01,2019-09-03])")),
        ],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_in(self, stbox1, argument):
        assert stbox1 in argument

    @pytest.mark.parametrize(
        "stbox1, stbox2, expected",
        [
            (stbx1, stbx2, STBox("STBOX X((1,1),(3,3))")),
            (stbz1, stbz2, STBox("STBOX Z((1,1,1),(3,3,3))")),
            (stbt1, stbt2, STBox("STBOX T([2019-09-01,2019-09-03])")),
            (stbxt1, stbxt2, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-03])")),
            (
                stbzt1,
                stbzt2,
                STBox("STBOX ZT(((1,1,1),(3,3,3)),[2019-09-01,2019-09-03])"),
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_union(self, stbox1, stbox2, expected):
        assert stbox1.union(stbox2) == expected
        assert stbox1 + stbox2 == expected

    @pytest.mark.parametrize(
        "stbox1, stbox2, expected",
        [
            (stbx1, stbx2, STBox("STBOX X((2,2),(2,2))")),
            (stbz1, stbz2, STBox("STBOX Z((2,2,2),(2,2,2))")),
            (stbt1, stbt2, STBox("STBOX T([2019-09-02,2019-09-02])")),
            (stbxt1, stbxt2, STBox("STBOX XT(((2,2),(2,2)),[2019-09-02,2019-09-02])")),
            (
                stbzt1,
                stbzt2,
                STBox("STBOX ZT(((2,2,2),(2,2,2)),[2019-09-02,2019-09-02])"),
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox T", "STBox XT", "STBox ZT"],
    )
    def test_intersection(self, stbox1, stbox2, expected):
        assert stbox1.intersection(stbox2) == expected
        assert stbox1 * stbox2 == expected


class TestSTBoxDistanceFunctions(TestSTBox):
    stbx = STBox("STBOX X((1,1),(2,2))")
    stbz = STBox("STBOX Z((1,1,1),(2,2,2))")
    stbt = STBox("STBOX T([2019-09-01,2019-09-02])")
    stbxt = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    stbzt = STBox("STBOX ZT(((1,1,1),(2,2,2)),[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "stbox, argument, expected",
        [
            (stbx, STBox("STBOX X((1,1),(3,3))"), 0),
            (stbz, STBox("STBOX Z((3,3,3),(3,3,3))"), math.sqrt(3)),
            (stbxt, STBox("STBOX XT(((1,1),(3,3)),[2019-09-01,2019-09-03])"), 0),
            (
                stbzt,
                STBox("STBOX ZT(((3,3,3),(3,3,3)),[2019-09-01,2019-09-03])"),
                math.sqrt(3),
            ),
        ],
        ids=["STBox X", "STBox Z", "STBox XT", "STBox ZT"],
    )
    def test_nearest_approach_distance(self, stbox, argument, expected):
        assert stbox.nad(argument) == expected


class TestSTBoxComparisons(TestSTBox):
    stbxt = STBox("STBOX XT(((1,1),(2,2)),[2019-09-01,2019-09-02])")
    other = STBox("STBOX XT(((3,3),(4,4)),[2019-09-01,2019-09-02])")

    def test_eq(self):
        _ = self.stbxt == self.other

    def test_ne(self):
        _ = self.stbxt != self.other

    def test_lt(self):
        _ = self.stbxt < self.other

    def test_le(self):
        _ = self.stbxt <= self.other

    def test_gt(self):
        _ = self.stbxt > self.other

    def test_ge(self):
        _ = self.stbxt >= self.other


class TestSTBoxTiling(TestSTBox):
    # Mirrors #test_time_split of the temporal split tests, on the space tiles
    trip = TGeomPointSeq(
        "SRID=3857;[Point(481000 6586000)@2020-06-01 08:00:00+00, Point(487000 6588000)@2020-06-01 08:30:00+00]"
    )

    # The space tiles of the box, as #test_time_split reads the time bins
    def test_space_tiles(self):
        tiles = self.trip.to_stbox().space_tiles(5e3, 0, 0, Point(0, 0), True)
        assert [row.index for row in tiles] == [1, 2]
        assert [row.tile.as_ewkt() for row in tiles] == [
            "SRID=3857;STBOX X((480000,6585000),(485000,6590000))",
            "SRID=3857;STBOX X((485000,6585000),(490000,6590000))",
        ]

    # The defaults of the space tiles are those of #TPoint.space_split: the y and z sizes of the
    # x size, the origin (0, 0, 0) and the upper border included
    def test_space_tiles_defaults(self):
        box = self.trip.to_stbox()
        assert [str(tile) for tile in box.space_tiles(5e3)] == [
            str(tile) for tile in box.space_tiles(5e3, 5e3, 5e3, Point(0, 0), True)
        ]

    # The defaults of the time tiles are those of #TPoint.space_time_split: the start of Monday,
    # January 3, 2000 and the upper border included
    def test_time_tiles_defaults(self):
        box = self.trip.to_stbox()
        assert [str(tile) for tile in box.time_tiles(timedelta(hours=1))] == [
            str(tile) for tile in box.time_tiles(timedelta(hours=1), "2000-01-03", True)
        ]

    # The fragments of the trip in those tiles, as #test_time_split reads the time fragments
    def test_tpoint_space_split(self):
        pieces = [row.tpoint for row in self.trip.space_split(5e3)]
        assert [str(piece) for piece in pieces] == [
            "{[POINT(481000 6586000)@2020-06-01 08:00:00+00, POINT(485000 6587333.333333333)@2020-06-01 08:20:00+00)}",
            "{[POINT(485000 6587333.333333333)@2020-06-01 08:20:00+00, POINT(487000 6588000)@2020-06-01 08:30:00+00]}",
        ]
