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

import pymeos
from pymeos.db.db_objects import db_classes, db_objects
from tests.conftest import TestPyMEOS

# The SQL type PyMEOS 1.3.0 named for each class that stated one, the name the database drivers
# of pymeos.db register the class under; PostgreSQL folds the case of a type name, so 1.3.0's
# dateSpanSet is datespanset
RELEASED = {
    "DateSet": "dateset",
    "DateSpan": "datespan",
    "DateSpanSet": "datespanset",
    "FloatSet": "floatset",
    "FloatSpan": "floatspan",
    "FloatSpanSet": "floatspanset",
    "GeographySet": "geogset",
    "GeometrySet": "geomset",
    "IntSet": "intset",
    "IntSpan": "intspan",
    "IntSpanSet": "intspanset",
    "STBox": "stbox",
    "TBool": "tbool",
    "TBox": "tbox",
    "TFloat": "tfloat",
    "TGeogPoint": "tgeogpoint",
    "TGeomPoint": "tgeompoint",
    "TInt": "tint",
    "TText": "ttext",
    "TextSet": "textset",
    "TsTzSet": "tstzset",
    "TsTzSpan": "tstzspan",
    "TsTzSpanSet": "tstzspanset",
}


class TestDbNames(TestPyMEOS):
    @pytest.mark.parametrize("name", sorted(RELEASED))
    def test_released_sql_name(self, name):
        # The class names the SQL type 1.3.0 named for it, as #test_released_name reads a
        # released member
        assert getattr(pymeos, name)._mobilitydb_name == RELEASED[name]

    @pytest.mark.parametrize("name", sorted(RELEASED))
    def test_released_class_registered(self, name):
        # Every class 1.3.0 registered is a class the drivers register, under the SQL type
        # 1.3.0 registered it under, as #test_released_sql_name reads the name, the class read
        # by identity since 1.3.0's GeometrySet is GeomSet now
        assert db_classes[RELEASED[name]] is getattr(pymeos, name)

    @pytest.mark.parametrize("cls", db_objects, ids=[cls.__name__ for cls in db_objects])
    def test_registered_sql_name(self, cls):
        # Every class the drivers register names its SQL type itself and reads a value from its
        # text, as classgen.py writes them, and is the one class registered under that type, as
        # #test_released_sql_name reads it
        assert "_mobilitydb_name" in vars(cls)
        assert callable(cls.read_from_cursor)
        assert db_classes[cls._mobilitydb_name] is cls
