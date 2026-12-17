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

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any, Generic, TypeVar

from .._deprecated import warn_deprecated

SourceType = TypeVar("SourceType")
ResultType = TypeVar("ResultType")
SelfAgg = TypeVar("SelfAgg", bound="Aggregation")


def _owner(value: Any, member: str) -> type:
    """The class of ``value`` that defines the generated aggregate ``member``, the class whose member answers it."""
    return next(c for c in type(value).__mro__ if member in c.__dict__)


def _named(value: Any, member: str) -> str:
    """``member`` named by the class defining it for ``value`` (#_owner): ``TGeomPoint.t_count`` for a trip."""
    return f"{_owner(value, member).__name__}.{member}"


class BaseAggregator(Generic[SourceType, ResultType]):
    """
    An aggregator of PyMEOS 1.3.0, kept one release as a deprecated alias of the
    aggregate members the catalog generates on the class of the aggregated values
    (``TFloat.t_avg``, ``TBool.t_and_agg``, ``TsTzSet.t_count``, ...), as
    #deprecated_alias keeps a released method name, warning through #warn_deprecated.

    A subclass names the generated member in ``_member``; #_answer calls that member
    of the class of the values, and a subclass over operands of several classes
    answers by grouping them by class and combining the groups' answers with a
    generated aggregate member. The warning names the members #_successors reads off
    the values, the calls that answer them.
    """

    _member: str = ""

    @classmethod
    def _check(cls, value: Any) -> None:
        """Refuse ``value`` through #_error if the aggregation does not take it."""

    @classmethod
    def _successors(cls, values: list[SourceType]) -> list[str]:
        """The generated members #_answer calls for ``values``, each named by the class defining it (#_named), in first-seen order."""
        return list(dict.fromkeys(_named(value, cls._member) for value in values))

    @classmethod
    def _warn(cls, name: str, values: list[SourceType], stacklevel: int) -> None:
        """Warn through #warn_deprecated that ``name`` is deprecated, naming the members #_successors reads off ``values``."""
        names = cls._successors(values)
        new = " or ".join(names) if names else f"the {cls._member} member of the class of the values"
        warn_deprecated(f"{cls.__name__}.{name}", new, stacklevel)

    @classmethod
    def _answer(cls, values: list[SourceType]) -> ResultType | None:
        """The aggregation of ``values``, ``None`` for no values, as the generated aggregate members answer (#warn_deprecated names the member)."""
        if not values:
            return None
        return getattr(type(values[0]), cls._member)(values)

    @classmethod
    def aggregate(cls, temporals: Iterable[SourceType]) -> ResultType | None:
        """
        Aggregate the values at once, warning through #_warn with the members that answer them.

        Args:
            temporals: the values to aggregate.

        Returns:
            The aggregation of the values, ``None`` for no values.
        """
        values = list(temporals)
        for value in values:
            cls._check(value)
        cls._warn("aggregate", values, 4)
        return cls._answer(values)

    @classmethod
    def start_aggregation(cls) -> Aggregation[SourceType, ResultType]:
        """
        An #Aggregation to which values are added one at a time, warning through #_warn
        when its answer is read, with the members that answer the values added.

        Returns:
            An empty #Aggregation.
        """
        return Aggregation(cls._check, cls._answer, lambda values: cls._warn("start_aggregation", values, 5))

    @classmethod
    def _error(cls, element: Any) -> None:
        """Raise the :class:`TypeError` PyMEOS 1.3.0 raises for a value an aggregation does not take (#_check)."""
        raise TypeError(
            f"Cannot perform aggregation ({cls.__name__}) with the following element: "
            f"{element} (Class: {element.__class__})"
        )


class Aggregation(Generic[SourceType, ResultType]):
    """
    An aggregation in progress, returned by #start_aggregation: it holds the values
    added and answers them through #_answer.
    """

    def __init__(
        self,
        check: Callable[[Any], None],
        answer: Callable[[list[SourceType]], ResultType | None],
        warn: Callable[[list[SourceType]], None],
    ) -> None:
        self._check = check
        self._answer = answer
        self._warn = warn
        self._values: list[SourceType] = []

    def add(self: SelfAgg, new_temporal: SourceType) -> SelfAgg:
        """
        Add a value to the aggregation, refused through #_check.

        Examples:
            >>> aggregation.add(temporal1).add(temporal2)

        Args:
            new_temporal: the value to add.

        Returns:
            ``self``, so that calls chain.
        """
        self._check(new_temporal)
        self._values.append(new_temporal)
        return self

    def aggregation(self) -> ResultType | None:
        """
        The aggregation of the values added so far (#_answer), warning through the
        #BaseAggregator._warn of the aggregator; more values can still be added.

        Returns:
            The aggregation of the values added, ``None`` for none.
        """
        self._warn(self._values)
        return self._answer(self._values)
