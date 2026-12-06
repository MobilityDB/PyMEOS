from __future__ import annotations

from typing import overload

from pymeos_cffi import *

from ...cbuffer import CBuffer
from ..base import Set


class CBufferSet(Set[CBuffer]):
    """
    Class for representing a set of :class:`CBuffer` values.

    ``CBufferSet`` objects can be created with a single argument of type string
    as in MobilityDB.

        >>> CBufferSet(string='{"Cbuffer(Point(1 1), 1)", "Cbuffer(Point(2 2), 2)"}')

    Another possibility is to create a ``CBufferSet`` object from a list of
    :class:`CBuffer` instances.

        >>> CBufferSet(elements=[CBuffer(point=Point(1, 1), radius=1)])

    """

    __slots__ = ["_inner"]

    _mobilitydb_name = "cbufferset"

    _parse_function = cbufferset_in
    _parse_value_function = lambda x: cbuffer_in(x) if isinstance(x, str) else x._inner
    _make_function = cbufferset_make

    # ------------------------- Constructors ----------------------------------

    @classmethod
    def from_ewkb(cls: type[Self], ewkb: bytes) -> Self:
        """
        Returns a :class:`CBufferSet` from its EWKB, the inverse of :meth:`as_ewkb`.

        Args:
            ewkb: The EWKB representation.

        Returns:
            A new :class:`CBufferSet` instance.

        MEOS Functions:
            set_from_wkb
        """
        from ...factory import _CollectionFactory

        return _CollectionFactory.create_collection(set_from_wkb(ewkb))

    @classmethod
    def from_hexewkb(cls: type[Self], hexewkb: str) -> Self:
        """
        Returns a :class:`CBufferSet` from its HEXEWKB, the inverse of :meth:`as_hexewkb`.

        Args:
            hexewkb: The HEXEWKB representation.

        Returns:
            A new :class:`CBufferSet` instance.

        MEOS Functions:
            set_from_hexwkb
        """
        from ...factory import _CollectionFactory

        return _CollectionFactory.create_collection(set_from_hexwkb(hexewkb))

    @classmethod
    def from_ewkt(cls: type[Self], ewkt: str) -> Self:
        """
        Returns a :class:`CBufferSet` from its EWKT, the inverse of :meth:`as_ewkt`.

        Args:
            ewkt: The EWKT representation.

        Returns:
            A new :class:`CBufferSet` instance.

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

    def start_element(self) -> CBuffer:
        """
        Returns the first element in ``self``.

        Returns:
            A :class:`CBuffer` instance

        MEOS Functions:
            cbufferset_start_value
        """
        return CBuffer(_inner=cbufferset_start_value(self._inner))

    def end_element(self) -> CBuffer:
        """
        Returns the last element in ``self``.

        Returns:
            A :class:`CBuffer` instance

        MEOS Functions:
            cbufferset_end_value
        """
        return CBuffer(_inner=cbufferset_end_value(self._inner))

    def element_n(self, n: int) -> CBuffer:
        """
        Returns the ``n``-th element in ``self``.

        Args:
            n: The 0-based index of the element to return.

        Returns:
            A :class:`CBuffer` instance

        MEOS Functions:
            cbufferset_value_n
        """
        super().element_n(n)
        return CBuffer(_inner=cbufferset_value_n(self._inner, n + 1)[0])

    def elements(self) -> list[CBuffer]:
        """
        Returns a list of all elements in ``self``.

        Returns:
            A list of :class:`CBuffer` instances

        MEOS Functions:
            cbufferset_values
        """
        elems = cbufferset_values(self._inner)
        return [CBuffer(_inner=elems[i]) for i in range(self.num_elements())]

    # ------------------------- Topological Operations ------------------------

    def contains(self, content: CBufferSet | CBuffer) -> bool:
        """
        Returns whether ``self`` contains ``content``.

        Args:
            content: object to compare with

        Returns:
            True if contains, False otherwise

        MEOS Functions:
            contains_set_cbuffer, contains_set_set
        """
        if isinstance(content, CBuffer):
            return contains_set_cbuffer(self._inner, content._inner)
        else:
            return super().contains(content)

    # ------------------------- Set Operations --------------------------------

    @overload
    def intersection(self, other: CBuffer) -> CBufferSet | None: ...

    @overload
    def intersection(self, other: CBufferSet) -> CBufferSet | None: ...

    def intersection(self, other):
        """
        Returns the intersection of ``self`` and ``other``.

        Args:
            other: A :class:`CBufferSet` or :class:`CBuffer` instance

        Returns:
            An object of the same type as ``other`` or ``None`` if the
            intersection is empty.

        MEOS Functions:
            intersection_set_cbuffer, intersection_set_set
        """
        if isinstance(other, CBuffer):
            result = intersection_set_cbuffer(self._inner, other._inner)
            return CBufferSet(_inner=result) if result is not None else None
        elif isinstance(other, CBufferSet):
            result = intersection_set_set(self._inner, other._inner)
            return CBufferSet(_inner=result) if result is not None else None
        else:
            return super().intersection(other)

    def minus(self, other: CBufferSet | CBuffer) -> CBufferSet | None:
        """
        Returns the difference of ``self`` and ``other``.

        Args:
            other: A :class:`CBufferSet` or :class:`CBuffer` instance

        Returns:
            A :class:`CBufferSet` instance or ``None`` if the difference is
            empty.

        MEOS Functions:
            minus_set_cbuffer, minus_set_set
        """
        if isinstance(other, CBuffer):
            result = minus_set_cbuffer(self._inner, other._inner)
            return CBufferSet(_inner=result) if result is not None else None
        elif isinstance(other, CBufferSet):
            result = minus_set_set(self._inner, other._inner)
            return CBufferSet(_inner=result) if result is not None else None
        else:
            return super().minus(other)

    def subtract_from(self, other: CBuffer) -> CBufferSet | None:
        """
        Returns the difference of ``other`` and ``self``.

        Args:
            other: A :class:`CBuffer` instance

        Returns:
            A :class:`CBufferSet` instance.

        MEOS Functions:
            minus_cbuffer_set

        See Also:
            :meth:`minus`
        """
        result = minus_cbuffer_set(other._inner, self._inner)
        return CBufferSet(_inner=result) if result is not None else None

    def union(self, other: CBufferSet | CBuffer) -> CBufferSet:
        """
        Returns the union of ``self`` and ``other``.

        Args:
            other: A :class:`CBufferSet` or :class:`CBuffer` instance

        Returns:
            A :class:`CBufferSet` instance.

        MEOS Functions:
            union_set_cbuffer, union_set_set
        """
        if isinstance(other, CBuffer):
            result = union_set_cbuffer(self._inner, other._inner)
            return CBufferSet(_inner=result) if result is not None else None
        elif isinstance(other, CBufferSet):
            result = union_set_set(self._inner, other._inner)
            return CBufferSet(_inner=result) if result is not None else None
        else:
            return super().union(other)
