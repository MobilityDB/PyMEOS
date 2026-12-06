from __future__ import annotations

from typing import overload

from pymeos_cffi import *

from ..base import Set
from .npoint import NPoint


class NPointSet(Set[NPoint]):
    """
    Class for representing a set of network points.

    ``NPointSet`` objects can be created with a single argument of type string
    as in MobilityDB.

        >>> NPointSet(string='{"NPoint(1, 0.5)", "NPoint(2, 0.3)"}')

    Another possibility is to create a ``NPointSet`` object from a list of
    network points.

        >>> NPointSet(elements=[NPoint(route=1, position=0.5), NPoint(route=2, position=0.3)])

    """

    __slots__ = ["_inner"]

    _mobilitydb_name = "npointset"

    _parse_function = npointset_in
    _parse_value_function = lambda x: npoint_in(x)[0] if isinstance(x, str) else x._inner[0]
    _make_function = npointset_make

    # ------------------------- Constructors ----------------------------------

    @classmethod
    def from_ewkb(cls: type[Self], ewkb: bytes) -> Self:
        """
        Returns a :class:`NPointSet` from its EWKB, the inverse of :meth:`as_ewkb`.

        Args:
            ewkb: The EWKB representation.

        Returns:
            A new :class:`NPointSet` instance.

        MEOS Functions:
            set_from_wkb
        """
        from ...factory import _CollectionFactory

        return _CollectionFactory.create_collection(set_from_wkb(ewkb))

    @classmethod
    def from_hexewkb(cls: type[Self], hexewkb: str) -> Self:
        """
        Returns a :class:`NPointSet` from its HEXEWKB, the inverse of :meth:`as_hexewkb`.

        Args:
            hexewkb: The HEXEWKB representation.

        Returns:
            A new :class:`NPointSet` instance.

        MEOS Functions:
            set_from_hexwkb
        """
        from ...factory import _CollectionFactory

        return _CollectionFactory.create_collection(set_from_hexwkb(hexewkb))

    @classmethod
    def from_ewkt(cls: type[Self], ewkt: str) -> Self:
        """
        Returns a :class:`NPointSet` from its EWKT, the inverse of :meth:`as_ewkt`.

        Args:
            ewkt: The EWKT representation.

        Returns:
            A new :class:`NPointSet` instance.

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

    def as_wkt(self, max_decimals: int = 15) -> str:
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

    def as_text(self, max_decimals: int = 15) -> str:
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
    def start_element(self) -> NPoint:
        """
        Returns the first element in ``self``.

        Returns:
            A :class:`NPoint` instance

        MEOS Functions:
            npointset_start_value
        """
        return NPoint(_inner=npointset_start_value(self._inner))

    def end_element(self) -> NPoint:
        """
        Returns the last element in ``self``.

        Returns:
            A :class:`NPoint` instance

        MEOS Functions:
            npointset_end_value
        """
        return NPoint(_inner=npointset_end_value(self._inner))

    def element_n(self, n: int) -> NPoint:
        """
        Returns the ``n``-th element in ``self``.

        Args:
            n: The 0-based index of the element to return.

        Returns:
            A :class:`NPoint` instance

        MEOS Functions:
            npointset_value_n
        """
        super().element_n(n)
        return NPoint(_inner=npointset_value_n(self._inner, n + 1)[0])

    def elements(self) -> list[NPoint]:
        """
        Returns the elements in ``self``.

        Returns:
            A list of :class:`NPoint` instances

        MEOS Functions:
            npointset_values
        """
        elems = npointset_values(self._inner)
        return [NPoint(_inner=elems[i]) for i in range(self.num_elements())]

    def routes(self) -> Set[int]:
        """
        Returns the set of route identifiers of the elements in ``self``.

        Returns:
            A new :class:`Set` instance with the route identifiers.

        MEOS Functions:
            npointset_routes
        """
        from ...factory import _CollectionFactory

        return _CollectionFactory.create_collection(npointset_routes(self._inner))

    # ------------------------- Topological Operations ------------------------

    def contains(self, content: NPointSet | NPoint) -> bool:
        """
        Returns whether ``self`` contains ``content``.

        Args:
            content: object to compare with

        Returns:
            True if contains, False otherwise

        MEOS Functions:
            contains_set_npoint, contains_set_set
        """
        if isinstance(content, NPoint):
            return contains_set_npoint(self._inner, content._inner)
        else:
            return super().contains(content)

    # ------------------------- Set Operations --------------------------------

    @overload
    def intersection(self, other: NPoint) -> NPointSet | None: ...

    @overload
    def intersection(self, other: NPointSet) -> NPointSet | None: ...

    def intersection(self, other):
        """
        Returns the intersection of ``self`` and ``other``.

        Args:
            other: A :class:`NPointSet` or :class:`NPoint` instance

        Returns:
            An object of the same type as ``other`` or ``None`` if the
            intersection is empty.

        MEOS Functions:
            intersection_set_npoint, intersection_set_set
        """
        if isinstance(other, NPoint):
            result = intersection_set_npoint(self._inner, other._inner)
            return NPointSet(_inner=result) if result is not None else None
        elif isinstance(other, NPointSet):
            result = intersection_set_set(self._inner, other._inner)
            return NPointSet(_inner=result) if result is not None else None
        else:
            return super().intersection(other)

    def minus(self, other: NPointSet | NPoint) -> NPointSet | None:
        """
        Returns the difference of ``self`` and ``other``.

        Args:
            other: A :class:`NPointSet` or :class:`NPoint` instance

        Returns:
            A :class:`NPointSet` instance or ``None`` if the difference is
            empty.

        MEOS Functions:
            minus_set_npoint, minus_set_set
        """
        if isinstance(other, NPoint):
            result = minus_set_npoint(self._inner, other._inner)
            return NPointSet(_inner=result) if result is not None else None
        elif isinstance(other, NPointSet):
            result = minus_set_set(self._inner, other._inner)
            return NPointSet(_inner=result) if result is not None else None
        else:
            return super().minus(other)

    def subtract_from(self, other: NPoint) -> NPointSet | None:
        """
        Returns the difference of ``other`` and ``self``.

        Args:
            other: A :class:`NPoint` instance

        Returns:
            A :class:`NPointSet` instance.

        MEOS Functions:
            minus_npoint_set

        See Also:
            :meth:`minus`
        """
        result = minus_npoint_set(other._inner, self._inner)
        return NPointSet(_inner=result) if result is not None else None

    def union(self, other: NPointSet | NPoint) -> NPointSet:
        """
        Returns the union of ``self`` and ``other``.

        Args:
            other: A :class:`NPointSet` or :class:`NPoint` instance

        Returns:
            A :class:`NPointSet` instance.

        MEOS Functions:
            union_set_npoint, union_set_set
        """
        if isinstance(other, NPoint):
            result = union_set_npoint(self._inner, other._inner)
            return NPointSet(_inner=result) if result is not None else None
        elif isinstance(other, NPointSet):
            result = union_set_set(self._inner, other._inner)
            return NPointSet(_inner=result) if result is not None else None
        else:
            return super().union(other)
