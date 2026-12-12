from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, TypeVar, overload

import shapely.geometry.base as shpb
from pymeos_cffi import *
from pymeos_cffi import interptype_from_string

from ..collections import *
from ..collections.cbuffer import CBuffer, CBufferSet
from ..geometry import gserialized_to_shapely_geometry
from ..mixins import TSpatialIO, TTemporallyComparable
from ..temporal import Temporal, TInstant, TSequence, TSequenceSet
from ._generated.tcbuffer_methods import TCBufferRegularMixin
from .tfloat import TFloat
from .tpoint import TPoint

if TYPE_CHECKING:
    from ..boxes import STBox

Self = TypeVar("Self", bound="TCBuffer")


class TCBuffer(
    TCBufferRegularMixin,
    Temporal[CBuffer, "TCBuffer", "TCBufferInst", "TCBufferSeq", "TCBufferSeqSet"],
    TTemporallyComparable,
    TSpatialIO,
    ABC,
):
    """
    Abstract class for temporal circular buffers.
    """

    _mobilitydb_name = "tcbuffer"

    BaseClass = CBuffer

    _parse_function = tcbuffer_in

    def __init__(self, _inner) -> None:
        super().__init__()

    # ------------------------- Constructors ----------------------------------
    @staticmethod
    def from_point_radius(point: TPoint, radius: TFloat) -> TCBuffer:
        """
        Create a temporal circular buffer from a temporal point and a temporal
        float representing the radius.

        Args:
            point: A :class:`TPoint` with the center.
            radius: A :class:`TFloat` with the radius.

        Returns:
            A new :class:`TCBuffer` object.

        MEOS Functions:
            tcbuffer_make
        """
        result = tcbuffer_make(point._inner, radius._inner)
        return Temporal._factory(result)

    # ------------------------- Output ----------------------------------------
    def __str__(self) -> str:
        """
        Returns the text representation of ``self``, its :meth:`as_text`.
        """
        return self.as_text()

    def as_text(self, max_decimals: int = 15) -> str:
        """
        Returns the string representation of `self`.

        Returns:
            A :class:`str` with the string representation of `self`.

        MEOS Functions:
            tspatial_as_text
        """
        return tspatial_as_text(self._inner, max_decimals)

    def as_wkt(self, precision: int = 15) -> str:
        """
        Returns the temporal circular buffer as a WKT string.

        Args:
            precision: The precision of the returned geometry.

        Returns:
            A new :class:`str` representing the temporal circular buffer.

        MEOS Functions:
            tspatial_as_text
        """
        return tspatial_as_text(self._inner, precision)

    def as_ewkt(self, precision: int = 15) -> str:
        """
        Returns the temporal circular buffer as an EWKT string.

        Args:
            precision: The precision of the returned geometry.

        Returns:
            A new :class:`str` representing the temporal circular buffer.

        MEOS Functions:
            tspatial_as_ewkt
        """
        return tspatial_as_ewkt(self._inner, precision)

    # ------------------------- Conversions -----------------------------------
    def to_tfloat(self) -> TFloat:
        """
        Returns the temporal float of the radii of `self`.

        Returns:
            A new :class:`TFloat` object.

        MEOS Functions:
            tcbuffer_to_tfloat
        """
        result = tcbuffer_to_tfloat(self._inner)
        return Temporal._factory(result)

    def to_tgeompoint(self) -> TPoint:
        """
        Returns the temporal geometry point of the centers of `self`.

        Returns:
            A new :class:`TGeomPoint` object.

        MEOS Functions:
            tcbuffer_to_tgeompoint
        """
        result = tcbuffer_to_tgeompoint(self._inner)
        return Temporal._factory(result)

    # ------------------------- Accessors -------------------------------------
    def bounding_box(self) -> STBox:
        """
        Returns the bounding box of `self`.

        Returns:
            An :class:`~pymeos.boxes.STBox` representing the bounding box.

        MEOS Functions:
            tspatial_to_stbox
        """
        from ..boxes import STBox

        return STBox(_inner=tspatial_to_stbox(self._inner))

    def radius(self) -> TFloat:
        """
        Returns the radius of `self` as a temporal float.

        Returns:
            A new :class:`TFloat` with the radius.

        MEOS Functions:
            tcbuffer_radius
        """
        result = tcbuffer_radius(self._inner)
        return Temporal._factory(result)

    def points(self) -> CBufferSet:
        """
        Returns the set of points of `self`.

        Returns:
            A :class:`CBufferSet` with the points.

        MEOS Functions:
            tcbuffer_points
        """
        return CBufferSet(_inner=tcbuffer_points(self._inner))

    def traversed_area(self) -> shpb.BaseGeometry:
        """
        Returns the traversed area of `self` as a `shapely`
        :class:`~shapely.geometry.base.BaseGeometry`.

        Returns:
            A new :class:`~shapely.geometry.base.BaseGeometry` representing the
            traversed area.

        MEOS Functions:
            tcbuffer_traversed_area
        """
        return gserialized_to_shapely_geometry(tcbuffer_traversed_area(self._inner), 15)

    # ------------------------- Spatial Reference System ----------------------
    def srid(self) -> int:
        """
        Returns the SRID of `self`.

        Returns:
            An :class:`int` representing the SRID.

        MEOS Functions:
            tspatial_srid
        """
        return tspatial_srid(self._inner)

    def set_srid(self: Self, srid: int) -> Self:
        """
        Returns a new :class:`TCBuffer` with the given SRID.

        Args:
            srid: The desired SRID.

        Returns:
            A new :class:`TCBuffer` instance.

        MEOS Functions:
            tspatial_set_srid
        """
        return self.__class__(_inner=tspatial_set_srid(self._inner, srid))

    # ------------------------- Transformations -------------------------------
    def round(self, max_decimals: int = 0) -> TCBuffer:
        """
        Round the coordinate values to a number of decimal places.

        Returns:
            A new :class:`TCBuffer` object.

        MEOS Functions:
            temporal_round
        """
        result = temporal_round(self._inner, max_decimals)
        return Temporal._factory(result)

    def transform(self: Self, srid: int) -> Self:
        """
        Returns a new :class:`TCBuffer` transformed to another SRID.

        Args:
            srid: The desired SRID.

        Returns:
            A new :class:`TCBuffer` instance.

        MEOS Functions:
            tspatial_transform
        """
        result = tspatial_transform(self._inner, srid)
        return Temporal._factory(result)

    # ------------------------- Value Accessors -------------------------------
    def start_value(self) -> CBuffer:
        """
        Returns the start value of `self`.

        Returns:
            A :class:`CBuffer` with the start value.

        MEOS Functions:
            tcbuffer_start_value
        """
        return CBuffer(_inner=tcbuffer_start_value(self._inner))

    def end_value(self) -> CBuffer:
        """
        Returns the end value of `self`.

        Returns:
            A :class:`CBuffer` with the end value.

        MEOS Functions:
            tcbuffer_end_value
        """
        return CBuffer(_inner=tcbuffer_end_value(self._inner))

    def value_set(self) -> set[CBuffer]:
        """
        Returns the set of values of `self`.

        Returns:
            A :class:`set` of :class:`CBuffer` with the values.

        MEOS Functions:
            tcbuffer_values
        """
        values, count = tcbuffer_values(self._inner)
        return {CBuffer(_inner=values[i]) for i in range(count)}

    def value_at_timestamp(self, timestamp: datetime) -> CBuffer:
        """
        Returns the value of `self` at the given timestamp.

        Args:
            timestamp: A :class:`datetime` representing the timestamp.

        Returns:
            A :class:`CBuffer` with the value.

        MEOS Functions:
            tcbuffer_value_at_timestamptz
        """
        value = tcbuffer_value_at_timestamptz(self._inner, datetime_to_timestamptz(timestamp), True)
        return None if value is None else CBuffer(_inner=value[0])

    # ------------------------- Constructors ----------------------------------
    @staticmethod
    def from_base_temporal(value: CBuffer, base: Temporal) -> TCBuffer:
        """
        Create a temporal circular buffer from a circular buffer and the time frame of another
        temporal object.

        Args:
            value: CBuffer value of the temporal.
            base: Temporal object to use as time frame.

        Returns:
            A new :class:`TCBuffer` object.

        MEOS Functions:
            tcbuffer_from_base_temp
        """
        result = tcbuffer_from_base_temp(value._inner, base._inner)
        return Temporal._factory(result)

    @staticmethod
    @overload
    def from_base_time(value: CBuffer, base: datetime, interpolation: None = None) -> TCBufferInst: ...

    @staticmethod
    @overload
    def from_base_time(value: CBuffer, base: TsTzSet, interpolation: None = None) -> TCBufferSeq: ...

    @staticmethod
    @overload
    def from_base_time(value: CBuffer, base: TsTzSpan, interpolation: str = None) -> TCBufferSeq: ...

    @staticmethod
    @overload
    def from_base_time(value: CBuffer, base: TsTzSpanSet, interpolation: str = None) -> TCBufferSeqSet: ...

    @staticmethod
    def from_base_time(value: CBuffer, base: Time, interpolation: str = None) -> TCBuffer:
        """
        Create a temporal circular buffer from a circular buffer and a time object.

        Args:
            value: CBuffer value.
            base: Time object to use as temporal dimension.
            interpolation: Interpolation of the temporal circular buffer.

        Returns:
            A new temporal circular buffer.

        MEOS Functions:
            tcbufferinst_make, tcbufferseq_from_base_tstzset,
            tcbufferseq_from_base_tstzspan, tcbufferseqset_from_base_tstzspanset
        """
        if isinstance(base, datetime):
            return TCBufferInst(_inner=tcbufferinst_make(value._inner, datetime_to_timestamptz(base)))
        elif isinstance(base, TsTzSet):
            return TCBufferSeq(_inner=tcbufferseq_from_base_tstzset(value._inner, base._inner))
        elif isinstance(base, TsTzSpan):
            return TCBufferSeq(
                _inner=tcbufferseq_from_base_tstzspan(value._inner, base._inner, interptype_from_string(interpolation))
            )
        elif isinstance(base, TsTzSpanSet):
            return TCBufferSeqSet(
                _inner=tcbufferseqset_from_base_tstzspanset(
                    value._inner, base._inner, interptype_from_string(interpolation)
                )
            )
        raise TypeError(f"Operation not supported with type {base.__class__}")

    @classmethod
    def from_mfjson(cls: type[Self], mfjson: str) -> Self:
        """
        Returns a temporal circular buffer from a MF-JSON string.

        Args:
            mfjson: The MF-JSON string.

        Returns:
            A temporal circular buffer.

        MEOS Functions:
            tcbuffer_from_mfjson
        """
        result = tcbuffer_from_mfjson(mfjson)
        return Temporal._factory(result)

    # ------------------------- Ever and Always Comparisons -------------------
    def never_equal(self, value: CBuffer | TCBuffer) -> bool:
        """
        Returns whether the values of `self` are never equal to `value`.

        Args:
            value: :class:`CBuffer` or :class:`TCBuffer` to compare.

        Returns:
            `True` if the values of `self` are never equal to `value`, `False`
            otherwise.

        MEOS Functions:
            ever_eq_tcbuffer_cbuffer, ever_eq_tcbuffer_tcbuffer
        """
        return not self.e_equal(value)

    def never_not_equal(self, value: CBuffer | TCBuffer) -> bool:
        """
        Returns whether the values of `self` are never not equal to `value`.

        Args:
            value: :class:`CBuffer` or :class:`TCBuffer` to compare.

        Returns:
            `True` if the values of `self` are never not equal to `value`,
            `False` otherwise.

        MEOS Functions:
            ever_ne_tcbuffer_cbuffer, ever_ne_tcbuffer_tcbuffer
        """
        return not self.e_not_equal(value)

    # ------------------------- Temporal Comparisons --------------------------
    # ------------------------- Restrictions ----------------------------------
    # ------------------------- Distance Operations ---------------------------
    # ------------------------- Ever Spatial Relationships --------------------
    def is_ever_contained_in(self, container: shpb.BaseGeometry | CBuffer) -> bool:
        """
        Returns whether `self` is ever contained by `container`, as
        #TPoint.is_ever_contained_in.

        MEOS Functions:
            econtains_geo_tcbuffer, econtains_cbuffer_tcbuffer
        """
        if isinstance(container, shpb.BaseGeometry):
            result = econtains_geo_tcbuffer(geo_to_gserialized(container, False), self._inner)
        elif isinstance(container, CBuffer):
            result = econtains_cbuffer_tcbuffer(container._inner, self._inner)
        else:
            raise TypeError(f"Operation not supported with type {container.__class__}")
        return result == 1

    def is_ever_coveredby(self, container: shpb.BaseGeometry | CBuffer) -> bool:
        """
        Returns whether `self` is ever covered by `container`: the covers
        relationship with `container` first, as #TCBuffer.is_ever_contained_in
        is for contains and as PostGIS's coveredby is for covers.

        MEOS Functions:
            ecovers_geo_tcbuffer, ecovers_cbuffer_tcbuffer
        """
        if isinstance(container, shpb.BaseGeometry):
            result = ecovers_geo_tcbuffer(geo_to_gserialized(container, False), self._inner)
        elif isinstance(container, CBuffer):
            result = ecovers_cbuffer_tcbuffer(container._inner, self._inner)
        else:
            raise TypeError(f"Operation not supported with type {container.__class__}")
        return result == 1

    # ------------------------- Always Spatial Relationships ------------------
    def is_always_contained_in(self, container: shpb.BaseGeometry | CBuffer) -> bool:
        """
        Returns whether `self` is always contained by `container`, as
        #TPoint.is_ever_contained_in for the ever relationship.

        MEOS Functions:
            acontains_geo_tcbuffer, acontains_cbuffer_tcbuffer
        """
        if isinstance(container, shpb.BaseGeometry):
            result = acontains_geo_tcbuffer(geo_to_gserialized(container, False), self._inner)
        elif isinstance(container, CBuffer):
            result = acontains_cbuffer_tcbuffer(container._inner, self._inner)
        else:
            raise TypeError(f"Operation not supported with type {container.__class__}")
        return result == 1

    def is_always_coveredby(self, container: shpb.BaseGeometry | CBuffer) -> bool:
        """
        Returns whether `self` is always covered by `container`: the covers
        relationship with `container` first, as
        #TCBuffer.is_always_contained_in is for contains.

        MEOS Functions:
            acovers_geo_tcbuffer, acovers_cbuffer_tcbuffer
        """
        if isinstance(container, shpb.BaseGeometry):
            result = acovers_geo_tcbuffer(geo_to_gserialized(container, False), self._inner)
        elif isinstance(container, CBuffer):
            result = acovers_cbuffer_tcbuffer(container._inner, self._inner)
        else:
            raise TypeError(f"Operation not supported with type {container.__class__}")
        return result == 1

    # ------------------------- Temporal Spatial Relationships ----------------
    # ------------------------- Database Operations ---------------------------
    @staticmethod
    def read_from_cursor(value, _=None):
        """
        Reads a :class:`TCBuffer` from a database cursor. Used when
        automatically loading objects from the database.
        Users should use the class constructor instead.
        """
        if not value:
            return None
        if value[0] != "{" and value[0] != "[" and value[0] != "(":
            return TCBufferInst(string=value)
        elif value[0] == "[" or value[0] == "(":
            return TCBufferSeq(string=value)
        elif value[0] == "{":
            if value[1] == "[" or value[1] == "(":
                return TCBufferSeqSet(string=value)
            else:
                return TCBufferSeq(string=value)
        raise Exception("ERROR: Could not parse temporal circular buffer value")


class TCBufferInst(
    TInstant[CBuffer, "TCBuffer", "TCBufferInst", "TCBufferSeq", "TCBufferSeqSet"],
    TCBuffer,
):
    """
    Class for representing temporal circular buffers at a single instant.
    """

    _make_function = lambda *args: None
    _cast_function = lambda x: None

    def __init__(
        self,
        string: str | None = None,
        *,
        _inner=None,
    ) -> None:
        super().__init__(string=string, _inner=_inner)


class TCBufferSeq(
    TSequence[CBuffer, "TCBuffer", "TCBufferInst", "TCBufferSeq", "TCBufferSeqSet"],
    TCBuffer,
):
    """
    Class for representing temporal circular buffers over a tstzspan of time.
    """

    ComponentClass = TCBufferInst

    def __init__(
        self,
        string: str | None = None,
        *,
        instant_list: list[str | TCBufferInst] | None = None,
        lower_inc: bool = True,
        upper_inc: bool = False,
        interpolation: str = "Linear",
        normalize: bool = True,
        _inner=None,
    ):
        super().__init__(
            string=string,
            instant_list=instant_list,
            lower_inc=lower_inc,
            upper_inc=upper_inc,
            interpolation=interpolation,
            normalize=normalize,
            _inner=_inner,
        )


class TCBufferSeqSet(
    TSequenceSet[CBuffer, "TCBuffer", "TCBufferInst", "TCBufferSeq", "TCBufferSeqSet"],
    TCBuffer,
):
    """
    Class for representing temporal circular buffers over a tstzspan of time
    with gaps.
    """

    ComponentClass = TCBufferSeq

    def __init__(
        self,
        string: str | None = None,
        *,
        sequence_list: list[str | TCBufferSeq] | None = None,
        normalize: bool = True,
        _inner=None,
    ):
        super().__init__(
            string=string,
            sequence_list=sequence_list,
            normalize=normalize,
            _inner=_inner,
        )
