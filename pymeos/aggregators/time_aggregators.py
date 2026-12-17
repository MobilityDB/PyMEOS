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

from datetime import datetime

from ..collections import Span, SpanSet, TsTzSet, TsTzSpan, TsTzSpanSet
from .aggregator import BaseAggregator


class TimeInstantaneousUnionAggregator(BaseAggregator):
    """
    Union of :class:`~datetime.datetime` and :class:`TsTzSet` values, a :class:`TsTzSet`:
    deprecated alias of ``TsTzSet.set_union_agg`` (#BaseAggregator).
    """

    _member = "set_union_agg"

    @classmethod
    def _check(cls, value) -> None:
        if not isinstance(value, (datetime, TsTzSet)):
            cls._error(value)

    @classmethod
    def _successors(cls, values: list) -> list[str]:
        # One class answers whatever the values: TsTzSet.set_union_agg, for the instants and the sets
        return ["TsTzSet.set_union_agg"]

    @classmethod
    def _answer(cls, values: list):
        instants = [v for v in values if isinstance(v, datetime)]
        sets = [v for v in values if isinstance(v, TsTzSet)]
        partials = [TsTzSet.set_union_agg(group) for group in (instants, sets) if group]
        if not partials:
            return None
        return partials[0] if len(partials) == 1 else TsTzSet.set_union_agg(partials)


class TimeContinuousUnionAggregator(BaseAggregator):
    """
    Union of :class:`TsTzSpan` and :class:`TsTzSpanSet` values, a :class:`TsTzSpanSet`:
    deprecated alias of ``TsTzSpan.span_union_agg`` and ``TsTzSpanSet.spanset_union_agg``
    (#BaseAggregator).
    """

    _member = "span_union_agg"

    @classmethod
    def _check(cls, value) -> None:
        if not isinstance(value, (TsTzSpan, TsTzSpanSet)):
            cls._error(value)

    @classmethod
    def _successors(cls, values: list) -> list[str]:
        """The generated members #_answer calls: Span.span_union_agg over the spans,
        SpanSet.spanset_union_agg over the span sets and over the two partial unions."""
        spans = any(isinstance(v, TsTzSpan) for v in values)
        spansets = any(isinstance(v, TsTzSpanSet) for v in values)
        return (["Span.span_union_agg"] if spans else []) + (["SpanSet.spanset_union_agg"] if spansets else [])

    @classmethod
    def _answer(cls, values: list):
        spans = [v for v in values if isinstance(v, TsTzSpan)]
        spansets = [v for v in values if isinstance(v, TsTzSpanSet)]
        partials = ([Span.span_union_agg(spans)] if spans else []) + (
            [SpanSet.spanset_union_agg(spansets)] if spansets else []
        )
        if not partials:
            return None
        return partials[0] if len(partials) == 1 else SpanSet.spanset_union_agg(partials)


__all__ = ["TimeInstantaneousUnionAggregator", "TimeContinuousUnionAggregator"]
