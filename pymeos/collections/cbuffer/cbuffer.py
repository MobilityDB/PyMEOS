from __future__ import annotations

from typing import TYPE_CHECKING

import shapely.geometry.base as shp
from pymeos_cffi import *

from ..._deprecated import deprecated_alias
from ...geometry import gserialized_to_shapely_geometry

if TYPE_CHECKING:
    from ...boxes import STBox


class CBuffer:
    """
    Class for representing a circular buffer, that is, a point together with a
    radius.

    ``CBuffer`` objects can be created with a single argument of type string as
    in MobilityDB.

        >>> CBuffer('Cbuffer(Point(1 1), 2)')

    Another possibility is to provide the ``point`` and the ``radius``
    arguments.

        >>> CBuffer(point=Point(1, 1), radius=2.0)

    """

    __slots__ = ["_inner"]

    _mobilitydb_name = "cbuffer"

    # ------------------------- Constructors ----------------------------------
    def __init__(
        self,
        string: str | None = None,
        *,
        point: str | shp.BaseGeometry | None = None,
        radius: float | None = None,
        _inner=None,
    ):
        assert (_inner is not None) or (string is not None) != (point is not None and radius is not None), (
            "Either string must be not None or both point and radius must be not None"
        )
        if _inner is not None:
            self._inner = _inner
        elif string is not None:
            self._inner = cbuffer_in(string)
        else:
            if isinstance(point, str):
                gs = geom_in(point, -1)
            else:
                gs = geometry_to_gserialized(point)
            self._inner = cbuffer_make(gs, float(radius))

    def __copy__(self) -> CBuffer:
        """
        Returns a copy of ``self``.

        Returns:
            A :class:`CBuffer` instance.

        MEOS Functions:
            cbuffer_copy
        """
        inner_copy = cbuffer_copy(self._inner)
        return CBuffer(_inner=inner_copy)

    from_wkb = deprecated_alias("from_binary")

    @staticmethod
    def from_binary(wkb: bytes) -> CBuffer:
        """
        Returns a `CBuffer` from its WKB representation.

        Args:
            wkb: WKB representation

        Returns:
            A new :class:`CBuffer` instance

        MEOS Functions:
            cbuffer_from_wkb
        """
        result = cbuffer_from_wkb(wkb)
        return CBuffer(_inner=result)

    @staticmethod
    def from_hexwkb(hexwkb: str) -> CBuffer:
        """
        Returns a `CBuffer` from its WKB representation in hex-encoded ASCII.

        Args:
            hexwkb: WKB representation in hex-encoded ASCII

        Returns:
            A new :class:`CBuffer` instance

        MEOS Functions:
            cbuffer_from_hexwkb
        """
        result = cbuffer_from_hexwkb(hexwkb)
        return CBuffer(_inner=result)

    # ------------------------- Output ----------------------------------------
    def __str__(self, max_decimals: int = 15):
        """
        Returns the string representation of ``self``.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            cbuffer_as_text
        """
        return self.as_text(max_decimals)

    def __repr__(self):
        """
        Returns the string representation of ``self``.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            cbuffer_out
        """
        return f"{self.__class__.__name__}({self})"

    def as_wkt(self, max_decimals: int = 15) -> str:
        """
        Returns the WKT representation of ``self``.

        Args:
            max_decimals: The number of decimal places to use.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            cbuffer_as_text
        """
        return cbuffer_as_text(self._inner, max_decimals)

    def as_text(self, max_decimals: int = 15) -> str:
        """
        Returns the WKT representation of ``self``.

        Args:
            max_decimals: The number of decimal places to use.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            cbuffer_as_text
        """
        return cbuffer_as_text(self._inner, max_decimals)

    def as_ewkt(self, max_decimals: int = 15) -> str:
        """
        Returns the EWKT representation of ``self``.

        Args:
            max_decimals: The number of decimal places to use.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            cbuffer_as_ewkt
        """
        return cbuffer_as_ewkt(self._inner, max_decimals)

    as_wkb = deprecated_alias("as_binary")

    def as_binary(self, endian: str = "") -> bytes:
        """
        Returns the WKB representation of ``self``.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`bytes` object with the WKB representation of ``self``.

        MEOS Functions:
            cbuffer_as_wkb, wkb_variant_from_endian
        """
        return cbuffer_as_wkb(self._inner, wkb_variant_from_endian(endian))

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
            cbuffer_as_hexwkb, wkb_variant_from_endian
        """
        return cbuffer_as_hexwkb(self._inner, wkb_variant_from_endian(endian))

    @staticmethod
    def from_text(string: str) -> CBuffer:
        """
        Returns a :class:`CBuffer` from its text, the inverse of :meth:`as_text`.

        Args:
            string: The text representation.

        Returns:
            A new :class:`CBuffer` instance.

        MEOS Functions:
            cbuffer_in
        """
        return CBuffer(_inner=cbuffer_in(string))

    @staticmethod
    def from_ewkt(ewkt: str) -> CBuffer:
        """
        Returns a :class:`CBuffer` from its EWKT, the inverse of :meth:`as_ewkt`.

        Args:
            ewkt: The EWKT representation.

        Returns:
            A new :class:`CBuffer` instance.

        MEOS Functions:
            cbuffer_in
        """
        return CBuffer(_inner=cbuffer_in(ewkt))

    @staticmethod
    def from_ewkb(ewkb: bytes) -> CBuffer:
        """
        Returns a :class:`CBuffer` from its EWKB, the inverse of :meth:`as_ewkb`.

        Args:
            ewkb: The EWKB representation.

        Returns:
            A new :class:`CBuffer` instance.

        MEOS Functions:
            cbuffer_from_wkb
        """
        return CBuffer(_inner=cbuffer_from_wkb(ewkb))

    @staticmethod
    def from_hexewkb(hexewkb: str) -> CBuffer:
        """
        Returns a :class:`CBuffer` from its hex-encoded EWKB, the inverse of :meth:`as_hexewkb`.

        Args:
            hexewkb: The HEXEWKB representation.

        Returns:
            A new :class:`CBuffer` instance.

        MEOS Functions:
            cbuffer_from_hexwkb
        """
        return CBuffer(_inner=cbuffer_from_hexwkb(hexewkb))

    def as_ewkb(self, endian: str = "") -> bytes:
        """
        Returns its Extended Well-Known Binary, its WKB carrying its SRID.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`bytes` instance.

        MEOS Functions:
            cbuffer_as_ewkb, wkb_variant_from_endian
        """
        return cbuffer_as_ewkb(self._inner, wkb_variant_from_endian(endian))

    def as_hexewkb(self, endian: str = "") -> str:
        """
        Returns its Extended Well-Known Binary as a hex-encoded string.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            cbuffer_as_hexewkb, wkb_variant_from_endian
        """
        return cbuffer_as_hexewkb(self._inner, wkb_variant_from_endian(endian))

    # ------------------------- Conversions -----------------------------------
    def to_geometry(self, precision: int = 15) -> shp.BaseGeometry:
        """
        Returns the geometry representation of ``self``.

        Args:
            precision: The number of decimal places to use for the coordinates.

        Returns:
            A new :class:`~shapely.geometry.base.BaseGeometry` instance.

        MEOS Functions:
            cbuffer_to_geom
        """
        return gserialized_to_shapely_geometry(cbuffer_to_geom(self._inner), precision)

    def to_stbox(self) -> STBox:
        """
        Returns the bounding box of ``self``.

        Returns:
            A new :class:`~pymeos.boxes.STBox` instance.

        MEOS Functions:
            cbuffer_to_stbox
        """
        from ...boxes import STBox

        return STBox(_inner=cbuffer_to_stbox(self._inner))

    @staticmethod
    def from_geometry(geom: shp.BaseGeometry) -> CBuffer:
        """
        Returns a `CBuffer` from a geometry.

        Args:
            geom: A :class:`~shapely.geometry.base.BaseGeometry` instance.

        Returns:
            A new :class:`CBuffer` instance.

        MEOS Functions:
            geom_to_cbuffer
        """
        result = geom_to_cbuffer(geometry_to_gserialized(geom))
        return CBuffer(_inner=result)

    # ------------------------- Accessors -------------------------------------
    def point(self, precision: int = 15) -> shp.BaseGeometry:
        """
        Returns the point of ``self``.

        Args:
            precision: The number of decimal places to use for the coordinates.

        Returns:
            A new :class:`~shapely.geometry.base.BaseGeometry` instance.

        MEOS Functions:
            cbuffer_point
        """
        return gserialized_to_shapely_geometry(cbuffer_point(self._inner), precision)

    def radius(self) -> float:
        """
        Returns the radius of ``self``.

        Returns:
            A :class:`float` instance.

        MEOS Functions:
            cbuffer_radius
        """
        return cbuffer_radius(self._inner)

    def srid(self) -> int:
        """
        Returns the SRID of ``self``.

        Returns:
            An :class:`int` instance.

        MEOS Functions:
            cbuffer_srid
        """
        return cbuffer_srid(self._inner)

    def hash(self) -> int:
        """
        Returns the hash of ``self``.

        Returns:
            An :class:`int` instance.

        MEOS Functions:
            cbuffer_hash
        """
        return cbuffer_hash(self._inner)

    def __hash__(self) -> int:
        """
        Returns the hash of ``self``.

        Returns:
            An :class:`int` instance.

        MEOS Functions:
            cbuffer_hash
        """
        return cbuffer_hash(self._inner)

    # ------------------------- Transformations -------------------------------
    def round(self, max_decimals: int = 0) -> CBuffer:
        """
        Returns `self` rounded to the given number of decimal digits.

        Args:
            max_decimals: Maximum number of decimal digits.

        Returns:
            A new :class:`CBuffer` instance.

        MEOS Functions:
            cbuffer_round
        """
        return CBuffer(_inner=cbuffer_round(self._inner, max_decimals))

    def set_srid(self, srid: int) -> CBuffer:
        """
        Returns a new :class:`CBuffer` with the SRID set to ``srid``.

        Args:
            srid: The SRID to set.

        Returns:
            A new :class:`CBuffer` instance.

        MEOS Functions:
            cbuffer_set_srid
        """
        new_inner = cbuffer_copy(self._inner)
        cbuffer_set_srid(new_inner, srid)
        return CBuffer(_inner=new_inner)

    def transform(self, srid: int) -> CBuffer:
        """
        Returns a new :class:`CBuffer` transformed to another SRID.

        Args:
            srid: The desired SRID.

        Returns:
            A new :class:`CBuffer` instance.

        MEOS Functions:
            cbuffer_transform
        """
        return CBuffer(_inner=cbuffer_transform(self._inner, srid))

    # ------------------------- Distance Operations ---------------------------
    def distance(self, other: CBuffer | shp.BaseGeometry | STBox) -> float:
        """
        Returns the distance between ``self`` and ``other``.

        Args:
            other: A :class:`CBuffer`, geometry or
                :class:`~pymeos.boxes.STBox` instance.

        Returns:
            A :class:`float` instance.

        MEOS Functions:
            distance_cbuffer_cbuffer, distance_cbuffer_geo,
            distance_cbuffer_stbox
        """
        from ...boxes import STBox

        if isinstance(other, CBuffer):
            return distance_cbuffer_cbuffer(self._inner, other._inner)
        elif isinstance(other, shp.BaseGeometry):
            return distance_cbuffer_geo(self._inner, geometry_to_gserialized(other))
        elif isinstance(other, STBox):
            return distance_cbuffer_stbox(self._inner, other._inner)
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    def nearest_approach_distance(self, other: STBox) -> float:
        """
        Returns the nearest approach distance between ``self`` and ``other``.

        Args:
            other: A :class:`~pymeos.boxes.STBox` instance.

        Returns:
            A :class:`float` instance.

        MEOS Functions:
            nad_cbuffer_stbox
        """
        from ...boxes import STBox

        if isinstance(other, STBox):
            return nad_cbuffer_stbox(self._inner, other._inner)
        else:
            raise TypeError(f"Operation not supported with type {other.__class__}")

    # ------------------------- Spatial Relationships -------------------------
    def contains(self, other: CBuffer) -> bool:
        """
        Returns whether ``self`` contains ``other``.

        Args:
            other: A :class:`CBuffer` instance.

        Returns:
            ``True`` if ``self`` contains ``other``, ``False`` otherwise.

        MEOS Functions:
            contains_cbuffer_cbuffer
        """
        return contains_cbuffer_cbuffer(self._inner, other._inner) == 1

    def covers(self, other: CBuffer) -> bool:
        """
        Returns whether ``self`` covers ``other``.

        Args:
            other: A :class:`CBuffer` instance.

        Returns:
            ``True`` if ``self`` covers ``other``, ``False`` otherwise.

        MEOS Functions:
            covers_cbuffer_cbuffer
        """
        return covers_cbuffer_cbuffer(self._inner, other._inner) == 1

    def is_disjoint(self, other: CBuffer) -> bool:
        """
        Returns whether ``self`` is disjoint from ``other``.

        Args:
            other: A :class:`CBuffer` instance.

        Returns:
            ``True`` if ``self`` is disjoint from ``other``, ``False``
            otherwise.

        MEOS Functions:
            disjoint_cbuffer_cbuffer
        """
        return disjoint_cbuffer_cbuffer(self._inner, other._inner) == 1

    def intersects(self, other: CBuffer) -> bool:
        """
        Returns whether ``self`` intersects ``other``.

        Args:
            other: A :class:`CBuffer` instance.

        Returns:
            ``True`` if ``self`` intersects ``other``, ``False`` otherwise.

        MEOS Functions:
            intersects_cbuffer_cbuffer
        """
        return intersects_cbuffer_cbuffer(self._inner, other._inner) == 1

    def touches(self, other: CBuffer) -> bool:
        """
        Returns whether ``self`` touches ``other``.

        Args:
            other: A :class:`CBuffer` instance.

        Returns:
            ``True`` if ``self`` touches ``other``, ``False`` otherwise.

        MEOS Functions:
            touches_cbuffer_cbuffer
        """
        return touches_cbuffer_cbuffer(self._inner, other._inner) == 1

    def is_within_distance(self, other: CBuffer, distance: float) -> bool:
        """
        Returns whether ``self`` is within ``distance`` of ``other``.

        Args:
            other: A :class:`CBuffer` instance.
            distance: The distance to check.

        Returns:
            ``True`` if ``self`` is within ``distance`` of ``other``, ``False``
            otherwise.

        MEOS Functions:
            dwithin_cbuffer_cbuffer
        """
        return dwithin_cbuffer_cbuffer(self._inner, other._inner, distance) == 1

    # ------------------------- Comparisons -----------------------------------
    def __eq__(self, other):
        """
        Returns whether ``self`` is equal to ``other``.

        Args:
            other: The object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is equal to ``other``, ``False`` otherwise.

        MEOS Functions:
            cbuffer_eq
        """
        if isinstance(other, self.__class__):
            return cbuffer_eq(self._inner, other._inner)
        return False

    def __ne__(self, other):
        """
        Returns whether ``self`` is not equal to ``other``.

        Args:
            other: The object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is not equal to ``other``, ``False``
            otherwise.

        MEOS Functions:
            cbuffer_ne
        """
        if isinstance(other, self.__class__):
            return cbuffer_ne(self._inner, other._inner)
        return True

    def __lt__(self, other):
        """
        Returns whether ``self`` is less than ``other``.

        Args:
            other: The object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is less than ``other``, ``False`` otherwise.

        MEOS Functions:
            cbuffer_lt
        """
        if isinstance(other, self.__class__):
            return cbuffer_lt(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __le__(self, other):
        """
        Returns whether ``self`` is less than or equal to ``other``.

        Args:
            other: The object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is less than or equal to ``other``, ``False``
            otherwise.

        MEOS Functions:
            cbuffer_le
        """
        if isinstance(other, self.__class__):
            return cbuffer_le(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __gt__(self, other):
        """
        Returns whether ``self`` is greater than ``other``.

        Args:
            other: The object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is greater than ``other``, ``False``
            otherwise.

        MEOS Functions:
            cbuffer_gt
        """
        if isinstance(other, self.__class__):
            return cbuffer_gt(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def __ge__(self, other):
        """
        Returns whether ``self`` is greater than or equal to ``other``.

        Args:
            other: The object to compare with ``self``.

        Returns:
            ``True`` if ``self`` is greater than or equal to ``other``,
            ``False`` otherwise.

        MEOS Functions:
            cbuffer_ge
        """
        if isinstance(other, self.__class__):
            return cbuffer_ge(self._inner, other._inner)
        raise TypeError(f"Operation not supported with type {other.__class__}")

    def cmp(self, other: CBuffer) -> int:
        """
        Returns -1, 0, or 1 depending on whether ``self`` is less than, equal
        to, or greater than ``other``.

        Args:
            other: A :class:`CBuffer` instance.

        Returns:
            An :class:`int` instance.

        MEOS Functions:
            cbuffer_cmp
        """
        return cbuffer_cmp(self._inner, other._inner)

    # ------------------------- Database Operations ---------------------------
    @staticmethod
    def read_from_cursor(value, _=None):
        """
        Reads a :class:`CBuffer` from a database cursor. Used when
        automatically loading objects from the database.
        Users should use the class constructor instead.
        """
        if not value:
            return None
        return CBuffer(string=value)
