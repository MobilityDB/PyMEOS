from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, TypeVar, overload

import shapely.geometry.base as shp
from pymeos_cffi import *
from pymeos_cffi import interptype_from_string

from ..collections import *
from ..collections.npoint import NPoint, NSegment
from ..geometry import gserialized_to_shapely_geometry
from ..mixins import TSpatialIO, TTemporallyComparable
from ..temporal import Temporal, TInstant, TSequence, TSequenceSet
from ._generated.tnpoint_methods import TNPointRegularMixin

if TYPE_CHECKING:
    from ..boxes import STBox
    from .tfloat import TFloat
    from .tpoint import TGeomPoint


Self = TypeVar("Self", bound="TNPoint")


class TNPoint(
    TNPointRegularMixin,
    Temporal[NPoint, "TNPoint", "TNPointInst", "TNPointSeq", "TNPointSeqSet"],
    TTemporallyComparable,
    TSpatialIO,
    ABC,
):
    """
    Abstract class for temporal network points.
    """

    _mobilitydb_name = "tnpoint"

    BaseClass = NPoint

    _parse_function = tnpoint_in

    def __init__(self, _inner) -> None:
        super().__init__()

    # ------------------------- Constructors ----------------------------------
    @staticmethod
    def from_base_temporal(value: NPoint, base: Temporal) -> TNPoint:
        """
        Create a temporal network point from a network point and the time frame of another
        temporal object.

        Args:
            value: NPoint value of the temporal.
            base: Temporal object to use as time frame.

        Returns:
            A new :class:`TNPoint` object.

        MEOS Functions:
            tnpoint_from_base_temp
        """
        result = tnpoint_from_base_temp(value._inner, base._inner)
        return Temporal._factory(result)

    @staticmethod
    @overload
    def from_base_time(value: NPoint, base: datetime, interpolation: None = None) -> TNPointInst: ...

    @staticmethod
    @overload
    def from_base_time(value: NPoint, base: TsTzSet, interpolation: None = None) -> TNPointSeq: ...

    @staticmethod
    @overload
    def from_base_time(value: NPoint, base: TsTzSpan, interpolation: str = None) -> TNPointSeq: ...

    @staticmethod
    @overload
    def from_base_time(value: NPoint, base: TsTzSpanSet, interpolation: str = None) -> TNPointSeqSet: ...

    @staticmethod
    def from_base_time(value: NPoint, base: Time, interpolation: str = None) -> TNPoint:
        """
        Create a temporal network point from a network point and a time object.

        Args:
            value: NPoint value.
            base: Time object to use as temporal dimension.
            interpolation: Interpolation of the temporal network point.

        Returns:
            A new temporal network point.

        MEOS Functions:
            tnpointinst_make, tnpointseq_from_base_tstzset,
            tnpointseq_from_base_tstzspan, tnpointseqset_from_base_tstzspanset
        """
        if isinstance(base, datetime):
            return TNPointInst(_inner=tnpointinst_make(value._inner, datetime_to_timestamptz(base)))
        elif isinstance(base, TsTzSet):
            return TNPointSeq(_inner=tnpointseq_from_base_tstzset(value._inner, base._inner))
        elif isinstance(base, TsTzSpan):
            return TNPointSeq(
                _inner=tnpointseq_from_base_tstzspan(value._inner, base._inner, interptype_from_string(interpolation))
            )
        elif isinstance(base, TsTzSpanSet):
            return TNPointSeqSet(
                _inner=tnpointseqset_from_base_tstzspanset(
                    value._inner, base._inner, interptype_from_string(interpolation)
                )
            )
        raise TypeError(f"Operation not supported with type {base.__class__}")

    @classmethod
    def from_mfjson(cls: type[Self], mfjson: str) -> Self:
        """
        Returns a temporal network point from a MF-JSON string.

        Args:
            mfjson: The MF-JSON string.

        Returns:
            A temporal network point.

        MEOS Functions:
            tnpoint_from_mfjson
        """
        result = tnpoint_from_mfjson(mfjson)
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
            A string with the string representation of `self`.

        MEOS Functions:
            tspatial_as_text
        """
        return tspatial_as_text(self._inner, max_decimals)

    def as_wkt(self, max_decimals: int = 15) -> str:
        """
        Returns the Well-Known Text representation of `self`.

        Returns:
            A string with the Well-Known Text representation of `self`.

        MEOS Functions:
            tspatial_as_text
        """
        return tspatial_as_text(self._inner, max_decimals)

    # ------------------------- Value Accessors -------------------------------
    def start_value(self) -> NPoint:
        """
        Returns the start value of `self`.

        Returns:
            A :class:`NPoint` with the start value.

        MEOS Functions:
            tnpoint_start_value
        """
        return NPoint(_inner=tnpoint_start_value(self._inner))

    def end_value(self) -> NPoint:
        """
        Returns the end value of `self`.

        Returns:
            A :class:`NPoint` with the end value.

        MEOS Functions:
            tnpoint_end_value
        """
        return NPoint(_inner=tnpoint_end_value(self._inner))

    def value_set(self) -> set[NPoint]:
        """
        Returns the set of values of `self`.

        Returns:
            A :class:`set` of :class:`NPoint` with the values.

        MEOS Functions:
            tnpoint_values
        """
        values, count = tnpoint_values(self._inner)
        return {NPoint(_inner=values[i]) for i in range(count)}

    def value_at_timestamp(self, timestamp: datetime) -> NPoint:
        """
        Returns the value of `self` at the given timestamp.

        Args:
            timestamp: A :class:`datetime` representing the timestamp.

        Returns:
            A :class:`NPoint` with the value.

        MEOS Functions:
            tnpoint_value_at_timestamptz
        """
        value = tnpoint_value_at_timestamptz(self._inner, datetime_to_timestamptz(timestamp), True)
        return None if value is None else NPoint(_inner=value[0])

    # ------------------------- Conversions -----------------------------------
    def to_tgeompoint(self) -> TGeomPoint:
        """
        Returns a temporal geometric point equivalent to `self`.

        Returns:
            A new :class:`TGeomPoint` instance.

        MEOS Functions:
            tnpoint_to_tgeompoint
        """
        result = tnpoint_to_tgeompoint(self._inner)
        return Temporal._factory(result)

    @staticmethod
    def from_tgeompoint(temporal: TGeomPoint) -> TNPoint:
        """
        Returns a temporal network point equivalent to a temporal geometric
        point.

        Args:
            temporal: A :class:`TGeomPoint` instance.

        Returns:
            A new :class:`TNPoint` instance.

        MEOS Functions:
            tgeompoint_to_tnpoint
        """
        result = tgeompoint_to_tnpoint(temporal._inner)
        return Temporal._factory(result)

    # ------------------------- Accessors -------------------------------------
    def bounding_box(self) -> STBox:
        """
        Returns the bounding box of `self`.

        Returns:
            A new :class:`STBox` instance.

        MEOS Functions:
            tspatial_to_stbox
        """
        from ..boxes import STBox

        return STBox(_inner=tspatial_to_stbox(self._inner))

    def route(self) -> int:
        """
        Returns the route identifier of `self`. Only defined when `self` stays
        on a single route.

        Returns:
            An :class:`int` with the route identifier.

        MEOS Functions:
            tnpoint_route
        """
        return tnpoint_route(self._inner)

    def routes(self) -> Set[int]:
        """
        Returns the set of route identifiers of `self`.

        Returns:
            A :class:`Set` instance with the route identifiers.

        MEOS Functions:
            tnpoint_routes
        """
        from ..factory import _CollectionFactory

        return _CollectionFactory.create_collection(tnpoint_routes(self._inner))

    def length(self) -> float:
        """
        Returns the length of the trajectory of `self`.

        Returns:
            A :class:`float` with the length.

        MEOS Functions:
            tnpoint_length
        """
        return tnpoint_length(self._inner)

    def cumulative_length(self) -> TFloat:
        """
        Returns the cumulative length of the trajectory of `self`.

        Returns:
            A new :class:`TFloat` instance.

        MEOS Functions:
            tnpoint_cumulative_length
        """
        result = tnpoint_cumulative_length(self._inner)
        return Temporal._factory(result)

    def speed(self) -> TFloat:
        """
        Returns the speed of `self`.

        Returns:
            A new :class:`TFloat` instance.

        MEOS Functions:
            tnpoint_speed
        """
        result = tnpoint_speed(self._inner)
        return Temporal._factory(result)

    def trajectory(self, precision: int = 15) -> shp.BaseGeometry:
        """
        Returns the trajectory of `self`.

        Args:
            precision: The number of decimal places to use for the coordinates.

        Returns:
            A new :class:`~shapely.geometry.base.BaseGeometry` instance.

        MEOS Functions:
            tnpoint_trajectory
        """
        return gserialized_to_shapely_geometry(tnpoint_trajectory(self._inner), precision)

    def time_weighted_centroid(self, precision: int = 15) -> shp.BaseGeometry:
        """
        Returns the time weighted centroid of `self`.

        Args:
            precision: The number of decimal places to use for the coordinates.

        Returns:
            A new :class:`~shapely.geometry.base.BaseGeometry` instance.

        MEOS Functions:
            tnpoint_twcentroid
        """
        return gserialized_to_shapely_geometry(tnpoint_twcentroid(self._inner), precision)

    def positions(self) -> list[NSegment]:
        """
        Returns the network segments covered by `self`.

        Returns:
            A :class:`list` of :class:`NSegment` with the positions.

        MEOS Functions:
            tnpoint_positions
        """
        nss, count = tnpoint_positions(self._inner)
        return [NSegment(_inner=nss[i]) for i in range(count)]

    # ------------------------- Spatial Reference System ----------------------
    def srid(self) -> int:
        """
        Returns the SRID of `self`.

        Returns:
            An :class:`int` with the SRID of `self`.

        MEOS Functions:
            tspatial_srid
        """
        return tspatial_srid(self._inner)

    def set_srid(self: Self, srid: int) -> Self:
        """
        Returns a copy of `self` with the SRID set to `srid`.

        Args:
            srid: The desired SRID.

        Returns:
            A new :class:`TNPoint` instance.

        MEOS Functions:
            tspatial_set_srid
        """
        return self.__class__(_inner=tspatial_set_srid(self._inner, srid))

    # ------------------------- Ever and Always Comparisons -------------------
    def never_equal(self, value: NPoint | TNPoint) -> bool:
        """
        Returns whether the values of `self` are never equal to `value`.

        Args:
            value: :class:`NPoint` or :class:`TNPoint` to compare.

        Returns:
            `True` if the values of `self` are never equal to `value`, `False`
            otherwise.

        MEOS Functions:
            ever_eq_tnpoint_npoint, ever_eq_tnpoint_tnpoint
        """
        return not self.e_equal(value)

    def never_not_equal(self, value: NPoint | TNPoint) -> bool:
        """
        Returns whether the values of `self` are never not equal to `value`.

        Args:
            value: :class:`NPoint` or :class:`TNPoint` to compare.

        Returns:
            `True` if the values of `self` are never not equal to `value`,
            `False` otherwise.

        MEOS Functions:
            ever_ne_tnpoint_npoint, ever_ne_tnpoint_tnpoint
        """
        return not self.e_not_equal(value)

    # ------------------------- Temporal Comparisons --------------------------
    # ------------------------- Distance Operations ---------------------------
    # ------------------------- Restrictions ----------------------------------
    # ------------------------- Database Operations ---------------------------
    @staticmethod
    def read_from_cursor(value, _=None):
        """
        Reads a :class:`TNPoint` from a database cursor. Used when
        automatically loading objects from the database.
        Users should use the class constructor instead.
        """
        if not value:
            return None
        if value.startswith("Interp=Stepwise;"):
            value1 = value.replace("Interp=Stepwise;", "")
            if value1[0] == "{":
                return TNPointSeqSet(string=value)
            else:
                return TNPointSeq(string=value)
        elif value[0] != "{" and value[0] != "[" and value[0] != "(":
            return TNPointInst(string=value)
        elif value[0] == "[" or value[0] == "(":
            return TNPointSeq(string=value)
        elif value[0] == "{":
            if value[1] == "[" or value[1] == "(":
                return TNPointSeqSet(string=value)
            else:
                return TNPointSeq(string=value)
        raise Exception("ERROR: Could not parse temporal network point value")


class TNPointInst(
    TInstant[NPoint, "TNPoint", "TNPointInst", "TNPointSeq", "TNPointSeqSet"],
    TNPoint,
):
    """
    Class for representing temporal network points at a single instant.
    """

    _make_function = tnpointinst_make
    _cast_function = lambda x: x._inner

    def __init__(
        self,
        string: str | None = None,
        *,
        value: str | NPoint | None = None,
        timestamp: str | datetime | None = None,
        _inner=None,
    ) -> None:
        super().__init__(string=string, value=value, timestamp=timestamp, _inner=_inner)


class TNPointSeq(
    TSequence[NPoint, "TNPoint", "TNPointInst", "TNPointSeq", "TNPointSeqSet"],
    TNPoint,
):
    """
    Class for representing temporal network points over a tstzspan of time.
    """

    ComponentClass = TNPointInst

    def __init__(
        self,
        string: str | None = None,
        *,
        instant_list: list[str | TNPointInst] | None = None,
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


class TNPointSeqSet(
    TSequenceSet[NPoint, "TNPoint", "TNPointInst", "TNPointSeq", "TNPointSeqSet"],
    TNPoint,
):
    """
    Class for representing temporal network points over a tstzspan of time
    with gaps.
    """

    ComponentClass = TNPointSeq

    def __init__(
        self,
        string: str | None = None,
        *,
        sequence_list: list[str | TNPointSeq] | None = None,
        normalize: bool = True,
        _inner=None,
    ):
        super().__init__(
            string=string,
            sequence_list=sequence_list,
            normalize=normalize,
            _inner=_inner,
        )
