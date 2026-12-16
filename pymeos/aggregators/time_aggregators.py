from datetime import datetime

from ..collections import Span, SpanSet, TsTzSet, TsTzSpan, TsTzSpanSet
from .aggregator import BaseAggregator


class TimeInstantaneousUnionAggregator(BaseAggregator):
    """
    Union of :class:`~datetime.datetime` and :class:`TsTzSet` values, a :class:`TsTzSet`:
    deprecated alias of ``TsTzSet.set_union_agg`` (#BaseAggregator).
    """

    _successor = "TsTzSet.set_union_agg"

    @classmethod
    def _check(cls, value) -> None:
        if not isinstance(value, (datetime, TsTzSet)):
            cls._error(value)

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

    _successor = "TsTzSpanSet.spanset_union_agg"

    @classmethod
    def _check(cls, value) -> None:
        if not isinstance(value, (TsTzSpan, TsTzSpanSet)):
            cls._error(value)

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
