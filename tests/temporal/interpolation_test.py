import pytest
from pymeos_cffi import MeosException

from pymeos import TFloatSeq, TIntSeq, TsTzSpan
from tests.conftest import TestPyMEOS


class TestInterpolationText(TestPyMEOS):
    """An interpolation crosses to MEOS as its text, read by #interptype_from_string and written
    by #interptype_name, as in every binding and in the SQL functions."""

    @pytest.mark.parametrize(
        "temporal, text",
        [
            (TFloatSeq("[1@2019-09-01, 2@2019-09-02]"), "Linear"),
            (TFloatSeq("Interp=Step;[1@2019-09-01, 2@2019-09-02]"), "Step"),
            (TFloatSeq("{1@2019-09-01, 2@2019-09-02}"), "Discrete"),
            (TIntSeq("[1@2019-09-01, 2@2019-09-02]"), "Step"),
        ],
        ids=["linear", "step", "discrete", "int step"],
    )
    def test_interpolation_is_the_text_meos_writes(self, temporal, text):
        assert temporal.interpolation() == text

    @pytest.mark.parametrize("text", ["Linear", "linear", "LINEAR"], ids=["Linear", "linear", "LINEAR"])
    def test_an_interpolation_is_read_without_regard_to_case(self, text):
        seq = TFloatSeq("Interp=Step;[1@2019-09-01, 2@2019-09-02]")
        assert seq.set_interpolation(text).interpolation() == "Linear"

    @pytest.mark.parametrize("text", ["Step", "Linear"], ids=["step", "linear"])
    def test_a_constructor_takes_the_text(self, text):
        seq = TFloatSeq.from_base_time(1.5, TsTzSpan("[2019-09-01, 2019-09-02]"), text)
        assert seq.interpolation() == text

    def test_an_unknown_text_is_refused(self):
        with pytest.raises(MeosException):
            TFloatSeq("[1@2019-09-01, 2@2019-09-02]").set_interpolation("Spline")
