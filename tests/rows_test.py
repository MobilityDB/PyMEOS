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

import gc
from datetime import datetime, timedelta, timezone

from pymeos_cffi.functions import _ffi

from pymeos import (
    GeomTimes,
    IndexTBox,
    IntTsTzSpanSet,
    Jsonb,
    JsonbEach,
    PointCoords,
    Pose,
    Quaternion,
    STBox,
    TBox,
    TFloat,
    TFloatSeq,
    TGeometrySeq,
    TGeomPointSeq,
    TimeTFloat,
    TIntSeq,
    TsTzSpanSet,
    Warp,
)
from pymeos._elements import element_at
from tests.conftest import TestPyMEOS


class TestRows(TestPyMEOS):
    """A function answering rows answers a list of records, one a row, its fields the
    columns the catalog states, in their order: the record is named after the SQL type of
    the row, else after the function. Each member is tested as #TestJsonb tests the JSON
    family, with the answer MobilityDB's SQL function gives for the same value, and the
    splits and tiles as #test_time_split and #test_space_tiles read them."""

    def test_unnest_answers_each_value_with_its_time(self):
        rows = TIntSeq("[1@2001-01-01, 2@2001-01-02, 1@2001-01-03]").unnest()
        assert [type(r) for r in rows] == [IntTsTzSpanSet, IntTsTzSpanSet]
        assert [r.value for r in rows] == [1, 2]
        assert rows[1].time == TsTzSpanSet("{[2001-01-02, 2001-01-03)}")

    def test_unnest_of_a_geometry_answers_its_geometries(self):
        rows = TGeometrySeq("{Point(1 1)@2001-01-01, Point(2 2)@2001-01-02}").unnest()
        assert [r.value.wkt for r in rows] == ["POINT (1 1)", "POINT (2 2)"]

    def test_splitting_by_time_answers_each_piece_with_its_bin(self):
        trip = TFloatSeq("[1@2024-12-06, 2@2024-12-07, 3@2024-12-08]")
        rows = trip.time_split(timedelta(days=1), datetime(2024, 12, 6, tzinfo=timezone.utc))
        assert [type(r) for r in rows] == [TimeTFloat] * 3
        assert [r.time for r in rows] == [datetime(2024, 12, d, tzinfo=timezone.utc) for d in (6, 7, 8)]
        assert all(isinstance(r.temp, TFloat) for r in rows)
        assert rows[2].temp == TFloatSeq("[3@2024-12-08]")

    def test_each_answers_the_keys_with_their_values(self):
        doc = Jsonb.from_text('{"a": 1, "b": "x"}')
        rows = doc.each()
        assert [type(r) for r in rows] == [JsonbEach, JsonbEach]
        assert [r.key for r in rows] == ["a", "b"]
        assert rows[0].value.as_text() == "1"
        assert [r.value for r in doc.each_text()] == ["1", "x"]

    def test_the_tiles_are_numbered_from_one(self):
        tiles = TBox("TBOXINT XT([1,5),[2001-01-01, 2001-01-02])").value_tiles_int(2, 0, True)
        assert [type(r) for r in tiles] == [IndexTBox] * 3
        assert [r.index for r in tiles] == [1, 2, 3]

    def test_a_quaternion_is_one_row(self):
        assert Pose.from_text("Pose(Point(1 1), 0)").quaternion() == Quaternion(1.0, 0.0, 0.0, 0.0)

    def test_an_mvt_geometry_is_one_row_with_its_times(self):
        trip = TGeomPointSeq("[POINT(1 1)@2000-01-01, POINT(2 2)@2000-01-02, POINT(3 3)@2000-01-03]")
        row = trip.as_mvt_geom(STBox("STBOX XT(((0,0),(10,10)),[2000-01-01, 2000-01-04])"), 4096, 0, True)
        assert isinstance(row, GeomTimes)
        assert row.geom.geom_type == "LineString"
        assert len(row.times) == 2
        assert row.times == sorted(row.times)

    def test_the_instants_of_a_point_are_parallel_lists(self):
        # A point without Z has no z coordinates, as #ExampleTPoint_Coords of GoMEOS reads them
        days = [datetime(2001, 1, d, tzinfo=timezone.utc) for d in (1, 2)]
        for start, end, z in (("Point(1 2)", "Point(3 4)", []), ("Point Z(1 2 3)", "Point Z(3 4 6)", [3, 6])):
            trip = TGeomPointSeq(f"[{start}@2001-01-01 00:00:00+00, {end}@2001-01-02 00:00:00+00]")
            coords = trip.coords()
            assert isinstance(coords, PointCoords)
            assert (coords.xcoords, coords.ycoords, coords.zcoords, coords.times) == ([1, 3], [2, 4], z, days)

    def test_a_warping_path_is_a_list_of_pairs(self):
        # The instants each step of the path pairs, as MobilityDB's dynTimeWarpPath answers them
        first = TFloatSeq("[1@2001-01-01, 5@2001-01-02, 3@2001-01-03]")
        second = TFloatSeq("[1@2001-01-01, 3@2001-01-03]")
        for path in (first.dyn_time_warp_path(second), first.frechet_distance_path(second)):
            assert {type(w) for w in path} == {Warp}
            assert sorted([path[0], path[-1]]) == [Warp(0, 0), Warp(2, 1)]

    def test_an_element_holds_the_array_it_stands_in(self):
        # The array is released once its last element is, as #TheValuesOfOneBlockShareItsOwner of
        # the ReleaseTests of MEOS.NET reads it
        released = []
        block = _ffi.gc(_ffi.new("Span[]", 3), lambda _: released.append(True))
        held = [element_at(block, i) for i in range(3)]
        assert [e - block for e in held] == [0, 1, 2]
        del block
        gc.collect()
        assert released == []
        del held[1:]
        gc.collect()
        assert released == []
        held.clear()
        gc.collect()
        assert released == [True]
