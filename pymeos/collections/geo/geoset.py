from __future__ import annotations

from abc import ABC
from typing import TypeVar, overload

import shapely as shp
from pymeos_cffi import (
    geog_in,
    geography_to_gserialized,
    geogset_in,
    geom_in,
    geometry_to_gserialized,
    geomset_in,
    geoset_end_value,
    geoset_make,
    geoset_start_value,
    geoset_value_n,
    geoset_values,
    intersection_set_geo,
    intersection_set_set,
    minus_geo_set,
    minus_set_geo,
    minus_set_set,
    set_from_hexwkb,
    set_from_wkb,
    set_round,
    spatialset_as_ewkb,
    spatialset_as_ewkt,
    spatialset_as_hexewkb,
    spatialset_as_text,
    spatialset_srid,
    union_set_geo,
    union_set_set,
    wkb_variant_from_endian,
)

from ...geometry import gserialized_to_shapely_geometry
from ..base import Set

Self = TypeVar("Self", bound="GeoSet")


class GeoSet(Set[shp.Geometry], ABC):
    __slots__ = ["_inner"]

    _make_function = geoset_make

    # ------------------------- Constructors ----------------------------------

    @classmethod
    def from_ewkb(cls: type[Self], ewkb: bytes) -> Self:
        """
        Returns a :class:`GeoSet` from its EWKB, the inverse of :meth:`as_ewkb`.

        Args:
            ewkb: The EWKB representation.

        Returns:
            A new :class:`GeoSet` instance.

        MEOS Functions:
            set_from_wkb
        """
        from ...factory import _CollectionFactory

        return _CollectionFactory.create_collection(set_from_wkb(ewkb))

    @classmethod
    def from_hexewkb(cls: type[Self], hexewkb: str) -> Self:
        """
        Returns a :class:`GeoSet` from its HEXEWKB, the inverse of :meth:`as_hexewkb`.

        Args:
            hexewkb: The HEXEWKB representation.

        Returns:
            A new :class:`GeoSet` instance.

        MEOS Functions:
            set_from_hexwkb
        """
        from ...factory import _CollectionFactory

        return _CollectionFactory.create_collection(set_from_hexwkb(hexewkb))

    @classmethod
    def from_ewkt(cls: type[Self], ewkt: str) -> Self:
        """
        Returns a :class:`GeoSet` from its EWKT, the inverse of :meth:`as_ewkt`.

        Args:
            ewkt: The EWKT representation.

        Returns:
            A new :class:`GeoSet` instance.

        MEOS Functions:
            <type>_in
        """
        return cls.from_text(ewkt)

    def as_ewkb(self, endian: str = "") -> bytes:
        """
        Returns the EWKB representation of ``self``, carrying its SRID.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`bytes` instance.

        MEOS Functions:
            spatialset_as_ewkb, wkb_variant_from_endian
        """
        return spatialset_as_ewkb(self._inner, wkb_variant_from_endian(endian))

    def as_hexewkb(self, endian: str = "") -> str:
        """
        Returns the HEXEWKB representation of ``self``, carrying its SRID.

        Args:
            endian: The byte order, ``"NDR"``, ``"XDR"`` or ``""`` for the
                machine's own.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            spatialset_as_hexewkb, wkb_variant_from_endian
        """
        return spatialset_as_hexewkb(self._inner, wkb_variant_from_endian(endian))

    # ------------------------- Output ----------------------------------------

    def __str__(self, max_decimals: int = 15):
        """
        Return the string representation of the content of ``self``.

        Returns:
            A new :class:`str` instance

        MEOS Functions:
            spatialset_as_text
        """
        return self.as_text(max_decimals)

    def as_ewkt(self, max_decimals: int = 15) -> str:
        """
        Returns the EWKT representation of ``self``.

        Args:
            max_decimals: The number of decimal places to use for the coordinates.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            spatialset_as_ewkt
        """
        return spatialset_as_ewkt(self._inner, max_decimals)

    def as_wkt(self, max_decimals: int = 15):
        """
        Returns the WKT representation of ``self``.

        Args:
            max_decimals: The number of decimal places to use for the coordinates.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            spatialset_as_text
        """
        return spatialset_as_text(self._inner, max_decimals)

    def as_text(self, max_decimals: int = 15):
        """
        Returns the WKT representation of ``self``.

        Args:
            max_decimals: The number of decimal places to use for the coordinates.

        Returns:
            A :class:`str` instance.

        MEOS Functions:
            spatialset_as_text
        """
        return spatialset_as_text(self._inner, max_decimals)

    # ------------------------- Conversions -----------------------------------

    def to_spanset(self):
        raise NotImplementedError()

    def to_span(self):
        raise NotImplementedError()

    # ------------------------- Accessors -------------------------------------

    def start_element(self) -> shp.Geometry:
        """
        Returns the first element in ``self``.

        Returns:
            A :class:`Geometry` instance

        MEOS Functions:
            geoset_start_value
        """
        return gserialized_to_shapely_geometry(geoset_start_value(self._inner))

    def end_element(self) -> shp.Geometry:
        """
        Returns the last element in ``self``.

        Returns:
            A :class:`Geometry` instance

        MEOS Functions:
            geoset_end_value
        """
        return gserialized_to_shapely_geometry(geoset_end_value(self._inner))

    def element_n(self, n: int) -> shp.Geometry:
        """
        Returns the ``n``-th element in ``self``.

        Args:
            n: The 0-based index of the element to return.

        Returns:
            A :class:`Geometry` instance

        MEOS Functions:
            geoset_value_n
        """
        super().element_n(n)
        return gserialized_to_shapely_geometry(geoset_value_n(self._inner, n + 1)[0])

    def elements(self) -> list[shp.Geometry]:
        """
        Returns a list of all elements in ``self``.

        Returns:
            A list of :class:`Geometry` instances

        MEOS Functions:
            geoset_values
        """
        elems = geoset_values(self._inner)[0]
        return [gserialized_to_shapely_geometry(elems[i]) for i in range(self.num_elements())]

    def srid(self) -> int:
        """
        Returns the SRID of ``self``.

        Returns:
            An integer

        MEOS Functions:
            spatialset_srid
        """
        return spatialset_srid(self._inner)

    # ------------------------- Topological Operations --------------------------------

    def contains(self, content: GeoSet | str) -> bool:
        """
        Returns whether ``self`` contains ``content``.

        Args:
            content: object to compare with

        Returns:
            True if contains, False otherwise
        """
        return super().contains(content)

    # ------------------------- Set Operations --------------------------------

    @overload
    def intersection(self, other: shp.Geometry) -> shp.Geometry | None: ...

    @overload
    def intersection(self, other: GeoSet) -> GeoSet | None: ...

    def intersection(self, other):
        """
        Returns the intersection of ``self`` and ``other``.

        Args:
            other: A :class:`GeoSet` or :class:`Geometry` instance

        Returns:
            An object of the same type as ``other`` or ``None`` if the intersection is empty.

        MEOS Functions:
            intersection_set_geo, intersection_set_set
        """
        if isinstance(other, shp.Geometry):
            return gserialized_to_shapely_geometry(intersection_set_geo(self._inner, geometry_to_gserialized(other))[0])
        elif isinstance(other, GeoSet):
            result = intersection_set_set(self._inner, other._inner)
            return GeoSet(_inner=result) if result is not None else None
        else:
            return super().intersection(other)

    def minus(self, other: GeoSet | shp.Geometry) -> GeoSet | None:
        """
        Returns the difference of ``self`` and ``other``.

        Args:
            other: A :class:`GeoSet` or :class:`Geometry` instance

        Returns:
            A :class:`GeoSet` instance or ``None`` if the difference is empty.

        MEOS Functions:
            minus_set_geo, minus_set_set

        See Also:
            :meth:`subtract_from`
        """
        if isinstance(other, shp.Geometry):
            result = minus_set_geo(self._inner, geometry_to_gserialized(other))
            return GeoSet(_inner=result) if result is not None else None
        elif isinstance(other, GeoSet):
            result = minus_set_set(self._inner, other._inner)
            return GeoSet(_inner=result) if result is not None else None
        else:
            return super().minus(other)

    def subtract_from(self, other: shp.Geometry) -> shp.Geometry | None:
        """
        Returns the difference of ``other`` and ``self``.

        Args:
            other: A :class:`Geometry` instance

        Returns:
            A :class:`Geometry` instance.

        MEOS Functions:
            minus_geo_set

        See Also:
            :meth:`minus`
        """
        result = minus_geo_set(geometry_to_gserialized(other), self._inner)
        return gserialized_to_shapely_geometry(result[0]) if result is not None else None

    def union(self, other: GeoSet | shp.Geometry) -> GeoSet:
        """
        Returns the union of ``self`` and ``other``.

        Args:
            other: A :class:`GeoSet` or :class:`Geometry` instance

        Returns:
            A :class:`GeoSet` instance.

        MEOS Functions:
            union_set_geo, union_set_set
        """
        if isinstance(other, shp.Geometry):
            result = union_set_geo(self._inner, geometry_to_gserialized(other))
            return GeoSet(_inner=result) if result is not None else None
        elif isinstance(other, GeoSet):
            result = union_set_set(self._inner, other._inner)
            return GeoSet(_inner=result) if result is not None else None
        else:
            return super().union(other)

    # ------------------------- Transformations ------------------------------------

    def round(self: Self, max_decimals: int) -> Self:
        """
        Rounds the coordinate values to a number of decimal places.

        Args:
            max_decimals: The number of decimal places to use for the coordinates.

        Returns:
            A new :class:`GeoSet` object of the same subtype of ``self``.

        MEOS Functions:
            tpoint_roundgeoset_round
        """
        return self.__class__(_inner=set_round(self._inner, max_decimals))


class GeometrySet(GeoSet):
    _mobilitydb_name = "geomset"

    _parse_function = geomset_in
    _parse_value_function = lambda x: geom_in(x, -1) if isinstance(x, str) else geometry_to_gserialized(x)


class GeographySet(GeoSet):
    _mobilitydb_name = "geogset"

    _parse_function = geogset_in
    _parse_value_function = lambda x: geog_in(x, -1) if isinstance(x, str) else geography_to_gserialized(x)
