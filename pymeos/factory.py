from pymeos_cffi import MeosType

from .collections import (
    CBufferSet,
    DateSet,
    DateSpan,
    DateSpanSet,
    FloatSet,
    FloatSpan,
    FloatSpanSet,
    GeographySet,
    GeometrySet,
    H3IndexSet,
    IntSet,
    IntSpan,
    IntSpanSet,
    NPointSet,
    PoseSet,
    QuadbinSet,
    S2CellSet,
    TextSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)

try:  # the compiled binding (same source pymeos_cffi's own enums use)
    from _meos_cffi import lib as _meos_lib
except Exception:  # pragma: no cover - the binding is present at runtime
    _meos_lib = None


def _meos_type(name: str):
    """Return the MEOS type tag for ``name``.

    Robust to ``pymeos_cffi`` not yet wrapping a valid, compiled MEOS type
    tag in its ``MeosType`` enum: prefer the exposed enum member, else read
    the constant from the compiled binding (``_meos_cffi.lib`` — the very
    source ``pymeos_cffi`` builds its enums from), else ``None`` so the
    mapping is skipped and importing never fails.  ``MeosType`` is an
    ``IntEnum``, so an ``int`` key matches ``inner.temptype`` lookups
    identically to an enum-keyed one.
    """
    member = getattr(MeosType, name, None)
    if member is not None:
        return member
    if _meos_lib is not None and hasattr(_meos_lib, name):
        return int(getattr(_meos_lib, name))
    return None


class _CollectionFactory:
    """
    Factory class to create the proper PyMEOS collection class from a MEOS object.

    This class is used internally by PyMEOS classes and there shouldn't be any need
    to be used outside of them.
    """

    _mapper = {
        MeosType.T_GEOMSET: GeometrySet,
        MeosType.T_GEOGSET: GeographySet,
        MeosType.T_INTSET: IntSet,
        MeosType.T_INTSPAN: IntSpan,
        MeosType.T_INTSPANSET: IntSpanSet,
        MeosType.T_FLOATSET: FloatSet,
        MeosType.T_FLOATSPAN: FloatSpan,
        MeosType.T_FLOATSPANSET: FloatSpanSet,
        MeosType.T_TEXTSET: TextSet,
        MeosType.T_DATESET: DateSet,
        MeosType.T_DATESPAN: DateSpan,
        MeosType.T_DATESPANSET: DateSpanSet,
        MeosType.T_TSTZSET: TsTzSet,
        MeosType.T_TSTZSPAN: TsTzSpan,
        MeosType.T_TSTZSPANSET: TsTzSpanSet,
    }

    @staticmethod
    def create_collection(inner):
        """
        Creates the appropriate PyMEOS Collection class from a meos object.

        Args:
            inner: MEOS object.

        Returns:
            An instance of the appropriate subclass of :class:`Collection` wrapping
            `inner`.
        """
        if inner is None:
            return None

        attributes = ["spansettype", "spantype", "settype"]
        collection_type = next(getattr(inner, attribute) for attribute in attributes if hasattr(inner, attribute))
        return _CollectionFactory._mapper[collection_type](_inner=inner)


# The collections of the families after 1.3, registered through `_meos_type` so a build whose
# `pymeos_cffi` does not wrap their tags in `MeosType` still imports.
for _tag, _cls in (
    ("T_NPOINTSET", NPointSet),
    ("T_CBUFFERSET", CBufferSet),
    ("T_POSESET", PoseSet),
    ("T_H3INDEXSET", H3IndexSet),
    ("T_QUADBINSET", QuadbinSet),
    ("T_S2CELLSET", S2CellSet),
):
    _k = _meos_type(_tag)
    if _k is not None:
        _CollectionFactory._mapper[_k] = _cls
