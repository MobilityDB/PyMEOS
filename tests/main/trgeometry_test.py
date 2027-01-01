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
from shapely import Point, Polygon

from pymeos import (
    Pose,
    TPoseInst,
    TPoseSeq,
    TRGeometry,
    TRGeometryInst,
    TRGeometrySeq,
    TRGeometrySeqSet,
    TsTzSpan,
)
from tests.conftest import TestPyMEOS


class TestTRgeometry(TestPyMEOS):
    pass


class TestTRgeometryConstructors(TestTRgeometry):
    geometry = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    tpi = TPoseInst("Pose(Point(1 1), 0.5)@2019-09-01")
    tps = TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    tri = TRGeometry.from_geometry_tpose(geometry, tpi)
    trs = TRGeometry.from_geometry_tpose(geometry, tps)

    @pytest.mark.parametrize(
        "temporal, expected_type",
        [
            (tri, TRGeometryInst),
            (trs, TRGeometrySeq),
        ],
        ids=["Instant", "Sequence"],
    )
    def test_from_geometry_tpose_constructor(self, temporal, expected_type):
        assert isinstance(temporal, expected_type)

    @pytest.mark.parametrize(
        "source, expected_type",
        [
            ("Polygon((0 0,1 0,1 1,0 1,0 0));Pose(Point(1 1), 0.5)@2019-09-01", TRGeometryInst),
            (
                "Polygon((0 0,1 0,1 1,0 1,0 0));[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]",
                TRGeometrySeq,
            ),
            (
                "Polygon((0 0,1 0,1 1,0 1,0 0));{[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]}",
                TRGeometrySeqSet,
            ),
        ],
        ids=["Instant", "Sequence", "SequenceSet"],
    )
    def test_string_constructor(self, source, expected_type):
        temporal = expected_type(source)
        assert isinstance(temporal, expected_type)
        assert temporal == expected_type(str(temporal))

    def test_instant_constructor(self):
        inst = TRGeometryInst.make(self.geometry, Pose("Pose(Point(1 1), 0.5)"), "2019-09-01")
        assert isinstance(inst, TRGeometryInst)

    @pytest.mark.parametrize(
        "temporal",
        [tri, trs],
        ids=["Instant", "Sequence"],
    )
    def test_from_as_hexwkb_constructor(self, temporal):
        assert temporal == temporal.__class__.from_hexwkb(temporal.as_hexwkb())

    @pytest.mark.parametrize(
        "temporal",
        [tri, trs],
        ids=["Instant", "Sequence"],
    )
    def test_copy_constructor(self, temporal):
        other = copy(temporal)
        assert temporal == other
        assert temporal is not other


class TestTRgeometryOutputs(TestTRgeometry):
    geometry = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    tpi = TPoseInst("Pose(Point(1 1), 0.5)@2019-09-01")
    tps = TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    tri = TRGeometry.from_geometry_tpose(geometry, tpi)
    trs = TRGeometry.from_geometry_tpose(geometry, tps)

    def test_str(self):
        assert str(self.tri) == "POLYGON((0 0,1 0,1 1,0 1,0 0));Pose(POINT(1 1),0.5)@2019-09-01 00:00:00+00"

    def test_repr(self):
        assert isinstance(repr(self.tri), str)

    def test_as_wkt(self):
        assert self.trs.as_text() == (
            "POLYGON((0 0,1 0,1 1,0 1,0 0));[Pose(POINT(1 1),0.5)@2019-09-01 00:00:00+00, "
            "Pose(POINT(2 2),0.3)@2019-09-02 00:00:00+00]"
        )

    def test_as_ewkt(self):
        assert self.trs.as_ewkt() == self.trs.as_text()


class TestTRgeometryAccessors(TestTRgeometry):
    geometry = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    tps = TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    trs = TRGeometry.from_geometry_tpose(geometry, tps)

    def test_interpolation(self):
        assert self.trs.interp() == "Linear"

    def test_start_value(self):
        assert self.trs.start_value() is not None

    def test_end_value(self):
        assert self.trs.end_value() is not None

    def test_values(self):
        assert self.trs.values() is not None

    def test_geometry(self):
        assert self.trs.geom() is not None

    def test_value_at_timestamp(self):
        value = self.trs.value_at_timestamp(datetime(2019, 9, 1, tzinfo=timezone.utc))
        assert value is not None

    def test_srid(self):
        assert isinstance(self.trs.srid(), int)

    def test_to_tpose(self):
        assert self.trs.to_tpose() is not None

    def test_to_tgeompoint(self):
        assert self.trs.to_tgeompoint() is not None

    def test_yaw(self):
        assert self.trs.yaw() is not None


class TestTRgeometryEverAlways(TestTRgeometry):
    geometry = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    tps = TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    trs = TRGeometry.from_geometry_tpose(geometry, tps)

    def test_always_equal(self):
        assert isinstance(self.trs.a_equal(self.geometry), bool)


# As #TestTCbufferSpatialRelationships, with values decided by a polygon around
# the whole motion and a point far from it.
class TestTRgeometrySpatialRelationships(TestTRgeometry):
    geometry = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    tps = TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    trs = TRGeometry.from_geometry_tpose(geometry, tps)
    around = Polygon([(-10, -10), (10, -10), (10, 10), (-10, 10)])
    far = Point(100, 100)
    far_trs = TRGeometry.from_geometry_tpose(
        geometry, TPoseSeq("[Pose(Point(100 100), 0)@2019-09-01, Pose(Point(101 101), 0)@2019-09-02]")
    )
    # A body in linear motion moves and turns between its poses, and every
    # relationship reads that motion; trs_step holds the same poses with step
    # interpolation. The assertions are those of #TestTCbufferSpatialRelationships.
    trs_step = TRGeometry.from_geometry_tpose(
        geometry, TPoseSeq("Interp=Step;[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    )

    def test_ever_relationships(self):
        assert self.trs.e_covers(self.far) is False
        assert self.trs_step.e_covers(self.far) is False
        assert self.trs.e_disjoint(self.far) is True
        assert self.trs.e_disjoint(self.far_trs) is True
        assert self.trs.e_dwithin(self.far, 1.0) is False
        assert self.trs.e_dwithin(self.far_trs, 1000.0) is True
        assert self.trs.ever_intersects(self.around) is True
        assert self.trs.ever_intersects(self.far_trs) is False
        assert self.trs.ever_touches(self.far) is False
        assert self.trs_step.ever_touches(self.far) is False

    # The always twin of #test_ever_relationships.
    def test_always_relationships(self):
        assert self.trs.a_covers(self.far) is False
        assert self.trs_step.a_covers(self.far) is False
        assert self.trs.a_disjoint(self.far) is True
        assert self.trs.a_disjoint(self.far_trs) is True
        assert self.trs.a_dwithin(self.far, 1.0) is False
        assert self.trs.a_dwithin(self.far_trs, 1000.0) is True
        assert self.trs.always_intersects(self.around) is True
        assert self.trs.always_intersects(self.far_trs) is False
        assert self.trs.always_touches(self.far) is False
        assert self.trs_step.always_touches(self.far) is False

    # The arms of #test_ever_relationships whose container is a geometry:
    # econtains_geo_trgeometry and ecovers_geo_trgeometry.
    def test_ever_contained_in_geometry(self):
        assert TRGeometry.e_contains(self.around, self.trs_step) is True
        assert TRGeometry.e_covers(self.around, self.trs_step) is True
        assert TRGeometry.e_covers(self.far, self.trs_step) is False
        assert TRGeometry.e_contains(self.around, self.trs) is True
        assert TRGeometry.e_covers(self.around, self.trs) is True
        assert TRGeometry.e_covers(self.far, self.trs) is False

    # The always twin of #test_ever_contained_in_geometry:
    # acontains_geo_trgeometry and acovers_geo_trgeometry.
    def test_always_contained_in_geometry(self):
        assert TRGeometry.a_contains(self.around, self.trs_step) is True
        assert TRGeometry.a_covers(self.around, self.trs_step) is True
        assert TRGeometry.a_covers(self.far, self.trs_step) is False
        assert TRGeometry.a_contains(self.around, self.trs) is True
        assert TRGeometry.a_covers(self.around, self.trs) is True
        assert TRGeometry.a_covers(self.far, self.trs) is False


class TestTRgeometryRestrictions(TestTRgeometry):
    geometry = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    tps = TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    trs = TRGeometry.from_geometry_tpose(geometry, tps)
    moving = TRGeometrySeq("Polygon((0 0,1 0,0 1,0 0));[Pose(Point(1 1),0)@2001-01-01, Pose(Point(3 1),0)@2001-01-03]")

    def test_at_timestamptz_value(self):
        assert str(self.moving.at_timestamptz(datetime(2001, 1, 2, tzinfo=timezone.utc))) == (
            "POLYGON((0 0,1 0,0 1,0 0));Pose(POINT(2 1),0)@2001-01-02 00:00:00+00"
        )

    def test_at_minus_tstzspan(self):
        span = TsTzSpan("[2001-01-01, 2001-01-02]")
        assert str(self.moving.at_tstzspan(span)) == (
            "POLYGON((0 0,1 0,0 1,0 0));[Pose(POINT(1 1),0)@2001-01-01 00:00:00+00, "
            "Pose(POINT(2 1),0)@2001-01-02 00:00:00+00]"
        )
        assert str(self.moving.minus_tstzspan(span)) == (
            "POLYGON((0 0,1 0,0 1,0 0));{(Pose(POINT(2 1),0)@2001-01-02 00:00:00+00, "
            "Pose(POINT(3 1),0)@2001-01-03 00:00:00+00]}"
        )

    def test_at_pose(self):
        assert str(self.moving.at_value(Pose("Pose(Point(1 1),0)"))) == (
            "POLYGON((0 0,1 0,0 1,0 0));{[Pose(POINT(1 1),0)@2001-01-01 00:00:00+00]}"
        )

    def test_within_distance(self):
        assert str(self.moving.t_dwithin(self.moving, 1.0)) == (
            "{[t@2001-01-01 00:00:00+00, t@2001-01-03 00:00:00+00]}"
        )

    def test_at_timestamp(self):
        result = self.trs.at_timestamptz(datetime(2019, 9, 1, tzinfo=timezone.utc))
        assert result is None or isinstance(result, TRGeometry)

    def test_minus_timestamp(self):
        result = self.trs.minus_timestamptz(datetime(2019, 9, 1, tzinfo=timezone.utc))
        assert result is None or isinstance(result, TRGeometry)


class TestTRgeometryDistance(TestTRgeometry):
    geometry = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    tps = TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    trs = TRGeometry.from_geometry_tpose(geometry, tps)

    def test_nearest_approach_distance(self):
        assert isinstance(
            self.trs.nad(Polygon([(5, 5), (6, 5), (6, 6), (5, 6)])),
            float,
        )


class TestTRgeometryGapMethods(TestTRgeometry):
    geometry = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    tps = TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01, Pose(Point(2 2), 0.3)@2019-09-02]")
    trs = TRGeometry.from_geometry_tpose(geometry, tps)

    def test_segments(self):
        assert isinstance(self.trs.segments(), list)

    # As #TestTGeomPointTransformations.test_to_instant, over values of one instant.
    @pytest.mark.parametrize(
        "temporal",
        [
            TRGeometry.from_geometry_tpose(geometry, TPoseInst("Pose(Point(1 1), 0.5)@2019-09-01")),
            TRGeometry.from_geometry_tpose(geometry, TPoseSeq("[Pose(Point(1 1), 0.5)@2019-09-01]")),
        ],
        ids=["Instant", "Sequence"],
    )
    def test_to_instant(self, temporal):
        expected = TRGeometry.from_geometry_tpose(self.geometry, TPoseInst("Pose(Point(1 1), 0.5)@2019-09-01"))
        temp = temporal.as_tinstant()
        assert isinstance(temp, TRGeometryInst)
        assert temp == expected

    def test_delete(self):
        r = self.trs.delete_timestamptz(datetime(2019, 9, 1, tzinfo=timezone.utc))
        assert r is None or isinstance(r, TRGeometry)

    def test_before_after(self):
        b = self.trs.before_timestamptz(datetime(2019, 9, 2, tzinfo=timezone.utc))
        a = self.trs.after_timestamptz(datetime(2019, 9, 1, tzinfo=timezone.utc))
        assert b is None or isinstance(b, TRGeometry)
        assert a is None or isinstance(a, TRGeometry)
