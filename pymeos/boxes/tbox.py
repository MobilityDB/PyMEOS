from __future__ import annotations

from pymeos_cffi import *

from .._deprecated import deprecated_alias
from ..collections import *
from ..main import TFloat, TInt, TNumber


class TBox:
    """
    Class for representing numeric temporal boxes. Both numeric and temporal
    bounds may be inclusive or not.

    ``TBox`` objects can be created with a single argument of type string as in
    MobilityDB.

        >>> TBox('TBOXINT XT([0, 10),[2020-06-01, 2020-06-05])')
        >>> TBox('TBOXFLOAT XT([0, 10),[2020-06-01, 2020-06-05])')
        >>> TBox('TBOX T([2020-06-01, 2020-06-05])')

    Another possibility is to provide the ``xmin``/``xmax`` (of type str or
    int/float) and ``tmin``/``tmax`` (of type str or datetime) named parameters,
    and optionally indicate whether the bounds are inclusive or exclusive (by
    default, lower bounds are inclusive and upper bounds are exclusive):

        >>> TBox(xmin=0, xmax=10, tmin='2020-06-01', tmax='2020-06-0')
        >>> TBox(xmin=0, xmax=10, tmin='2020-06-01', tmax='2020-06-0', xmax_inc=True, tmax_inc=True)
        >>> TBox(xmin='0', xmax='10', tmin=parse('2020-06-01'), tmax=parse('2020-06-0'))

    Note that you can create a TBox with only the numerical or the temporal
    dimension. In these cases, it will be equivalent to a
    :class:`~pymeos.time.tstzspan.TsTzSpan` (if it only has temporal dimension) or
    to a :class:`FloatSpan` (if it only has the numeric dimension).
    """

    __slots__ = ["_inner"]

    _mobilitydb_name = "tbox"

    def _inner_tstzspan(self):
        from pymeos_cffi.functions import _ffi

        return _ffi.addressof(self._inner.tstzspan)

    def _inner_span(self):
        from pymeos_cffi.functions import _ffi

        return _ffi.addressof(self._inner.span)

    def _is_float(self) -> bool:
        return self._inner.span.spantype == MeosType.T_FLOATSPAN

    # ------------------------- Constructors ----------------------------------
    def __init__(
        self,
        string: str | None = None,
        *,
        xmin: str | int | float | None = None,
        xmax: str | int | float | None = None,
        tmin: str | datetime | None = None,
        tmax: str | datetime | None = None,
        xmin_inc: bool = True,
        xmax_inc: bool = False,
        tmin_inc: bool = True,
        tmax_inc: bool = False,
        _inner=None,
    ):
        assert (_inner is not None) or (string is not None) != (
            (xmin is not None and xmax is not None) or (tmin is not None and tmax is not None)
        ), "Either string must be not None or at least a bound pair (xmin/max or tmin/max) must be not None"
        if _inner is not None:
            self._inner = _inner
        elif string is not None:
            self._inner = tbox_in(string)
        else:
            span = None
            tstzspan = None
            if xmin is not None and xmax is not None:
                if isinstance(xmin, int) and isinstance(xmax, int):
                    span = intspan_make(xmin, xmax, xmin_inc, xmax_inc)
                else:
                    span = floatspan_make(float(xmin), float(xmax), xmin_inc, xmax_inc)
            if tmin is not None and tmax is not None:
                tstzspan = TsTzSpan(lower=tmin, upper=tmax, lower_inc=tmin_inc, upper_inc=tmax_inc)._inner
            self._inner = tbox_make(span, tstzspan)

    def __copy__(self) -> TBox:
        """
        Returns a copy of ``self``.

        Returns:
            A :class:`TBox` instance.

        MEOS Functions:
            tbox_copy
        """
        inner_copy = tbox_copy(self._inner)
        return TBox(_inner=inner_copy)

    from_wkb = deprecated_alias("from_binary")

    @staticmethod
    def from_binary(wkb: bytes) -> TBox:
        """
        Returns a `TBox` from its WKB representation.

        Args:
            wkb: WKB representation

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            tbox_from_wkb
        """
        result = tbox_from_wkb(wkb)
        return TBox(_inner=result)

    @staticmethod
    def from_hexwkb(hexwkb: str) -> TBox:
        """
        Returns a `TBox` from its WKB representation in hex-encoded ASCII.

        Args:
            hexwkb: WKB representation in hex-encoded ASCII

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            tbox_from_hexwkb
        """
        result = tbox_from_hexwkb(hexwkb)
        return TBox(_inner=result)

    @staticmethod
    def from_value(value: int | float | IntSpan | FloatSpan) -> TBox:
        """
        Returns a `TBox` from a numeric value or span. The created `TBox` will
        only have a numerical dimension.

        Args:
            value: value to be canverted into a TBox

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            int_to_tbox, float_to_tbox, span_to_tbox, span_to_tbox
        """
        if isinstance(value, int):
            result = int_to_tbox(value)
        elif isinstance(value, float):
            result = float_to_tbox(value)
        elif isinstance(value, (IntSpan, FloatSpan)):
            result = span_to_tbox(value._inner)
        else:
            raise TypeError(f"Operation not supported with type {value.__class__}")
        return TBox(_inner=result)

    @staticmethod
    def from_time(time: Time) -> TBox:
        """
        Returns a `TBox` from a :class:`~pymeos.time.time.Time` object. The
        created `TBox` will only have a temporal dimension.

        Args:
            time: value to be canverted into a TBox

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            timestamptz_to_tbox, tstzset_to_tbox, tstzspan_to_tbox,
            tstzspanset_to_tbox
        """
        if isinstance(time, datetime):
            result = timestamptz_to_tbox(datetime_to_timestamptz(time))
        elif isinstance(time, TsTzSet):
            result = set_to_tbox(time._inner)
        elif isinstance(time, TsTzSpan):
            result = span_to_tbox(time._inner)
        elif isinstance(time, TsTzSpanSet):
            result = spanset_to_tbox(time._inner)
        else:
            raise TypeError(f"Operation not supported with type {time.__class__}")
        return TBox(_inner=result)

    @staticmethod
    def from_value_time(value: int | float | IntSpan | FloatSpan, time: datetime | TsTzSpan) -> TBox:
        """
        Returns a `TBox` from a numerical and a temporal object.

        Args:
            value: numerical span of the TBox
            time: temporal span of the TBox

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            int_timestamptz_to_tbox, int_tstzspan_to_tbox,
            float_timestamptz_to_tbox, float_tstzspan_to_tbox,
            span_timestamptz_to_tbox, span_tstzspan_to_tbox
        """
        if isinstance(value, int) and isinstance(time, datetime):
            result = int_timestamptz_to_tbox(value, datetime_to_timestamptz(time))
        elif isinstance(value, int) and isinstance(time, TsTzSpan):
            result = int_tstzspan_to_tbox(value, time._inner)
        elif isinstance(value, float) and isinstance(time, datetime):
            result = float_timestamptz_to_tbox(value, datetime_to_timestamptz(time))
        elif isinstance(value, float) and isinstance(time, TsTzSpan):
            result = float_tstzspan_to_tbox(value, time._inner)
        elif isinstance(value, IntSpan) and isinstance(time, datetime):
            result = numspan_timestamptz_to_tbox(value._inner, datetime_to_timestamptz(time))
        elif isinstance(value, IntSpan) and isinstance(time, TsTzSpan):
            result = numspan_tstzspan_to_tbox(value._inner, time._inner)
        elif isinstance(value, FloatSpan) and isinstance(time, datetime):
            result = numspan_timestamptz_to_tbox(value._inner, datetime_to_timestamptz(time))
        elif isinstance(value, FloatSpan) and isinstance(time, TsTzSpan):
            result = numspan_tstzspan_to_tbox(value._inner, time._inner)
        else:
            raise TypeError(f"Operation not supported with types {value.__class__} and {time.__class__}")
        return TBox(_inner=result)

    @staticmethod
    def from_tnumber(temporal: TNumber) -> TBox:
        """
        Returns a `TBox` from a :class:`~pymeos.main.tnumber.TNumber` object.

        Args:
            temporal: temporal number to be canverted into a TBox

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            tnumber_to_tbox
        """
        return TBox(_inner=tnumber_to_tbox(temporal._inner))

    @staticmethod
    def from_text(text: str) -> TBox:
        """
        Returns a :class:`TBox` from its text, the inverse of :meth:`as_text`.

        Args:
            text: The text representation.

        Returns:
            A new :class:`TBox` instance.

        MEOS Functions:
            tbox_in
        """
        return TBox(string=text)

    # ------------------------- Output ----------------------------------------
    def __str__(self) -> str:
        """
        Returns the text representation of ``self``, its :meth:`as_text`.
        """
        return self.as_text()

    def as_text(self, max_decimals: int = 15) -> str:
        """
        Returns a string representation of ``self``.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            tbox_out
        """
        return tbox_out(self._inner, max_decimals)

    def __repr__(self):
        """
        Returns a string representation of ``self``.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            tbox_out
        """
        return f"{self.__class__.__name__}({self})"

    as_wkb = deprecated_alias("as_binary")

    def as_binary(self, endian: str = "") -> bytes:
        """
        Returns the WKB representation of ``self``.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`str` object with the WKB representation of ``self``.

        MEOS Functions:
            tbox_as_wkb, wkb_variant_from_endian
        """
        return tbox_as_wkb(self._inner, wkb_variant_from_endian(endian))

    def as_hexwkb(self, endian: str = "") -> str:
        """
        Returns the WKB representation of ``self`` in hex-encoded ASCII.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`str` object with the WKB representation of ``self`` in
            hex-encoded ASCII.

        MEOS Functions:
            tbox_as_hexwkb, wkb_variant_from_endian
        """
        return tbox_as_hexwkb(self._inner, wkb_variant_from_endian(endian))

    # ------------------------- Conversions ----------------------------------
    def to_floatspan(self) -> FloatSpan:
        """
        Returns the numeric span of ``self``.

        Returns:
            A new :class:`FloatSpan` instance

        MEOS Functions:
            tbox_to_floatspan
        """
        from ..collections import FloatSpan

        return FloatSpan(_inner=tbox_to_floatspan(self._inner))

    def to_tstzspan(self) -> TsTzSpan:
        """
        Returns the temporal span of ``self``.

        Returns:
            A new :class:`~pymeos.time.tstzspan.TsTzSpan` instance

        MEOS Functions:
            tbox_to_tstzspan
        """
        return TsTzSpan(_inner=tbox_to_tstzspan(self._inner))

    # ------------------------- Accessors -------------------------------------
    def has_x(self) -> bool:
        """
        Returns whether ``self`` has a numeric dimension.

        Returns:
            True if ``self`` has a numeric dimension, False otherwise

        MEOS Functions:
            tbox_hasx
        """
        return tbox_hasx(self._inner)

    def has_t(self) -> bool:
        """
        Returns whether ``self`` has a temporal dimension.

        Returns:
            True if ``self`` has a temporal dimension, False otherwise

        MEOS Functions:
            tbox_hast
        """
        return tbox_hast(self._inner)

    def xmin(self) -> float:
        """
        Returns the numeric lower bound of ``self``.

        Returns:
            The numeric lower bound of the `TBox` as a :class:`float`

        MEOS Functions:
            tbox_xmin
        """
        return tbox_xmin(self._inner)

    def xmin_inc(self) -> bool:
        """
        Returns whether the xmin value of the tbox is inclusive or not

        Returns:
            True if the xmin value of the tbox is inclusive and False otherwise

        MEOS Functions:
            tbox_xmin_inc
        """
        return tbox_xmin_inc(self._inner)

    def xmax(self) -> float:
        """
        Returns the numeric upper bound of ``self``.

        Returns:
            The numeric upper bound of the `TBox` as a :class:`float`

        MEOS Functions:
            tbox_xmax
        """
        return tbox_xmax(self._inner)

    def xmax_inc(self) -> bool:
        """
        Returns whether the xmax value of the tbox is inclusive or not

        Returns:
            True if the xmax value of the tbox is inclusive and False otherwise

        MEOS Functions:
            tbox_xmax_inc
        """
        return tbox_xmax_inc(self._inner)

    def tmin(self):
        """
        Returns the temporal lower bound of ``self``.

        Returns:
            The temporal lower bound of the `TBox` as a
            :class:`~datetime.datetime`

        MEOS Functions:
            tbox_tmin
        """
        result = tbox_tmin(self._inner)
        if not result:
            return None
        return timestamptz_to_datetime(result)

    def tmin_inc(self) -> bool:
        """
        Returns whether the tmin value of the tbox is inclusive or not

        Returns:
            True if the tmin value of the tbox is inclusive and False otherwise

        MEOS Functions:
            tbox_tmin_inc
        """
        return tbox_tmin_inc(self._inner)

    def tmax(self):
        """
        Returns the temporal upper bound of ``self``.

        Returns:
            The temporal upper bound of the `TBox` as a
            :class:`~datetime.datetime`

        MEOS Functions:
            tbox_tmax
        """
        result = tbox_tmax(self._inner)
        if not result:
            return None
        return timestamptz_to_datetime(result)

    def tmax_inc(self) -> bool:
        """
        Returns whether the tmax value of the tbox is inclusive or not

        Returns:
            True if the tmax value of the tbox is inclusive and False otherwise

        MEOS Functions:
            tbox_tmax_inc
        """
        return tbox_tmax_inc(self._inner)

    # ------------------------- Transformation --------------------------------
    def expand(self, other: int | float | timedelta) -> TBox:
        """
        Returns the result of expanding ``self`` with the ``other``. Depending
        on the type of ``other``, the expansion will be of the numeric
        dimension (:class:`float`) or temporal (:class:`~datetime.timedelta`).

        Args:
            other: object used to expand ``self``

        Returns:
            A new :class:`TBox` instance.

        MEOS Functions:
            tfloatbox_expand, tintbox_expand, tbox_expand_time
        """
        if isinstance(other, (int, float)):
            if self._is_float():
                result = tfloatbox_expand(self._inner, float(other))
            else:
                result = tintbox_expand(self._inner, int(other))
        elif isinstance(other, timedelta):
            result = tbox_expand_time(self._inner, timedelta_to_interval(other))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")
        return TBox(_inner=result)

    def shift_value(self, delta: int | float) -> TBox:
        """
        Returns a new `TBox` with the value dimension shifted by `delta`.

        Args:
            delta: value to shift

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            span_shift_scale

        See Also:
            :meth:`Span.shift`
        """
        return self.shift_scale_value(shift=delta)

    def shift_time(self, delta: timedelta) -> TBox:
        """
        Returns a new `TBox` with the time dimension shifted by `delta`.

        Args:
            delta: :class:`datetime.timedelta` instance to shift

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            tbox_shift_time

        See Also:
            :meth:`TsTzSpan.shift`
        """
        return TBox(_inner=tbox_shift_time(self._inner, timedelta_to_interval(delta)))

    def scale_value(self, width: int | float) -> TBox:
        """
        Returns a new `TBox` with the value dimension having width `width`.

        Args:
            width: value of the new width

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            span_shift_scale

        See Also:
            :meth:`Span.scale`
        """
        return self.shift_scale_value(width=width)

    def scale_time(self, duration: timedelta) -> TBox:
        """
        Returns a new `TBox` with the time dimension having duration `duration`.

        Args:
            duration: :class:`datetime.timedelta` instance with new duration

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            tbox_scale_time

        See Also:
            :meth:`TsTzSpan.scale`
        """
        return TBox(_inner=tbox_scale_time(self._inner, timedelta_to_interval(duration)))

    def shift_scale_value(
        self,
        shift: int | float | None = None,
        width: int | float | None = None,
    ) -> TBox:
        """
        Returns a new TBox with the value span shifted by `shift` and
        width `width`.

        Examples:
            >>> tbox = TBox('TBoxInt XT([0, 5),[2020-06-01, 2020-06-02])')
            >>> tbox.shift_scale_value(shift=2, width=4)
            >>> 'TBOXINT XT([2, 7),[2020-06-01 00:00:00+02, 2020-06-02 00:00:00+02])'

        Args:
            shift: :value to shift the start of the value span
            width: value representing the width of the value span

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            tintbox_shift_value, tintbox_scale_value, tintbox_shift_scale_value,
            tfloatbox_shift_value, tfloatbox_scale_value, tfloatbox_shift_scale_value

        See Also:
            :meth:`Span.shift_scale`
        """
        assert shift is not None or width is not None, "shift and width deltas must not be both None"
        if (shift is None or isinstance(shift, int)) and (width is None or isinstance(width, int)):
            shift_value, scale_value, shift_scale_value = (
                tintbox_shift_value,
                tintbox_scale_value,
                tintbox_shift_scale_value,
            )
        elif (shift is None or isinstance(shift, float)) and (width is None or isinstance(width, float)):
            shift_value, scale_value, shift_scale_value = (
                tfloatbox_shift_value,
                tfloatbox_scale_value,
                tfloatbox_shift_scale_value,
            )
        else:
            raise TypeError(f"Operation not supported with type {self.__class__}")
        if width is None:
            result = shift_value(self._inner, shift)
        elif shift is None:
            result = scale_value(self._inner, width)
        else:
            result = shift_scale_value(self._inner, shift, width)
        return TBox(_inner=result)

    def shift_scale_time(self, shift: timedelta | None = None, duration: timedelta | None = None) -> TBox:
        """
        Returns a new TBox with the temporal span shifted by `shift` and
        duration `duration`.

        Examples:
            >>> tbox = TBox('TBoxInt XT([0, 10),[2020-06-01, 2020-06-05])')
            >>> tbox.shift_scale_time(shift=timedelta(days=2), duration=timedelta(days=4))
            >>> 'TBOXINT XT([0, 10),[2020-06-03 00:00:00+02, 2020-06-07 00:00:00+02])'

        Args:
            shift: :class:`datetime.timedelta` instance to shift the start of
                the temporal span
            duration: :class:`datetime.timedelta` instance representing the
                duration of the temporal span

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            tbox_shift_time, tbox_scale_time, tbox_shift_scale_time

        See Also:
            :meth:`TsTzSpan.shift_scale`
        """
        assert shift is not None or duration is not None, "shift and duration deltas must not be both None"
        if shift is None:
            result = tbox_scale_time(self._inner, timedelta_to_interval(duration))
        elif duration is None:
            result = tbox_shift_time(self._inner, timedelta_to_interval(shift))
        else:
            result = tbox_shift_scale_time(self._inner, timedelta_to_interval(shift), timedelta_to_interval(duration))
        return TBox(_inner=result)

    def round(self, max_decimals: int = 0) -> TBox:
        """
        Returns `self` rounded to the given number of decimal digits.

        Args:
            max_decimals: Maximum number of decimal digits.

        Returns:
            A new :class:`TBox` instance

        MEOS Functions:
            tbox_round
        """
        if not self._is_float():
            return TBox(_inner=tbox_copy(self._inner))
        return TBox(_inner=tbox_round(self._inner, max_decimals))

    # ------------------------- Set Operations --------------------------------
    def union(self, other: TBox, strict: bool | None = True) -> TBox:
        """
        Returns the union of `self` with `other`.

        Args:
            other: temporal object to merge with
            strict: Whether to fail if the boxes do not intersect.

        Returns:
            A :class:`TBox` instance.

        MEOS Functions:
            union_tbox_tbox
        """
        return TBox(_inner=union_tbox_tbox(self._inner, other._inner, strict))

    def __add__(self, other):
        """
        Returns the union of `self` with `other`. Fails if the union is not
        contiguous.

        Args:
            other: temporal object to merge with

        Returns:
            A :class:`TBox` instance.

        MEOS Functions:
            union_tbox_tbox
        """
        return self.union(other, False)

    # TODO: Check returning None for empty intersection is the desired behaviour
    def intersection(self, other: TBox) -> TBox | None:
        """
        Returns the intersection of `self` with `other`.

        Args:
            other: temporal object to merge with

        Returns:
            A :class:`TBox` instance if the instersection is not empty, `None`
            otherwise.

        MEOS Functions:
            intersection_tbox_tbox
        """
        result = intersection_tbox_tbox(self._inner, other._inner)
        return TBox(_inner=result) if result else None

    def __mul__(self, other):
        """
        Returns the intersection of `self` with `other`.

        Args:
            other: temporal object to merge with

        Returns:
            A :class:`TBox` instance if the instersection is not empty, `None`
            otherwise.

        MEOS Functions:
            intersection_tbox_tbox
        """
        return self.intersection(other)

    # ------------------------- Topological Operations ------------------------
    def is_adjacent(self, other: int | float | IntSpan | FloatSpan | TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is adjacent to ``other``. That is, they share
        only the temporal or numerical bound and only one of them contains it.

        Examples:
            >>> TBox('TBoxInt XT([0, 1], [2012-01-01, 2012-01-02))').is_adjacent(TBox('TBoxInt XT([0, 1], [2012-01-02, 2012-01-03])'))
            >>> True
            >>> TBox('TBoxInt XT([0, 1], [2012-01-01, 2012-01-02])').is_adjacent(TBox('TBoxInt XT([0, 1], [2012-01-02, 2012-01-03])'))
            >>> False  # Both contain bound
            >>> TBox('TBoxInt XT([0, 1), [2012-01-01, 2012-01-02))').is_adjacent(TBox('TBoxInt XT([1, 2], [2012-01-02, 2012-01-03])')
            >>> False  # Adjacent in both bounds

        Args:
            other: object to compare with

        Returns:
            True if adjacent, False otherwise

        MEOS Functions:
            adjacent_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, int):
            return adjacent_span_span(self._inner_span(), float_to_span(float(other)))
        elif isinstance(other, float):
            return adjacent_span_span(self._inner_span(), float_to_span(other))
        elif isinstance(other, IntSpan):
            from pymeos_cffi.functions import _ffi

            return adjacent_span_span(_ffi.addressof(self._inner, "span"), other._inner)
        elif isinstance(other, FloatSpan):
            return adjacent_span_span(self._inner.span, other._inner)
        elif isinstance(other, TBox):
            return adjacent_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return adjacent_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_contained_in(self, container: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is contained in ``container``.

        Examples:
            >>> TBox('TBoxInt XT([1, 2], [2012-01-02, 2012-01-03])').is_contained_in(TBox('TBoxInt XT([1, 4], [2012-01-01, 2012-01-04])'))
            >>> True
            >>> TBox('TBoxFloat XT((1, 2), (2012-01-01, 2012-01-02))').is_contained_in(TBox('TBoxFloat XT([1, 4], [2012-01-01, 2012-01-02])'))
            >>> True
            >>> TBox('TBoxFloat XT([1, 2], [2012-01-01, 2012-01-02])').is_contained_in(TBox('TBoxFloat XT((1, 2), (2012-01-01, 2012-01-02))'))
            >>> False

        Args:
            container: temporal object to compare with

        Returns:
            True if contained, False otherwise

        MEOS Functions:
            contained_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(container, TBox):
            return contained_tbox_tbox(self._inner, container._inner)
        elif isinstance(container, TNumber):
            return contained_tbox_tbox(self._inner, tnumber_to_tbox(container._inner))
        else:
            raise TypeError(f"Operation not supported with type {container.__class__}")

    def contains(self, content: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` temporally contains ``content``.

        Examples:
            >>> TBox('TBoxInt XT([1, 4], [2012-01-01, 2012-01-04]').contains(TBox('TBoxInt XT([2, 3], [2012-01-02, 2012-01-03]'))
            >>> True
            >>> TBox('TBoxFloat XT([1, 2], [2012-01-01, 2012-01-02]').contains(TBox('TBoxFloat XT((1, 2), (2012-01-01, 2012-01-02)'))
            >>> True
            >>> TBox('TBoxFloat XT((1, 2), (2012-01-01, 2012-01-02)').contains(TBox('TBoxFloat XT([1, 2], [2012-01-01, 2012-01-02]'))
            >>> False

        Args:
            content: temporal object to compare with

        Returns:
            True if contains, False otherwise

        MEOS Functions:
            contains_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(content, TBox):
            return contains_tbox_tbox(self._inner, content._inner)
        elif isinstance(content, TNumber):
            return contains_tbox_tbox(self._inner, tnumber_to_tbox(content._inner))
        else:
            raise TypeError(f"Operation not supported with type {content.__class__}")

    def __contains__(self, item):
        """
        Returns whether ``self`` temporally contains ``item``.

        Examples:
            >>> TBox('TBoxInt XT([2, 3], [2012-01-02, 2012-01-03]') in TBox('TBoxInt XT([1, 4], [2012-01-01, 2012-01-04]')
            >>> True
            >>> TBox('TBoxFloat XT((1, 2), (2012-01-01, 2012-01-02)') in TBox('TBoxFloat XT([1, 2], [2012-01-01, 2012-01-02]')
            >>> True
            >>> TBox('TBoxFloat XT([1, 2], [2012-01-01, 2012-01-02]') in TBox('TBoxFloat XT((1, 2), (2012-01-01, 2012-01-02)')
            >>> False

        Args:
            item: temporal object to compare with

        Returns:
            True if contains, False otherwise

        MEOS Functions:
            contains_tbox_tbox, tnumber_to_tbox
        """
        return self.contains(item)

    def overlaps(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` overlaps ``other``. That is, both share at
        least an instant or a value.

        Args:
            other: temporal object to compare with

        Returns:
            True if overlaps, False otherwise

        MEOS Functions:
            overlaps_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return overlaps_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return overlaps_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_same(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is the same as ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if same, False otherwise

        MEOS Functions:
            same_tbox_tbox, tnumber_to_tbox

        """
        if isinstance(other, TBox):
            return same_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return same_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    # ------------------------- Position Operations ---------------------------
    def is_left(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is strictly to the left of ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if left, False otherwise

        MEOS Functions:
            left_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return left_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return left_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_over_or_left(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is to the left of ``other`` allowing overlap.
        That is, ``self`` does not extend to the right of ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if overleft, False otherwise

        MEOS Functions:
            overleft_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return overleft_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return overleft_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_right(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is strictly to the right of ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if right, False otherwise

        MEOS Functions:
            right_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return right_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return right_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_over_or_right(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is to the right of ``other`` allowing overlap.
        That is, ``self`` does not extend to the left of ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if overright, False otherwise

        MEOS Functions:
            overright_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return overright_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return overright_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_before(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is strictly before ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if before, False otherwise

        MEOS Functions:
            before_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return before_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return before_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_over_or_before(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is before ``other`` allowing overlap. That is,
        ``self`` does not extend after ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if overbefore, False otherwise

        MEOS Functions:
            overbefore_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return overbefore_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return overbefore_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_after(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is strictly after ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if after, False otherwise

        MEOS Functions:
            after_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return after_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return after_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def is_over_or_after(self, other: TBox | TNumber) -> bool:
        """
        Returns whether ``self`` is after ``other`` allowing overlap. That is,
        ``self`` does not extend before``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if overafter, False otherwise

        MEOS Functions:
            overafter_tbox_tbox, tnumber_to_tbox
        """
        if isinstance(other, TBox):
            return overafter_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TNumber):
            return overafter_tbox_tbox(self._inner, tnumber_to_tbox(other._inner))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    # ------------------------- Distance Operations ---------------------------
    def nearest_approach_distance(self, other: TBox | TNumber) -> float:
        """
        Returns the distance between the nearest points of ``self`` and ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            A :class:`float` with the distance between the nearest points of
            ``self`` and ``other``.

        MEOS Functions:
            nad_tbox_tbox
        """
        if isinstance(other, TBox):
            return nad_tbox_tbox(self._inner, other._inner)
        elif isinstance(other, TInt):
            return nad_tint_tbox(other._inner, self._inner)
        elif isinstance(other, TFloat):
            return nad_tfloat_tbox(other._inner, self._inner)
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    # ------------------------- Splitting --------------------------------------
    def tile(
        self,
        size: float,
        duration: timedelta | str,
        origin: float = 0.0,
        start: datetime | str | None = None,
    ) -> list[TBox]:
        """
        Returns a list of TBoxes resulting from tiling ``self``.

        Args:
            size: size of the numeric dimension of the tiles
            duration: size of the temporal dimenstion of the tiles
            origin: origin of the numeric dimension of the tiles
            start: origin of the temporal dimension of the tiles. If None, the
                start time used by default is Monday, January 3, 2000.

        Returns:
            A list of :class:`TBox` instances.

        MEOS Functions:
            tintbox_tile_list, tfloabox_tile_list
        """
        dt = timedelta_to_interval(duration) if isinstance(duration, timedelta) else interval_in(duration, -1)
        st = (
            datetime_to_timestamptz(start)
            if isinstance(start, datetime)
            else (timestamptz_in(start, -1) if isinstance(start, str) else timestamptz_in("2000-01-03", -1))
        )
        if self._is_float():
            tiles, count = tfloatbox_value_time_tiles(self._inner, size, dt, origin, st, border_inc=True)
        else:
            tiles, count = tintbox_value_time_tiles(self._inner, int(size), dt, int(origin), st, border_inc=True)
        return [TBox(_inner=tiles + c) for c in range(count)]

    # ------------------------- Comparisons -----------------------------------
    def __eq__(self, other):
        """
        Returns whether ``self`` is equal to ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if equal, False otherwise

        MEOS Functions:
            tbox_eq
        """
        if isinstance(other, self.__class__):
            return tbox_eq(self._inner, other._inner)
        return False

    def __ne__(self, other):
        """
        Returns whether ``self`` is not equal to ``other``.

        Args:
            other: temporal object to compare with

        Returns:
            True if not equal, False otherwise

        MEOS Functions:
            tbox_ne
        """
        if isinstance(other, self.__class__):
            return tbox_ne(self._inner, other._inner)
        return True

    def __lt__(self, other):
        """
        Returns whether ``self`` is less than ``other``. The time
        dimension is compared first, then the space dimension.

        Args:
            other: temporal object to compare with

        Returns:
            True if less than, False otherwise

        MEOS Functions:
            tbox_lt
        """
        if isinstance(other, self.__class__):
            return tbox_lt(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __le__(self, other):
        """
        Returns whether ``self`` is less than or equal to ``other``. The time
        dimension is compared first, then the space dimension.

        Args:
            other: temporal object to compare with

        Returns:
            True if less than or equal to, False otherwise

        MEOS Functions:
            tbox_le
        """
        if isinstance(other, self.__class__):
            return tbox_le(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __gt__(self, other):
        """
        Returns whether ``self`` is greater than ``other``. The time dimension
        is compared first, then the space dimension.

        Args:
            other: temporal object to compare with

        Returns:
            True if greater than, False otherwise

        MEOS Functions:
            tbox_gt
        """
        if isinstance(other, self.__class__):
            return tbox_gt(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __ge__(self, other):
        """
        Returns whether ``self`` is greater than or equal to ``other``. The
        time dimension is compared first, then the space dimension.

        Args:
            other: temporal object to compare with

        Returns:
            True if greater than or equal to, False otherwise

        MEOS Functions:
            tbox_ge
        """
        if isinstance(other, self.__class__):
            return tbox_ge(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    # ------------------------- Plot Operations -------------------------------
    def plot(self, *args, **kwargs):
        """
        Plots ``self``.

        See Also:
            :func:`~pymeos.plotters.box_plotter.BoxPlotter.plot_tbox`
        """
        from ..plotters import BoxPlotter

        return BoxPlotter.plot_tbox(self, *args, **kwargs)

    # ------------------------- Database Operations ---------------------------
    @staticmethod
    def read_from_cursor(value, _=None):
        """
        Reads a :class:`TBox` from a database cursor. Used when automatically
        loading objects from the database.
        Users should use the class constructor instead.
        """
        if not value:
            return None
        return TBox(string=value)
