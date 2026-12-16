from datetime import datetime

from ..collections import Span, TsTzSet, TsTzSpan, TsTzSpanSet
from ..temporal import Temporal, TInt
from .aggregator import BaseAggregator


def _owner(value, member: str) -> type:
    """The class of ``value`` that defines the generated aggregate ``member``, as #BaseAggregator calls it."""
    return next(c for c in type(value).__mro__ if member in c.__dict__)


def _by_owner(values: list, member: str) -> list:
    """The answers of ``member`` over ``values`` grouped by the class defining it (#_owner), in first-seen order."""
    groups: dict[type, list] = {}
    for value in values:
        groups.setdefault(_owner(value, member), []).append(value)
    return [getattr(owner, member)(group) for owner, group in groups.items()]


def _count(cls, values: list):
    """The temporal count of ``values``: each class's ``t_count``, the partial counts added by ``TInt.t_sum`` (#_by_owner)."""
    if not values:
        return None
    instants = [v for v in values if isinstance(v, datetime)]
    others = [v for v in values if not isinstance(v, datetime)]
    partials = ([TsTzSet.t_count(instants)] if instants else []) + _by_owner(others, "t_count")
    return partials[0] if len(partials) == 1 else TInt.t_sum(partials)


class TemporalInstantCountAggregator(BaseAggregator):
    """
    Temporal count of instantaneous values: :class:`~datetime.datetime`, :class:`TsTzSet`,
    and temporal values of discrete interpolation. Deprecated alias of the ``t_count``
    member of the values' class (#BaseAggregator).
    """

    _successor = "TsTzSet.t_count"

    @classmethod
    def _check(cls, value) -> None:
        if not (
            isinstance(value, (datetime, TsTzSet)) or (isinstance(value, Temporal) and value.interp() == "Discrete")
        ):
            cls._error(value)

    @classmethod
    def _answer(cls, values: list):
        return _count(cls, values)


class TemporalPeriodCountAggregator(BaseAggregator):
    """
    Temporal count of values over periods: :class:`TsTzSpan`, :class:`TsTzSpanSet`, and
    temporal values of continuous interpolation. Deprecated alias of the ``t_count``
    member of the values' class (#BaseAggregator).
    """

    _successor = "TsTzSpan.t_count"

    @classmethod
    def _check(cls, value) -> None:
        if not (
            isinstance(value, (TsTzSpan, TsTzSpanSet)) or (isinstance(value, Temporal) and value.interp() != "Discrete")
        ):
            cls._error(value)

    @classmethod
    def _answer(cls, values: list):
        return _count(cls, values)


class TemporalExtentAggregator(BaseAggregator):
    """
    Time extent of times and temporal values, a :class:`TsTzSpan`: deprecated alias of
    the ``extent`` member of the times' class, a temporal value read by its
    ``to_tstzspan`` (#BaseAggregator).
    """

    _successor = "TsTzSpan.extent"

    @classmethod
    def _check(cls, value) -> None:
        if not isinstance(value, (datetime, TsTzSet, TsTzSpan, TsTzSpanSet, Temporal)):
            cls._error(value)

    @classmethod
    def _answer(cls, values: list):
        if not values:
            return None
        instants = [v for v in values if isinstance(v, datetime)]
        spans = [v.to_tstzspan() for v in values if isinstance(v, Temporal)]
        times = [v for v in values if isinstance(v, (TsTzSet, TsTzSpan, TsTzSpanSet))]
        partials = ([TsTzSet.extent(instants)] if instants else []) + spans + _by_owner(times, "extent")
        return partials[0] if len(partials) == 1 else Span.extent(partials)


__all__ = [
    "TemporalInstantCountAggregator",
    "TemporalPeriodCountAggregator",
    "TemporalExtentAggregator",
]
