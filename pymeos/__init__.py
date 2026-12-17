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

from pymeos_cffi import (
    MeosAggregationError,
    MeosArgumentError,
    MeosDirectoryError,
    MeosDivisionByZeroError,
    MeosException,
    MeosFileError,
    MeosGeoJsonInputError,
    MeosGeoJsonOutputError,
    MeosInternalError,
    MeosInternalTypeError,
    MeosInvalidArgError,
    MeosInvalidArgTypeError,
    MeosInvalidArgValueError,
    MeosIoError,
    MeosMemoryAllocError,
    MeosMfJsonInputError,
    MeosMfJsonOutputError,
    MeosTextInputError,
    MeosTextOutputError,
    MeosValueOutOfRangeError,
    MeosWkbInputError,
    MeosWkbOutputError,
)

from .aggregators import *
from .boxes import *
from .cbuffer import *
from .cbuffer import __all__ as _cbuffer_all
from .collection import *
from .collection import __all__ as _collection_all
from .collections import *
from .h3 import *
from .h3 import __all__ as _h3_all
from .json import *
from .json import __all__ as _json_all
from .meos_init import *
from .npoint import *
from .npoint import __all__ as _npoint_all
from .pointcloud import *
from .pointcloud import __all__ as _pointcloud_all
from .pose import *
from .pose import __all__ as _pose_all
from .quadbin import *
from .quadbin import __all__ as _quadbin_all
from .raster import *
from .raster import __all__ as _raster_all
from .s2cell import *
from .s2cell import __all__ as _s2cell_all
from .temporal import *
from .temporal import __all__ as _temporal_all

__version__ = "1.4.0-alpha-1"
__all__ = [
    # initialization
    "pymeos_initialize",
    "pymeos_finalize",
    # version
    "pymeos_version",
    "pymeos_full_version",
    # boxes
    "Box",
    "TBox",
    "STBox",
    # Collections
    "Time",
    "TsTzSpan",
    "TsTzSet",
    "TsTzSpanSet",
    "TextSet",
    "IntSet",
    "IntSpan",
    "IntSpanSet",
    "FloatSet",
    "FloatSpan",
    "FloatSpanSet",
    "GeoSet",
    "GeometrySet",
    "GeographySet",
    "NPoint",
    "NPointSet",
    "NSegment",
    "CBuffer",
    "CBufferSet",
    "Pose",
    "PoseSet",
    "H3Index",
    "H3IndexSet",
    "Quadbin",
    "QuadbinSet",
    "S2Cell",
    "S2CellSet",
    # extras
    # aggregators
    "TemporalInstantCountAggregator",
    "TemporalPeriodCountAggregator",
    "TemporalExtentAggregator",
    "TemporalAndAggregator",
    "TemporalOrAggregator",
    "TemporalAverageAggregator",
    "TemporalNumberExtentAggregator",
    "TemporalIntMaxAggregator",
    "TemporalIntMinAggregator",
    "TemporalIntSumAggregator",
    "TemporalFloatMaxAggregator",
    "TemporalFloatMinAggregator",
    "TemporalFloatSumAggregator",
    "TemporalTextMaxAggregator",
    "TemporalTextMinAggregator",
    "TemporalPointExtentAggregator",
    "TimeInstantaneousUnionAggregator",
    "TimeContinuousUnionAggregator",
    # exceptions
    "MeosException",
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
]
# The classes classgen.py generates, by the names their module exports.
for _family_all in (
    _temporal_all,
    _collection_all,
    _cbuffer_all,
    _h3_all,
    _json_all,
    _npoint_all,
    _pointcloud_all,
    _pose_all,
    _quadbin_all,
    _raster_all,
    _s2cell_all,
):
    __all__ += [name for name in _family_all if name not in __all__]
del _family_all

# The names of PyMEOS 1.3.0 kept one release as deprecated members (pymeos/_released.py)
from . import _released  # noqa: E402


def __getattr__(name: str):
    """The classes of PyMEOS 1.3.0 that no generated class answers (TInterpolation,
    TPointInst, TPointSeq, TPointSeqSet), kept one release and warning, as the members of
    pymeos/_released.py warn."""
    if name in _released.RELEASED_CLASSES:
        from ._deprecated import warn_deprecated

        cls, new = _released.RELEASED_CLASSES[name]
        warn_deprecated(name, new)
        return cls
    raise AttributeError(f"module 'pymeos' has no attribute {name!r}")
