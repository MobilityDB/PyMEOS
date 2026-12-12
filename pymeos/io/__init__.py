"""
Data-lake interchange for PyMEOS temporal types.

Mirrors the MobilityDuck data-lake consumer recipe so files written by either
tool interoperate: an opaque MEOS-WKB payload column, O(1) native-scalar
bounding-box *sidecar* columns that let Parquet/Arrow engines prune row groups
without decoding the temporal payload, and a ``temporal`` footer declaring the
column encodings.

The Parquet surface lives in :mod:`pymeos.io.parquet`, the DataFrame of a temporal
value in :mod:`pymeos.io.dataframe`. Importing this package
does not require ``pyarrow``; only calling the read/write helpers does
(``pip install pymeos[parquet]``).
"""

from .dataframe import to_dataframe
from .parquet import (
    FOOTER_VERSION,
    WKB_ENCODING,
    WKB_ENCODING_VERSION,
    from_arrow,
    read_temporal,
    temporal_footer,
    to_arrow,
    write_temporal,
)

__all__ = [
    "to_dataframe",
    "temporal_footer",
    "to_arrow",
    "from_arrow",
    "write_temporal",
    "read_temporal",
    "FOOTER_VERSION",
    "WKB_ENCODING",
    "WKB_ENCODING_VERSION",
]
