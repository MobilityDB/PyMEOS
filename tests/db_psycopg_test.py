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

import pytest

from pymeos import STBox, TFloat, TGeomPoint, TsTzSpan
from pymeos.db.psycopg import _pymeos_loader_factory, _PymeosDumper
from tests.conftest import TestPyMEOS

# A value of each kind the drivers register and its text, as PostgreSQL sends it
VALUES = [
    (TFloat, "[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00]"),
    (TGeomPoint, "[POINT(1 1)@2019-09-01 00:00:00+00, POINT(2 2)@2019-09-02 00:00:00+00]"),
    (TsTzSpan, "[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00]"),
    (STBox, "STBOX X((1,1),(2,2))"),
]


class TestPsycopgLoader(TestPyMEOS):
    @pytest.mark.parametrize("cls, text", VALUES, ids=[cls.__name__ for cls, _ in VALUES])
    @pytest.mark.parametrize("buffer", [bytes, memoryview], ids=["bytes", "memoryview"])
    def test_load(self, cls, text, buffer):
        # The loader reads the value from either buffer the implementations of psycopg pass,
        # the value #_PymeosDumper writes back as the same text
        loader = _pymeos_loader_factory(cls)(0)
        value = loader.load(buffer(text.encode()))
        assert value == cls.read_from_cursor(text)
        assert _PymeosDumper(cls).dump(value) == str(value).encode()
