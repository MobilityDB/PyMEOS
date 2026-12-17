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

from pymeos import Pose, STBox, TFloat, TGeomPoint, TsTzSpan
from pymeos.db.db_objects import db_classes, mobilitydb_types_query
from pymeos.db.psycopg import MobilityDB, _pymeos_loader_factory, _PymeosDumper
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


class _Cursor:
    """A cursor answering the query of #mobilitydb_types_query with the rows of a database."""

    def __init__(self, rows):
        self.rows = rows
        self.executed = []

    def execute(self, query, params):
        self.executed.append((query, params))

    def fetchall(self):
        return self.rows


class _Adapters:
    def __init__(self):
        self.loaders = {}
        self.dumpers = {}

    def register_loader(self, oid, loader):
        self.loaders[oid] = loader

    def register_dumper(self, cls, dumper):
        self.dumpers[cls] = dumper


class _Connection:
    def __init__(self, rows):
        self.cur = _Cursor(rows)
        self.adapters = _Adapters()

    def cursor(self):
        return self.cur


class TestPsycopgRegister(TestPyMEOS):
    def test_register_types_of_mobilitydb(self):
        # register asks the database which of the types of db_classes an extension of
        # MobilityDB created, and registers the class of each type it answers and no other, as
        # #test_load reads the loader of one class
        connection = _Connection([("tgeompoint", 17001, "public"), ("pose", 17002, "public")])
        MobilityDB.register(connection)
        ((query, (names,)),) = connection.cur.executed
        assert query == mobilitydb_types_query("%s")
        assert sorted(names) == sorted(db_classes)
        assert set(connection.adapters.loaders) == {17001, 17002}
        assert set(connection.adapters.dumpers) == {TGeomPoint, Pose}
        loader = connection.adapters.loaders[17002](0)
        assert loader.load(b"Pose(POINT(1 1),0.5)") == Pose("Pose(POINT(1 1),0.5)")
