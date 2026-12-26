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

from copy import copy
from datetime import datetime, timedelta, timezone

import pytest

from pymeos import (
    FloatSpan,
    IntSpan,
    MeosException,
    TBox,
    TFloatInst,
    TFloatSeq,
    TFloatSeqSet,
    TIntInst,
    TIntSeq,
    TIntSeqSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)
from tests.conftest import TestPyMEOS


class TestTBox(TestPyMEOS):
    @staticmethod
    def assert_tbox_equality(
        tbox: TBox,
        xmin: float = None,
        xmax: float = None,
        tmin: datetime = None,
        tmax: datetime = None,
        xmin_inc: bool = None,
        xmax_inc: bool = None,
        tmin_inc: bool = None,
        tmax_inc: bool = None,
    ):
        if xmin is not None:
            assert tbox.x_min() == xmin
        if xmax is not None:
            assert tbox.x_max() == xmax
        if tmin is not None:
            assert tbox.t_min() == tmin
        if tmax is not None:
            assert tbox.t_max() == tmax
        if xmin_inc is not None:
            assert tbox.x_min_inc() == xmin_inc
        if xmax_inc is not None:
            assert tbox.x_max_inc() == xmax_inc
        if tmin_inc is not None:
            assert tbox.t_min_inc() == tmin_inc
        if tmax_inc is not None:
            assert tbox.t_max_inc() == tmax_inc


class TestTBoxConstructors(TestTBox):
    tbt = TBox("TBOX T([2019-09-01,2019-09-02])")

    tbfx = TBox("TBOXFLOAT X([1,2])")
    tbfxt = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")

    tbix = TBox("TBOXINT X([1,2])")
    tbixt = TBox("TBOXINT XT([1,2],[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "source, expected",
        [
            ("TBOX T([2019-09-01,2019-09-02])", tbt),
            ("TBOXFLOAT X([1,2])", tbfx),
            ("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])", tbfxt),
            ("TBOXINT X([1,2])", tbix),
            ("TBOXINT XT([1,2],[2019-09-01,2019-09-02])", tbixt),
        ],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_string_constructor(self, source, expected):
        tb = TBox(source)
        assert isinstance(tb, TBox)
        assert tb == expected

    @pytest.mark.parametrize(
        "args, expected",
        [
            ((None, TsTzSpan("[2019-09-01, 2019-09-02]")), tbt),
            ((FloatSpan("[1, 2]"), None), tbfx),
            ((FloatSpan("[1, 2]"), TsTzSpan("[2019-09-01, 2019-09-02]")), tbfxt),
            ((IntSpan("[1, 2]"), None), tbix),
            ((IntSpan("[1, 2]"), TsTzSpan("[2019-09-01, 2019-09-02]")), tbixt),
        ],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_values_constructor(self, args, expected):
        tb = TBox.make(*args)
        assert isinstance(tb, TBox)
        assert tb == expected

    # def test_hexwkb_constructor(self):
    #     source = (
    #         "010321000300A01E4E713402000000F66B85340200070003000000000000F03F"
    #         "0000000000000040"
    #     )
    #     tbox = TBox.from_hexwkb(source)
    #     assert isinstance(tbox, TBox)
    #     assert tbox == self.tbfxt

    @pytest.mark.parametrize(
        "value, expected",
        [
            (TBox.from_int(1), "TBOXINT X([1, 2))"),
            (TBox.from_float(1.5), "TBOXFLOAT X([1.5, 1.5])"),
            (IntSpan("[1, 2]").to_tbox(), "TBOXINT X([1, 3))"),
            (FloatSpan("[1.5, 2.5]").to_tbox(), "TBOXFLOAT X([1.5, 2.5])"),
        ],
        ids=["int", "float", "IntSpan", "FloatSpan"],
    )
    def test_from_value_constructor(self, value, expected):
        tb = value
        assert isinstance(tb, TBox)
        assert str(tb) == expected

    @pytest.mark.parametrize(
        "time, expected",
        [
            (
                TBox.from_timestamptz(datetime(2019, 9, 1)),
                "TBOX T([2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                TsTzSet("{2019-09-01, 2019-09-02}").to_tbox(),
                "TBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TsTzSpan("[2019-09-01, 2019-09-02]").to_tbox(),
                "TBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TsTzSpanSet("{[2019-09-01, 2019-09-02],[2019-09-03, 2019-09-05]}").to_tbox(),
                "TBOX T([2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])",
            ),
        ],
        ids=["Timestamp", "TsTzSet", "TsTzSpan", "TsTzSpanSet"],
    )
    def test_from_time_constructor(self, time, expected):
        tb = time
        assert isinstance(tb, TBox)
        assert str(tb) == expected

    @pytest.mark.parametrize(
        "value, time, expected",
        [
            (
                1,
                datetime(2019, 9, 1),
                "TBOXINT XT([1, 2),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                1.5,
                datetime(2019, 9, 1),
                "TBOXFLOAT XT([1.5, 1.5],[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                IntSpan(lower=1, upper=2, lower_inc=True, upper_inc=True),
                datetime(2019, 9, 1),
                "TBOXINT XT([1, 3),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                FloatSpan(lower=1.5, upper=2.5, lower_inc=True, upper_inc=True),
                datetime(2019, 9, 1),
                "TBOXFLOAT XT([1.5, 2.5],[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                1,
                TsTzSpan("[2019-09-01, 2019-09-02]"),
                "TBOXINT XT([1, 2),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                1.5,
                TsTzSpan("[2019-09-01, 2019-09-02]"),
                "TBOXFLOAT XT([1.5, 1.5],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                IntSpan(lower=1, upper=2, lower_inc=True, upper_inc=True),
                TsTzSpan("[2019-09-01, 2019-09-02]"),
                "TBOXINT XT([1, 3),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                FloatSpan(lower=1.5, upper=2.5, lower_inc=True, upper_inc=True),
                TsTzSpan("[2019-09-01, 2019-09-02]"),
                "TBOXFLOAT XT([1.5, 2.5],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
        ],
        ids=[
            "int-Timestamp",
            "float-Timestamp",
            "IntSpan-Timestamp",
            "FloatSpan-Timestamp",
            "int-TsTzSpan",
            "float-TsTzSpan",
            "IntSpan-TsTzSpan",
            "FloatSpan-TsTzSpan",
        ],
    )
    def test_from_value_time_constructor(self, value, time, expected):
        kind = "int" if isinstance(value, int) else "float" if isinstance(value, float) else "numspan"
        at = "timestamptz" if isinstance(time, datetime) else "tstzspan"
        tb = getattr(TBox, f"from_{kind}_{at}")(value, time)
        assert isinstance(tb, TBox)
        assert str(tb) == expected

    @pytest.mark.parametrize(
        "tnumber, expected",
        [
            (
                TIntInst("1@2019-09-01"),
                "TBOXINT XT([1, 2),[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                TIntSeq("{1@2019-09-01,2@2019-09-02}"),
                "TBOXINT XT([1, 3),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TIntSeq("(1@2019-09-01,2@2019-09-02]"),
                "TBOXINT XT([1, 3),(2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TIntSeqSet("{(1@2019-09-01,2@2019-09-02],(1@2019-09-03,2@2019-09-05]}"),
                "TBOXINT XT([1, 3),(2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])",
            ),
            (
                TFloatInst("1.5@2019-09-01"),
                "TBOXFLOAT XT([1.5, 1.5],[2019-09-01 00:00:00+00, 2019-09-01 00:00:00+00])",
            ),
            (
                TFloatSeq("{1.5@2019-09-01,2.5@2019-09-02}"),
                "TBOXFLOAT XT([1.5, 2.5],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (
                TFloatSeq("[1.5@2019-09-01,2.5@2019-09-02)"),
                "TBOXFLOAT XT([1.5, 2.5),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00))",
            ),
            (
                TFloatSeqSet("{[1.5@2019-09-01,2.5@2019-09-02),[1.5@2019-09-03,1.5@2019-09-05)}"),
                "TBOXFLOAT XT([1.5, 2.5),[2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00))",
            ),
        ],
        ids=[
            "TInt Instant",
            "TInt Discrete Sequence",
            "TInt Sequence",
            "TInt Sequence Set",
            "TFloat Instant",
            "TFloat Discrete Sequence",
            "TFloat Sequence",
            "TFloat Sequence Set",
        ],
    )
    def test_from_tnumber_constructor(self, tnumber, expected):
        tb = tnumber.to_tbox()
        assert isinstance(tb, TBox)
        assert str(tb) == expected

    @pytest.mark.parametrize("tbox", [tbfx, tbt, tbfxt], ids=["TBoxFloat X", "TBox T", "TBoxFloat XT"])
    def test_from_as_constructor(self, tbox):
        assert tbox == TBox(str(tbox))
        assert tbox == tbox.from_binary(tbox.as_binary())
        assert tbox == tbox.from_hexwkb(tbox.as_hexwkb())

    @pytest.mark.parametrize("tbox", [tbfx, tbt, tbfxt], ids=["TBoxFloat X", "TBox T", "TBoxFloat XT"])
    def test_copy_constructor(self, tbox):
        other = copy(tbox)
        assert tbox == other
        assert tbox is not other

    @pytest.mark.parametrize(
        "constructor, args",
        [
            (TBox.from_numspan_timestamptz, (1, datetime(2019, 9, 1))),
            (TBox.from_int_tstzspan, (1, 1)),
            (TBox.make, (1, None)),
        ],
        ids=["from_numspan_timestamptz", "from_int_tstzspan", "make"],
    )
    def test_wrong_type_in_constructors(self, constructor, args):
        with pytest.raises(TypeError):
            constructor(*args)


class TestTBoxOutputs(TestTBox):
    tbt = TBox("TBOX T([2019-09-01,2019-09-02])")

    tbfx = TBox("TBOXFLOAT X([1,2])")
    tbfxt = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")

    tbix = TBox("TBOXINT X([1,2])")
    tbixt = TBox("TBOXINT XT([1,2],[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbt, "TBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])"),
            (tbfx, "TBOXFLOAT X([1, 2])"),
            (
                tbfxt,
                "TBOXFLOAT XT([1, 2],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
            (tbix, "TBOXINT X([1, 3))"),
            (
                tbixt,
                "TBOXINT XT([1, 3),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00])",
            ),
        ],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_str(self, tbox, expected):
        assert str(tbox) == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbt, "TBox(TBOX T([2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00]))"),
            (tbfx, "TBox(TBOXFLOAT X([1, 2]))"),
            (
                tbfxt,
                "TBox(TBOXFLOAT XT([1, 2],[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00]))",
            ),
            (tbix, "TBox(TBOXINT X([1, 3)))"),
            (
                tbixt,
                "TBox(TBOXINT XT([1, 3),[2019-09-01 00:00:00+00, 2019-09-02 00:00:00+00]))",
            ),
        ],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_repr(self, tbox, expected):
        assert repr(tbox) == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbt, "010221000300A01E4E713402000000F66B85340200"),
            (tbfx, "0101070003000000000000F03F0000000000000040"),
            (
                tbfxt,
                "010321000300A01E4E713402000000F66B85340200070003000000000000F03F0000000000000040",
            ),
            (tbix, "01010D00010100000003000000"),
            (tbixt, "010321000300A01E4E713402000000F66B853402000D00010100000003000000"),
        ],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_as_hexwkb(self, tbox, expected):
        assert tbox == TBox.from_hexwkb(tbox.as_hexwkb())

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbfx, FloatSpan(lower=1.0, upper=2.0, lower_inc=True, upper_inc=True)),
            (tbfxt, FloatSpan(lower=1.0, upper=2.0, lower_inc=True, upper_inc=True)),
            (tbix, FloatSpan(lower=1.0, upper=2.0, lower_inc=True, upper_inc=True)),
            (tbixt, FloatSpan(lower=1.0, upper=2.0, lower_inc=True, upper_inc=True)),
        ],
        ids=["TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_to_floatspan(self, tbox, expected):
        tb = tbox.to_floatspan()
        assert isinstance(tb, FloatSpan)
        assert tb == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbt, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tbfxt, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tbixt, TsTzSpan("[2019-09-01, 2019-09-02]")),
        ],
        ids=["TBox T", "TBoxFloat XT", "TBoxInt XT"],
    )
    def test_to_tstzspan(self, tbox, expected):
        tb = tbox.to_tstzspan()
        assert isinstance(tb, TsTzSpan)
        assert tb == expected


class TestTBoxAccessors(TestTBox):
    tbt = TBox("TBOX T([2019-09-01,2019-09-02])")

    tbfx = TBox("TBOXFLOAT X([1,2])")
    tbfxt = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")

    tbix = TBox("TBOXINT X([1,2])")
    tbixt = TBox("TBOXINT XT([1,2],[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "tbox, expected",
        [(tbt, False), (tbfx, True), (tbfxt, True), (tbix, True), (tbixt, True)],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_has_x(self, tbox, expected):
        assert tbox.has_x() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [(tbt, True), (tbfx, False), (tbfxt, True), (tbix, False), (tbixt, True)],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_has_t(self, tbox, expected):
        assert tbox.has_t() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [(tbt, None), (tbfx, 1), (tbfxt, 1), (tbix, 1), (tbixt, 1)],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_xmin(self, tbox, expected):
        assert tbox.x_min() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [(tbt, None), (tbfx, True), (tbfxt, True), (tbix, True), (tbixt, True)],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_xmin_inc(self, tbox, expected):
        assert tbox.x_min_inc() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [(tbfx, 2), (tbt, None), (tbfxt, 2)],
        ids=["TBoxFloat X", "TBox T", "TBoxFloat XT"],
    )
    def test_xmax(self, tbox, expected):
        assert tbox.x_max() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [(tbt, None), (tbfx, True), (tbfxt, True), (tbix, False), (tbixt, False)],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_xmax_inc(self, tbox, expected):
        assert tbox.x_max_inc() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbt, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tbfx, None),
            (tbfxt, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tbix, None),
            (tbixt, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
        ],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_tmin(self, tbox, expected):
        assert tbox.t_min() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [(tbt, True), (tbfx, None), (tbfxt, True), (tbix, None), (tbixt, True)],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_tmin_inc(self, tbox, expected):
        assert tbox.t_min_inc() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbt, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tbfx, None),
            (tbfxt, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tbix, None),
            (tbixt, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
        ],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_tmax(self, tbox, expected):
        assert tbox.t_max() == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [(tbt, True), (tbfx, None), (tbfxt, True), (tbix, None), (tbixt, True)],
        ids=["TBox T", "TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_tmax_inc(self, tbox, expected):
        assert tbox.t_max_inc() == expected


class TestTBoxTransformations(TestTBox):
    tbt = TBox("TBOX T([2019-09-01,2019-09-02])")

    tbfx = TBox("TBOXFLOAT X([1,2])")
    tbfxt = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")

    tbix = TBox("TBOXINT X([1,2])")
    tbixt = TBox("TBOXINT XT([1,2],[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([0, 3])")),
            (tbfxt, TBox("TBOXFLOAT XT([0,3],[2019-09-01, 2019-09-02])")),
            (tbix, TBox("TBOXINT X([0, 4))")),
            (tbixt, TBox("TBOXINT XT([0,4),[2019-09-01, 2019-09-02])")),
        ],
        ids=["TBoxFloat X", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_expand_value(self, tbox, expected):
        tb = tbox.expand_int(1) if isinstance(tbox.to_span(), IntSpan) else tbox.expand_float(1)
        assert isinstance(tb, TBox)
        assert tb == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (tbt, TBox("TBOX T([2019-08-31, 2019-09-03])")),
            (tbfxt, TBox("TBOXFLOAT XT([1,2],[2019-08-31, 2019-09-03])")),
            (tbixt, TBox("TBOXINT XT([1,3),[2019-08-31, 2019-09-03])")),
        ],
        ids=["TBox T", "TBoxFloat XT", "TBoxInt XT"],
    )
    def test_expand_time(self, tbox, expected):
        tb = tbox.expand_time(timedelta(days=1))
        assert isinstance(tb, TBox)
        assert tb == expected

    @pytest.mark.parametrize(
        "tbox, delta, expected",
        [
            (tbfx, 2.0, TBox("TBOXFLOAT X([3,4])")),
            (tbfx, -2.0, TBox("TBOXFLOAT X([-1,0])")),
            (tbfxt, 2.0, TBox("TBOXFLOAT XT([3,4],[2019-09-01, 2019-09-02])")),
            (tbfxt, -2.0, TBox("TBOXFLOAT XT([-1,0],[2019-09-01, 2019-09-02])")),
            (tbix, 2, TBox("TBOXINT X([3,5))")),
            (tbix, -2, TBox("TBOXINT X([-1,1))")),
            (tbixt, 2, TBox("TBOXINT XT([3,5),[2019-09-01, 2019-09-02])")),
            (tbixt, -2, TBox("TBOXINT XT([-1,1),[2019-09-01, 2019-09-02])")),
        ],
        ids=[
            "TBox T positive",
            "TBox T negative",
            "TBoxFloat XT positive",
            "TBoxFloat XT negative",
            "TBoxInt X positive",
            "TBoxInt X negative",
            "TBoxInt XT positive",
            "TBoxInt XT negative",
        ],
    )
    def test_shift_value(self, tbox, delta, expected):
        typed = tbox.shift_value_int if isinstance(delta, int) else tbox.shift_value_float
        assert typed(delta) == expected

    @pytest.mark.parametrize(
        "tbox, delta, expected",
        [
            (tbt, timedelta(days=4), TBox("TBOX T([2019-09-05,2019-09-06])")),
            (tbt, timedelta(days=-4), TBox("TBOX T([2019-08-28,2019-08-29])")),
            (
                tbt,
                timedelta(hours=2),
                TBox("TBOX T([2019-09-01 02:00:00,2019-09-02 02:00:00])"),
            ),
            (
                tbt,
                timedelta(hours=-2),
                TBox("TBOX T([2019-08-31 22:00:00,2019-09-01 22:00:00])"),
            ),
            (
                tbfxt,
                timedelta(days=4),
                TBox("TBOXFLOAT XT([1, 2],[2019-09-05, 2019-09-06])"),
            ),
            (
                tbfxt,
                timedelta(days=-4),
                TBox("TBOXFLOAT XT([1, 2],[2019-08-28, 2019-08-29])"),
            ),
            (
                tbfxt,
                timedelta(hours=2),
                TBox("TBOXFLOAT XT([1, 2],[2019-09-01 02:00:00+00, 2019-09-02 02:00:00+00])"),
            ),
            (
                tbfxt,
                timedelta(hours=-2),
                TBox("TBOXFLOAT XT([1, 2],[2019-08-31 22:00:00+00, 2019-09-01 22:00:00+00])"),
            ),
            (
                tbixt,
                timedelta(days=4),
                TBox("TBOXINT XT([1, 3),[2019-09-05, 2019-09-06])"),
            ),
            (
                tbixt,
                timedelta(days=-4),
                TBox("TBOXINT XT([1, 3),[2019-08-28, 2019-08-29])"),
            ),
            (
                tbixt,
                timedelta(hours=2),
                TBox("TBOXINT XT([1, 3),[2019-09-01 02:00:00+00, 2019-09-02 02:00:00+00])"),
            ),
            (
                tbixt,
                timedelta(hours=-2),
                TBox("TBOXINT XT([1, 3),[2019-08-31 22:00:00+00, 2019-09-01 22:00:00+00])"),
            ),
        ],
        ids=[
            "TBox T positive days",
            "TBox T negative days",
            "TBox T positive hours",
            "TBox T negative hours",
            "TBoxFloat XT positive days",
            "TBoxFloat XT negative days",
            "TBoxFloat XT positive hours",
            "TBoxFloat XT negative hours",
            "TBoxInt XT positive days",
            "TBoxInt XT negative days",
            "TBoxInt XT positive hours",
            "TBoxInt XT negative hours",
        ],
    )
    def test_shift_time(self, tbox, delta, expected):
        assert tbox.shift_time(delta) == expected

    @pytest.mark.parametrize(
        "tbox, delta, expected",
        [
            (tbfx, 4.0, TBox("TBOXFLOAT X([1,5])")),
            (tbfxt, 4.0, TBox("TBOXFLOAT XT([1,5],[2019-09-01, 2019-09-02])")),
            (tbix, 4, TBox("TBOXINT X([1,6))")),
            (tbixt, 4, TBox("TBOXINT XT([1,6),[2019-09-01, 2019-09-02])")),
        ],
        ids=["TBox T", "TBoxFloat XT", "TBoxInt X", "TBoxInt XT"],
    )
    def test_scale_value(self, tbox, delta, expected):
        typed = tbox.scale_value_int if isinstance(delta, int) else tbox.scale_value_float
        assert typed(delta) == expected

    @pytest.mark.parametrize(
        "tbox, delta, expected",
        [
            (tbt, timedelta(days=4), TBox("TBOX T([2019-09-01,2019-09-05])")),
            (tbt, timedelta(hours=2), TBox("TBOX T([2019-09-01,2019-09-01 02:00:00])")),
            (
                tbfxt,
                timedelta(days=4),
                TBox("TBOXFLOAT XT([1, 2],[2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])"),
            ),
            (
                tbfxt,
                timedelta(hours=2),
                TBox("TBOXFLOAT XT([1, 2],[2019-09-01 00:00:00+00, 2019-09-01 02:00:00+00])"),
            ),
            (
                tbixt,
                timedelta(days=4),
                TBox("TBOXINT XT([1, 3),[2019-09-01 00:00:00+00, 2019-09-05 00:00:00+00])"),
            ),
            (
                tbixt,
                timedelta(hours=2),
                TBox("TBOXINT XT([1, 3),[2019-09-01 00:00:00+00, 2019-09-01 02:00:00+00])"),
            ),
        ],
        ids=[
            "TBox T days",
            "TBox T hours",
            "TBoxFloat XT days",
            "TBoxFloat XT hours",
            "TBoxInt XT days",
            "TBoxInt XT hours",
        ],
    )
    def test_scale_time(self, tbox, delta, expected):
        assert tbox.scale_time(delta) == expected

    @pytest.mark.parametrize(
        "tbox, delta, width, expected",
        [
            (tbfx, 2.0, 4.0, TBox("TBOXFLOAT X([3,7])")),
            (tbfx, -2.0, 4.0, TBox("TBOXFLOAT X([-1,3])")),
            (tbfxt, 2.0, 4.0, TBox("TBOXFLOAT XT([3,7],[2019-09-01, 2019-09-02])")),
            (tbfxt, -2.0, 4.0, TBox("TBOXFLOAT XT([-1,3],[2019-09-01, 2019-09-02])")),
            (tbix, 2, 4, TBox("TBOXINT X([3,8))")),
            (tbix, -2, 4, TBox("TBOXINT X([-1,4))")),
            (tbixt, 2, 4, TBox("TBOXINT XT([3,8),[2019-09-01, 2019-09-02])")),
            (tbixt, -2, 4, TBox("TBOXINT XT([-1,4),[2019-09-01, 2019-09-02])")),
        ],
        ids=[
            "TBoxFloat X positive",
            "TBoxFloat X negative",
            "TBoxFloat XT positive",
            "TBoxFloat XT negative",
            "TBoxInt X positive",
            "TBoxInt X negative",
            "TBoxInt XT positive",
            "TBoxInt XT negative",
        ],
    )
    def test_shift_scale_value(self, tbox, delta, width, expected):
        number = delta if delta is not None else width
        typed = tbox.shift_scale_value_int if isinstance(number, int) else tbox.shift_scale_value_float
        assert typed(delta, width) == expected

    @pytest.mark.parametrize(
        "tbox, delta, duration, expected",
        [
            (
                tbt,
                timedelta(days=2),
                timedelta(days=4),
                TBox("TBOX T([2019-09-03, 2019-09-07])"),
            ),
            (
                tbt,
                timedelta(days=-2),
                timedelta(days=4),
                TBox("TBOX T([2019-08-30, 2019-09-03])"),
            ),
            (
                tbfxt,
                timedelta(days=2),
                timedelta(days=4),
                TBox("TBOXFLOAT XT([1, 2],[2019-09-03, 2019-09-07])"),
            ),
            (
                tbfxt,
                timedelta(days=-2),
                timedelta(days=4),
                TBox("TBOXFLOAT XT([1, 2],[2019-08-30, 2019-09-03])"),
            ),
            (
                tbixt,
                timedelta(days=2),
                timedelta(days=4),
                TBox("TBOXINT XT([1, 3),[2019-09-03, 2019-09-07])"),
            ),
            (
                tbixt,
                timedelta(days=-2),
                timedelta(days=4),
                TBox("TBOXINT XT([1, 3),[2019-08-30, 2019-09-03])"),
            ),
        ],
        ids=[
            "TBox T positive",
            "TBox T negative",
            "TBoxFloat XT positive",
            "TBoxFloat XT negative",
            "TBoxInt XT positive",
            "TBoxInt XT negative",
        ],
    )
    def test_shift_scale_time(self, tbox, delta, duration, expected):
        assert tbox.shift_scale_time(delta, duration) == expected

    @pytest.mark.parametrize(
        "tbox, expected",
        [
            (
                TBox("TBOXFLOAT X([1.123456789,2.123456789])"),
                TBox("TBOXFLOAT X([1.12,2.12])"),
            ),
            (
                TBox("TBOXFLOAT XT([1.123456789,2.123456789],[2019-09-01, 2019-09-02])"),
                TBox("TBOXFLOAT XT([1.12,2.12],[2019-09-01, 2019-09-02])"),
            ),
        ],
        ids=["TBoxFloat X", "TBoxFloat XT"],
    )
    def test_round(self, tbox, expected):
        assert tbox.round(maxdd=2) == expected

    # Rounding is defined on float values alone, as round(tfloat) and round(floatspan) are
    @pytest.mark.parametrize(
        "tbox",
        [TBox("TBOXINT X([1,2])"), TBox("TBOXINT XT([1,2],[2019-09-01, 2019-09-02])")],
        ids=["TBoxInt X", "TBoxInt XT"],
    )
    def test_round_of_an_integer_box_raises(self, tbox):
        with pytest.raises(MeosException):
            tbox.round(maxdd=2)


class TestTBoxTopologicalFunctions(TestTBox):
    tbfx = TBox("TBOXFLOAT X([1,2])")
    tbt = TBox("TBOX T([2019-09-01,2019-09-02])")
    tbfxt = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([1,3])"), False),
            (tbfx, TBox("TBOXFLOAT X((2,3])"), True),
            (tbt, TBox("TBOX T([2019-09-01,2019-09-03])"), False),
            (tbt, TBox("TBOX T((2019-09-02,2019-09-03])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([1,3],[2019-09-01,2019-09-03])"), False),
            (tbfxt, TBox("TBOXFLOAT XT((2,3],[2019-09-02,2019-09-03])"), True),
        ],
        ids=[
            "TBoxFloat X False",
            "TBoxFloat X True",
            "TBox T False",
            "TBox T True",
            "TBoxFloat XT False",
            "TBoxFloat XT True",
        ],
    )
    def test_is_adjacent(self, tbox, argument, expected):
        assert tbox.adjacent(argument) == expected

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([2,3])"), False),
            (tbfx, TBox("TBOXFLOAT X([1,3])"), True),
            (tbt, TBox("TBOX T([2019-09-02,2019-09-03])"), False),
            (tbt, TBox("TBOX T([2019-09-01,2019-09-03])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([2,3],[2019-09-02,2019-09-03])"), False),
            (tbfxt, TBox("TBOXFLOAT XT([1,3],[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "TBoxFloat X False",
            "TBoxFloat X True",
            "TBox T False",
            "TBox T True",
            "TBoxFloat XT False",
            "TBoxFloat XT True",
        ],
    )
    def test_is_contained_in_contains(self, tbox, argument, expected):
        assert tbox.contained(argument) == expected
        assert argument.contains(tbox) == expected

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([3,3])"), False),
            (tbfx, TBox("TBOXFLOAT X([1,3])"), True),
            (tbt, TBox("TBOX T([2019-09-03,2019-09-03])"), False),
            (tbt, TBox("TBOX T([2019-09-01,2019-09-03])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([3,3],[2019-09-02,2019-09-03])"), False),
            (tbfxt, TBox("TBOXFLOAT XT([1,3],[2019-09-01,2019-09-03])"), True),
        ],
        ids=[
            "TBoxFloat X False",
            "TBoxFloat X True",
            "TBox T False",
            "TBox T True",
            "TBoxFloat XT False",
            "TBoxFloat XT True",
        ],
    )
    def test_overlaps(self, tbox, argument, expected):
        assert tbox.overlaps(argument) == expected

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([3,3])"), False),
            (tbfx, TBox("TBOXFLOAT X([1,2])"), True),
            (tbt, TBox("TBOX T([2019-09-03,2019-09-03])"), False),
            (tbt, TBox("TBOX T([2019-09-01,2019-09-02])"), True),
            (tbfxt, TBox("TBOXFLOAT X([3,3])"), False),
            (tbfxt, TBox("TBOXFLOAT X([1,2])"), True),
        ],
        ids=[
            "TBoxFloat X False",
            "TBoxFloat X True",
            "TBox T False",
            "TBox T True",
            "TBoxFloat XT False",
            "TBoxFloat XT True",
        ],
    )
    def test_is_same(self, tbox, argument, expected):
        assert tbox.same(argument) == expected


class TestTBoxPositionFunctions(TestTBox):
    tbt = TBox("TBOX T([2019-09-01,2019-09-02])")

    tbfx = TBox("TBOXFLOAT X([1,2])")
    tbfxt = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")

    tbix = TBox("TBOXINT X([1,2])")
    tbixt = TBox("TBOXINT XT([1,2],[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([1,3])"), False),
            (tbfx, TBox("TBOXFLOAT X([3,4])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([1,3],[2019-09-01,2019-09-03])"), False),
            (tbfxt, TBox("TBOXFLOAT XT([3,4],[2019-09-02,2019-09-03])"), True),
            (tbix, TBox("TBOXINT X([1,3])"), False),
            (tbix, TBox("TBOXINT X([3,4])"), True),
            (tbixt, TBox("TBOXINT XT([1,3],[2019-09-01,2019-09-03])"), False),
            (tbixt, TBox("TBOXINT XT([3,4],[2019-09-02,2019-09-03])"), True),
            (tbfx, TFloatSeq("[1@2019-09-01, 3@2019-09-03]"), False),
            (tbfx, TFloatSeq("[3@2019-09-01, 4@2019-09-03]"), True),
            (tbfxt, TFloatSeq("[1@2019-09-01, 3@2019-09-03]"), False),
            (tbfxt, TFloatSeq("[3@2019-09-01, 4@2019-09-03]"), True),
            (tbix, TIntSeq("[1@2019-09-01, 3@2019-09-03]"), False),
            (tbix, TIntSeq("[3@2019-09-01, 4@2019-09-03]"), True),
            (tbixt, TIntSeq("[1@2019-09-01, 3@2019-09-03]"), False),
            (tbixt, TIntSeq("[3@2019-09-01, 4@2019-09-03]"), True),
        ],
        ids=[
            "TBoxFloat X False",
            "TBoxFloat X True",
            "TBoxFloat XT False",
            "TBoxFloat XT True",
            "TBoxInt X False",
            "TBoxInt X True",
            "TBoxInt XT False",
            "TBoxInt XT True",
            "TFloat X False",
            "TFloat X True",
            "TFloat XT False",
            "TFloat XT True",
            "TInt X False",
            "TInt X True",
            "TInt XT False",
            "TInt XT True",
        ],
    )
    def test_is_left_right(self, tbox, argument, expected):
        assert tbox.left(argument) == expected
        assert argument.right(tbox) == expected

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([1,1])"), False),
            (tbfx, TBox("TBOXFLOAT X([3,4])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([1,1],[2019-09-01,2019-09-03])"), False),
            (tbfxt, TBox("TBOXFLOAT XT([3,4],[2019-09-02,2019-09-03])"), True),
            (tbix, TBox("TBOXINT X([1,1])"), False),
            (tbix, TBox("TBOXINT X([3,4])"), True),
            (tbixt, TBox("TBOXINT XT([1,1],[2019-09-01,2019-09-03])"), False),
            (tbixt, TBox("TBOXINT XT([3,4],[2019-09-02,2019-09-03])"), True),
            (tbfx, TFloatSeq("[1@2019-09-01, 1@2019-09-03]"), False),
            (tbfx, TFloatSeq("[3@2019-09-01, 4@2019-09-03]"), True),
            (tbfxt, TFloatSeq("[1@2019-09-01, 1@2019-09-03]"), False),
            (tbfxt, TFloatSeq("[3@2019-09-01, 4@2019-09-03]"), True),
            (tbix, TIntSeq("[1@2019-09-01, 1@2019-09-03]"), False),
            (tbix, TIntSeq("[3@2019-09-01, 4@2019-09-03]"), True),
            (tbixt, TIntSeq("[1@2019-09-01, 1@2019-09-03]"), False),
            (tbixt, TIntSeq("[3@2019-09-01, 4@2019-09-03]"), True),
        ],
        ids=[
            "TBoxFloat X False",
            "TBoxFloat X True",
            "TBoxFloat XT False",
            "TBoxFloat XT True",
            "TBoxInt X False",
            "TBoxInt X True",
            "TBoxInt XT False",
            "TBoxInt XT True",
            "TFloat X False",
            "TFloat X True",
            "TFloat XT False",
            "TFloat XT True",
            "TInt X False",
            "TInt X True",
            "TInt XT False",
            "TInt XT True",
        ],
    )
    def test_is_over_or_left(self, tbox, argument, expected):
        assert tbox.overleft(argument) == expected

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([0,1])"), False),
            (tbfx, TBox("TBOXFLOAT X([3,4])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([0,1],[2019-09-01,2019-09-03])"), False),
            (tbfxt, TBox("TBOXFLOAT XT([3,4],[2019-09-02,2019-09-03])"), True),
        ],
        ids=[
            "TBoxFloat X False",
            "TBoxFloat X True",
            "TBoxFloat XT False",
            "TBoxFloat XT True",
        ],
    )
    def test_is_over_or_right(self, tbox, argument, expected):
        # The temporal numbers name it is_over_or_right, the boxes overright
        overright = argument.overright if isinstance(argument, TBox) else argument.is_over_or_right
        assert overright(tbox) == expected

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbt, TBox("TBOX T([2019-09-01,2019-09-03])"), False),
            (tbt, TBox("TBOX T([2019-09-03,2019-09-03])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([1,3],[2019-09-01,2019-09-03])"), False),
            (tbfxt, TBox("TBOXFLOAT XT([3,4],[2019-09-03,2019-09-03])"), True),
        ],
        ids=["TBox T False", "TBox T True", "TBoxFloat XT False", "TBoxFloat XT True"],
    )
    def test_is_before_after(self, tbox, argument, expected):
        assert tbox.before(argument) == expected
        assert argument.after(tbox) == expected

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbt, TBox("TBOX T([2019-09-01,2019-09-01])"), False),
            (tbt, TBox("TBOX T([2019-09-03,2019-09-03])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([1,3],[2019-09-01,2019-09-01])"), False),
            (tbfxt, TBox("TBOXFLOAT XT([3,4],[2019-09-03,2019-09-03])"), True),
        ],
        ids=["TBox T False", "TBox T True", "TBoxFloat XT False", "TBoxFloat XT True"],
    )
    def test_is_over_or_before(self, tbox, argument, expected):
        assert tbox.overbefore(argument) == expected

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbt, TBox("TBOX T([2019-09-03,2019-09-03])"), False),
            (tbt, TBox("TBOX T([2019-09-01,2019-09-03])"), True),
            (tbfxt, TBox("TBOXFLOAT XT([1,3],[2019-09-02,2019-09-03])"), False),
            (tbfxt, TBox("TBOXFLOAT XT([3,4],[2019-09-01,2019-09-03])"), True),
        ],
        ids=["TBox T False", "TBox T True", "TBoxFloat XT False", "TBoxFloat XT True"],
    )
    def test_is_over_or_after(self, tbox, argument, expected):
        assert tbox.overafter(argument) == expected


class TestTBoxSetFunctions(TestTBox):
    tbx1 = TBox("TBOXFLOAT X([1,2])")
    tbt1 = TBox("TBOX T([2019-09-01,2019-09-02])")
    tbxt1 = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")
    tbx2 = TBox("TBOXFLOAT X([2,3])")
    tbt2 = TBox("TBOX T([2019-09-02,2019-09-03])")
    tbxt2 = TBox("TBOXFLOAT XT([2,3],[2019-09-02,2019-09-03])")

    @pytest.mark.parametrize(
        "tbox1, tbox2, expected",
        [
            (tbx1, tbx2, TBox("TBOXFLOAT X([1,3])")),
            (tbt1, tbt2, TBox("TBOXFLOAT T([2019-09-01,2019-09-03])")),
            (tbxt1, tbxt2, TBox("TBOXFLOAT XT([1,3],[2019-09-01,2019-09-03])")),
        ],
        ids=["TBoxFloat X", "TBox T", "TBoxFloat XT"],
    )
    def test_union(self, tbox1, tbox2, expected):
        assert tbox1.union(tbox2) == expected
        assert tbox1 + tbox2 == expected

    @pytest.mark.parametrize(
        "tbox1, tbox2, expected",
        [
            (tbx1, tbx2, TBox("TBOXFLOAT X([2,2])")),
            (tbt1, tbt2, TBox("TBOX T([2019-09-02,2019-09-02])")),
            (tbxt1, tbxt2, TBox("TBOXFLOAT XT([2,2],[2019-09-02,2019-09-02])")),
        ],
        ids=["TBoxFloat X", "TBpx T", "TBoxFloat XT"],
    )
    def test_intersection(self, tbox1, tbox2, expected):
        assert tbox1.intersection(tbox2) == expected
        assert tbox1 * tbox2 == expected


class TestTBoxDistanceFunctions(TestTBox):
    tbfx = TBox("TBOXFLOAT X([1,2])")
    tbt = TBox("TBOX T([2019-09-01,2019-09-02])")
    tbfxt = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")

    @pytest.mark.parametrize(
        "tbox, argument, expected",
        [
            (tbfx, TBox("TBOXFLOAT X([1,3])"), 0),
            (tbfx, TBox("TBOXFLOAT X([3,4])"), 1),
            (tbfxt, TBox("TBOXFLOAT XT([1,3],[2019-09-01,2019-09-03])"), 0),
            (tbfxt, TBox("TBOXFLOAT XT([3,4],[2019-09-01,2019-09-03])"), 1),
        ],
        ids=[
            "TBoxFloat X Intersection",
            "TBoxFloat X Distance",
            "TBoxFloat XT Intersection",
            "TBoxFloat XT Distance",
        ],
    )
    def test_nearest_approach_distance(self, tbox, argument, expected):
        assert tbox.nad(argument) == expected


class TestTBoxComparisons(TestTBox):
    tbfxt = TBox("TBOXFLOAT XT([1,2],[2019-09-01,2019-09-02])")
    other = TBox("TBOXFLOAT XT([3,4],[2019-09-03,2019-09-04])")

    def test_eq(self):
        _ = self.tbfxt == self.other

    def test_ne(self):
        _ = self.tbfxt != self.other

    def test_lt(self):
        _ = self.tbfxt < self.other

    def test_le(self):
        _ = self.tbfxt <= self.other

    def test_gt(self):
        _ = self.tbfxt > self.other

    def test_ge(self):
        _ = self.tbfxt >= self.other


class TestTBoxTiling(TestTBox):
    # Mirrors #test_value_time_split of the temporal split tests, on the value-time tiles
    def test_tile(self):
        box = TBox("TBOXFLOAT XT([0, 33.35670867892772],[2020-06-01 08:00:15.533+02, 2020-06-06 01:53:54.08198+02])")
        tiles = box.value_time_tiles_float(
            10, timedelta(days=1), 0.0, datetime(2020, 6, 1, tzinfo=timezone(timedelta(hours=2)))
        )
        assert [row.index for row in tiles] == list(range(1, 25))
        assert [row.tile for row in tiles] == [
            TBox(f"TBOXFLOAT XT([{v}, {v + 10}),[2020-06-0{d} 00:00:00+02, 2020-06-0{d + 1} 00:00:00+02))")
            for d in range(1, 7)
            for v in (0, 10, 20, 30)
        ]
