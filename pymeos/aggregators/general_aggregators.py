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

from ..collections import Span, TsTzSet, TsTzSpan, TsTzSpanSet
from ..temporal import Temporal, TInt
from .aggregator import BaseAggregator, _named, _owner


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


def _count_members(values: list) -> list[str]:
    """The generated members #_count calls for ``values`` (#_named), the sum of the partial counts included."""
    instants = any(isinstance(v, datetime) for v in values)
    others = [v for v in values if not isinstance(v, datetime)]
    names = list(dict.fromkeys((["TsTzSet.t_count"] if instants else []) + [_named(v, "t_count") for v in others]))
    # #_count adds its partial counts, one for the instants and one per class of #_by_owner
    partials = int(instants) + len({_owner(v, "t_count") for v in others})
    return names + ["TInt.t_sum"] if partials > 1 else names


class TemporalInstantCountAggregator(BaseAggregator):
    """
    Temporal count of instantaneous values: :class:`~datetime.datetime`, :class:`TsTzSet`,
    and temporal values of discrete interpolation. Deprecated alias of the ``t_count``
    member of the values' class (#BaseAggregator).
    """

    _member = "t_count"

    @classmethod
    def _check(cls, value) -> None:
        if not (
            isinstance(value, (datetime, TsTzSet)) or (isinstance(value, Temporal) and value.interp() == "Discrete")
        ):
            cls._error(value)

    @classmethod
    def _successors(cls, values: list) -> list[str]:
        return _count_members(values)

    @classmethod
    def _answer(cls, values: list):
        return _count(cls, values)


class TemporalPeriodCountAggregator(BaseAggregator):
    """
    Temporal count of values over periods: :class:`TsTzSpan`, :class:`TsTzSpanSet`, and
    temporal values of continuous interpolation. Deprecated alias of the ``t_count``
    member of the values' class (#BaseAggregator).
    """

    _member = "t_count"

    @classmethod
    def _check(cls, value) -> None:
        if not (
            isinstance(value, (TsTzSpan, TsTzSpanSet)) or (isinstance(value, Temporal) and value.interp() != "Discrete")
        ):
            cls._error(value)

    @classmethod
    def _successors(cls, values: list) -> list[str]:
        return _count_members(values)

    @classmethod
    def _answer(cls, values: list):
        return _count(cls, values)


class TemporalExtentAggregator(BaseAggregator):
    """
    Time extent of times and temporal values, a :class:`TsTzSpan`: deprecated alias of
    the ``extent`` member of the times' class, a temporal value read by its
    ``to_tstzspan`` (#BaseAggregator).
    """

    _member = "extent"

    @classmethod
    def _check(cls, value) -> None:
        if not isinstance(value, (datetime, TsTzSet, TsTzSpan, TsTzSpanSet, Temporal)):
            cls._error(value)

    @classmethod
    def _successors(cls, values: list) -> list[str]:
        """The generated members #_answer calls: an instant's extent, a temporal value's
        to_tstzspan, a time's extent (#_named), and Span.extent over the partial extents."""
        names = []
        for v in values:
            if isinstance(v, datetime):
                names.append("TsTzSet.extent")
            elif isinstance(v, Temporal):
                names.append(_named(v, "to_tstzspan"))
            else:
                names.append(_named(v, "extent"))
        partials = (
            (1 if any(isinstance(v, datetime) for v in values) else 0)
            + sum(1 for v in values if isinstance(v, Temporal))
            + len({_owner(v, "extent") for v in values if isinstance(v, (TsTzSet, TsTzSpan, TsTzSpanSet))})
        )
        names = list(dict.fromkeys(names))
        return names + ["Span.extent"] if partials > 1 else names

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
