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

"""
A temporal value as a pandas DataFrame, or a temporal geometry or geography as a
GeoPandas GeoDataFrame, read through the generated members of its class, as
#to_arrow of :mod:`pymeos.io.parquet` reads a column of them for Arrow.

Each temporal class answers ``to_dataframe()``, which tools/oo_codegen/classgen.py
generates from the catalog's ``temporalTypes`` and which calls :func:`frame`.

Importing this module does not require pandas or geopandas; only calling
:func:`frame` or :func:`to_dataframe` does.
"""

from __future__ import annotations

from ..temporal import TSequenceSet


def frame(temporal, column: str, geographic: bool):
    """
    Returns the instants of ``temporal`` as a DataFrame indexed by time, its values
    in ``column``, as a GeoDataFrame in the SRID of ``temporal`` when ``geographic``.
    A sequence set is indexed by the sequence, counted from 1 as MEOS counts it, and
    the time. The thin-layer twin of #to_arrow: it calls only generated members.

    Args:
        temporal: A :class:`~pymeos.Temporal`.
        column: The name of the column of the values.
        geographic: Whether the values are geometries or geographies.

    Returns:
        A :class:`pandas.DataFrame`, or a :class:`geopandas.GeoDataFrame`.
    """
    if isinstance(temporal, TSequenceSet):
        sequences = temporal.sequences()
        data = {
            "sequence": [n for n, seq in enumerate(sequences, start=1) for _ in range(seq.num_instants())],
            "time": [t for seq in sequences for t in seq.timestamps()],
            column: [i.value() for seq in sequences for i in seq.instants()],
        }
        index = ["sequence", "time"]
    else:
        data = {"time": temporal.timestamps(), column: [i.value() for i in temporal.instants()]}
        index = ["time"]
    if geographic:
        import geopandas

        return geopandas.GeoDataFrame(data, crs=temporal.srid()).set_index(keys=index)
    import pandas

    return pandas.DataFrame(data).set_index(keys=index)


def to_dataframe(temporal):
    """
    Returns ``temporal.to_dataframe()``: the DataFrame of ``temporal`` with the
    column ``value``, or the GeoDataFrame of a temporal geometry or geography with
    the column ``geometry``.

    Args:
        temporal: A :class:`~pymeos.Temporal`.

    Returns:
        A :class:`pandas.DataFrame`, or a :class:`geopandas.GeoDataFrame`.
    """
    return temporal.to_dataframe()
