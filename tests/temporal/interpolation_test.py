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
        assert temporal.interp() == text

    @pytest.mark.parametrize("text", ["Linear", "linear", "LINEAR"], ids=["Linear", "linear", "LINEAR"])
    def test_an_interpolation_is_read_without_regard_to_case(self, text):
        seq = TFloatSeq("Interp=Step;[1@2019-09-01, 2@2019-09-02]")
        assert seq.set_interp(text).interp() == "Linear"

    @pytest.mark.parametrize("text", ["Step", "Linear"], ids=["step", "linear"])
    def test_a_constructor_takes_the_text(self, text):
        seq = TFloatSeq.from_base_tstzspan(1.5, TsTzSpan("[2019-09-01, 2019-09-02]"), text)
        assert seq.interp() == text

    def test_an_unknown_text_is_refused(self):
        with pytest.raises(MeosException):
            TFloatSeq("[1@2019-09-01, 2@2019-09-02]").set_interp("Spline")
