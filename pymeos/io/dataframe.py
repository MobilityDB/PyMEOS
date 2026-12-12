"""
A temporal value as a pandas DataFrame, or a temporal point as a GeoPandas
GeoDataFrame, read through the generated members of its class, as
#to_arrow of :mod:`pymeos.io.parquet` reads a column of them for Arrow.

Importing this module does not require pandas or geopandas; only calling
:func:`to_dataframe` does.
"""

from __future__ import annotations

from ..temporal import TPoint, TSequenceSet


def to_dataframe(temporal):
    """
    Returns ``temporal`` as a DataFrame indexed by time, with the column ``value``
    (``geometry`` for a temporal point, as a GeoDataFrame in the point's SRID). A
    sequence set is indexed by the sequence, counted from 1 as MEOS counts it, and
    the time. The thin-layer twin of #to_arrow: it calls only generated members.

    Args:
        temporal: A :class:`~pymeos.Temporal`.

    Returns:
        A :class:`pandas.DataFrame`, or a :class:`geopandas.GeoDataFrame` for a
        :class:`~pymeos.TPoint`.
    """
    point = isinstance(temporal, TPoint)
    column = "geometry" if point else "value"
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
    if point:
        import geopandas

        return geopandas.GeoDataFrame(data, crs=temporal.srid()).set_index(keys=index)
    import pandas

    return pandas.DataFrame(data).set_index(keys=index)
