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
