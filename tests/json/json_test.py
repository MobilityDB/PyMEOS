from pymeos import Jsonb, JsonPath
from tests.conftest import TestPyMEOS


class TestJsonb(TestPyMEOS):
    """The classes tools/oo_codegen/classgen.py generates for the JSON family,
    tested as #TestRaster tests the RASTER classes: each method the object model
    assigns, with the answer PostgreSQL's jsonb gives for the same value."""

    @staticmethod
    def doc():
        return Jsonb.in_('{"a": 1, "b": [1, 2]}')

    def test_text_round_trip(self):
        assert self.doc().out() == '{"a": 1, "b": [1, 2]}'

    def test_fields_and_elements(self):
        doc = self.doc()
        assert doc.object_field_text("a") == "1"
        assert doc.object_field("b").array_length() == 2
        assert doc.object_field("b").array_element(1).out() == "2"

    def test_containment_and_keys(self):
        doc = self.doc()
        assert doc.contains(Jsonb.in_('{"a": 1}'))
        assert not doc.contains(Jsonb.in_('{"a": 2}'))
        assert doc.exists("b")
        assert not doc.exists("c")

    def test_concat_and_delete(self):
        doc = self.doc()
        assert doc.concat(Jsonb.in_('{"c": 3}')).out() == '{"a": 1, "b": [1, 2], "c": 3}'
        assert doc.delete("a").out() == '{"b": [1, 2]}'

    def test_equality_ignores_key_order(self):
        assert self.doc().eq(Jsonb.in_('{"b": [1, 2], "a": 1}'))
        assert self.doc().lt(Jsonb.in_('{"a": 1, "b": [1, 3]}'))

    def test_path_query(self):
        first = self.doc().path_query_first(JsonPath.in_("$.b[1]"), Jsonb.in_("{}"), False, False)
        assert first.out() == "2"
        assert self.doc().path_exists(JsonPath.in_("$.a"), Jsonb.in_("{}"), False, False)

    def test_arrays_of_answers(self):
        doc = self.doc()
        assert doc.object_keys() == ["a", "b"]
        assert [e.out() for e in doc.object_field("b").array_elements()] == ["1", "2"]
        assert Jsonb.in_('["x", 1]').array_elements_text() == ["x", "1"]
        found = doc.path_query_all(JsonPath.in_("$.b[*]"), Jsonb.in_("{}"), False, False)
        assert [e.out() for e in found] == ["1", "2"]
