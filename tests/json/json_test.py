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

from pymeos import Jsonb, JsonPath
from tests.conftest import TestPyMEOS


class TestJsonb(TestPyMEOS):
    """The classes tools/oo_codegen/classgen.py generates for the JSON family,
    tested as #TestRaster tests the RASTER classes: each method the object model
    assigns, with the answer PostgreSQL's jsonb gives for the same value."""

    @staticmethod
    def doc():
        return Jsonb.from_text('{"a": 1, "b": [1, 2]}')

    def test_text_round_trip(self):
        assert self.doc().as_text() == '{"a": 1, "b": [1, 2]}'

    def test_fields_and_elements(self):
        doc = self.doc()
        assert doc.object_field_text("a") == "1"
        assert doc.object_field("b").array_length() == 2
        assert doc.object_field("b").array_element(1).as_text() == "2"

    def test_containment_and_keys(self):
        doc = self.doc()
        assert doc.contains(Jsonb.from_text('{"a": 1}'))
        assert not doc.contains(Jsonb.from_text('{"a": 2}'))
        assert doc.exists("b")
        assert not doc.exists("c")

    def test_concat_and_delete(self):
        doc = self.doc()
        assert doc.concat(Jsonb.from_text('{"c": 3}')).as_text() == '{"a": 1, "b": [1, 2], "c": 3}'
        assert doc.delete("a").as_text() == '{"b": [1, 2]}'

    def test_equality_ignores_key_order(self):
        assert self.doc().eq(Jsonb.from_text('{"b": [1, 2], "a": 1}'))
        assert self.doc().lt(Jsonb.from_text('{"a": 1, "b": [1, 3]}'))

    def test_path_query(self):
        first = self.doc().path_query_first(JsonPath("$.b[1]"), Jsonb.from_text("{}"), False, False)
        assert first.as_text() == "2"
        assert self.doc().path_exists(JsonPath("$.a"), Jsonb.from_text("{}"), False, False)

    def test_arrays_of_answers(self):
        doc = self.doc()
        assert doc.object_keys() == ["a", "b"]
        assert [e.as_text() for e in doc.object_field("b").array_elements()] == ["1", "2"]
        assert Jsonb.from_text('["x", 1]').array_elements_text() == ["x", "1"]
        found = doc.path_query_all(JsonPath("$.b[*]"), Jsonb.from_text("{}"), False, False)
        assert [e.as_text() for e in found] == ["1", "2"]
