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

"""The names of PyMEOS 1.3.0 that no MEOS function answers as it stands, kept one release as
deprecated members of the generated classes: a member answering through other generated
members, a constructor keyword, :class:`TInterpolation`, the abstract temporal points
(:class:`TPointInst`, :class:`TPointSeq`, :class:`TPointSeqSet`) and the mixins of
pymeos.mixins. Each warns as
#deprecated_alias warns, naming the member to call instead.

A released name whose member now answers the same call is a deprecated alias written by
tools/oo_codegen/classgen.py (RENAMED_IN, RELEASED_JOINED); this module holds the others,
as :mod:`pymeos.io.dataframe` holds the code no MEOS function projects.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from enum import IntEnum

import pymeos_cffi
import shapely.geometry as shp
import shapely.wkt

from ._deprecated import warn_deprecated
from .box.box import STBox, TBox
from .collection.collection import (
    DateSet,
    DateSpan,
    DateSpanSet,
    FloatSet,
    FloatSpan,
    FloatSpanSet,
    GeoSet,
    IntSet,
    IntSpan,
    IntSpanSet,
    TextSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)
from .temporal.temporal import (
    TBool,
    TBoolInst,
    TBoolSeq,
    TBoolSeqSet,
    Temporal,
    TFloat,
    TFloatInst,
    TFloatSeq,
    TFloatSeqSet,
    TGeo,
    TGeogPoint,
    TGeogPointInst,
    TGeogPointSeq,
    TGeogPointSeqSet,
    TGeomPoint,
    TGeomPointInst,
    TGeomPointSeq,
    TGeomPointSeqSet,
    TInstant,
    TInt,
    TIntInst,
    TIntSeq,
    TIntSeqSet,
    TNumber,
    TPoint,
    TSequence,
    TSequenceSet,
    TText,
    TTextInst,
    TTextSeq,
    TTextSeqSet,
)


class TInterpolation(IntEnum):
    """The interpolation of a temporal value as PyMEOS 1.3.0 named it; a member now takes
    and answers its text ('None', 'Discrete', 'Step', 'Linear'), as MEOS writes it."""

    NONE = 0
    DISCRETE = 1
    STEPWISE = 2
    LINEAR = 3

    def to_string(self) -> str:
        return ("None", "Discrete", "Step", "Linear")[self.value]

    @staticmethod
    def from_string(source: str, none: bool = True) -> TInterpolation:
        name = source.lower()
        if name == "discrete":
            return TInterpolation.DISCRETE
        if name == "linear":
            return TInterpolation.LINEAR
        if name in ("stepwise", "step"):
            return TInterpolation.STEPWISE
        if name == "none" or none:
            return TInterpolation.NONE
        raise ValueError(f"Value {source} doesn't represent a valid interpolation")


def _interp(interpolation: TInterpolation | str) -> str:
    """The text of an interpolation, given as 1.3.0's enumeration or as its text."""
    return interpolation.to_string() if isinstance(interpolation, TInterpolation) else interpolation


class _ReleasedPointClass(type):
    """The type of TPointInst, TPointSeq and TPointSeqSet of PyMEOS 1.3.0, the abstract
    temporal points of one subtype, kept as #TInterpolation is kept: a class is one when it
    is a TPoint of that subtype, as the generated classes state by their bases
    (TGeogPointInst is a TPoint and a TInstant)."""

    def __instancecheck__(cls, value) -> bool:
        return isinstance(value, TPoint) and isinstance(value, cls.subtype)

    def __subclasscheck__(cls, subclass) -> bool:
        return issubclass(subclass, TPoint) and issubclass(subclass, cls.subtype)


class TPointInst(metaclass=_ReleasedPointClass):
    """The temporal point instants, TGeomPointInst and TGeogPointInst."""

    subtype = TInstant


class TPointSeq(metaclass=_ReleasedPointClass):
    """The temporal point sequences, TGeomPointSeq and TGeogPointSeq."""

    subtype = TSequence


class TPointSeqSet(metaclass=_ReleasedPointClass):
    """The temporal point sequence sets, TGeomPointSeqSet and TGeogPointSeqSet."""

    subtype = TSequenceSet


# The classes of PyMEOS 1.3.0 that no generated class answers, with the names to use
# instead, which pymeos.__getattr__ answers warning as #_ReleasedAttribute warns
RELEASED_CLASSES = {
    "TInterpolation": (TInterpolation, "the text of the interpolation"),
    "TPointInst": (TPointInst, "TPoint and TInstant"),
    "TPointSeq": (TPointSeq, "TPoint and TSequence"),
    "TPointSeqSet": (TPointSeqSet, "TPoint and TSequenceSet"),
}


def _released(cls: type, name: str, new: str, kind=None):
    """Set ``cls.name`` to the decorated function, warning that ``name`` is deprecated in
    favour of ``new`` before it answers, as #deprecated_alias warns; ``kind`` is
    staticmethod or classmethod for a member called on the class."""

    def place(function):
        def member(*args, **kwargs):
            warn_deprecated(name, new)
            return function(*args, **kwargs)

        member.__name__ = name
        member.__qualname__ = f"{cls.__name__}.{name}"
        member.__doc__ = f"Deprecated: the PyMEOS 1.3.0 name, answered through {new}."
        setattr(cls, name, kind(member) if kind else member)
        return function

    return place


class _ReleasedAttribute:
    """A class attribute of PyMEOS 1.3.0, answering its value and warning, as
    #deprecated_alias answers a member."""

    def __init__(self, value, new: str):
        self.value = value
        self.new = new

    def __set_name__(self, owner, name: str) -> None:
        self.name = name

    def __get__(self, obj, objtype=None):
        warn_deprecated(self.name, self.new)
        return self.value


def _attribute(cls: type, name: str, value, new: str) -> None:
    attribute = _ReleasedAttribute(value, new)
    attribute.name = name
    setattr(cls, name, attribute)


# The base type, the component class and the default interpolation of each class of 1.3.0
_INSTANTS = {
    TBoolSeq: TBoolInst,
    TIntSeq: TIntInst,
    TFloatSeq: TFloatInst,
    TTextSeq: TTextInst,
    TGeomPointSeq: TGeomPointInst,
    TGeogPointSeq: TGeogPointInst,
}
_SEQUENCES = {
    TBoolSeqSet: TBoolSeq,
    TIntSeqSet: TIntSeq,
    TFloatSeqSet: TFloatSeq,
    TTextSeqSet: TTextSeq,
    TGeomPointSeqSet: TGeomPointSeq,
    TGeogPointSeqSet: TGeogPointSeq,
}
for _base, _value in ((TBool, bool), (TInt, int), (TFloat, float), (TText, str), (TPoint, shp.Point)):
    _attribute(_base, "BaseClass", _value, "basetype_name")
for _component in (*_INSTANTS.items(), *_SEQUENCES.items()):
    _attribute(_component[0], "ComponentClass", _component[1], "subtype")
for _base in (TFloat, TPoint):
    _attribute(_base, "DefaultInterpolation", TInterpolation.LINEAR, "interp")


def _default_interp(cls: type) -> str:
    """The interpolation 1.3.0 gave a sequence its constructor was not told: linear for a
    number with a continuous base type or a point, step otherwise."""
    return "Linear" if issubclass(cls, (TFloat, TPoint)) else "Step"


# The constructor keywords of 1.3.0: an instant from value (point) and timestamp, a sequence
# from instant_list, a sequence set from sequence_list
_new = Temporal.__new__


def __new__(cls, string=None, *, _inner=None, **released):
    if released:
        _inner = _released_inner(cls, released)
    return _new(cls, string, _inner=_inner)


def __init__(self, string=None, *, _inner=None, **released):
    pass


def _released_inner(cls: type, kw: dict):
    if "instant_list" in kw:
        warn_deprecated("instant_list", "make", 4)
        instant = _INSTANTS.get(cls) or next(i for s, i in _INSTANTS.items() if issubclass(s, cls))
        instants = [x if isinstance(x, TInstant) else instant(x) for x in kw["instant_list"]]
        interpolation = kw.get("interpolation")
        interp = _interp(interpolation) if interpolation is not None else _default_interp(cls)
        made = cls.make(
            instants, kw.get("lower_inc", True), kw.get("upper_inc", False), interp, kw.get("normalize", True)
        )
        return made._inner
    if "sequence_list" in kw:
        warn_deprecated("sequence_list", "make", 4)
        sequence = _SEQUENCES.get(cls) or next(q for s, q in _SEQUENCES.items() if issubclass(s, cls))
        sequences = [x if isinstance(x, TSequence) else sequence(x) for x in kw["sequence_list"]]
        return cls.make(sequences, kw.get("normalize", True))._inner
    if "point" in kw:
        warn_deprecated("point", "make", 4)
        point, timestamp = kw["point"], kw["timestamp"]
        text = f"POINT({' '.join(str(x) for x in point)})" if isinstance(point, tuple) else f"{point}"
        srid = kw.get("srid", 4326 if issubclass(cls, TGeogPoint) else 0)
        return cls(f"SRID={srid};{text}@{timestamp}" if srid is not None else f"{text}@{timestamp}")._inner
    if "value" in kw:
        warn_deprecated("value", "make", 4)
        return cls.make(kw["value"], kw["timestamp"])._inner
    raise TypeError(f"{cls.__name__} takes no {', '.join(kw)}")


Temporal.__new__ = staticmethod(__new__)
Temporal.__init__ = __init__


@_released(TSequence, "from_instants", "make", classmethod)
def _from_instants(cls, instant_list, lower_inc=True, upper_inc=False, interpolation=None, normalize=True):
    instants = [x if isinstance(x, TInstant) else _INSTANTS[cls](x) for x in instant_list]
    interp = _interp(interpolation) if interpolation is not None else _default_interp(cls)
    return cls.make(instants, lower_inc, upper_inc, interp, normalize)


@_released(TSequenceSet, "from_sequences", "make", classmethod)
def _from_sequences(cls, sequence_list=None, normalize=True):
    sequences = [x if isinstance(x, TSequence) else _SEQUENCES[cls](x) for x in sequence_list]
    return cls.make(sequences, normalize)


@_released(Temporal, "from_merge", "merge_array", classmethod)
def _from_merge(cls, *temporals):
    return Temporal.merge_array([t for t in temporals if t is not None])


# A value made on a time, by the members of each subtype, as 1.3.0's from_base_time
def _from_base_time(instant: type, sequence: type, sequenceset: type, geodetic: bool | None = None):
    # A float or a point sequence takes its interpolation, a point its geodetic flag
    continuous = issubclass(sequence, (TFloat, TPoint))

    def from_base_time(value, base, interpolation=None):
        """1.3.0's from_base_time over the generated #from_base_tstzspan and its siblings
        of each subtype, as #_from_instants answers 1.3.0's from_instants over #make."""
        extra = () if geodetic is None else (geodetic,)
        interp = (
            (_interp(interpolation) if interpolation is not None else _default_interp(sequence),) if continuous else ()
        )
        if isinstance(base, datetime):
            return instant.make(value, base, *extra)
        if isinstance(base, TsTzSet):
            return sequence.from_base_tstzset(value, base, *extra)
        if isinstance(base, TsTzSpan):
            return sequence.from_base_tstzspan(value, base, *interp, *extra)
        if isinstance(base, TsTzSpanSet):
            return sequenceset.from_base_tstzspanset(value, base, *interp, *extra)
        raise TypeError(f"Operation not supported with type {base.__class__}")

    return from_base_time


for _classes in (
    (TBool, TBoolInst, TBoolSeq, TBoolSeqSet, None),
    (TInt, TIntInst, TIntSeq, TIntSeqSet, None),
    (TFloat, TFloatInst, TFloatSeq, TFloatSeqSet, None),
    (TText, TTextInst, TTextSeq, TTextSeqSet, None),
    (TGeomPoint, TGeomPointInst, TGeomPointSeq, TGeomPointSeqSet, False),
    (TGeogPoint, TGeogPointInst, TGeogPointSeq, TGeogPointSeqSet, True),
):
    _released(_classes[0], "from_base_time", "from_base_tstzspan", staticmethod)(_from_base_time(*_classes[1:]))


@_released(TGeogPoint, "from_base_temporal", "from_base_temp", staticmethod)
def _geog_from_base_temporal(value, base):
    return TPoint.from_base_temp(value, base, True)


# Interpolation, read and set as TInterpolation
@_released(Temporal, "interpolation", "interp")
def _interpolation(self):
    return TInterpolation.from_string(self.interp())


@_released(Temporal, "set_interpolation", "set_interp")
def _set_interpolation(self, interpolation):
    return self.set_interp(_interp(interpolation))


@_released(Temporal, "to_sequence", "as_tsequence")
def _to_sequence(self, interpolation):
    return self.as_tsequence(_interp(interpolation))


@_released(Temporal, "to_sequenceset", "as_tsequenceset")
def _to_sequenceset(self, interpolation):
    return self.as_tsequenceset(_interp(interpolation))


@_released(Temporal, "append_instant", "append_tinstant")
def _append_instant(self, instant, max_dist=0.0, max_time=None, default_interpolation=None):
    interp = self.interp()
    if interp == "None":
        interp = _interp(default_interpolation) if default_interpolation is not None else _default_interp(type(self))
    return self.append_tinstant(instant, interp, max_dist, max_time, False)


def _duration(duration):
    """A duration given as a timedelta or as its text, which 1.3.0 also took."""
    if isinstance(duration, str):
        from pymeos_cffi import interval_in, interval_to_timedelta

        return interval_to_timedelta(interval_in(duration, -1))
    return duration


@_released(Temporal, "temporal_precision", "tprecision")
def _temporal_precision(self, duration, start=None):
    return self.tprecision(_duration(duration), start if start is not None else "2000-01-03")


@_released(Temporal, "temporal_sample", "tsample")
def _temporal_sample(self, duration, start=None, interpolation=None):
    interp = _interp(interpolation) if interpolation is not None else self.interp()
    return self.tsample(_duration(duration), start if start is not None else "2000-01-03", interp)


@_released(Temporal, "time_split_n", "time_split")
def _time_split_n(self, n):
    start, end = self.start_timestamptz(), self.end_timestamptz()
    if start == end:
        return [self]
    return self.time_split((end - start) / n, start)[0]


# Values and times as 1.3.0 answered them
@_released(Temporal, "value_set", "values")
def _value_set(self):
    return set(self.values())


@_released(Temporal, "timestamp_n", "timestamptz_n")
def _timestamp_n(self, n):
    # 1.3.0 counted from 0, MEOS counts from 1
    return self.timestamptz_n(n + 1)


@_released(TInstant, "timestamp", "start_timestamptz")
def _timestamp(self):
    return self.start_timestamptz()


@_released(Temporal, "value_at_timestamp", "value_at_timestamptz")
def _value_at_timestamp(self, timestamp):
    return self.value_at_timestamptz(timestamp, True)


@_released(TBool, "min_value", "values")
def _min_value(self):
    return min(self.values())


@_released(TBool, "max_value", "values")
def _max_value(self):
    return max(self.values())


@_released(TBool, "when_false", "t_not and when_true")
def _when_false(self):
    return self.t_not().when_true()


# The time of a value compared with a time, a temporal value or a box, by its time span
def _time_of(other):
    if isinstance(other, (Temporal, TBox, STBox)):
        return other.to_tstzspan()
    if isinstance(other, datetime):
        return TsTzSpan.from_timestamptz(other)
    return other


for _name, _new_name, _test in (
    ("temporally_contains", "to_tstzspan and contains", lambda s, o: s.contains(o)),
    ("temporally_overlaps", "to_tstzspan and overlaps", lambda s, o: s.overlaps(o)),
    ("is_temporally_adjacent", "to_tstzspan and adjacent", lambda s, o: s.adjacent(o)),
    ("is_temporally_contained_in", "to_tstzspan and contained", lambda s, o: s.contained(o)),
):
    _released(Temporal, _name, _new_name)(lambda self, other, _test=_test: _test(self.to_tstzspan(), _time_of(other)))


# The comparisons 1.3.0 answered as the negation of the ever comparison
for _classes, _pairs in (
    ((TBool,), (("never_eq", "ever_equal"),)),
    ((TNumber, TText, TPoint), (("never_equal", "ever_equal"), ("never_not_equal", "ever_not_equal"))),
    (
        (TNumber, TText),
        (
            ("never_greater", "ever_greater_than"),
            ("never_greater_or_equal", "ever_greater_equal"),
            ("never_less", "ever_less_than"),
            ("never_less_or_equal", "ever_less_equal"),
        ),
    ),
):
    for _class in _classes:
        for _old, _ever in _pairs:
            _released(_class, _old, f"not {_ever}")(lambda self, value, _ever=_ever: not getattr(self, _ever)(value))


# Arithmetic with the number first: the number calls t_sub and t_div as the first operand,
# and t_add and t_mul answer either order
for _old, _new_name in (("radd", "t_add"), ("rmul", "t_mul")):
    _released(TNumber, _old, _new_name)(lambda self, other, _new_name=_new_name: getattr(self, _new_name)(other))
for _old, _new_name in (("rsub", "t_sub"), ("rdiv", "t_div")):
    _released(TNumber, _old, _new_name)(
        lambda self, other, _new_name=_new_name: getattr(type(self), _new_name)(other, self)
    )


@_released(TText, "concatenate", "t_concat")
def _concatenate(self, other, other_before=False):
    return TText.t_concat(other, self) if other_before else self.t_concat(other)


# Simplification with 1.3.0's default, unsynchronized distances
for _class in (TFloat, TPoint):
    _released(_class, "simplify_douglas_peucker", "douglas_peucker_simplify")(
        lambda self, distance, synchronized=False: self.douglas_peucker_simplify(distance, synchronized)
    )
    _released(_class, "simplify_max_distance", "max_dist_simplify")(
        lambda self, distance, synchronized=False: self.max_dist_simplify(distance, synchronized)
    )
    _released(_class, "simplify_min_distance", "min_dist_simplify")(
        lambda self, distance: self.min_dist_simplify(distance)
    )
    _released(_class, "simplify_min_tdelta", "min_time_delta_simplify")(
        lambda self, distance: self.min_time_delta_simplify(distance)
    )


# Temporal points: a geometry at 1.3.0's precision, and a box read as its geometry
def _at_precision(geometry, precision: int):
    """A geometry with each coordinate at ``precision`` decimal digits, as 1.3.0 read MEOS's
    text output written at that precision."""
    if geometry is None or precision >= 15:
        return geometry
    return shapely.wkt.loads(shapely.wkt.dumps(geometry, rounding_precision=precision))


@_released(TPoint, "to_shapely_geometry", "trajectory")
def _to_shapely_geometry(self, precision=15, unary_union=False):
    return _at_precision(self.trajectory(unary_union), precision)


@_released(TPoint, "time_weighted_centroid", "tw_centroid")
def _time_weighted_centroid(self, precision=15):
    return _at_precision(self.tw_centroid(), precision)


@_released(TPoint, "as_geojson", "trajectory")
def _as_geojson(self, unary_union=False, option=1, precision=15, srs=None):
    from pymeos_cffi import geo_as_geojson, geo_to_gserialized

    gs = geo_to_gserialized(self.trajectory(unary_union), isinstance(self, TGeogPoint))
    return geo_as_geojson(gs, option, precision, srs)


@_released(TPoint, "has_z", "to_stbox and has_z")
def _has_z(self):
    return self.to_stbox().has_z()


def _geometry_of(other):
    return other.to_geo() if isinstance(other, STBox) else other


for _old, _new_name in (("intersects", "t_intersects"), ("disjoint", "t_disjoint"), ("touches", "t_touches")):
    _released(TGeomPoint, _old, _new_name)(
        lambda self, other, _new_name=_new_name: getattr(self, _new_name)(_geometry_of(other))
    )


@_released(TGeomPoint, "within_distance", "t_dwithin")
def _within_distance(self, other, distance):
    return self.t_dwithin(_geometry_of(other), distance)


@_released(TPoint, "is_ever_within_distance", "ever_dwithin")
def _is_ever_within_distance(self, other, distance):
    return self.ever_dwithin(_geometry_of(other), distance)


@_released(TPoint, "distance", "t_distance")
def _point_distance(self, other):
    return self.t_distance(_geometry_of(other))


@_released(TPoint, "is_ever_contained_in", "ever_contains")
def _is_ever_contained_in(self, container):
    return TGeo.ever_contains(_geometry_of(container), self)


@_released(TPoint, "is_spatially_contained_in", "t_contains")
def _is_spatially_contained_in(self, container):
    return TGeo.t_contains(_geometry_of(container), self)


@_released(TPoint, "tile", "at_stbox")
def _point_tile(self, size, duration=None, origin=None, start=None, remove_empty=False):
    tiles = STBox.tile(self.to_stbox(), size, duration, origin, start)
    pieces = [self.at_stbox(tile) for tile in tiles]
    return [p for p in pieces if p] if remove_empty else pieces


# Boxes
@_released(STBox, "tile", "space_time_tiles")
def _stbox_tile(self, size=None, duration=None, origin=None, start=None, border_inc=True):
    if size is None:
        size = (
            max(
                self.x_max() - self.x_min(),
                self.y_max() - self.y_min(),
                self.z_max() - self.z_min() if self.has_z() else 0,
            )
            + 1
        )
    origin = origin if origin is not None else "Point(0 0 0)"
    start = start if start is not None else "2000-01-03"
    if duration is None:
        return self.space_tiles(size, size, size, origin, border_inc)
    return self.space_time_tiles(size, size, size, duration, origin, start, border_inc)


@_released(STBox, "expand", "expand_space or expand_time")
def _stbox_expand(self, other):
    return self.expand_time(other) if isinstance(other, timedelta) else self.expand_space(float(other))


def _is_float_box(box: TBox) -> bool:
    return isinstance(box.to_span(), FloatSpan)


@_released(TBox, "expand", "expand_int or expand_float or expand_time")
def _tbox_expand(self, other):
    if isinstance(other, timedelta):
        return self.expand_time(other)
    return self.expand_float(float(other)) if _is_float_box(self) else self.expand_int(int(other))


@_released(TBox, "shift_scale_value", "shift_scale_value_int or shift_scale_value_float")
def _tbox_shift_scale_value(self, shift=None, width=None):
    if width is None:
        return self.shift_value_int(shift) if isinstance(shift, int) else self.shift_value_float(shift)
    if shift is None:
        return self.scale_value_int(width) if isinstance(width, int) else self.scale_value_float(width)
    if (shift is None or isinstance(shift, int)) and (width is None or isinstance(width, int)):
        return self.shift_scale_value_int(shift if shift is not None else 0, width if width is not None else 0)
    return self.shift_scale_value_float(shift if shift is not None else 0.0, width if width is not None else 0.0)


@_released(TBox, "shift_value", "shift_value_int or shift_value_float")
def _tbox_shift_value(self, delta):
    return self.shift_value_int(delta) if isinstance(delta, int) else self.shift_value_float(delta)


@_released(TBox, "scale_value", "scale_value_int or scale_value_float")
def _tbox_scale_value(self, width):
    return self.scale_value_int(width) if isinstance(width, int) else self.scale_value_float(width)


@_released(TBox, "nearest_approach_distance", "nad")
def _tbox_nad(self, other):
    return other.nad(self) if isinstance(other, TNumber) else self.nad(other)


def _time_box(box_class: type, time):
    if isinstance(time, datetime):
        return box_class.from_timestamptz(time)
    if isinstance(time, (TsTzSet, TsTzSpan, TsTzSpanSet)):
        return time.to_tbox() if box_class is TBox else time.to_stbox()
    raise TypeError(f"Operation not supported with type {time.__class__}")


_released(TBox, "from_time", "from_timestamptz or to_tbox", staticmethod)(lambda time: _time_box(TBox, time))
_released(STBox, "from_time", "from_timestamptz or to_stbox", staticmethod)(lambda time: _time_box(STBox, time))


@_released(TBox, "from_value", "from_int or from_float or to_tbox", staticmethod)
def _tbox_from_value(value):
    if isinstance(value, bool):
        raise TypeError(f"Operation not supported with type {value.__class__}")
    if isinstance(value, int):
        return TBox.from_int(value)
    if isinstance(value, float):
        return TBox.from_float(value)
    if isinstance(value, (IntSpan, FloatSpan)):
        return value.to_tbox()
    raise TypeError(f"Operation not supported with type {value.__class__}")


@_released(TBox, "from_value_time", "from_int_timestamptz and its siblings", staticmethod)
def _tbox_from_value_time(value, time):
    at = "timestamptz" if isinstance(time, datetime) else "tstzspan"
    if isinstance(value, bool) or not isinstance(time, (datetime, TsTzSpan)):
        raise TypeError(f"Operation not supported with types {value.__class__} and {time.__class__}")
    if isinstance(value, int):
        return getattr(TBox, f"from_int_{at}")(value, time)
    if isinstance(value, float):
        return getattr(TBox, f"from_float_{at}")(value, time)
    if isinstance(value, (IntSpan, FloatSpan)):
        return getattr(TBox, f"from_numspan_{at}")(value, time)
    raise TypeError(f"Operation not supported with types {value.__class__} and {time.__class__}")


_released(TBox, "from_tnumber", "to_tbox", staticmethod)(lambda temporal: temporal.to_tbox())
_released(STBox, "from_tpoint", "to_stbox", staticmethod)(lambda temporal: temporal.to_stbox())


@_released(STBox, "from_geometry_time", "from_geo_timestamptz or from_geo_tstzspan", staticmethod)
def _stbox_from_geometry_time(geometry, time, geodetic=False):
    if isinstance(time, datetime):
        return STBox.from_geo_timestamptz(geometry, time, geodetic)
    if isinstance(time, TsTzSpan):
        return STBox.from_geo_tstzspan(geometry, time, geodetic)
    raise TypeError(f"Operation not supported with types {geometry.__class__} and {time.__class__}")


@_released(STBox, "from_expanding_bounding_box", "expand_space", staticmethod)
def _stbox_from_expanding_bounding_box(value, expansion, geodetic=False):
    if isinstance(value, STBox):
        box = value
    elif isinstance(value, TPoint):
        box = value.to_stbox()
    else:
        box = STBox.from_geometry(value, geodetic)
    return box.expand_space(expansion)


# Plotting, by the plotters of the thin layer
def _plotter(cls: type, name: str, plotter: str, method: str) -> None:
    def plot(self, *args, **kwargs):
        from . import plotters

        return getattr(getattr(plotters, plotter), method)(self, *args, **kwargs)

    _released(cls, name, f"{plotter}.{method}")(plot)


for _class in (TBoolSeq, TIntSeq, TFloatSeq, TTextSeq):
    _plotter(_class, "plot", "TemporalSequencePlotter", "plot")
for _class in (TBoolSeqSet, TIntSeqSet, TFloatSeqSet, TTextSeqSet):
    _plotter(_class, "plot", "TemporalSequenceSetPlotter", "plot")
for _class in (TGeomPointSeq, TGeogPointSeq):
    _plotter(_class, "plot", "TemporalPointSequencePlotter", "plot_xy")
for _class in (TGeomPointSeqSet, TGeogPointSeqSet):
    _plotter(_class, "plot", "TemporalPointSequenceSetPlotter", "plot_xy")
_plotter(TBox, "plot", "BoxPlotter", "plot_tbox")
_plotter(STBox, "plot_xy", "BoxPlotter", "plot_stbox_xy")
_plotter(STBox, "plot_xt", "BoxPlotter", "plot_stbox_xt")
_plotter(STBox, "plot_yt", "BoxPlotter", "plot_stbox_yt")
_plotter(TsTzSet, "plot", "TimePlotter", "plot_tstzset")
_plotter(TsTzSpan, "plot", "TimePlotter", "plot_tstzspan")
_plotter(TsTzSpanSet, "plot", "TimePlotter", "plot_tstzspanset")


# Collections
@_released(TsTzSet, "duration", "to_span and duration")
def _tstzset_duration(self):
    return self.to_span().duration()


@_released(DateSet, "duration", "to_span and duration")
def _dateset_duration(self):
    return self.to_span().duration()


@_released(DateSpan, "duration_in_days", "duration")
def _duration_in_days(self):
    return self.duration().days


for _class in (IntSpanSet, FloatSpanSet, DateSpanSet):
    _released(_class, "is_same", "span and same")(
        lambda self, other, _class=_class: self.span().same(other.span() if isinstance(other, _class) else other)
    )
_released(TsTzSet, "is_adjacent", "to_span and adjacent")(lambda self, other: self.to_span().adjacent(_time_of(other)))
_released(TsTzSet, "is_same", "to_span and same")(lambda self, other: self.to_span().same(_time_of(other)))
# The difference of a value and a set, which minus answers with the value first, as the
# set's __rsub__ calls it (a geometry first: shapely's __sub__ would take the call)
for _class in (IntSet, FloatSet, TextSet, DateSet, TsTzSet, GeoSet):
    _released(_class, "subtract_from", "minus")(lambda self, other: type(self).minus(other, self))
_released(GeoSet, "as_wkt", "as_text")(lambda self, max_decimals=15: self.as_text(max_decimals))
# The dates drawn as the times they span, as #_plotter draws the times
_plotter_dates = (
    (DateSet, "plot_tstzspanset", lambda dates: dates.to_spanset().to_tstzspanset()),
    (DateSpan, "plot_tstzspan", lambda dates: dates.to_tstzspan()),
    (DateSpanSet, "plot_tstzspanset", lambda dates: dates.to_tstzspanset()),
)
for _class, _method, _times in _plotter_dates:

    def _plot_dates(self, *args, _method=_method, _times=_times, **kwargs):
        from . import plotters

        return getattr(plotters.TimePlotter, _method)(_times(self), *args, **kwargs)

    _released(_class, "plot", f"TimePlotter.{_method}")(_plot_dates)


@_released(TBox, "tile", "value_time_tiles_int or value_time_tiles_float")
def _tbox_tile(self, size, duration, origin=0.0, start=None):
    start = start if start is not None else "2000-01-03"
    if _is_float_box(self):
        return self.value_time_tiles_float(size, duration, origin, start)
    return self.value_time_tiles_int(int(size), duration, int(origin), start)


# The component class of an instant, which PyMEOS 1.3.0 stated as None
for _class in (TBoolInst, TIntInst, TFloatInst, TTextInst, TGeomPointInst, TGeogPointInst):
    _attribute(_class, "ComponentClass", None, "subtype")


class _ReleasedMixin(type):
    """The type of the mixins of PyMEOS 1.3.0 (pymeos.mixins), kept as #_ReleasedPointClass
    keeps the abstract temporal points: a class is one when it is one of the generated classes
    that took the mixin in 1.3.0."""

    def __instancecheck__(cls, value) -> bool:
        return isinstance(value, cls.classes)

    def __subclasscheck__(cls, subclass) -> bool:
        return issubclass(subclass, cls.classes)


class TComparable(metaclass=_ReleasedMixin):
    """The temporal values compared by their values, every temporal value."""

    classes = (Temporal,)


class TTemporallyEquatable(metaclass=_ReleasedMixin):
    """The temporal values compared for equality at each instant, every temporal value."""

    classes = (Temporal,)


class TTemporallyComparable(metaclass=_ReleasedMixin):
    """The temporal values ordered at each instant, the temporal integers, floats and texts."""

    classes = (TInt, TFloat, TText)


class TSimplifiable(metaclass=_ReleasedMixin):
    """The temporal values simplified, the temporal floats and points."""

    classes = (TFloat, TPoint)


# The exceptions of PyMEOS 1.3.0, each answered by the exception of its MEOS error code, which
# pymeos_cffi names after the catalog's error contract. A group of 1.3.0, the internal, argument
# and input-output errors, is the tuple of the classes it held, which ``except`` and isinstance
# read as the group.
_INTERNAL = (
    pymeos_cffi.MeosInternalErrorException,
    pymeos_cffi.MeosInternalTypeErrorException,
    pymeos_cffi.MeosValueOutOfRangeException,
    pymeos_cffi.MeosDivisionByZeroException,
    pymeos_cffi.MeosMemoryAllocErrorException,
    pymeos_cffi.MeosAggregationErrorException,
    pymeos_cffi.MeosDirectoryErrorException,
    pymeos_cffi.MeosFileErrorException,
)
_ARGUMENT = (
    pymeos_cffi.MeosInvalidArgException,
    pymeos_cffi.MeosInvalidArgTypeException,
    pymeos_cffi.MeosInvalidArgValueException,
)
_IO = (
    pymeos_cffi.MeosMFJSONInputException,
    pymeos_cffi.MeosMFJSONOutputException,
    pymeos_cffi.MeosTextInputException,
    pymeos_cffi.MeosTextOutputException,
    pymeos_cffi.MeosWKBInputException,
    pymeos_cffi.MeosWKBOutputException,
    pymeos_cffi.MeosGeoJSONInputException,
    pymeos_cffi.MeosGeoJSONOutputException,
)
RELEASED_ERRORS = {
    "MeosInternalError": (_INTERNAL, "MeosInternalErrorException and the internal error classes"),
    "MeosArgumentError": (
        _ARGUMENT,
        "MeosInvalidArgException, MeosInvalidArgTypeException and MeosInvalidArgValueException",
    ),
    "MeosIoError": (_IO, "the input and output error classes"),
    "MeosInternalTypeError": (pymeos_cffi.MeosInternalTypeErrorException, "MeosInternalTypeErrorException"),
    "MeosValueOutOfRangeError": (pymeos_cffi.MeosValueOutOfRangeException, "MeosValueOutOfRangeException"),
    "MeosDivisionByZeroError": (pymeos_cffi.MeosDivisionByZeroException, "MeosDivisionByZeroException"),
    "MeosMemoryAllocError": (pymeos_cffi.MeosMemoryAllocErrorException, "MeosMemoryAllocErrorException"),
    "MeosAggregationError": (pymeos_cffi.MeosAggregationErrorException, "MeosAggregationErrorException"),
    "MeosDirectoryError": (pymeos_cffi.MeosDirectoryErrorException, "MeosDirectoryErrorException"),
    "MeosFileError": (pymeos_cffi.MeosFileErrorException, "MeosFileErrorException"),
    "MeosInvalidArgError": (pymeos_cffi.MeosInvalidArgException, "MeosInvalidArgException"),
    "MeosInvalidArgTypeError": (pymeos_cffi.MeosInvalidArgTypeException, "MeosInvalidArgTypeException"),
    "MeosInvalidArgValueError": (pymeos_cffi.MeosInvalidArgValueException, "MeosInvalidArgValueException"),
    "MeosMfJsonInputError": (pymeos_cffi.MeosMFJSONInputException, "MeosMFJSONInputException"),
    "MeosMfJsonOutputError": (pymeos_cffi.MeosMFJSONOutputException, "MeosMFJSONOutputException"),
    "MeosTextInputError": (pymeos_cffi.MeosTextInputException, "MeosTextInputException"),
    "MeosTextOutputError": (pymeos_cffi.MeosTextOutputException, "MeosTextOutputException"),
    "MeosWkbInputError": (pymeos_cffi.MeosWKBInputException, "MeosWKBInputException"),
    "MeosWkbOutputError": (pymeos_cffi.MeosWKBOutputException, "MeosWKBOutputException"),
    "MeosGeoJsonInputError": (pymeos_cffi.MeosGeoJSONInputException, "MeosGeoJSONInputException"),
    "MeosGeoJsonOutputError": (pymeos_cffi.MeosGeoJSONOutputException, "MeosGeoJSONOutputException"),
}
RELEASED_CLASSES.update(RELEASED_ERRORS)

# The classes of PyMEOS 1.3.0 that each of its packages exports and no generated class
# answers, which the __getattr__ of the package answers by #released_class
RELEASED_MODULES = {
    "pymeos": (
        "TInterpolation",
        "TPointInst",
        "TPointSeq",
        "TPointSeqSet",
        "MeosInternalError",
        "MeosArgumentError",
        "MeosIoError",
        "MeosInternalTypeError",
        "MeosValueOutOfRangeError",
        "MeosDivisionByZeroError",
        "MeosMemoryAllocError",
        "MeosAggregationError",
        "MeosDirectoryError",
        "MeosFileError",
        "MeosInvalidArgError",
        "MeosInvalidArgTypeError",
        "MeosInvalidArgValueError",
        "MeosMfJsonInputError",
        "MeosMfJsonOutputError",
        "MeosTextInputError",
        "MeosTextOutputError",
        "MeosWkbInputError",
        "MeosWkbOutputError",
        "MeosGeoJsonInputError",
        "MeosGeoJsonOutputError",
    ),
    "pymeos.temporal": ("TInterpolation",),
    "pymeos.main": ("TPointInst", "TPointSeq", "TPointSeqSet"),
    "pymeos.mixins": ("TComparable", "TSimplifiable", "TTemporallyComparable", "TTemporallyEquatable"),
}
RELEASED_CLASSES.update(
    {
        "TComparable": (TComparable, "Temporal"),
        "TTemporallyEquatable": (TTemporallyEquatable, "Temporal"),
        "TTemporallyComparable": (TTemporallyComparable, "TInt, TFloat and TText"),
        "TSimplifiable": (TSimplifiable, "TFloat and TPoint"),
    }
)


def released_class(module: str, name: str):
    """The class ``name`` of PyMEOS 1.3.0 that the package ``module`` exported, warning that
    it is deprecated, as the members of this module warn."""
    if name in RELEASED_MODULES.get(module, ()):
        cls, new = RELEASED_CLASSES[name]
        warn_deprecated(name, new)
        return cls
    raise AttributeError(f"module {module!r} has no attribute {name!r}")
