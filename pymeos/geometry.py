"""The shapely geometry of a MEOS geometry, the conversion PyMEOS owns.

A MEOS function answering a geometry answers a ``GSERIALIZED *``, which pymeos_cffi
hands over as it is; PyMEOS reads it as shapely through MEOS's own text output and
SRID, as #geo_to_gserialized of pymeos_cffi writes a shapely geometry for MEOS.
"""

from __future__ import annotations

from typing import Annotated

import shapely.geometry as spg
from pymeos_cffi import geo_as_text, geo_srid
from pymeos_cffi.functions import _ffi
from shapely import set_srid, wkt
from shapely.geometry.base import BaseGeometry

__all__ = ["gserialized_to_shapely_geometry", "gserialized_to_shapely_point"]


def gserialized_to_shapely_geometry(
    geom: Annotated[_ffi.CData, "const GSERIALIZED *"], precision: int = 15
) -> BaseGeometry:
    """The shapely geometry of a MEOS geometry, its coordinates written with
    ``precision`` decimal digits and its SRID kept when it states one"""
    geometry = wkt.loads(geo_as_text(geom, precision))
    srid = geo_srid(geom)
    if srid > 0:
        geometry = set_srid(geometry, srid)
    return geometry


def gserialized_to_shapely_point(geom: Annotated[_ffi.CData, "const GSERIALIZED *"], precision: int = 15) -> spg.Point:
    """The shapely point of a MEOS point, as #gserialized_to_shapely_geometry reads
    any geometry"""
    return gserialized_to_shapely_geometry(geom, precision)
