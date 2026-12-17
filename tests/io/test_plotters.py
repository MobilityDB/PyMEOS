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

from datetime import datetime, timezone

import pytest

pytest.importorskip("matplotlib")  # the optional `plot` extra

import matplotlib  # noqa: E402

matplotlib.use("Agg")

from pymeos import (  # noqa: E402
    DateSet,
    DateSpan,
    DateSpanSet,
    FloatSpan,
    IntSpan,
    STBox,
    TBox,
    TFloatSeq,
    TFloatSeqSet,
    TGeogPointSeq,
    TGeomPointSeq,
    TGeomPointSeqSet,
    TIntSeq,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)
from pymeos.plotters import (  # noqa: E402
    BoxPlotter,
    SpanPlotter,
    TemporalPointSequencePlotter,
    TemporalPointSequenceSetPlotter,
    TemporalSequencePlotter,
    TemporalSequenceSetPlotter,
    TimePlotter,
)
from tests.conftest import TestPyMEOS  # noqa: E402

# Each plotter method and a value it draws: every method draws through the members of the
# generated classes
DRAWINGS = [
    (TimePlotter.plot_timestamp, datetime(2019, 9, 1, tzinfo=timezone.utc)),
    (TimePlotter.plot_tstzset, TsTzSet("{2019-09-01, 2019-09-03}")),
    (TimePlotter.plot_tstzspan, TsTzSpan("[2019-09-01, 2019-09-03)")),
    (TimePlotter.plot_tstzspanset, TsTzSpanSet("{[2019-09-01, 2019-09-02], (2019-09-04, 2019-09-05)}")),
    (SpanPlotter.plot_span, IntSpan("[1, 3)")),
    (SpanPlotter.plot_span, FloatSpan("[1.5, 2.5]")),
    (BoxPlotter.plot_tbox, TBox("TBOXFLOAT XT([1.5, 2.5],[2019-09-01, 2019-09-02])")),
    (BoxPlotter.plot_tbox, TBox("TBOXFLOAT X([1.5, 2.5])")),
    (BoxPlotter.plot_tbox, TBox("TBOX T([2019-09-01, 2019-09-02])")),
    (BoxPlotter.plot_stbox_xy, STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")),
    (BoxPlotter.plot_stbox_xt, STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")),
    (BoxPlotter.plot_stbox_yt, STBox("STBOX XT(((1,1),(2,2)),[2019-09-01, 2019-09-02])")),
    (TemporalSequencePlotter.plot, TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-03]")),
    (TemporalSequencePlotter.plot, TIntSeq("[1@2019-09-01, 2@2019-09-03]")),
    (TemporalSequencePlotter.plot, TFloatSeq("{1.5@2019-09-01, 2.5@2019-09-03}")),
    (TemporalSequenceSetPlotter.plot, TFloatSeqSet("{[1.5@2019-09-01, 2.5@2019-09-03], [3@2019-09-05]}")),
    (TemporalPointSequencePlotter.plot_xy, TGeomPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]")),
    (TemporalPointSequencePlotter.plot_xy, TGeogPointSeq("[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03]")),
    (
        TemporalPointSequenceSetPlotter.plot_xy,
        TGeomPointSeqSet("{[Point(1 1)@2019-09-01, Point(3 3)@2019-09-03], [Point(4 4)@2019-09-05]}"),
    ),
]


class TestPlotters(TestPyMEOS):
    @pytest.mark.parametrize(
        "method, value",
        DRAWINGS,
        ids=[f"{m.__qualname__}-{type(v).__name__}-{i}" for i, (m, v) in enumerate(DRAWINGS)],
    )
    def test_plot(self, method, value):
        # Each method draws its value, as #test_tfloat_numeric_sidecars_roundtrip writes and
        # reads each value of its module
        import matplotlib.pyplot as plt

        assert method(value) is not None
        plt.close("all")

    @pytest.mark.parametrize(
        "value, method",
        [
            (DateSet("{2019-09-01, 2019-09-03}"), "plot_tstzspanset"),
            (DateSpan("[2019-09-01, 2019-09-03]"), "plot_tstzspan"),
            (DateSpanSet("{[2019-09-01, 2019-09-02], [2019-09-04, 2019-09-05]}"), "plot_tstzspanset"),
        ],
        ids=lambda v: type(v).__name__ if not isinstance(v, str) else v,
    )
    def test_released_date_plot(self, value, method):
        # The plot of the dates of PyMEOS 1.3.0 draws the times they span, as #test_plot draws
        # the times
        import matplotlib.pyplot as plt

        with pytest.warns(DeprecationWarning, match=f"plot is deprecated, use TimePlotter.{method}"):
            assert value.plot() is not None
        plt.close("all")
