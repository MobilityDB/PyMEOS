import pytest

from pymeos import BigIntSet, BigIntSpan, BigIntSpanSet, IntSet, JsonbSet, PoseSet, TsTzSpanSet
from tests.conftest import TestPyMEOS


class TestCollectionFactory(TestPyMEOS):
    """A set, span or span set a MEOS function answers is of the class of its MEOS type,
    as the constructors of #TestFloatSet read their values."""

    @pytest.mark.parametrize(
        "cls, text",
        [
            (BigIntSet, "{1, 2}"),
            (BigIntSpan, "[1, 3)"),
            (BigIntSpanSet, "{[1, 3), [5, 7)}"),
            (JsonbSet, '{"[1]", "{\\"a\\": 1}"}'),
            (PoseSet, '{"Pose(Point(1 1), 0.5)"}'),
            (IntSet, "{1, 2}"),
            (TsTzSpanSet, "{[2019-09-01, 2019-09-02]}"),
        ],
        ids=["BigIntSet", "BigIntSpan", "BigIntSpanSet", "JsonbSet", "PoseSet", "IntSet", "TsTzSpanSet"],
    )
    def test_answer_is_of_its_class(self, cls, text):
        value = cls(text)
        answer = value.copy()
        assert type(answer) is cls
        assert answer == value
