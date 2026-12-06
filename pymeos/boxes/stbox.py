from __future__ import annotations

from typing import TYPE_CHECKING

import shapely.geometry.base as shp
from pymeos_cffi import *

from .._deprecated import deprecated_alias
from ..collections import *
from ..geometry import gserialized_to_shapely_geometry
from ..main import TPoint
from ..temporal import Temporal

if TYPE_CHECKING:
    from .box import Box


class STBox:
    """
    Class for representing a spatio-temporal box. Temporal bounds may be inclusive or
    exclusive.

    ``STBox`` objects can be created with a single argument of type string as in MobilityDB.

        >>> STBox('STBOX ZT(((1.0,2.0,3.0),(4.0,5.0,6.0)),[2001-01-01, 2001-01-02])')

    Another possibility is to provide the different dimensions with the corresponding parameters:
        - ``xmin``, ``xmax``, ``ymin``, ``ymax`` for spatial dimension
        - ``zmin``, ``zmax`` for the third spatial dimension
        - ``tmin``, ``tmax`` for temporal dimension
        - ``tmin_inc``, ``tmax_inc`` to specify if the temporal bounds are inclusive or exclusive
        - ``geodetic`` to specify if the spatial dimension is geodetic
        - ``srid`` to specify the spatial reference system identifier

    Note that at least the 2D spatial dimension or the temporal dimension must be provided.

        >>> STBox(xmin=1.0, xmax=4.0, ymin=2.0, ymax=5.0, tmin=datetime(2001, 1, 1), tmax=datetime(2001, 1, 2))

    """

    __slots__ = ["_inner"]

    _mobilitydb_name = "stbox"

    def _get_box(
        self,
        other: shp.BaseGeometry | STBox | Temporal | Time,
        allow_space_only: bool = True,
        allow_time_only: bool = False,
    ) -> STBox:
        if allow_space_only and isinstance(other, shp.BaseGeometry):
            other_box = geo_to_stbox(geo_to_gserialized(other, self.geodetic()))
        elif isinstance(other, STBox):
            other_box = other._inner
        elif isinstance(other, TPoint):
            other_box = tspatial_to_stbox(other._inner)
        elif allow_time_only and isinstance(other, Temporal):
            other_box = tstzspan_to_stbox(temporal_to_tstzspan(other._inner))
        elif allow_time_only and isinstance(other, datetime):
            other_box = timestamptz_to_stbox(datetime_to_timestamptz(other))
        elif allow_time_only and isinstance(other, TsTzSet):
            other_box = tstzset_to_stbox(other._inner)
        elif allow_time_only and isinstance(other, TsTzSpan):
            other_box = tstzspan_to_stbox(other._inner)
        elif allow_time_only and isinstance(other, TsTzSpanSet):
            other_box = tstzspanset_to_stbox(other._inner)
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")
        return other_box

    # ------------------------- Constructors ----------------------------------
    def __init__(
        self,
        string: str | None = None,
        *,
        xmin: str | float | None = None,
        xmax: str | float | None = None,
        ymin: str | float | None = None,
        ymax: str | float | None = None,
        zmin: str | float | None = None,
        zmax: str | float | None = None,
        tmin: str | datetime | None = None,
        tmax: str | datetime | None = None,
        tmin_inc: bool = True,
        tmax_inc: bool = True,
        geodetic: bool = False,
        srid: int | None = None,
        _inner=None,
    ):
        assert (_inner is not None) or (string is not None) != (
            (xmin is not None and xmax is not None and ymin is not None and ymax is not None)
            or (tmin is not None and tmax is not None)
        ), (
            "Either string must be not None or at least a bound pair (xmin/max"
            " and ymin/max, or tmin/max) must be not None"
        )

        if _inner is not None:
            self._inner = _inner
        elif string is not None:
            self._inner = stbox_in(string)
        else:
            tstzspan = None
            hast = tmin is not None and tmax is not None
            hasx = xmin is not None and xmax is not None and ymin is not None and ymax is not None
            hasz = zmin is not None and zmax is not None
            if hast:
                tstzspan = TsTzSpan(lower=tmin, upper=tmax, lower_inc=tmin_inc, upper_inc=tmax_inc)._inner
            self._inner = stbox_make(
                hasx,
                hasz,
                geodetic,
                srid or 0,
                float(xmin or 0),
                float(xmax or 0),
                float(ymin or 0),
                float(ymax or 0),
                float(zmin or 0),
                float(zmax or 0),
                tstzspan,
            )

    def __copy__(self) -> STBox:
        """
        Returns a copy of ``self``.

        Returns:
            A :class:`STBox` instance.

        MEOS Functions:
            stbox_copy
        """
        inner_copy = stbox_copy(self._inner)
        return STBox(_inner=inner_copy)

    from_wkb = deprecated_alias("from_binary")

    @staticmethod
    def from_binary(wkb: bytes) -> STBox:
        """
        Returns a `STBox` from its WKB representation.

        Args:
            wkb: WKB representation

        Returns:
            A new :class:`STBox` instance

        MEOS Functions:
            stbox_from_wkb
        """
        result = stbox_from_wkb(wkb)
        return STBox(_inner=result)

    @staticmethod
    def from_hexwkb(hexwkb: str) -> STBox:
        """
        Returns a `STBox` from its WKB representation in hex-encoded ASCII.

        Args:
            hexwkb: WKB representation in hex-encoded ASCII

        Returns:
            A new :class:`STBox` instance

        MEOS Functions:
            stbox_from_hexwkb
        """
        result = stbox_from_hexwkb(hexwkb)
        return STBox(_inner=result)

    @staticmethod
    def from_geometry(geom: shp.BaseGeometry, geodetic: bool = False) -> STBox:
        """
        Returns a `STBox` from a `shp.BaseGeometry`.

        Args:
            geom: A `shp.BaseGeometry` instance.
            geodetic: Whether to create a geodetic or geometric `STBox`.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            geom_in, geog_in, geo_to_stbox
        """
        gs = geo_to_gserialized(geom, geodetic)
        return STBox(_inner=geo_to_stbox(gs))

    @staticmethod
    def from_time(time: Time) -> STBox:
        """
        Returns a `STBox` from a `Time` instance.

        Args:
            time: A `Time` instance.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            timestamp_to_stbox, tstzset_to_stbox, tstzspan_to_stbox,
            tstzspanset_to_stbox
        """
        if isinstance(time, datetime):
            result = timestamptz_to_stbox(datetime_to_timestamptz(time))
        elif isinstance(time, TsTzSet):
            result = tstzset_to_stbox(time._inner)
        elif isinstance(time, TsTzSpan):
            result = tstzspan_to_stbox(time._inner)
        elif isinstance(time, TsTzSpanSet):
            result = tstzspanset_to_stbox(time._inner)
        else:
            raise TypeError(f"Operation not supported with type {time.__class__}")
        return STBox(_inner=result)

    @staticmethod
    def from_geometry_time(
        geometry: shp.BaseGeometry,
        time: datetime | TsTzSpan,
        geodetic: bool = False,
    ) -> STBox:
        """
        Returns a `STBox` from a space and time dimension.

        Args:
            geometry: A `shp.BaseGeometry` instance representing the space dimension.
            time: A `Time` instance representing the time dimension.
            geodetic: Whether to create a geodetic or geometric `STBox`.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            geo_timestamp_to_stbox, geo_tstzspan_to_stbox
        """
        gs = geo_to_gserialized(geometry, geodetic)
        if isinstance(time, datetime):
            result = geo_timestamptz_to_stbox(gs, datetime_to_timestamptz(time))
        elif isinstance(time, TsTzSpan):
            result = geo_tstzspan_to_stbox(gs, time._inner)
        else:
            raise TypeError(f"Operation not supported with types {geometry.__class__} and {time.__class__}")
        return STBox(_inner=result)

    @staticmethod
    def from_tpoint(temporal: TPoint) -> STBox:
        """
        Returns the bounding box of a `TPoint` instance as an `STBox`.

        Args:
            temporal: A `TPoint` instance.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            tspatial_to_stbox
        """
        return STBox(_inner=tspatial_to_stbox(temporal._inner))

    @staticmethod
    def from_expanding_bounding_box(
        value: shp.BaseGeometry | TPoint | STBox,
        expansion: float,
        geodetic: bool | None = False,
    ) -> STBox:
        """
        Returns a `STBox` from a `shp.BaseGeometry`, `TPoint` or `STBox` instance,
        expanding its bounding box by the given amount.

        Args:
            value: A `shp.BaseGeometry`, `TPoint` or `STBox` instance.
            expansion: The amount to expand the bounding box.
            geodetic: Whether to create a geodetic or geometric `STBox`.
            Only used when value is a `shp.BaseGeometry` instance.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            geo_expand_space, tpoint_expand_space, stbox_expand_space
        """
        if isinstance(value, shp.BaseGeometry):
            gs = geo_to_gserialized(value, geodetic)
            box = geo_to_stbox(gs)
        elif isinstance(value, TPoint):
            box = tspatial_to_stbox(value._inner)
        elif isinstance(value, STBox):
            box = value._inner
        else:
            raise TypeError(f"Operation not supported with type {value.__class__}")
        return STBox(_inner=stbox_expand_space(box, expansion))

    @staticmethod
    def from_text(text: str) -> STBox:
        """
        Returns a :class:`STBox` from its text, the inverse of :meth:`as_text`.

        Args:
            text: The text representation.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            stbox_in
        """
        return STBox(string=text)

    @staticmethod
    def from_ewkb(ewkb: bytes) -> STBox:
        """
        Returns a :class:`STBox` from its EWKB, the inverse of :meth:`as_ewkb`.

        Args:
            ewkb: The EWKB representation.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            stbox_from_wkb
        """
        return STBox(_inner=stbox_from_wkb(ewkb))

    @staticmethod
    def from_hexewkb(hexewkb: str) -> STBox:
        """
        Returns a :class:`STBox` from its HEXEWKB, the inverse of :meth:`as_hexewkb`.

        Args:
            hexewkb: The HEXEWKB representation.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            stbox_from_hexwkb
        """
        return STBox(_inner=stbox_from_hexwkb(hexewkb))

    def as_ewkb(self, endian: str = "") -> bytes:
        """
        Returns the EWKB representation of ``self``, carrying its SRID.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`bytes` instance.

        MEOS Functions:
            stbox_as_ewkb, wkb_variant_from_endian
        """
        return stbox_as_ewkb(self._inner, wkb_variant_from_endian(endian))

    def as_hexewkb(self, endian: str = "") -> str:
        """
        Returns the HEXEWKB representation of ``self``, carrying its SRID.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            stbox_as_hexewkb, wkb_variant_from_endian
        """
        return stbox_as_hexewkb(self._inner, wkb_variant_from_endian(endian))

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
            stbox_out
        """
        return stbox_out(self._inner, max_decimals)

    def __repr__(self):
        """
        Returns a string representation of ``self``.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            stbox_out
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
            stbox_as_wkb, wkb_variant_from_endian
        """
        return stbox_as_wkb(self._inner, wkb_variant_from_endian(endian))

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
            stbox_as_hexwkb, wkb_variant_from_endian
        """
        return stbox_as_hexwkb(self._inner, wkb_variant_from_endian(endian))

    # ------------------------- Conversions ----------------------------------
    def to_geometry(self, precision: int = 15) -> shp.BaseGeometry:
        """
        Returns the spatial dimension of ``self`` as a `shapely`
        :class:`~shapely.BaseGeometry` instance.

        Args:
            precision: The precision of the geometry coordinates.

        Returns:
            A new :class:`~shapely.BaseGeometry` instance.

        MEOS Functions:
            stbox_to_geo
        """
        return gserialized_to_shapely_geometry(stbox_to_geo(self._inner), precision)

    def to_tstzspan(self) -> TsTzSpan:
        """
        Returns the temporal dimension of ``self`` as a `TsTzSpan` instance.

        Returns:
            A new :class:`TsTzSpan` instance.

        MEOS Functions:
            stbox_to_tstzspan
        """
        return TsTzSpan(_inner=stbox_to_tstzspan(self._inner))

    # ------------------------- Accessors -------------------------------------
    def has_xy(self) -> bool:
        """
        Returns whether ``self`` has a spatial (XY) dimension.

        Returns:
            True if ``self`` has a spatial dimension, False otherwise.

        MEOS Functions:
            stbox_hasx
        """
        return stbox_hasx(self._inner)

    def has_z(self) -> bool:
        """
        Returns whether ``self`` has a Z dimension.

        Returns:
            True if ``self`` has a Z dimension, False otherwise.

        MEOS Functions:
            stbox_hasz
        """
        return stbox_hasz(self._inner)

    def has_t(self) -> bool:
        """
        Returns whether ``self`` has a time dimension.

        Returns:
            True if ``self`` has a time dimension, False otherwise.

        MEOS Functions:
            stbox_hast
        """
        return stbox_hast(self._inner)

    def geodetic(self) -> bool:
        """
        Returns whether ``self`` is geodetic.

        Returns:
            True if ``self`` is geodetic, False otherwise.

        MEOS Functions:
            stbox_isgeodetic
        """
        return stbox_isgeodetic(self._inner)

    def xmin(self) -> float | None:
        """
        Returns the minimum X coordinate of ``self``.

        Returns:
            A :class:`float` with the minimum X coordinate of ``self``.

        MEOS Functions:
            stbox_xmin
        """
        return stbox_xmin(self._inner)

    def ymin(self) -> float | None:
        """
        Returns the minimum Y coordinate of ``self``.

        Returns:
            A :class:`float` with the minimum Y coordinate of ``self``.

        MEOS Functions:
            stbox_ymin
        """
        return stbox_ymin(self._inner)

    def zmin(self) -> float | None:
        """
        Returns the minimum Z coordinate of ``self``.

        Returns:
            A :class:`float` with the minimum Z coordinate of ``self``.

        MEOS Functions:
            stbox_zmin
        """
        return stbox_zmin(self._inner)

    def tmin(self) -> datetime | None:
        """
        Returns the starting time of ``self``.

        Returns:
            A :class:`datetime` with the minimum time coordinate of ``self``.

        MEOS Functions:
            stbox_tmin
        """
        result = stbox_tmin(self._inner)
        return timestamptz_to_datetime(result) if result else None

    def tmin_inc(self) -> bool:
        """
        Returns whether starting time of ``self`` is inclusive or not

        Returns:
            True if the starting time of ``self`` is inclusive and False
            otherwise

        MEOS Functions:
            stbox_tmin_inc
        """
        return stbox_tmin_inc(self._inner)

    def xmax(self) -> float | None:
        """
        Returns the maximum X coordinate of ``self``.

        Returns:
            A :class:`float` with the maximum X coordinate of ``self``.

        MEOS Functions:
            stbox_xmax
        """
        return stbox_xmax(self._inner)

    def ymax(self) -> float | None:
        """
        Returns the maximum Y coordinate of ``self``.

        Returns:
            A :class:`float` with the maximum Y coordinate of ``self``.

        MEOS Functions:
            stbox_ymax
        """
        return stbox_ymax(self._inner)

    def zmax(self) -> float | None:
        """
        Returns the maximum Z coordinate of ``self``.

        Returns:
            A :class:`float` with the maximum Z coordinate of ``self``.

        MEOS Functions:
            stbox_zmax
        """
        return stbox_zmax(self._inner)

    def tmax(self) -> datetime | None:
        """
        Returns the ending time of ``self``.

        Returns:
            A :class:`datetime` with the maximum time coordinate of ``self``.

        MEOS Functions:
            stbox_tmax
        """
        result = stbox_tmax(self._inner)
        return timestamptz_to_datetime(result) if result else None

    def tmax_inc(self) -> bool:
        """
        Returns whether ending time of ``self`` is inclusive or not

        Returns:
            True if the ending time of ``self`` is inclusive and False otherwise

        MEOS Functions:
            stbox_tmax_inc
        """
        return stbox_tmax_inc(self._inner)

    # ------------------------- Spatial Reference System ----------------------
    def srid(self) -> int:
        """
        Returns the SRID of ``self``.

        Returns:
            An :class:`int` with the SRID of ``self``.

        MEOS Functions:
            stbox_srid
        """
        return self._inner.srid

    def set_srid(self, value: int) -> STBox:
        """
        Returns a copy of ``self`` with the SRID set to ``value``.

        Args:
            value: The new SRID.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            stbox_set_srid
        """
        return STBox(_inner=stbox_set_srid(self._inner, value))

    # ------------------------- Transformations -------------------------------
    def get_space(self) -> STBox:
        """
        Get the spatial dimension of ``self``, removing the temporal dimension
        if any

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            stbox_get_space
        """
        result = stbox_get_space(self._inner)
        return STBox(_inner=result)

    def expand(self, other: int | float | timedelta) -> STBox:
        """
        Expands ``self`` with `other`.
        If `other` is a :class:`int` or a :class:`float`, the result is equal
        to ``self`` but with the spatial dimensions expanded by `other` in all
        directions. If `other` is a :class:`timedelta`, the result is equal to
        ``self``  but with the temporal dimension expanded by `other` in both
        directions.

        Args:
            other: The object to expand ``self`` with.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            stbox_expand_space, stbox_expand_time
        """
        if isinstance(other, (int, float)):
            result = stbox_expand_space(self._inner, float(other))
        elif isinstance(other, timedelta):
            result = stbox_expand_time(self._inner, timedelta_to_interval(other))
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")
        return STBox(_inner=result)

    def shift_time(self, delta: timedelta) -> STBox:
        """
        Returns a new `STBox` with the time dimension shifted by `delta`.

        Args:
            delta: :class:`datetime.timedelta` instance to shift

        Returns:
            A new :class:`STBox` instance

        MEOS Functions:
            stbox_shift_time

        See Also:
            :meth:`STBox.shift`
        """
        return STBox(_inner=stbox_shift_time(self._inner, timedelta_to_interval(delta)))

    def scale_time(self, duration: timedelta) -> STBox:
        """
        Returns a new `STBox` with the time dimension having duration
        `duration`.

        Args:
            duration: :class:`datetime.timedelta` instance with new duration

        Returns:
            A new :class:`STBox` instance

        MEOS Functions:
            stbox_scale_time

        See Also:
            :meth:`STBox.scale`
        """
        return STBox(_inner=stbox_scale_time(self._inner, timedelta_to_interval(duration)))

    def shift_scale_time(self, shift: timedelta | None = None, duration: timedelta | None = None) -> STBox:
        """
        Returns a new `STBox` with the time dimension shifted by `shift` and
        with duration `duration`.

        Args:
            shift: :class:`datetime.timedelta` instance to shift
            duration: :class:`datetime.timedelta` instance with new duration

        Returns:
            A new :class:`STBox` instance

        MEOS Functions:
            stbox_shift_time, stbox_scale_time, stbox_shift_scale_time

        See Also:
            :meth:`TsTzSpan.shift_scale`
        """
        assert shift is not None or duration is not None, "shift and scale deltas must not be both None"
        if shift is None:
            result = stbox_scale_time(self._inner, timedelta_to_interval(duration))
        elif duration is None:
            result = stbox_shift_time(self._inner, timedelta_to_interval(shift))
        else:
            result = stbox_shift_scale_time(self._inner, timedelta_to_interval(shift), timedelta_to_interval(duration))
        return STBox(_inner=result)

    def round(self, max_decimals: int | None = 0) -> STBox:
        """
        Returns `self` rounded to the given number of decimal digits.

        Args:
            max_decimals: Maximum number of decimal digits.

        Returns:
            A new :class:`STBox` instance

        MEOS Functions:
            stbox_round
        """
        new_inner = stbox_copy(self._inner)
        stbox_round(new_inner, max_decimals)
        return STBox(_inner=new_inner)

    def transform(self, srid: int) -> STBox:
        """
        Returns a new :class:`STBox` transformed to another SRID

        Args:
            srid: The desired SRID

        Returns:
             A new :class:`STBox` instance

         MEOS Functions:
            stbox_transform
        """
        result = stbox_transform(self._inner, srid)
        return STBox(_inner=result)

    # ------------------------- Set Operations --------------------------------
    def union(self, other: STBox, strict: bool | None = False) -> STBox:
        """
        Returns the union of `self` with `other`.

        Args:
            other: spatiotemporal box to merge with
            strict: Whether to fail if the boxes do not intersect.

        Returns:
            A :class:`STBox` instance.

        MEOS Functions:
            union_stbox_stbox
        """
        return STBox(_inner=union_stbox_stbox(self._inner, other._inner, strict))

    def __add__(self, other):
        """
        Returns the union of `self` with `other`. Fails if the union is not
        contiguous.

        Args:
            other: spatiotemporal box to merge with

        Returns:
            A :class:`STBox` instance.

        MEOS Functions:
            union_stbox_stbox
        """
        return self.union(other, False)

    # TODO: Check returning None for empty intersection is the desired behaviour
    def intersection(self, other: STBox) -> STBox | None:
        """
        Returns the intersection of `self` with `other`.

        Args:
            other: temporal object to merge with

        Returns:
            A :class:`STBox` instance if the instersection is not empty, `None`
            otherwise.

        MEOS Functions:
            intersection_stbox_stbox
        """
        result = intersection_stbox_stbox(self._inner, other._inner)
        return STBox(_inner=result) if result else None

    def __mul__(self, other):
        """
        Returns the intersection of `self` with `other`.

        Args:
            other: temporal object to merge with

        Returns:
            A :class:`STBox` instance if the instersection is not empty, `None`
            otherwise.

        MEOS Functions:
            intersection_stbox_stbox
        """
        return self.intersection(other)

    # ------------------------- Topological Operations ------------------------
    def is_adjacent(self, other: shp.BaseGeometry | STBox | Temporal | Time) -> bool:
        """
        Returns whether ``self`` and `other` are adjacent. Two spatiotemporal
        boxes are adjacent if they share n dimensions and the intersection is
        of at most n-1 dimensions. Note that for `TPoint` instances, the
        bounding box of the temporal point is used.

        Args:
            other: The other spatiotemporal object to check adjacency with
            ``self``.

        Returns:
            ``True`` if ``self`` and `other` are adjacent, ``False`` otherwise.

        MEOS Functions:
            adjacent_stbox_stbox
        """
        return adjacent_stbox_stbox(self._inner, self._get_box(other, allow_time_only=True))

    def is_contained_in(self, container: shp.BaseGeometry | STBox | Temporal | Time) -> bool:
        """
        Returns whether ``self`` is contained in `container`. Note that for
        `TPoint` instances, the bounding box of the temporal point is used.

        Args:
            container: The spatiotemporal object to check containment with
            ``self``.

        Returns:
            ``True`` if ``self`` is contained in `container`, ``False`` otherwise.

        MEOS Functions:
            contained_stbox_stbox
        """
        return contained_stbox_stbox(self._inner, self._get_box(container, allow_time_only=True))

    def contains(self, content: shp.BaseGeometry | STBox | Temporal | Time) -> bool:
        """
        Returns whether ``self`` contains `content`. Note that for `TPoint`
        instances, the bounding box of the temporal point is used.

        Args:
            content: The spatiotemporal object to check containment with
            ``self``.

        Returns:
            ``True`` if ``self`` contains `content`, ``False`` otherwise.

        MEOS Functions:
            contains_stbox_stbox
        """
        return contains_stbox_stbox(self._inner, self._get_box(content, allow_time_only=True))

    def __contains__(self, item):
        """
        Returns whether ``self`` contains `item`.

        Args:
            item: The spatiotemporal object to check if it is contained in
            ``self``.

        Returns:
            ``True`` if ``self`` contains ``item``, ``False`` otherwise.

        MEOS Functions:
            contains_stbox_stbox

        See Also:
            :meth:`STBox.contains`
        """
        return self.contains(item)

    def overlaps(self, other: shp.BaseGeometry | STBox | Temporal | Time) -> bool:
        """
        Returns whether ``self`` overlaps `other`. Note that for `TPoint`
        instances, the bounding box of the temporal point is used.

        Args:
            other: The spatiotemporal object to check overlap with ``self``.

        Returns:
            ``True`` if ``self`` overlaps `other`, ``False`` otherwise.

        MEOS Functions:
            overlaps_stbox_stbox
        """
        return overlaps_stbox_stbox(self._inner, self._get_box(other, allow_time_only=True))

    def is_same(self, other: shp.BaseGeometry | STBox | Temporal | Time) -> bool:
        """
        Returns whether ``self`` is the same as `other`. Note that for `TPoint`
        instances, the bounding box of the temporal point is used.

        Args:
            other: The spatiotemporal object to check equality with ``self``.

        Returns:
            ``True`` if ``self`` is the same as `other`, ``False`` otherwise.

        MEOS Functions:
            same_stbox_stbox
        """
        return same_stbox_stbox(self._inner, self._get_box(other, allow_time_only=True))

    # ------------------------- Position Operations ---------------------------
    def is_left(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is strictly to the left  of `other`. Checks
        the X dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is strictly to the left of `other`,
            ``False`` otherwise.

        MEOS Functions:
            left_stbox_stbox
        """
        return left_stbox_stbox(self._inner, self._get_box(other))

    def is_over_or_left(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is to the left `other` allowing for overlap.
        That is, ``self`` does not extend to the right of `other`. Checks the
        X dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is to the left of `other` allowing for
            overlap, ``False`` otherwise.

        MEOS Functions:
            overleft_stbox_stbox, tspatial_to_stbox
        """
        return overleft_stbox_stbox(self._inner, self._get_box(other))

    def is_right(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is strictly to the right of `other`.
        Checks the X dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is strictly to the right of `other`,
            ``False`` otherwise.

        MEOS Functions:
            right_stbox_stbox
        """
        return right_stbox_stbox(self._inner, self._get_box(other))

    def is_over_or_right(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is to the right of `other` allowing for
        overlap. That is, ``self`` does not extend to the left of `other`.
        Checks the X dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is to the right of `other` allowing for
            overlap, ``False`` otherwise.

        MEOS Functions:
            overright_stbox_stbox
        """
        return overright_stbox_stbox(self._inner, self._get_box(other))

    def is_below(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is strictly below `other`.
        Checks the Y dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is strictly below `other`, ``False``
            otherwise.

        MEOS Functions:
            below_stbox_stbox
        """
        return below_stbox_stbox(self._inner, self._get_box(other))

    def is_over_or_below(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is below `other` allowing for overlap.
        That is, ``self`` does not extend above `other`. Checks the Y dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is below `other` allowing for overlap,
            ``False`` otherwise.

        MEOS Functions:
            overbelow_stbox_stbox
        """
        return overbelow_stbox_stbox(self._inner, self._get_box(other))

    def is_above(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is strictly above `other`.
        Checks the Y dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is strictly above `other`, ``False``
            otherwise.

        MEOS Functions:
            above_stbox_stbox
        """
        return above_stbox_stbox(self._inner, self._get_box(other))

    def is_over_or_above(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is above `other` allowing for overlap.
        That is, ``self`` does not extend below `other`.
        Checks the Y dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is above `other` allowing for overlap,
            ``False`` otherwise.

        MEOS Functions:
            overabove_stbox_stbox
        """
        return overabove_stbox_stbox(self._inner, self._get_box(other))

    def is_front(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is strictly in front of `other`.
        Checks the Z dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is strictly in front of `other`, ``False``
            otherwise.

        MEOS Functions:
            front_stbox_stbox
        """
        return front_stbox_stbox(self._inner, self._get_box(other))

    def is_over_or_front(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is in front of `other` allowing for overlap.
        That is, ``self`` does not extend behind `other`.
        Checks the Z dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is in front of `other` allowing for overlap,
            ``False`` otherwise.

        MEOS Functions:
            overfront_stbox_stbox
        """
        return overfront_stbox_stbox(self._inner, self._get_box(other))

    def is_behind(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is strictly behind `other`.
        Checks the Z dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is strictly behind `other`, ``False``
            otherwise.

        MEOS Functions:
            back_stbox_stbox
        """
        return back_stbox_stbox(self._inner, self._get_box(other))

    def is_over_or_behind(self, other: shp.BaseGeometry | STBox | TPoint) -> bool:
        """
        Returns whether ``self`` is behind `other` allowing for overlap.
        That is, ``self`` does not extend in front of `other`.
        Checks the Z dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is behind `other` allowing for overlap,
            ``False`` otherwise.

        MEOS Functions:
            overback_stbox_stbox
        """
        return overback_stbox_stbox(self._inner, self._get_box(other))

    def is_before(self, other: Box | Temporal | Time) -> bool:
        """
        Returns whether ``self`` is strictly before `other`.
        Checks the time dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is strictly before `other`, ``False``
            otherwise.
        """
        return self.to_tstzspan().is_before(other)

    def is_over_or_before(self, other: Box | Temporal | Time) -> bool:
        """
        Returns whether ``self`` is before `other` allowing for overlap.
        That is, ``self`` does not extend after `other`.
        Checks the time dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is before `other` allowing for overlap,
            ``False`` otherwise.
        """
        return self.to_tstzspan().is_over_or_before(other)

    def is_after(self, other: Box | Temporal | Time) -> bool:
        """
        Returns whether ``self`` is strictly after `other`.
        Checks the time dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is strictly after `other`, ``False``
            otherwise.
        """
        return self.to_tstzspan().is_after(other)

    def is_over_or_after(self, other: Box | Temporal | Time) -> bool:
        """
        Returns whether ``self`` is after `other` allowing for overlap.
        That is, ``self`` does not extend before `other`.
        Checks the time dimension.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is after `other` allowing for overlap,
            ``False`` otherwise.
        """
        return self.to_tstzspan().is_over_or_after(other)

    # ------------------------- Distance Operations ---------------------------
    def nearest_approach_distance(self, other: shp.BaseGeometry | STBox | TPoint) -> float:
        """
        Returns the distance between the nearest points of ``self`` and `other`.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            A :class:`float` with the distance between the nearest points of
            ``self`` and ``other``.

        MEOS Functions:
            nad_stbox_geo, nad_stbox_stbox, nad_tgeo_stbox
        """
        if isinstance(other, shp.BaseGeometry):
            gs = geo_to_gserialized(other, self.geodetic())
            return nad_stbox_geo(self._inner, gs, spheroid=True)
        elif isinstance(other, STBox):
            return nad_stbox_stbox(self._inner, other._inner, spheroid=True)
        elif isinstance(other, TPoint):
            return nad_tgeo_stbox(other._inner, self._inner, spheroid=True)
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    # ------------------------- Splitting --------------------------------------
    def quad_split_flat(self) -> list[STBox]:
        """
        Returns a list of 4 (or 8 if `self`has Z dimension) :class:`STBox`
        instances resulting from the quad  split of ``self``.

        Indices of returned array are as follows (back only present if Z
        dimension is present):

           >>> #    (front)          (back)
           >>> # -------------   -------------
           >>> # |  2  |  3  |   |  6  |  7  |
           >>> # ------------- + -------------
           >>> # |  0  |  1  |   |  4  |  5  |
           >>> # -------------   -------------

        Returns:
            A :class:`list` of :class:`STBox` instances.

        MEOS Functions:
            stbox_quad_split
        """
        boxes, count = stbox_quad_split(self._inner)
        return [STBox(_inner=boxes + i) for i in range(count)]

    def quad_split(self) -> list[list[STBox]] | list[list[list[STBox]]]:
        """
        Returns a 2D (YxX) or 3D (ZxYxX) list of :class:`STBox` instances
        resulting from the quad split of ``self``.

        Indices of returned array are as follows:

           >>> #       (front)
           >>> # -------------------
           >>> # | [1][0] | [1][1] |
           >>> # -------------------
           >>> # | [0][0] | [0][1] |
           >>> # -------------------

        If Z dimension is present:

           >>> #          (front)                      (back)
           >>> # -------------------------   -------------------------
           >>> # | [0][1][0] | [0][1][1] |   | [1][1][0] | [1][1][1] |
           >>> # ------------------------- + -------------------------
           >>> # | [0][0][0] | [0][0][1] |   | [1][0][0] | [1][0][1] |
           >>> # -------------------------   -------------------------


        Returns:
            A 2D or 3D :class:`list` of :class:`STBox` instances.

        MEOS Functions:
            stbox_quad_split

        """
        boxes, count = stbox_quad_split(self._inner)
        if self.has_z():
            return [
                [
                    [STBox(_inner=boxes + i) for i in range(2)],
                    [STBox(_inner=boxes + i) for i in range(2, 4)],
                ],
                [
                    [STBox(_inner=boxes + i) for i in range(4, 6)],
                    [STBox(_inner=boxes + i) for i in range(6, 8)],
                ],
            ]
        else:
            return [
                [STBox(_inner=boxes + i) for i in range(2)],
                [STBox(_inner=boxes + i) for i in range(2, 4)],
            ]

    def space_tiles(
        self,
        xsize: float,
        ysize: float | None = None,
        zsize: float | None = None,
        origin: shp.BaseGeometry | None = None,
        border_inc: bool = True,
    ) -> list[STBox]:
        """
        Returns the spatial tiles of ``self``.

        The arguments are those of the MEOS function, marshalled and given
        their defaults as #TPoint.space_split marshals them.

        Args:
            xsize: The size of the tiles along the x dimension.
            ysize: The size of the tiles along the y dimension. If not
                provided, ``xsize``; 0 also takes ``xsize``.
            zsize: The size of the tiles along the z dimension, read only for a
                box with Z. If not provided, ``xsize``; 0 also takes ``xsize``.
            origin: The origin of the spatial tiling. If not provided, the
                origin will be (0, 0, 0).
            border_inc: Whether a tile contains its upper border. If not
                provided, True.

        Returns:
            A list of `STBox` instances.

        MEOS Functions:
            stbox_space_tiles
        """
        ysz = ysize if ysize is not None else xsize
        zsz = zsize if zsize is not None else xsize
        gs = (
            geo_to_gserialized(origin, self.geodetic())
            if origin is not None
            else (geog_in("Point(0 0 0)", -1) if self.geodetic() else geom_in("Point(0 0 0)", -1))
        )
        tiles, count = stbox_space_tiles(self._inner, xsize, ysz, zsz, gs, border_inc)
        return [STBox(_inner=tiles + i) for i in range(count)]

    def space_time_tiles(
        self,
        xsize: float,
        ysize: float,
        zsize: float,
        duration: timedelta | str,
        origin: shp.BaseGeometry,
        start: datetime | str,
        border_inc: bool,
    ) -> list[STBox]:
        """
        Returns the spatiotemporal tiles of ``self``.

        The arguments are those of the MEOS function, marshalled as
        #TPoint.space_time_split marshals the duration, the origin and the start.

        Args:
            xsize: The size of the tiles along the x dimension.
            ysize: The size of the tiles along the y dimension; 0 takes ``xsize``.
            zsize: The size of the tiles along the z dimension, read only for a
                box with Z; 0 takes ``xsize``.
            duration: The duration of the tiles.
            origin: The origin of the spatial tiling.
            start: The origin of the temporal tiling.
            border_inc: Whether a tile contains its upper border.

        Returns:
            A list of `STBox` instances.

        MEOS Functions:
            stbox_space_time_tiles
        """
        dt = timedelta_to_interval(duration) if isinstance(duration, timedelta) else interval_in(duration, -1)
        gs = geo_to_gserialized(origin, self.geodetic())
        st = datetime_to_timestamptz(start) if isinstance(start, datetime) else timestamptz_in(start, -1)
        tiles, count = stbox_space_time_tiles(self._inner, xsize, ysize, zsize, dt, gs, st, border_inc)
        return [STBox(_inner=tiles + i) for i in range(count)]

    def time_tiles(
        self,
        duration: timedelta | str,
        start: datetime | str | None = None,
        border_inc: bool = True,
    ) -> list[STBox]:
        """
        Returns the temporal tiles of ``self``.

        The arguments are those of the MEOS function, marshalled and given
        their defaults as #TPoint.space_time_split marshals them.

        Args:
            duration: The duration of the tiles.
            start: The origin of the temporal tiling. If not provided, the
                start time used by default is Monday, January 3, 2000.
            border_inc: Whether a tile contains its upper border. If not
                provided, True.

        Returns:
            A list of `STBox` instances.

        MEOS Functions:
            stbox_time_tiles
        """
        dt = timedelta_to_interval(duration) if isinstance(duration, timedelta) else interval_in(duration, -1)
        if start is None:
            st = timestamptz_in("2000-01-03", -1)
        else:
            st = datetime_to_timestamptz(start) if isinstance(start, datetime) else timestamptz_in(start, -1)
        tiles, count = stbox_time_tiles(self._inner, dt, st, border_inc)
        return [STBox(_inner=tiles + i) for i in range(count)]

    # ------------------------- Comparisons -----------------------------------
    def __eq__(self, other):
        """
        Returns whether ``self`` is equal to `other`.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is equal to ``other``, ``False`` otherwise.

        MEOS Functions:
            stbox_eq
        """
        if isinstance(other, self.__class__):
            return stbox_eq(self._inner, other._inner)
        return False

    def __ne__(self, other):
        """
        Returns whether ``self`` is not equal to `other`.

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is not equal to ``other``, ``False`` otherwise.

        MEOS Functions:
            stbox_ne
        """
        if isinstance(other, self.__class__):
            return stbox_ne(self._inner, other._inner)
        return True

    def __lt__(self, other):
        """
        Returns whether ``self`` is less than `other`. Compares first the SRID,
        then the time dimension, and finally the spatial dimension (X, then Y
        then Z lower bounds and then the upper bounds).

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is less than ``other``, ``False`` otherwise.

        MEOS Functions:
            stbox_lt
        """
        if isinstance(other, self.__class__):
            return stbox_lt(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __le__(self, other):
        """
        Returns whether ``self`` is less than or equal to `other`. Compares
        first the SRID, then the time dimension, and finally the spatial
        dimension (X, then Y then Z lower bounds and then the upper bounds).

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is less than or equal to ``other``, ``False``
            otherwise.

        MEOS Functions:
            stbox_le
        """
        if isinstance(other, self.__class__):
            return stbox_le(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __gt__(self, other):
        """
        Returns whether ``self`` is greater than `other`. Compares first the
        SRID, then the time dimension, and finally the spatial dimension (X,
        then Y then Z lower bounds and then the upper bounds).

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is greater than ``other``, ``False`` otherwise.

        MEOS Functions:
            stbox_gt
        """
        if isinstance(other, self.__class__):
            return stbox_gt(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __ge__(self, other):
        """
        Returns whether ``self`` is greater than or equal to `other`. Compares
        first the SRID, then the time dimension, and finally the spatial
        dimension (X, then Y then Z lower bounds and then the upper bounds).

        Args:
            other: The spatiotemporal object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is greater than or equal to ``other``,
            ``False`` otherwise.

        MEOS Functions:
            stbox_ge
        """
        if isinstance(other, self.__class__):
            return stbox_ge(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    # ------------------------- Plot Operations -------------------------------
    def plot_xy(self, *args, **kwargs):
        """
        Plots the spatial dimension (XY) of ``self``.

        See Also:
            :func:`~pymeos.plotters.box_plotter.BoxPlotter.plot_stbox_xy`
        """
        from ..plotters import BoxPlotter

        return BoxPlotter.plot_stbox_xy(self, *args, **kwargs)

    def plot_xt(self, *args, **kwargs):
        """
        Plots the first spatial dimension and the temporal dimension (XT) of
        ``self``.

        See Also:
            :func:`~pymeos.plotters.box_plotter.BoxPlotter.plot_stbox_xt`
        """
        from ..plotters import BoxPlotter

        return BoxPlotter.plot_stbox_xt(self, *args, **kwargs)

    def plot_yt(self, *args, **kwargs):
        """
        Plots the second spatial dimension and the temporal dimension (YT) of
        ``self``.

        See Also:
            :func:`~pymeos.plotters.box_plotter.BoxPlotter.plot_stbox_yt`
        """
        from ..plotters import BoxPlotter

        return BoxPlotter.plot_stbox_yt(self, *args, **kwargs)

    # ------------------------- Database Operations ---------------------------
    @staticmethod
    def read_from_cursor(value, _=None):
        """
        Reads a :class:`STBox` from a database cursor. Used when automatically
        loading objects from the database.
        Users should use the class constructor instead.
        """
        if not value:
            return None
        return STBox(string=value)
