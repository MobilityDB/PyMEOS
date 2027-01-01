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

import pytest

from pymeos import BandStats, GeomVal, PixelAsPoints, Raster, ValueCount
from tests.conftest import TestPyMEOS


class TestRaster(TestPyMEOS):
    """The classes tools/oo_codegen/classgen.py generates for the RASTER family,
    tested as #TestTBox tests a box: each method the object model assigns, an
    operator dispatching on its operand's type and each aggregate over a class's
    values. Each answer is the one MobilityDB's 500_raster test states for the
    same tiles."""

    @staticmethod
    def tiles():
        """The example of the manual: two 2x2 tiles of one 32BF band, the second
        one pixel east and one south of the first, holding 1 and 3."""
        return [
            Raster.make_empty(2, 2, 0, 2, 1, -1, 0, 0, 3857).add_band(1, "32BF", 1, -9999, True),
            Raster.make_empty(2, 2, 1, 1, 1, -1, 0, 0, 3857).add_band(1, "32BF", 3, -9999, True),
        ]

    def test_statistics_of_a_band_span_the_tiles(self):
        stats = Raster.summary_stats_agg(self.tiles(), 1, True)
        assert isinstance(stats, BandStats)
        assert (stats.count(), stats.sum(), stats.mean(), stats.stddev(), stats.min(), stats.max()) == (
            8,
            16,
            2,
            1,
            1,
            3,
        )

    def test_union_takes_the_mean_where_the_tiles_overlap(self):
        # {{1,1,NULL},{1,2,3},{NULL,3,3}}: seven pixels of value, summing to 14.
        union = Raster.raster_union(self.tiles(), 1, "MEAN")
        stats = union.summary_stats(1, True)
        assert (stats.count(), stats.sum(), stats.min(), stats.max()) == (7, 14, 1, 3)

    def test_a_nodata_pixel_is_none(self):
        # The union #test_union_takes_the_mean_where_the_tiles_overlap reads, pixel by pixel
        union = Raster.raster_union(self.tiles(), 1, "MEAN")
        assert union.dump_values(1, True) == [1, 1, None, 1, 2, 3, None, 3, 3]
        assert union.dump_values(1, False) == [1, 1, -9999, 1, 2, 3, -9999, 3, 3]

    def test_an_aggregate_over_no_values_is_none(self):
        assert Raster.summary_stats_agg([], 1, True) is None
        assert Raster.raster_union([], 1, "MEAN") is None

    def test_an_operator_dispatches_on_its_operand(self):
        tile = self.tiles()[0]
        assert tile.add(1.5).summary_stats(1, True).mean() == 2.5
        assert tile.add(tile).summary_stats(1, True).mean() == 2
        with pytest.raises(TypeError):
            tile.add("1.5")

    def test_an_operator_without_a_commutator_takes_the_number_on_its_left(self):
        """``-`` and ``/`` have no commutator, so the forward member on the tile
        and the static member on the class are one method of one name, as
        #test_an_operator_dispatches_on_its_operand dispatches on the operand:
        ``tile.sub(0.5)`` is SQL's ``tile - 0.5`` and ``Raster.sub(5.0, tile)``
        is ``5.0 - tile``."""
        tile = self.tiles()[0]
        assert tile.sub(0.5).summary_stats(1, True).mean() == 0.5
        assert Raster.sub(5.0, tile).summary_stats(1, True).mean() == 4
        assert tile.div(4.0).summary_stats(1, True).mean() == 0.25
        assert Raster.div(3.0, tile).summary_stats(1, True).mean() == 3
        with pytest.raises(TypeError):
            tile.sub("0.5")

    def test_an_argument_takes_the_default_of_its_own_sql_argument(self):
        """SQL takes the band last, with a default, and C before the span: the span has no
        default, and a trajectory over the first of #tiles, whose pixels hold 1, reads it."""
        import inspect

        from pymeos import FloatSpan, TGeomPoint

        assert inspect.signature(Raster.e_value).parameters["vspan"].default is inspect.Parameter.empty
        tile = self.tiles()[0]
        traj = TGeomPoint("SRID=3857;[Point(0.5 0.5)@2000-01-01, Point(1.5 1.5)@2000-01-02]")
        assert Raster.e_value(traj, tile, 1, FloatSpan("[1, 2]")) is True
        assert Raster.a_value(traj, tile, 1, FloatSpan("[2, 3]")) is False

    def test_a_writer_takes_its_options(self):
        """A writer of the raster takes its creation options as a list, built as
        #test_statistics_of_a_band_span_the_tiles builds its tiles; GTiff is the
        writer every GDAL MEOS links carries."""
        tile = Raster.make_empty(2, 2, 0, 2, 1, -1, 0, 0, 3857).add_band(1, "8BUI", 7, 0, False)
        assert tile.as_tiff(["TILED=NO"], 3857)[:2] in (b"II", b"MM")


class TestRasterBlocks(TestPyMEOS):
    """The rows a raster answers and the blocks of pixels it takes, as blocks_test.go of
    GoMEOS tests them"""

    @staticmethod
    def grid(value):
        """A raster of three columns and two rows holding ``value``, as #tiles builds its own"""
        return Raster.make_empty(3, 2, 0, 2, 1, -1, 0, 0, 3857).add_band(1, "64BF", value, -9999, True)

    @staticmethod
    def pixels(raster):
        """The value of each pixel holding data, by its column and row, as #pixels of GoMEOS's"""
        return {(p.x, p.y): p.val for p in raster.pixel_as_points(1, True)}

    def test_a_block_sets_its_pixels(self):
        tile = self.grid(0).set_values(1, 1, 1, [[1.5, None, 3.5], [4.5, 5.5, 6.5]])
        assert self.pixels(tile) == {(1, 1): 1.5, (3, 1): 3.5, (1, 2): 4.5, (2, 2): 5.5, (3, 2): 6.5}

    def test_a_block_leaves_pixels_unset(self):
        # A None flag sets its pixel, as a False one does
        noset = [[None, True, False], [False, None, True]]
        tile = self.grid(7).set_values(1, 1, 1, [[1, 2, 3], [4, 5, 6]], noset)
        assert self.pixels(tile) == {(1, 1): 1, (2, 1): 7, (3, 1): 3, (1, 2): 4, (2, 2): 5, (3, 2): 7}

    @pytest.mark.parametrize("values", [None, [], [[]], [[1, 2], [3]]])
    def test_a_block_of_uneven_rows_is_refused(self, values):
        with pytest.raises(ValueError, match="values"):
            self.grid(0).set_values(1, 1, 1, values)

    def test_a_pixel_is_a_row_with_its_point(self):
        rows = self.grid(7).pixel_as_points()
        assert [type(r) for r in rows] == [PixelAsPoints] * 6
        assert (rows[0].geom.x, rows[0].geom.y, rows[0].val, rows[0].x, rows[0].y) == (0, 2, 7, 1, 1)

    def test_the_pixels_of_one_value_are_one_polygon(self):
        (row,) = self.grid(7).dump_as_polygons()
        assert isinstance(row, GeomVal)
        assert (row.geom.geom_type, row.geom.bounds, row.val) == ("Polygon", (0, 0, 3, 2), 7)

    def test_the_values_are_counted(self):
        tile = self.grid(7).set_values(1, 1, 1, [[1, 1, 2]])
        assert sorted(tile.value_count()) == [ValueCount(1, 2), ValueCount(2, 1), ValueCount(7, 3)]
        assert tile.value_count(1, True, [1, 9], 0) == [ValueCount(1, 2), ValueCount(9, 0)]
