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

import inspect
from random import Random

import pytest
import shapely

import pymeos
from pymeos import (
    FloatSpan,
    HistogramCells,
    IndexNeighbor,
    MeosArray,
    MeosException,
    NDStats,
    RTree,
    RTreeNNCursor,
    SpanStats,
    SPNNCursor,
    SPTree,
    STBox,
    TBox,
    TemporalStats,
    TFloatSeq,
    TGeomPointInst,
)
from tests.conftest import TestPyMEOS

COUNT = 500


def _boxes(seed: int, side: float = 8) -> list[tuple[float, float, float, float]]:
    """The bounds of COUNT boxes in a square of side 100."""
    rnd = Random(seed)
    at = [(rnd.uniform(0, 100), rnd.uniform(0, 100)) for _ in range(COUNT)]
    return [(x, y, x + rnd.uniform(0, side), y + rnd.uniform(0, side)) for x, y in at]


def _stbox(b) -> STBox:
    return STBox(f"STBOX X(({b[0]!r},{b[1]!r}),({b[2]!r},{b[3]!r}))")


def _overlaps(a, b) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def _contains(a, b) -> bool:
    return a[0] <= b[0] and b[2] <= a[2] and a[1] <= b[1] and b[3] <= a[3]


def _ids(result: MeosArray) -> list[int]:
    return [result.id(i) for i in range(result.count())]


TREES = {
    "rtree": (RTree.create_stbox, RTreeNNCursor),
    "quadtree": (lambda: SPTree.create_stbox("quadtree"), SPNNCursor),
    "kdtree": (lambda: SPTree.create_stbox("kdtree"), SPNNCursor),
}


class TestIndex(TestPyMEOS):
    """The in-memory indexes answer what a scan of the boxes answers, as #TestRows compares
    the rows of a function with its SQL answer."""

    @pytest.fixture(params=TREES)
    def tree(self, request):
        """An index over the boxes of seed 1, the box at position i under the id i, and the
        class of its nearest-neighbor walk."""
        create, cursor = TREES[request.param]
        tree = create()
        for i, b in enumerate(_boxes(1)):
            assert tree.insert_stbox(_stbox(b), i)
        return tree, cursor

    @pytest.mark.parametrize(
        "op, test",
        [("overlaps", _overlaps), ("contains", _contains), ("contained", lambda a, b: _contains(b, a))],
    )
    def test_a_search_answers_the_ids_a_scan_finds(self, tree, op, test):
        result, found = MeosArray.create_index_result(), 0
        for query in [(40, 40, 60, 60), (10, 10, 10.5, 10.5), (200, 200, 201, 201), *_boxes(1)[:5]]:
            expected = [i for i, b in enumerate(_boxes(1)) if test(b, query)]
            assert tree[0].search_stbox(op, _stbox(query), result) == len(expected)
            assert sorted(_ids(result)) == expected
            found += len(expected)
        assert found > 0

    def test_a_join_answers_the_pairs_a_scan_finds(self, tree):
        other = type(tree[0]).create_stbox(*(["quadtree"] if isinstance(tree[0], SPTree) else []))
        for i, b in enumerate(_boxes(2)):
            other.insert_stbox(_stbox(b), i)
        result = MeosArray.create_index_result()
        expected = {(i, j) for i, a in enumerate(_boxes(1)) for j, b in enumerate(_boxes(2)) if _overlaps(a, b)}
        assert tree[0].join(other, "overlaps", result) == len(expected) > 0
        ids = _ids(result)
        assert set(zip(ids[::2], ids[1::2], strict=True)) == expected

    def test_a_walk_answers_the_neighbors_in_order_of_distance(self, tree):
        def distance(b):
            dx, dy = max(b[0] - 50, 0, 50 - b[2]), max(b[1] - 50, 0, 50 - b[3])
            return (dx * dx + dy * dy) ** 0.5

        cursor = tree[1].open_stbox(tree[0], _stbox((50, 50, 50, 50)))
        walk = []
        while (neighbor := cursor.next()) is not None:
            assert type(neighbor) is IndexNeighbor
            walk.append(neighbor)
        assert cursor.next() is None
        boxes = _boxes(1)
        assert sorted(n.id for n in walk) == list(range(COUNT))
        assert [n.distance for n in walk] == sorted(n.distance for n in walk)
        assert all(n.distance == pytest.approx(distance(boxes[n.id])) for n in walk)

    def test_a_load_answers_as_inserts_do(self):
        boxes = _boxes(1)
        tree, result = RTree.create_stbox(), MeosArray.create_index_result()
        assert tree.load_stbox([_stbox(b) for b in boxes], [10 * i for i in range(COUNT)])
        assert tree.num_entries() == COUNT
        tree.search_stbox("overlaps", _stbox((40, 40, 60, 60)), result)
        assert sorted(_ids(result)) == [10 * i for i, b in enumerate(boxes) if _overlaps(b, (40, 40, 60, 60))]

    def test_an_unknown_operator_is_refused(self, tree):
        with pytest.raises(MeosException):
            tree[0].search_stbox("near", _stbox((0, 0, 1, 1)), MeosArray.create_index_result())

    def test_an_argument_of_another_class_is_refused(self, tree):
        with pytest.raises(TypeError):
            tree[0].search_stbox("overlaps", FloatSpan("[1, 2]"), MeosArray.create_index_result())


class TestStats(TestPyMEOS):
    """The statistics estimate the share a scan counts, and cross as bytes, as #TestIndex
    compares an index with a scan."""

    def _spans(self, seed: int):
        rnd = Random(seed)
        bounds = [(x, x + rnd.uniform(0.1, 10)) for x in (rnd.uniform(0, 100) for _ in range(COUNT))]
        return bounds, SpanStats.make([FloatSpan(f"[{a!r}, {b!r}]") for a, b in bounds], 100)

    def test_span_stats_estimate_a_restriction_and_a_join(self):
        (a, stats1), (b, stats2) = self._spans(1), self._spans(2)
        share = sum(lo <= 30 and hi >= 20 for lo, hi in a) / COUNT
        assert stats1.sel("&&", FloatSpan("[20, 30]")) == pytest.approx(share, abs=0.02)
        share = sum(lo <= hi2 and lo2 <= hi for lo, hi in a for lo2, hi2 in b) / COUNT**2
        assert stats1.joinsel("&&", stats2) == pytest.approx(share, abs=0.02)

    def test_span_stats_answer_their_histograms(self):
        bounds, stats = self._spans(1)
        histogram, lengths = stats.bounds(), stats.lengths()
        assert histogram[0].lower() == min(lo for lo, _ in bounds)
        assert histogram[-1].upper() == max(hi for _, hi in bounds)
        assert lengths == sorted(lengths)
        assert lengths[-1] == pytest.approx(max(hi - lo for lo, hi in bounds))

    def test_temporal_stats_answer_those_of_the_values_and_of_the_time(self):
        rnd = Random(3)
        low = [rnd.uniform(0, 100) for _ in range(COUNT)]
        stats = TemporalStats.make([TFloatSeq(f"[{v!r}@2001-01-01, {v + 5!r}@2001-01-02]") for v in low], 100)
        share = sum(v <= 30 and v + 5 >= 20 for v in low) / COUNT
        assert stats.value().sel("&&", FloatSpan("[20, 30]")) == pytest.approx(share, abs=0.02)
        assert stats.sel("&&", TBox("TBOXFLOAT X([20, 30])")) == pytest.approx(share, abs=0.02)
        assert len(stats.time().bounds()) > 0

    def test_nd_stats_estimate_geometries_and_temporal_points(self):
        rnd = Random(4)
        at = [(rnd.uniform(0, 100), rnd.uniform(0, 100)) for _ in range(COUNT)]
        share = sum(20 <= x <= 60 and 20 <= y <= 60 for x, y in at) / COUNT
        box = _stbox((20, 20, 60, 60))
        geo = NDStats.make_geo([shapely.Point(p) for p in at], 100)
        assert geo.sel_geo("&&", box) == pytest.approx(share, abs=0.05)
        points = [TGeomPointInst(f"Point({x!r} {y!r})@2001-01-01") for x, y in at]
        stats, time = NDStats.make(points, 100), TemporalStats.make(points, 100)
        assert stats.sel(time, "&&", box) == pytest.approx(share, abs=0.05)
        cells = stats.histogram()
        assert isinstance(cells, HistogramCells)
        assert len(cells.boxes) == len(cells.values)
        assert sum(cells.values) == pytest.approx(COUNT)

    def test_statistics_cross_as_bytes(self):
        stats = self._spans(1)[1]
        again = SpanStats.deserialize(stats.serialize())
        assert again.serialize() == stats.serialize()
        assert again.sel("&&", FloatSpan("[20, 30]")) == stats.sel("&&", FloatSpan("[20, 30]"))
        with pytest.raises(MeosException):
            SpanStats.deserialize(stats.serialize()[:-1])


class TestFreed(TestPyMEOS):
    """An object released by a call refuses every other one, where a call on the memory MEOS
    freed would crash, as #test_an_unknown_operator_is_refused tests an error of MEOS."""

    def _objects(self):
        geoms = [shapely.Point(i, i) for i in range(10)]
        temps = [TFloatSeq(f"[{i}@2001-01-01, {i + 1}@2001-01-02]") for i in range(10)]
        rtree, sptree = RTree.create_stbox(), SPTree.create_stbox("quadtree")
        box = _stbox((0, 0, 1, 1))
        yield rtree, "free"
        yield sptree, "free"
        yield RTreeNNCursor.open_stbox(RTree.create_stbox(), box), "close"
        yield SPNNCursor.open_stbox(SPTree.create_stbox("kdtree"), box), "close"
        yield SpanStats.make([FloatSpan("[1, 2]")] * 3, 10), "free"
        yield TemporalStats.make(temps, 10), "free"
        yield NDStats.make_geo(geoms, 10), "free_geo"
        yield MeosArray.create_index_result(), "destroy"

    def _value(self, annotation: str):
        """An argument of the class a member states."""
        return {
            "int": 1,
            "str": "overlaps",
            "Span": FloatSpan("[1, 2]"),
            "TBox": TBox("TBOXFLOAT X([1, 2])"),
            "STBox": _stbox((0, 0, 1, 1)),
            "Temporal": TFloatSeq("[1@2001-01-01, 2@2001-01-02]"),
            "MeosArray": MeosArray.create_index_result(),
            "RTree": RTree.create_stbox(),
            "SPTree": SPTree.create_stbox("quadtree"),
            "SpanStats": SpanStats.make([FloatSpan("[1, 2]")] * 3, 10),
            "TemporalStats": TemporalStats.make([TFloatSeq("[1@2001-01-01, 2@2001-01-02]")] * 3, 10),
            "NDStats": NDStats.make_geo([shapely.Point(1, 1), shapely.Point(2, 2)], 10),
            "list[int]": [1],
            "list[Span]": [FloatSpan("[1, 2]")],
            "list[TBox]": [TBox("TBOXFLOAT X([1, 2])")],
            "list[STBox]": [_stbox((0, 0, 1, 1))],
        }.get(annotation)

    def test_every_call_on_a_released_object_is_refused(self):
        called = 0
        for obj, release in self._objects():
            getattr(obj, release)()
            for name, member in inspect.getmembers(obj, inspect.ismethod):
                if name.startswith("_"):
                    continue
                if name in ("free", "free_geo", "close", "destroy", "destroy_free", "reset", "reset_free"):
                    member()  # MEOS releases nothing for NULL
                    continue
                params = list(inspect.signature(member).parameters.values())
                args = [self._value(p.annotation) for p in params]
                if any(a is None for a in args):
                    assert any("TPCBox" in p.annotation for p in params), (name, params)
                    continue
                if "oper" in [p.name for p in params]:
                    args = ["&&" if p.name == "oper" else a for p, a in zip(params, args, strict=True)]
                with pytest.raises(MeosException):
                    member(*args)
                called += 1
        assert called > 40

    def test_the_classes_are_exported_at_the_root(self):
        for name in pymeos.value.__all__:
            assert getattr(pymeos, name) is getattr(pymeos.value, name)
