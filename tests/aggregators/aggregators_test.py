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

import re
from datetime import date, datetime, timezone

import pytest

from pymeos import (
    DateSet,
    DateSpan,
    FloatSet,
    FloatSpan,
    IntSet,
    IntSpan,
    Set,
    Span,
    STBox,
    TBool,
    TBoolSeq,
    TBoolSeqSet,
    TBox,
    TFloat,
    TFloatSeq,
    TFloatSeqSet,
    TGeomPoint,
    TGeomPointSeq,
    TInt,
    TIntSeq,
    TIntSeqSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
    TText,
    TTextSeq,
    TTextSeqSet,
)
from pymeos.aggregators import (
    TemporalAndAggregator,
    TemporalAverageAggregator,
    TemporalExtentAggregator,
    TemporalFloatMaxAggregator,
    TemporalFloatMinAggregator,
    TemporalFloatSumAggregator,
    TemporalInstantCountAggregator,
    TemporalIntMaxAggregator,
    TemporalIntMinAggregator,
    TemporalIntSumAggregator,
    TemporalNumberExtentAggregator,
    TemporalOrAggregator,
    TemporalPeriodCountAggregator,
    TemporalPointExtentAggregator,
    TemporalTextMaxAggregator,
    TemporalTextMinAggregator,
    TimeContinuousUnionAggregator,
    TimeInstantaneousUnionAggregator,
)
from tests.conftest import TestPyMEOS


class TestAggregators(TestPyMEOS):
    """Every aggregator on two overlapping inputs, laid out as #TestTBoxConstructors is."""

    ints = [TIntSeq("[1@2000-01-01, 3@2000-01-03]"), TIntSeq("[2@2000-01-02, 2@2000-01-04]")]
    floats = [TFloatSeq("[1@2000-01-01, 3@2000-01-03]"), TFloatSeq("[2@2000-01-02, 2@2000-01-04]")]
    bools = [TBoolSeq("[t@2000-01-01, f@2000-01-03]"), TBoolSeq("[t@2000-01-02, t@2000-01-04]")]
    texts = [TTextSeq('["a"@2000-01-01, "c"@2000-01-03]'), TTextSeq('["b"@2000-01-02, "b"@2000-01-04]')]
    points = [
        TGeomPointSeq("[POINT(0 0)@2000-01-01, POINT(2 2)@2000-01-03]"),
        TGeomPointSeq("[POINT(1 3)@2000-01-02, POINT(1 3)@2000-01-04]"),
    ]
    spans = [TsTzSpan("[2000-01-01, 2000-01-03]"), TsTzSpan("[2000-01-02, 2000-01-04]")]
    sets = [TsTzSet("{2000-01-01, 2000-01-03}"), TsTzSet("{2000-01-02, 2000-01-03}")]

    @pytest.mark.parametrize(
        "aggregator, inputs, expected",
        [
            (
                TemporalAndAggregator,
                bools,
                TBoolSeqSet("{[t@2000-01-01, f@2000-01-03], (t@2000-01-03, t@2000-01-04]}"),
            ),
            (TemporalOrAggregator, bools, TBoolSeqSet("{[t@2000-01-01, t@2000-01-04]}")),
            (
                TemporalIntMaxAggregator,
                ints,
                TIntSeqSet("{[1@2000-01-01, 2@2000-01-02, 3@2000-01-03], (2@2000-01-03, 2@2000-01-04]}"),
            ),
            (
                TemporalIntMinAggregator,
                ints,
                TIntSeqSet("{[1@2000-01-01, 2@2000-01-03, 2@2000-01-04]}"),
            ),
            (
                TemporalIntSumAggregator,
                ints,
                TIntSeqSet("{[1@2000-01-01, 3@2000-01-02, 5@2000-01-03], (2@2000-01-03, 2@2000-01-04]}"),
            ),
            (
                TemporalFloatMaxAggregator,
                floats,
                TFloatSeqSet("{[1@2000-01-01, 3@2000-01-03], (2@2000-01-03, 2@2000-01-04]}"),
            ),
            (
                TemporalFloatMinAggregator,
                floats,
                TFloatSeqSet("{[1@2000-01-01, 2@2000-01-02, 2@2000-01-04]}"),
            ),
            (
                TemporalFloatSumAggregator,
                floats,
                TFloatSeqSet(
                    "{[1@2000-01-01, 2@2000-01-02), [4@2000-01-02, 5@2000-01-03], (2@2000-01-03, 2@2000-01-04]}"
                ),
            ),
            (
                TemporalAverageAggregator,
                floats,
                TFloatSeqSet("{[1@2000-01-01, 2@2000-01-02, 2.5@2000-01-03], (2@2000-01-03, 2@2000-01-04]}"),
            ),
            (
                TemporalTextMaxAggregator,
                texts,
                TTextSeqSet('{["a"@2000-01-01, "b"@2000-01-02, "c"@2000-01-03], ("b"@2000-01-03, "b"@2000-01-04]}'),
            ),
            (
                TemporalTextMinAggregator,
                texts,
                TTextSeqSet('{["a"@2000-01-01, "b"@2000-01-03, "b"@2000-01-04]}'),
            ),
            (
                TemporalInstantCountAggregator,
                sets,
                TIntSeq("{1@2000-01-01, 1@2000-01-02, 2@2000-01-03}"),
            ),
            (
                TemporalPeriodCountAggregator,
                spans,
                TIntSeqSet("{[1@2000-01-01, 2@2000-01-02, 2@2000-01-03], (1@2000-01-03, 1@2000-01-04]}"),
            ),
            (
                TimeInstantaneousUnionAggregator,
                sets,
                TsTzSet("{2000-01-01, 2000-01-02, 2000-01-03}"),
            ),
            (
                TimeContinuousUnionAggregator,
                spans,
                TsTzSpanSet("{[2000-01-01, 2000-01-04]}"),
            ),
        ],
        ids=[
            "And",
            "Or",
            "IntMax",
            "IntMin",
            "IntSum",
            "FloatMax",
            "FloatMin",
            "FloatSum",
            "Average",
            "TextMax",
            "TextMin",
            "InstantCount",
            "PeriodCount",
            "InstantaneousUnion",
            "ContinuousUnion",
        ],
    )
    def test_aggregate(self, aggregator, inputs, expected):
        assert aggregator.aggregate(inputs) == expected

    @pytest.mark.parametrize(
        "aggregator, inputs, expected",
        [
            (
                TemporalNumberExtentAggregator,
                floats,
                TBox("TBOXFLOAT XT([1, 3],[2000-01-01, 2000-01-04])"),
            ),
            (
                TemporalPointExtentAggregator,
                points,
                STBox("STBOX XT(((0,0),(2,3)),[2000-01-01, 2000-01-04])"),
            ),
            (TemporalExtentAggregator, ints, TsTzSpan("[2000-01-01, 2000-01-04]")),
        ],
        ids=["NumberExtent", "PointExtent", "TimeExtent"],
    )
    def test_extent(self, aggregator, inputs, expected):
        assert aggregator.aggregate(inputs) == expected

    @pytest.mark.parametrize(
        "extent, inputs, expected",
        [
            (TFloat.extent, floats, TBox("TBOXFLOAT XT([1, 3],[2000-01-01, 2000-01-04])")),
            (TInt.extent, ints, TBox("TBOXINT XT([1, 4),[2000-01-01, 2000-01-04])")),
            (TGeomPoint.extent, points, STBox("STBOX XT(((0,0),(2,3)),[2000-01-01, 2000-01-04])")),
            (TBool.extent, bools, TsTzSpan("[2000-01-01, 2000-01-04]")),
            (TText.extent, texts, TsTzSpan("[2000-01-01, 2000-01-04]")),
            (Span.extent, spans, TsTzSpan("[2000-01-01, 2000-01-04]")),
            (Set.extent, sets, TsTzSpan("[2000-01-01, 2000-01-03]")),
        ],
        ids=["TFloat", "TInt", "TGeomPoint", "TBool", "TText", "Span", "Set"],
    )
    def test_generated_extent(self, extent, inputs, expected):
        """The generated extent on the inputs and answers of #test_extent: the catalog states
        no final function for it, so the answer is the state."""
        assert extent(inputs) == expected

    @pytest.mark.parametrize(
        "extent",
        [TFloat.extent, TGeomPoint.extent, TBool.extent, Span.extent],
        ids=["TFloat", "TGeomPoint", "TBool", "Span"],
    )
    def test_generated_extent_of_no_values(self, extent):
        """No values answer None, as #test_generated_extent's aggregate of none."""
        assert extent([]) is None

    times = [
        datetime(2000, 1, 1, tzinfo=timezone.utc),
        datetime(2000, 1, 3, tzinfo=timezone.utc),
        datetime(2000, 1, 3, tzinfo=timezone.utc),
        datetime(2000, 1, 2, tzinfo=timezone.utc),
    ]

    @pytest.mark.parametrize(
        "generated, aggregator",
        [
            (TsTzSet.t_count, TemporalInstantCountAggregator),
            (TsTzSet.set_union_agg, TimeInstantaneousUnionAggregator),
        ],
        ids=["TCount", "SetUnion"],
    )
    def test_generated_aggregate_of_timestamps(self, generated, aggregator):
        """The aggregates over timestamps, held by TsTzSet, answer as the aggregators of
        #test_aggregate do on the same timestamps, and on sets as on their elements."""
        assert generated(self.times) == aggregator.aggregate(self.times)
        assert generated(self.sets) == aggregator.aggregate(self.sets)

    @pytest.mark.parametrize(
        "extent, values, expected",
        [
            (TsTzSet.extent, times, TsTzSpan("[2000-01-01, 2000-01-03]")),
            (IntSet.extent, [3, 1, 2], IntSpan("[1, 4)")),
            (FloatSet.extent, [3.5, 1.5], FloatSpan("[1.5, 3.5]")),
            (DateSet.extent, [date(2000, 1, 3), date(2000, 1, 1)], DateSpan("[2000-01-01, 2000-01-04)")),
        ],
        ids=["TsTzSet", "IntSet", "FloatSet", "DateSet"],
    )
    def test_generated_extent_of_base_values(self, extent, values, expected):
        """The extent of base values, as #test_generated_extent's of temporal values."""
        assert extent(values) == expected

    @pytest.mark.parametrize(
        "union, values, expected",
        [
            (IntSet.set_union_agg, [3, 1, 3], IntSet("{1, 3}")),
            (FloatSet.set_union_agg, [3.5, 1.5, 3.5], FloatSet("{1.5, 3.5}")),
            (DateSet.set_union_agg, [date(2000, 1, 3), date(2000, 1, 1)], DateSet("{2000-01-01, 2000-01-03}")),
        ],
        ids=["IntSet", "FloatSet", "DateSet"],
    )
    def test_generated_set_union_of_base_values(self, union, values, expected):
        """The union of base values in their set, as #test_generated_aggregate_of_timestamps's."""
        assert union(values) == expected

    def test_generated_aggregate_of_base_values_refuses_a_mixed_list(self):
        """A list no overload of #test_generated_aggregate_of_timestamps takes whole is refused."""
        with pytest.raises(TypeError):
            TsTzSet.t_count([self.times[0], self.sets[0]])

    def test_generated_aggregate_of_no_base_values(self):
        """No values answer None, as #test_generated_extent_of_no_values."""
        assert TsTzSet.set_union_agg([]) is None

    def test_incremental_aggregation(self):
        aggregation = TemporalIntSumAggregator.start_aggregation()
        for temporal in self.ints:
            aggregation.add(temporal)
        assert aggregation.aggregation() == TemporalIntSumAggregator.aggregate(self.ints)

    aggregators = [
        TemporalAndAggregator,
        TemporalOrAggregator,
        TemporalAverageAggregator,
        TemporalNumberExtentAggregator,
        TemporalIntMaxAggregator,
        TemporalIntMinAggregator,
        TemporalIntSumAggregator,
        TemporalFloatMaxAggregator,
        TemporalFloatMinAggregator,
        TemporalFloatSumAggregator,
        TemporalTextMaxAggregator,
        TemporalTextMinAggregator,
        TemporalPointExtentAggregator,
        TemporalInstantCountAggregator,
        TemporalPeriodCountAggregator,
        TemporalExtentAggregator,
        TimeInstantaneousUnionAggregator,
        TimeContinuousUnionAggregator,
    ]

    @pytest.mark.parametrize(
        "aggregator, values, successor",
        [
            (TemporalAndAggregator, bools, "TBool.t_and_agg"),
            (TemporalOrAggregator, bools, "TBool.t_or_agg"),
            (TemporalAverageAggregator, floats, "TFloat.t_avg"),
            (TemporalAverageAggregator, ints, "TInt.t_avg"),
            (TemporalNumberExtentAggregator, floats, "TFloat.extent"),
            (TemporalNumberExtentAggregator, ints, "TInt.extent"),
            (TemporalIntMaxAggregator, ints, "TInt.t_max_agg"),
            (TemporalIntMinAggregator, ints, "TInt.t_min_agg"),
            (TemporalIntSumAggregator, ints, "TInt.t_sum"),
            (TemporalFloatMaxAggregator, floats, "TFloat.t_max_agg"),
            (TemporalFloatMinAggregator, floats, "TFloat.t_min_agg"),
            (TemporalFloatSumAggregator, floats, "TFloat.t_sum"),
            (TemporalTextMaxAggregator, texts, "TText.t_max_agg"),
            (TemporalTextMinAggregator, texts, "TText.t_min_agg"),
            (TemporalPointExtentAggregator, points, "TGeomPoint.extent"),
            (TemporalInstantCountAggregator, sets, "TsTzSet.t_count"),
            (TemporalInstantCountAggregator, [times[0], sets[1]], "TsTzSet.t_count or TInt.t_sum"),
            (TemporalPeriodCountAggregator, spans, "Span.t_count"),
            (TemporalPeriodCountAggregator, points, "TGeomPoint.t_count"),
            (TemporalPeriodCountAggregator, [spans[0], floats[0]], "Span.t_count or TFloat.t_count or TInt.t_sum"),
            (TemporalExtentAggregator, spans, "Span.extent"),
            (TemporalExtentAggregator, floats, "Temporal.to_tstzspan or Span.extent"),
            (TimeInstantaneousUnionAggregator, [times[0], sets[1]], "TsTzSet.set_union_agg"),
            (TimeContinuousUnionAggregator, spans, "Span.span_union_agg"),
            (
                TimeContinuousUnionAggregator,
                [spans[0], TsTzSpanSet("{[2000-01-02, 2000-01-04]}")],
                "Span.span_union_agg or SpanSet.spanset_union_agg",
            ),
        ],
        ids=lambda v: v.__name__ if isinstance(v, type) else None,
    )
    def test_aggregator_is_deprecated(self, aggregator, values, successor):
        """Each aggregator of PyMEOS 1.3.0 warns, naming the generated members that answer the
        values, each by the class defining it, the calls #test_aggregator_of_operands_of_several_classes
        answers through, at once and when an incremental aggregation is read."""
        warned = f"{aggregator.__name__}.aggregate is deprecated, use {successor}, "
        with pytest.warns(DeprecationWarning, match=re.escape(warned)):
            aggregator.aggregate(values)
        aggregation = aggregator.start_aggregation()
        for value in values:
            aggregation.add(value)
        warned = f"{aggregator.__name__}.start_aggregation is deprecated, use {successor}, "
        with pytest.warns(DeprecationWarning, match=re.escape(warned)):
            aggregation.aggregation()

    @pytest.mark.parametrize("aggregator", aggregators, ids=lambda a: a.__name__)
    def test_aggregator_of_no_values_is_deprecated(self, aggregator):
        """No values warn naming the member of the class of the values, as
        #test_aggregator_is_deprecated names the class the values give."""
        with pytest.warns(DeprecationWarning, match=f"{aggregator.__name__}.aggregate is deprecated"):
            aggregator.aggregate([])
        with pytest.warns(DeprecationWarning, match=f"{aggregator.__name__}.start_aggregation is deprecated"):
            aggregator.start_aggregation().aggregation()

    @pytest.mark.parametrize("aggregator", aggregators, ids=lambda a: a.__name__)
    def test_aggregator_of_no_values(self, aggregator):
        """No values answer None, as #test_generated_extent_of_no_values, at once and incrementally."""
        assert aggregator.aggregate([]) is None
        assert aggregator.start_aggregation().aggregation() is None

    @pytest.mark.parametrize(
        "aggregator, inputs, expected",
        [
            (
                TemporalInstantCountAggregator,
                [times[0], sets[1], TIntSeq("{1@2000-01-01, 2@2000-01-03}")],
                TIntSeq("{2@2000-01-01, 1@2000-01-02, 2@2000-01-03}"),
            ),
            (
                TemporalPeriodCountAggregator,
                [spans[0], TFloatSeq("[2@2000-01-02, 2@2000-01-04]")],
                TIntSeqSet("{[1@2000-01-01, 2@2000-01-02, 2@2000-01-03], (1@2000-01-03, 1@2000-01-04]}"),
            ),
            (
                TemporalExtentAggregator,
                [datetime(2000, 1, 9, tzinfo=timezone.utc), sets[1], TFloatSeq("[1@2000-01-03, 3@2000-01-05]")],
                TsTzSpan("[2000-01-02, 2000-01-09]"),
            ),
            (
                TimeInstantaneousUnionAggregator,
                [times[0], sets[1]],
                TsTzSet("{2000-01-01, 2000-01-02, 2000-01-03}"),
            ),
            (
                TimeContinuousUnionAggregator,
                [spans[0], TsTzSpanSet("{[2000-01-02, 2000-01-04], [2000-01-06, 2000-01-07]}")],
                TsTzSpanSet("{[2000-01-01, 2000-01-04], [2000-01-06, 2000-01-07]}"),
            ),
        ],
        ids=["InstantCount", "PeriodCount", "TimeExtent", "InstantaneousUnion", "ContinuousUnion"],
    )
    def test_aggregator_of_operands_of_several_classes(self, aggregator, inputs, expected):
        """An aggregator over operands of several classes answers as on each class alone
        (#test_aggregate), the classes' answers combined, at once and incrementally."""
        assert aggregator.aggregate(inputs) == expected
        aggregation = aggregator.start_aggregation()
        for value in inputs:
            aggregation.add(value)
        assert aggregation.aggregation() == expected

    @pytest.mark.parametrize(
        "aggregator, value",
        [
            (TemporalInstantCountAggregator, floats[0]),
            (TemporalPeriodCountAggregator, TIntSeq("{1@2000-01-01, 2@2000-01-03}")),
            (TimeInstantaneousUnionAggregator, spans[0]),
            (TimeContinuousUnionAggregator, times[0]),
        ],
        ids=["InstantCount", "PeriodCount", "InstantaneousUnion", "ContinuousUnion"],
    )
    def test_aggregator_refuses_an_operand_it_does_not_take(self, aggregator, value):
        """A value the aggregator does not take is refused when added, as PyMEOS 1.3.0 refuses it."""
        with pytest.raises(TypeError, match="Cannot perform aggregation"):
            aggregator.aggregate([value])
        with pytest.raises(TypeError, match="Cannot perform aggregation"):
            aggregator.start_aggregation().add(value)
