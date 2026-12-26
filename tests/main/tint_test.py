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
from operator import not_

import pytest
from pymeos_cffi import MeosException

from pymeos import (
    IntSet,
    IntSpan,
    IntSpanSet,
    TBoolInst,
    TBoolSeq,
    TBoolSeqSet,
    TBox,
    TFloat,
    TFloatInst,
    TFloatSeq,
    TFloatSeqSet,
    TInt,
    TIntInst,
    TIntSeq,
    TIntSeqSet,
    TsTzSet,
    TsTzSpan,
    TsTzSpanSet,
)
from tests.conftest import TestPyMEOS


class TestTInt(TestPyMEOS):
    pass


class TestTIntConstructors(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "source, type, interpolation",
        [
            (TFloatInst("1.5@2019-09-01"), TIntInst, "None"),
            (
                TFloatSeq("{1.5@2019-09-01, 0.5@2019-09-02}"),
                TIntSeq,
                "Discrete",
            ),
            (
                TFloatSeq("[1.5@2019-09-01, 0.5@2019-09-02]"),
                TIntSeq,
                "Step",
            ),
            (
                TFloatSeqSet("{[1.5@2019-09-01, 0.5@2019-09-02],[1.5@2019-09-03, 1.5@2019-09-05]}"),
                TIntSeqSet,
                "Step",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_base_constructor(self, source, type, interpolation):
        ti = TInt.from_base_temp(1, source)
        assert isinstance(ti, type)
        assert ti.interp() == interpolation

    @pytest.mark.parametrize(
        "constructor, source, type, interpolation",
        [
            (TIntInst.make, datetime(2000, 1, 1), TIntInst, "None"),
            (
                TIntSeq.from_base_tstzset,
                TsTzSet("{2019-09-01, 2019-09-02}"),
                TIntSeq,
                "Discrete",
            ),
            (TIntSeq.from_base_tstzspan, TsTzSpan("[2019-09-01, 2019-09-02]"), TIntSeq, "Step"),
            (
                TIntSeqSet.from_base_tstzspanset,
                TsTzSpanSet("{[2019-09-01, 2019-09-02],[2019-09-03, 2019-09-05]}"),
                TIntSeqSet,
                "Step",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_base_time_constructor(self, constructor, source, type, interpolation):
        ti = constructor(1, source)
        assert isinstance(ti, type)
        assert ti.interp() == interpolation

    @pytest.mark.parametrize(
        "source, type, interpolation, expected",
        [
            ("1@2019-09-01", TIntInst, "None", "1@2019-09-01 00:00:00+00"),
            (
                "{1@2019-09-01, 2@2019-09-02}",
                TIntSeq,
                "Discrete",
                "{1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00}",
            ),
            (
                "[1@2019-09-01, 2@2019-09-02]",
                TIntSeq,
                "Step",
                "[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00]",
            ),
            (
                "{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}",
                TIntSeqSet,
                "Step",
                "{[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], "
                "[1@2019-09-03 00:00:00+00, 1@2019-09-05 00:00:00+00]}",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_string_constructor(self, source, type, interpolation, expected):
        ti = type(source)
        assert isinstance(ti, type)
        assert ti.interp() == interpolation
        assert str(ti) == expected

    @pytest.mark.parametrize(
        "source, type, expected",
        [
            (
                "[1@2019-09-01, 1@2019-09-02, 1@2019-09-03, 2@2019-09-05]",
                TIntSeq,
                "[1@2019-09-01 00:00:00+00, 2@2019-09-05 00:00:00+00]",
            ),
            (
                "{[1@2019-09-01, 1@2019-09-02, 1@2019-09-03, 2@2019-09-05],[1@2019-09-07, 1@2019-09-08, 1@2019-09-09]}",
                TIntSeqSet,
                "{[1@2019-09-01 00:00:00+00, 2@2019-09-05 00:00:00+00], "
                "[1@2019-09-07 00:00:00+00, 1@2019-09-09 00:00:00+00]}",
            ),
        ],
        ids=["Sequence", "SequenceSet"],
    )
    def test_string_constructor_normalization(self, source, type, expected):
        ti = type(source)
        assert isinstance(ti, type)
        assert str(ti) == expected

    @pytest.mark.parametrize(
        "value, timestamp",
        [
            (1, datetime(2019, 9, 1, tzinfo=timezone.utc)),
            ("1", datetime(2019, 9, 1, tzinfo=timezone.utc)),
            (1, "2019-09-01"),
            ("1", "2019-09-01"),
        ],
        ids=["int-datetime", "string-datetime", "int-string", "string-string"],
    )
    def test_value_timestamp_instant_constructor(self, value, timestamp):
        tii = TIntInst.make(value, timestamp)
        assert str(tii) == "1@2019-09-01 00:00:00+00"

    @pytest.mark.parametrize(
        "list, interpolation, normalize, expected",
        [
            (
                [TIntInst("1@2019-09-01"), TIntInst("2@2019-09-03")],
                "Discrete",
                False,
                "{1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00}",
            ),
            (
                [TIntInst("1@2019-09-01"), TIntInst("2@2019-09-03")],
                "Step",
                False,
                "[1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00]",
            ),
            (
                [TIntInst("1@2019-09-01"), TIntInst("2@2019-09-03")],
                "Discrete",
                False,
                "{1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00}",
            ),
            (
                [TIntInst("1@2019-09-01"), TIntInst("2@2019-09-03")],
                "Step",
                False,
                "[1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00]",
            ),
            (
                [TIntInst("1@2019-09-01"), TIntInst("2@2019-09-03")],
                "Discrete",
                False,
                "{1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00}",
            ),
            (
                [TIntInst("1@2019-09-01"), TIntInst("2@2019-09-03")],
                "Step",
                False,
                "[1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00]",
            ),
            (
                [TIntInst("1@2019-09-01"), TIntInst("1@2019-09-02"), TIntInst("2@2019-09-03")],
                "Step",
                True,
                "[1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00]",
            ),
            (
                [
                    TIntInst("1@2019-09-01"),
                    TIntInst("1@2019-09-02"),
                    TIntInst("2@2019-09-03"),
                ],
                "Step",
                True,
                "[1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00]",
            ),
            (
                [TIntInst("1@2019-09-01"), TIntInst("1@2019-09-02"), TIntInst("2@2019-09-03")],
                "Step",
                True,
                "[1@2019-09-01 00:00:00+00, 2@2019-09-03 00:00:00+00]",
            ),
        ],
        ids=[
            "String Discrete",
            "String Stepwise",
            "TIntInst Discrete",
            "TIntInst Stepwise",
            "Mixed Discrete",
            "Mixed Stepwise",
            "String Stepwise Normalized",
            "TIntInst Stepwise Normalized",
            "Mixed Stepwise Normalized",
        ],
    )
    def test_instant_list_sequence_constructor(self, list, interpolation, normalize, expected):
        tis = TIntSeq.make(list, True, True, interpolation, normalize)
        assert str(tis) == expected
        assert tis.interp() == interpolation

    @pytest.mark.parametrize(
        "params, result",
        [
            (
                (
                    [
                        TIntInst("1@2000-01-01"),
                        TIntInst("5@2000-01-02"),
                        TIntInst("6@2000-01-05"),
                    ],
                    "Step",
                    None,
                    0.0,
                ),
                TIntSeqSet("Interp=Step;{[1@2000-01-01, 5@2000-01-02, 6@2000-01-05]}"),
            ),
            (
                (
                    [
                        TIntInst("1@2000-01-01"),
                        TIntInst("5@2000-01-02"),
                        TIntInst("6@2000-01-05"),
                    ],
                    "Step",
                    None,
                    2.0,
                ),
                TIntSeqSet("Interp=Step;{[1@2000-01-01], [5@2000-01-02, 6@2000-01-05]}"),
            ),
            (
                (
                    [
                        TIntInst("1@2000-01-01"),
                        TIntInst("5@2000-01-02"),
                        TIntInst("6@2000-01-05"),
                    ],
                    "Step",
                    timedelta(days=2),
                    0.0,
                ),
                TIntSeqSet("Interp=Step;{[1@2000-01-01, 5@2000-01-02], [6@2000-01-05]}"),
            ),
            (
                (
                    [
                        TIntInst("1@2000-01-01"),
                        TIntInst("5@2000-01-02"),
                        TIntInst("6@2000-01-05"),
                    ],
                    "Step",
                    timedelta(days=2),
                    2.0,
                ),
                TIntSeqSet("Interp=Step;{[1@2000-01-01], [5@2000-01-02], [6@2000-01-05]}"),
            ),
        ],
        ids=[
            "No Gaps Stepwise",
            "Value Gaps Stepwise",
            "Time Gaps Stepwise",
            "Value and Time Gaps Stepwise",
        ],
    )
    def test_gaps_constructor(self, params, result):
        assert TIntSeqSet.make_gaps(*params) == result

    @pytest.mark.parametrize(
        "params",
        [
            {"interp": "Linear"},
            {"interp": "Discrete"},
        ],
        ids=[
            "Linear Interpolation",
            "Discrete Interpolation",
        ],
    )
    def test_gaps_constructor_with_invalid_parameters_raises(self, params):
        instants = [
            TIntInst.make(1, "2000-01-01"),
            TIntInst.make(5, "2000-01-02"),
            TIntInst.make(6, "2000-01-03"),
        ]
        with pytest.raises(MeosException):
            TIntSeqSet.make_gaps(instants, maxt=None, maxdist=0.0, **params)

    @pytest.mark.parametrize(
        "temporal",
        [tii, tids, tis, tiss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_from_as_constructor(self, temporal):
        assert temporal == temporal.__class__(str(temporal))
        assert temporal == temporal.from_binary(temporal.as_binary())
        assert temporal == temporal.from_hexwkb(temporal.as_hexwkb())
        assert temporal == temporal.from_mfjson(temporal.as_mfjson())

    @pytest.mark.parametrize(
        "temporal",
        [tii, tids, tis, tiss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_copy_constructor(self, temporal):
        other = copy(temporal)
        assert temporal == other
        assert temporal is not other


class TestTIntOutputs(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, "1@2019-09-01 00:00:00+00"),
            (tids, "{1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00}"),
            (tis, "[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00]"),
            (
                tiss,
                "{[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], "
                "[1@2019-09-03 00:00:00+00, 1@2019-09-05 00:00:00+00]}",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_str(self, temporal, expected):
        assert str(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, "TIntInst(1@2019-09-01 00:00:00+00)"),
            (tids, "TIntSeq({1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00})"),
            (tis, "TIntSeq([1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00])"),
            (
                tiss,
                "TIntSeqSet({[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], "
                "[1@2019-09-03 00:00:00+00, 1@2019-09-05 00:00:00+00]})",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_repr(self, temporal, expected):
        assert repr(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, "1@2019-09-01 00:00:00+00"),
            (tids, "{1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00}"),
            (tis, "[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00]"),
            (
                tiss,
                "{[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], "
                "[1@2019-09-03 00:00:00+00, 1@2019-09-05 00:00:00+00]}",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_as_wkt(self, temporal, expected):
        assert temporal.as_text() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, "011D00010100000000A01E4E71340200"),
            (
                tids,
                "011D000602000000030100000000A01E4E71340200020000000000F66B85340200",
            ),
            (tis, "011D000A02000000030100000000A01E4E71340200020000000000F66B85340200"),
            (
                tiss,
                "011D000B0200000002000000030100000000A01E4E71340200020000000000F66B85340200"
                "0200000003010000000060CD89993402000100000000207CC5C1340200",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_as_hexwkb(self, temporal, expected):
        assert temporal == TInt.from_hexwkb(temporal.as_hexwkb())

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (
                tii,
                "{\n"
                '  "type": "MovingInteger",\n'
                '  "bbox": [\n'
                "    1,\n"
                "    1\n"
                "  ],\n"
                '  "period": {\n'
                '    "begin": "2019-09-01T00:00:00+00:00",\n'
                '    "end": "2019-09-01T00:00:00+00:00",\n'
                '    "lower_inc": true,\n'
                '    "upper_inc": true\n'
                "  },\n"
                '  "values": [\n'
                "    1\n"
                "  ],\n"
                '  "datetimes": [\n'
                '    "2019-09-01T00:00:00+00:00"\n'
                "  ],\n"
                '  "interpolation": "None"\n'
                "}",
            ),
            (
                tids,
                "{\n"
                '  "type": "MovingInteger",\n'
                '  "bbox": [\n'
                "    1,\n"
                "    2\n"
                "  ],\n"
                '  "period": {\n'
                '    "begin": "2019-09-01T00:00:00+00:00",\n'
                '    "end": "2019-09-02T00:00:00+00:00",\n'
                '    "lower_inc": true,\n'
                '    "upper_inc": true\n'
                "  },\n"
                '  "values": [\n'
                "    1,\n"
                "    2\n"
                "  ],\n"
                '  "datetimes": [\n'
                '    "2019-09-01T00:00:00+00:00",\n'
                '    "2019-09-02T00:00:00+00:00"\n'
                "  ],\n"
                '  "lower_inc": true,\n'
                '  "upper_inc": true,\n'
                '  "interpolation": "Discrete"\n'
                "}",
            ),
            (
                tis,
                "{\n"
                '  "type": "MovingInteger",\n'
                '  "bbox": [\n'
                "    1,\n"
                "    2\n"
                "  ],\n"
                '  "period": {\n'
                '    "begin": "2019-09-01T00:00:00+00:00",\n'
                '    "end": "2019-09-02T00:00:00+00:00",\n'
                '    "lower_inc": true,\n'
                '    "upper_inc": true\n'
                "  },\n"
                '  "values": [\n'
                "    1,\n"
                "    2\n"
                "  ],\n"
                '  "datetimes": [\n'
                '    "2019-09-01T00:00:00+00:00",\n'
                '    "2019-09-02T00:00:00+00:00"\n'
                "  ],\n"
                '  "lower_inc": true,\n'
                '  "upper_inc": true,\n'
                '  "interpolation": "Step"\n'
                "}",
            ),
            (
                tiss,
                "{\n"
                '  "type": "MovingInteger",\n'
                '  "bbox": [\n'
                "    1,\n"
                "    2\n"
                "  ],\n"
                '  "period": {\n'
                '    "begin": "2019-09-01T00:00:00+00:00",\n'
                '    "end": "2019-09-05T00:00:00+00:00",\n'
                '    "lower_inc": true,\n'
                '    "upper_inc": true\n'
                "  },\n"
                '  "sequences": [\n'
                "    {\n"
                '      "values": [\n'
                "        1,\n"
                "        2\n"
                "      ],\n"
                '      "datetimes": [\n'
                '        "2019-09-01T00:00:00+00:00",\n'
                '        "2019-09-02T00:00:00+00:00"\n'
                "      ],\n"
                '      "lower_inc": true,\n'
                '      "upper_inc": true\n'
                "    },\n"
                "    {\n"
                '      "values": [\n'
                "        1,\n"
                "        1\n"
                "      ],\n"
                '      "datetimes": [\n'
                '        "2019-09-03T00:00:00+00:00",\n'
                '        "2019-09-05T00:00:00+00:00"\n'
                "      ],\n"
                '      "lower_inc": true,\n'
                '      "upper_inc": true\n'
                "    }\n"
                "  ],\n"
                '  "interpolation": "Step"\n'
                "}",
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_as_mfjson(self, temporal, expected):
        assert temporal.as_mfjson(1, 3, 6) == expected


class TestTIntConversions(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TFloatInst("1@2019-09-01")),
            (tids, TFloatSeq("{1@2019-09-01,2@2019-09-02}")),
            (tis, TFloatSeq("Interp=Step;[1@2019-09-01,2@2019-09-02]")),
            (
                tiss,
                TFloatSeqSet("Interp=Step;{[1@2019-09-01,2@2019-09-02],[1@2019-09-03,1@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Step Sequence", "Step Sequence Set"],
    )
    def test_to_tfloat(self, temporal, expected):
        temp = temporal.to_tfloat()
        assert isinstance(temp, TFloat)
        assert temp == expected


class TestTIntAccessors(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TBox("TBOXINT XT([1,1],[2019-09-01, 2019-09-01])")),
            (tids, TBox("TBOXINT XT([1,2],[2019-09-01, 2019-09-02])")),
            (tis, TBox("TBOXINT XT([1,2],[2019-09-01, 2019-09-02])")),
            (tiss, TBox("TBOXINT XT([1,2],[2019-09-01, 2019-09-05])")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_bounding_box(self, temporal, expected):
        assert temporal.to_tbox() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, "None"),
            (tids, "Discrete"),
            (tis, "Step"),
            (tiss, "Step"),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_interpolation(self, temporal, expected):
        assert temporal.interp() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, IntSet("{1}")),
            (tids, IntSet("{1, 2}")),
            (tis, IntSet("{1, 2}")),
            (tiss, IntSet("{1, 2}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_value_set(self, temporal, expected):
        assert temporal.valueset() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tii, [1]), (tids, [1, 2]), (tis, [1, 2]), (tiss, [1, 2])],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_values(self, temporal, expected):
        assert temporal.values() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True)),
            (tids, IntSpan(lower=1, upper=2, lower_inc=True, upper_inc=True)),
            (tis, IntSpan(lower=1, upper=2, lower_inc=True, upper_inc=True)),
            (tiss, IntSpan(lower=1, upper=2, lower_inc=True, upper_inc=True)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_value_span(self, temporal, expected):
        assert temporal.to_span() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, IntSpanSet("{[1,1]}")),
            (tids, IntSpanSet("{[1,2]}")),
            (tis, IntSpanSet("{[1,2]}")),
            (tiss, IntSpanSet("{[1,2]}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_value_spans(self, temporal, expected):
        assert temporal.valuespans() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tii, 1), (tids, 1), (tis, 1), (tiss, 1)],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_start_value(self, temporal, expected):
        assert temporal.start_value() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tii, 1), (tids, 2), (tis, 2), (tiss, 1)],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_end_value(self, temporal, expected):
        assert temporal.end_value() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tii, 1), (tids, 1), (tis, 1), (tiss, 1)],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_min_value(self, temporal, expected):
        assert temporal.min_value() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tii, 1), (tids, 2), (tis, 2), (tiss, 2)],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_max_value(self, temporal, expected):
        assert temporal.max_value() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tii, 1), (tids, 1), (tis, 1), (tiss, 1)],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_value_at_timestamp(self, temporal, expected):
        assert temporal.value_at_timestamp(datetime(2019, 9, 1)) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TsTzSpanSet("{[2019-09-01, 2019-09-01]}")),
            (tids, TsTzSpanSet("{[2019-09-01, 2019-09-01], [2019-09-02, 2019-09-02]}")),
            (tis, TsTzSpanSet("{[2019-09-01, 2019-09-02]}")),
            (tiss, TsTzSpanSet("{[2019-09-01, 2019-09-02], [2019-09-03, 2019-09-05]}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time(self, temporal, expected):
        assert temporal.time() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, timedelta()),
            (tids, timedelta()),
            (tis, timedelta(days=1)),
            (tiss, timedelta(days=3)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_duration(self, temporal, expected):
        assert temporal.duration() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, timedelta()),
            (tids, timedelta(days=1)),
            (tis, timedelta(days=1)),
            (tiss, timedelta(days=4)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_duration_ignoring_gaps(self, temporal, expected):
        assert temporal.duration(boundspan=True) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TsTzSpan("[2019-09-01, 2019-09-01]")),
            (tids, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tis, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tiss, TsTzSpan("[2019-09-01, 2019-09-05]")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_tstzspan(self, temporal, expected):
        assert temporal.to_tstzspan() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TsTzSpan("[2019-09-01, 2019-09-01]")),
            (tids, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tis, TsTzSpan("[2019-09-01, 2019-09-02]")),
            (tiss, TsTzSpan("[2019-09-01, 2019-09-05]")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_timespan(self, temporal, expected):
        assert temporal.to_tstzspan() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, 1),
            (tids, 2),
            (tis, 2),
            (tiss, 4),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_num_instants(self, temporal, expected):
        assert temporal.num_instants() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, tii),
            (tids, tii),
            (tis, tii),
            (tiss, tii),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_start_instant(self, temporal, expected):
        assert temporal.start_instant() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, tii),
            (tids, TIntInst("2@2019-09-02")),
            (tis, TIntInst("2@2019-09-02")),
            (tiss, TIntInst("1@2019-09-05")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_end_instant(self, temporal, expected):
        assert temporal.end_instant() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, tii),
            (tids, tii),
            (tis, tii),
            (tiss, tii),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_min_instant(self, temporal, expected):
        assert temporal.min_instant() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, tii),
            (tids, TIntInst("2@2019-09-02")),
            (tis, TIntInst("2@2019-09-02")),
            (tiss, TIntInst("2@2019-09-02")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_max_instant(self, temporal, expected):
        assert temporal.max_instant() == expected

    @pytest.mark.parametrize(
        "temporal, n, expected",
        [
            (tii, 1, tii),
            (tids, 2, TIntInst("2@2019-09-02")),
            (tis, 2, TIntInst("2@2019-09-02")),
            (tiss, 3, TIntInst("1@2019-09-03")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_instant_n(self, temporal, n, expected):
        assert temporal.instant_n(n) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, [tii]),
            (tids, [tii, TIntInst("2@2019-09-02")]),
            (tis, [tii, TIntInst("2@2019-09-02")]),
            (
                tiss,
                [
                    tii,
                    TIntInst("2@2019-09-02"),
                    TIntInst("1@2019-09-03"),
                    TIntInst("1@2019-09-05"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_instants(self, temporal, expected):
        assert temporal.instants() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, 1),
            (tids, 2),
            (tis, 2),
            (tiss, 4),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_num_timestamps(self, temporal, expected):
        assert temporal.num_timestamps() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tids, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tis, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tiss, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_start_timestamp(self, temporal, expected):
        assert temporal.start_timestamptz() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tids, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tis, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tiss, datetime(year=2019, month=9, day=5, tzinfo=timezone.utc)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_end_timestamp(self, temporal, expected):
        assert temporal.end_timestamptz() == expected

    @pytest.mark.parametrize(
        "temporal, n, expected",
        [
            (tii, 1, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)),
            (tids, 2, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tis, 2, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc)),
            (tiss, 3, datetime(year=2019, month=9, day=3, tzinfo=timezone.utc)),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_timestamp_n(self, temporal, n, expected):
        assert temporal.timestamptz_n(n) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, [datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)]),
            (
                tids,
                [
                    datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=2, tzinfo=timezone.utc),
                ],
            ),
            (
                tis,
                [
                    datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=2, tzinfo=timezone.utc),
                ],
            ),
            (
                tiss,
                [
                    datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=2, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=3, tzinfo=timezone.utc),
                    datetime(year=2019, month=9, day=5, tzinfo=timezone.utc),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_timestamps(self, temporal, expected):
        assert temporal.timestamps() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tids, [TIntSeq("[1@2019-09-01]"), TIntSeq("[2@2019-09-02]")]),
            (tis, [TIntSeq("[1@2019-09-01, 1@2019-09-02)"), TIntSeq("[2@2019-09-02]")]),
            (
                tiss,
                [
                    TIntSeq("[1@2019-09-01, 1@2019-09-02)"),
                    TIntSeq("[2@2019-09-02]"),
                    TIntSeq("[1@2019-09-03, 1@2019-09-05]"),
                ],
            ),
        ],
        ids=["Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_segments(self, temporal, expected):
        assert temporal.segments() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [(tii, 440045318), (tids, 523775680), (tis, 523775680), (tiss, 2660990281)],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_hash(self, temporal, expected):
        assert hash(temporal) == expected

    def test_value_timestamp(self):
        assert self.tii.value() == 1
        assert self.tii.timestamptz() == datetime(year=2019, month=9, day=1, tzinfo=timezone.utc)

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tids, True),
            (tis, True),
        ],
        ids=["Discrete Sequence", "Sequence"],
    )
    def test_lower_upper_inc(self, temporal, expected):
        assert temporal.lower_inc() == expected
        assert temporal.upper_inc() == expected

    def test_sequenceset_sequence_functions(self):
        tiss1 = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05], [3@2019-09-06]}")
        assert tiss1.num_sequences() == 3
        assert tiss1.start_sequence() == TIntSeq("[1@2019-09-01, 2@2019-09-02]")
        assert tiss1.end_sequence() == TIntSeq("[3@2019-09-06]")
        assert tiss1.sequence_n(2) == TIntSeq("[1@2019-09-03, 1@2019-09-05]")
        assert tiss1.sequences() == [
            TIntSeq("[1@2019-09-01, 2@2019-09-02]"),
            TIntSeq("[1@2019-09-03, 1@2019-09-05]"),
            TIntSeq("[3@2019-09-06]"),
        ]

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, 0),
            (tids, 0),
            (tis, 86400000000),
            (tiss, 259200000000),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_integral(self, temporal, expected):
        assert temporal.integral() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, 1),
            (tids, 1.5),
            (tis, 1),
            (tiss, 1),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time_weighted_average(self, temporal, expected):
        assert temporal.tw_avg() == expected


class TestTIntTransformations(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    tis_d = TIntSeq("[1@2019-09-01]")
    tiss_d = TIntSeqSet("{[1@2019-09-01],[2@2019-09-03]}")

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (TIntInst("1@2019-09-01"), tii),
            (TIntSeq("{1@2019-09-01}"), tii),
            (TIntSeq("[1@2019-09-01]"), tii),
            (TIntSeqSet("{[1@2019-09-01]}"), tii),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_instant(self, temporal, expected):
        temp = temporal.as_tinstant()
        assert isinstance(temp, TIntInst)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (
                TIntInst("1@2019-09-01"),
                "Step",
                TIntSeq("[1@2019-09-01]"),
            ),
            (
                TIntSeq("{1@2019-09-01, 2@2019-09-02}"),
                "Discrete",
                TIntSeq("{1@2019-09-01, 2@2019-09-02}"),
            ),
            (
                TIntSeq("[1@2019-09-01, 2@2019-09-02]"),
                "Step",
                TIntSeq("[1@2019-09-01, 2@2019-09-02]"),
            ),
            (
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02]}"),
                "Step",
                TIntSeq("[1@2019-09-01, 2@2019-09-02]"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_sequence(self, temporal, interpolation, expected):
        temp = temporal.as_tsequence(interpolation)
        assert isinstance(temp, TIntSeq)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (
                TIntInst("1@2019-09-01"),
                "Step",
                TIntSeqSet("{[1@2019-09-01]}"),
            ),
            (
                TIntSeq("{1@2019-09-01, 2@2019-09-02}"),
                "Step",
                TIntSeqSet("{[1@2019-09-01], [2@2019-09-02]}"),
            ),
            (
                TIntSeq("[1@2019-09-01, 2@2019-09-02]"),
                "Step",
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02]}"),
            ),
            (
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02]}"),
                "Step",
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_sequenceset(self, temporal, interpolation, expected):
        temp = temporal.as_tsequenceset(interpolation)
        assert isinstance(temp, TIntSeqSet)
        assert temp == expected

    @pytest.mark.parametrize(
        "temporal, interpolation, expected",
        [
            (tii, "Discrete", TIntSeq("{1@2019-09-01}")),
            (tids, "Discrete", tids),
            (tis_d, "Discrete", TIntSeq("{1@2019-09-01}")),
            (tiss_d, "Discrete", TIntSeq("{1@2019-09-01,2@2019-09-03}")),
            (tii, "Step", TIntSeq("[1@2019-09-01]")),
            (
                tids,
                "Step",
                TIntSeqSet("{[1@2019-09-01], [2@2019-09-02]}"),
            ),
            (tis, "Step", tis),
            (tiss, "Step", tiss),
        ],
        ids=[
            "Instant to discrete",
            "Discrete Sequence to discrete",
            "Sequence to discrete",
            "SequenceSet to discrete",
            "Instant to step",
            "Discrete Sequence to step",
            "Sequence to step",
            "SequenceSet to step",
        ],
    )
    def test_set_interpolation(self, temporal, interpolation, expected):
        assert temporal.set_interp(interpolation) == expected

    @pytest.mark.parametrize(
        "tint, delta, expected",
        [
            (tii, 2, TIntInst("3@2019-09-01")),
            (tii, -2, TIntInst("-1@2019-09-01")),
            (tids, 2, TIntSeq("{3@2019-09-01, 4@2019-09-02}")),
            (tids, -2, TIntSeq("{-1@2019-09-01, 0@2019-09-02}")),
            (tis, 2, TIntSeq("[3@2019-09-01, 4@2019-09-02]")),
            (tis, -2, TIntSeq("[-1@2019-09-01, 0@2019-09-02]")),
            (
                tiss,
                2,
                TIntSeqSet("{[3@2019-09-01, 4@2019-09-02],[3@2019-09-03, 3@2019-09-05]}"),
            ),
            (
                tiss,
                -2,
                TIntSeqSet("{[-1@2019-09-01, 0@2019-09-02],[-1@2019-09-03, -1@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant positive",
            "Instant negative",
            "Discrete Sequence positive",
            "Discrete Sequence negative",
            "Sequence positive",
            "Sequence negative",
            "Sequence Set positive",
            "Sequence Set negative",
        ],
    )
    def test_shift_value(self, tint, delta, expected):
        assert tint.shift_value(delta) == expected

    @pytest.mark.parametrize(
        "tint, width, expected",
        [
            (tii, 3, TIntInst("1@2019-09-01")),
            (tids, 3, TIntSeq("{1@2019-09-01, 4@2019-09-02}")),
            (tis, 3, TIntSeq("[1@2019-09-01, 4@2019-09-02]")),
            (
                tiss,
                3,
                TIntSeqSet("{[1@2019-09-01, 4@2019-09-02], [1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant",
            "Discrete Sequence",
            "Sequence",
            "Sequence Set",
        ],
    )
    def test_scale_value(self, tint, width, expected):
        assert tint.scale_value(width) == expected

    @pytest.mark.parametrize(
        "tint, delta, width, expected",
        [
            (tii, 2, 3, TIntInst("3@2019-09-01")),
            (tii, -2, 3, TIntInst("-1@2019-09-01")),
            (tids, 2, 3, TIntSeq("{3@2019-09-01, 6@2019-09-02}")),
            (tids, -2, 3, TIntSeq("{-1@2019-09-01, 2@2019-09-02}")),
            (tis, 2, 3, TIntSeq("[3@2019-09-01, 6@2019-09-02]")),
            (tis, -2, 3, TIntSeq("[-1@2019-09-01, 2@2019-09-02]")),
            (
                tiss,
                2,
                3,
                TIntSeqSet("{[3@2019-09-01, 6@2019-09-02], [3@2019-09-03, 3@2019-09-05]}"),
            ),
            (
                tiss,
                -2,
                3,
                TIntSeqSet("{[-1@2019-09-01, 2@2019-09-02], [-1@2019-09-03, -1@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant positive",
            "Instant negative",
            "Discrete Sequence positive",
            "Discrete Sequence negative",
            "Sequence positive",
            "Sequence negative",
            "Sequence Set positive",
            "Sequence Set negative",
        ],
    )
    def test_shift_scale_value(self, tint, delta, width, expected):
        assert tint.shift_scale_value(delta, width) == expected

    @pytest.mark.parametrize(
        "tint, delta, expected",
        [
            (tii, timedelta(days=4), TIntInst("1@2019-09-05")),
            (tii, timedelta(days=-4), TIntInst("1@2019-08-28")),
            (tii, timedelta(hours=2), TIntInst("1@2019-09-01 02:00:00")),
            (tii, timedelta(hours=-2), TIntInst("1@2019-08-31 22:00:00")),
            (tids, timedelta(days=4), TIntSeq("{1@2019-09-05, 2@2019-09-06}")),
            (tids, timedelta(days=-4), TIntSeq("{1@2019-08-28, 2@2019-08-29}")),
            (
                tids,
                timedelta(hours=2),
                TIntSeq("{1@2019-09-01 02:00:00, 2@2019-09-02 02:00:00}"),
            ),
            (
                tids,
                timedelta(hours=-2),
                TIntSeq("{1@2019-08-31 22:00:00, 2@2019-09-01 22:00:00}"),
            ),
            (tis, timedelta(days=4), TIntSeq("[1@2019-09-05, 2@2019-09-06]")),
            (tis, timedelta(days=-4), TIntSeq("[1@2019-08-28, 2@2019-08-29]")),
            (
                tis,
                timedelta(hours=2),
                TIntSeq("[1@2019-09-01 02:00:00, 2@2019-09-02 02:00:00]"),
            ),
            (
                tis,
                timedelta(hours=-2),
                TIntSeq("[1@2019-08-31 22:00:00, 2@2019-09-01 22:00:00]"),
            ),
            (
                tiss,
                timedelta(days=4),
                TIntSeqSet("{[1@2019-09-05, 2@2019-09-06],[1@2019-09-07, 1@2019-09-09]}"),
            ),
            (
                tiss,
                timedelta(days=-4),
                TIntSeqSet("{[1@2019-08-28, 2@2019-08-29],[1@2019-08-30, 1@2019-09-01]}"),
            ),
            (
                tiss,
                timedelta(hours=2),
                TIntSeqSet(
                    "{[1@2019-09-01 02:00:00, 2@2019-09-02 02:00:00],[1@2019-09-03 02:00:00, 1@2019-09-05 02:00:00]}"
                ),
            ),
            (
                tiss,
                timedelta(hours=-2),
                TIntSeqSet(
                    "{[1@2019-08-31 22:00:00, 2@2019-09-01 22:00:00],[1@2019-09-02 22:00:00, 1@2019-09-04 22:00:00]}"
                ),
            ),
        ],
        ids=[
            "Instant positive days",
            "Instant negative days",
            "Instant positive hours",
            "Instant negative hours",
            "Discrete Sequence positive days",
            "Discrete Sequence negative days",
            "Discrete Sequence positive hours",
            "Discrete Sequence negative hours",
            "Sequence positive days",
            "Sequence negative days",
            "Sequence positive hours",
            "Sequence negative hours",
            "Sequence Set positive days",
            "Sequence Set negative days",
            "Sequence Set positive hours",
            "Sequence Set negative hours",
        ],
    )
    def test_shift_time(self, tint, delta, expected):
        assert tint.shift_time(delta) == expected

    @pytest.mark.parametrize(
        "tint, delta, expected",
        [
            (tii, timedelta(days=4), TIntInst("1@2019-09-01")),
            (tii, timedelta(hours=2), TIntInst("1@2019-09-01")),
            (tids, timedelta(days=4), TIntSeq("{1@2019-09-01, 2@2019-09-05}")),
            (
                tids,
                timedelta(hours=2),
                TIntSeq("{1@2019-09-01 00:00:00, 2@2019-09-01 02:00:00}"),
            ),
            (tis, timedelta(days=4), TIntSeq("[1@2019-09-01, 2@2019-09-05]")),
            (
                tis,
                timedelta(hours=2),
                TIntSeq("[1@2019-09-01 00:00:00, 2@2019-09-01 02:00:00]"),
            ),
            (
                tiss,
                timedelta(days=4),
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}"),
            ),
            (
                tiss,
                timedelta(hours=2),
                TIntSeqSet(
                    "{[1@2019-09-01 00:00:00, 2@2019-09-01 00:30:00],[1@2019-09-01 01:00:00, 1@2019-09-01 02:00:00]}"
                ),
            ),
        ],
        ids=[
            "Instant positive days",
            "Instant positive hours",
            "Discrete Sequence positive days",
            "Discrete Sequence positive hours",
            "Sequence positive days",
            "Sequence positive hours",
            "Sequence Set positive days",
            "Sequence Set positive hours",
        ],
    )
    def test_scale_time(self, tint, delta, expected):
        assert tint.scale_time(delta) == expected

    def test_shift_scale_time(self):
        assert self.tiss.shift_scale_time(timedelta(days=4), timedelta(hours=2)) == TIntSeqSet(
            "{[1@2019-09-05 00:00:00, 2@2019-09-05 00:30:00],[1@2019-09-05 01:00:00, 1@2019-09-05 02:00:00]}"
        )

    @pytest.mark.parametrize(
        "tint, delta, interpolation, expected",
        [
            (tii, timedelta(days=4), "None", TIntInst("1@2019-09-01")),
            (tii, timedelta(hours=12), "None", TIntInst("1@2019-09-01")),
            (tids, timedelta(days=4), "Discrete", TIntSeq("{1@2019-09-01}")),
            (tids, timedelta(hours=12), "Discrete", TIntSeq("{1@2019-09-01, 2@2019-09-02}")),
            (tis, timedelta(days=4), "Step", TIntSeq("[1@2019-09-01]")),
            (
                tis,
                timedelta(hours=12),
                "Step",
                TIntSeq("[1@2019-09-01, 2@2019-09-02]"),
            ),
            (tiss, timedelta(days=4), "Step", TIntSeq("{1@2019-09-01,1@2019-09-05}")),
            (
                tiss,
                timedelta(hours=12),
                "Step",
                TIntSeqSet(
                    "{[1@2019-09-01 00:00:00+00, 2@2019-09-02 00:00:00+00], "
                    "[1@2019-09-03 00:00:00+00, 1@2019-09-05 00:00:00+00]}"
                ),
            ),
        ],
        ids=[
            "Instant days",
            "Instant hours",
            "Discrete Sequence days",
            "Discrete Sequence hours",
            "Sequence days",
            "Sequence hours",
            "Sequence Set days",
            "Sequence Set hours",
        ],
    )
    def test_temporal_sample(self, tint, delta, interpolation, expected):
        assert tint.tsample(delta, "2019-09-01", interpolation) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TFloatInst("1@2019-09-01")),
            (tids, TFloatSeq("{1@2019-09-01, 2@2019-09-02}")),
            (tis, TFloatSeq("Interp=Step;[1@2019-09-01, 2@2019-09-02]")),
            (
                tiss,
                TFloatSeqSet("Interp=Step;{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_to_tfloat(self, temporal, expected):
        assert temporal.to_tfloat() == expected


class TestTIntModifications(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, sequence, expected",
        [
            (tii, TIntSeq("{1@2019-09-03}"), TIntSeq("{1@2019-09-01, 1@2019-09-03}")),
            (
                tids,
                TIntSeq("{1@2019-09-03}"),
                TIntSeq("{1@2019-09-01, 2@2019-09-02, 1@2019-09-03}"),
            ),
            (
                tis,
                TIntSeq("[1@2019-09-03]"),
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02, 1@2019-09-03]}"),
            ),
            (
                tiss,
                TIntSeq("[1@2019-09-06]"),
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-06]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_insert(self, temporal, sequence, expected):
        assert temporal.insert(sequence) == expected

    @pytest.mark.parametrize(
        "temporal, instant, expected",
        [
            (tii, TIntInst("2@2019-09-01"), TIntInst("2@2019-09-01")),
            (tids, TIntInst("2@2019-09-01"), TIntSeq("{2@2019-09-01, 2@2019-09-02}")),
            (
                tis,
                TIntInst("2@2019-09-01"),
                TIntSeqSet("{[2@2019-09-01], (1@2019-09-01, 2@2019-09-02]}"),
            ),
            (
                tiss,
                TIntInst("2@2019-09-01"),
                TIntSeqSet("{[2@2019-09-01], (1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_update(self, temporal, instant, expected):
        assert temporal.update(instant) == expected

    @pytest.mark.parametrize(
        "temporal, time, expected",
        [
            (tii, datetime(year=2019, month=9, day=1, tzinfo=timezone.utc), None),
            (tii, datetime(year=2019, month=9, day=2, tzinfo=timezone.utc), tii),
            (
                tids,
                datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                TIntSeq("{2@2019-09-02}"),
            ),
            (
                tis,
                datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                TIntSeq("[2@2019-09-02]"),
            ),
            (
                tiss,
                datetime(year=2019, month=9, day=1, tzinfo=timezone.utc),
                TIntSeqSet("{[2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant intersection",
            "Instant disjoint",
            "Discrete Sequence",
            "Sequence",
            "SequenceSet",
        ],
    )
    def test_delete(self, temporal, time, expected):
        assert temporal.delete_timestamptz(time) == expected

    @pytest.mark.parametrize(
        "temporal, instant, interpolation, expected",
        [
            (tii, TIntInst("1@2019-09-02"), "Step", TIntSeq("[1@2019-09-01, 1@2019-09-02]")),
            (
                tids,
                TIntInst("1@2019-09-03"),
                "Discrete",
                TIntSeq("{1@2019-09-01, 2@2019-09-02, 1@2019-09-03}"),
            ),
            (
                tis,
                TIntInst("1@2019-09-03"),
                "Step",
                TIntSeq("[1@2019-09-01, 2@2019-09-02, 1@2019-09-03]"),
            ),
            (
                tiss,
                TIntInst("1@2019-09-06"),
                "Step",
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-06]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_append_instant(self, temporal, instant, interpolation, expected):
        assert temporal.append_tinstant(instant, interpolation) == expected

    @pytest.mark.parametrize(
        "temporal, sequence, expected",
        [
            (
                tids,
                TIntSeq("{1@2019-09-03}"),
                TIntSeq("{1@2019-09-01, 2@2019-09-02, 1@2019-09-03}"),
            ),
            (
                tis,
                TIntSeq("[1@2019-09-03]"),
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02], [1@2019-09-03]}"),
            ),
            (
                tiss,
                TIntSeq("[1@2019-09-06]"),
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05],[1@2019-09-06]}"),
            ),
        ],
        ids=["Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_append_sequence(self, temporal, sequence, expected):
        assert temporal.append_tsequence(sequence) == expected


class TestTIntMathematicalOperations(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")
    tintarg = TIntSeq("[2@2019-09-01, 1@2019-09-02, 1@2019-09-03]")

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, tintarg, TIntInst("3@2019-09-01")),
            (tids, tintarg, TIntSeq("{3@2019-09-01, 3@2019-09-02}")),
            (tis, tintarg, TIntSeq("[3@2019-09-01, 3@2019-09-02]")),
            (
                tiss,
                tintarg,
                TIntSeqSet("{[3@2019-09-01, 3@2019-09-02],[2@2019-09-03]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_add_temporal(self, temporal, argument, expected):
        assert temporal.t_add(argument) == expected
        assert temporal + argument == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, TIntInst("2@2019-09-01")),
            (tids, 1, TIntSeq("{2@2019-09-01, 3@2019-09-02}")),
            (tis, 1, TIntSeq("[2@2019-09-01, 3@2019-09-02]")),
            (
                tiss,
                1,
                TIntSeqSet("{[2@2019-09-01, 3@2019-09-02],[2@2019-09-03, 2@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_add_int_float(self, temporal, argument, expected):
        assert temporal.t_add(argument) == expected
        assert (temporal + argument) == expected
        assert (argument + temporal) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, tintarg, TIntInst("-1@2019-09-01")),
            (tids, tintarg, TIntSeq("{-1@2019-09-01, 1@2019-09-02}")),
            (tis, tintarg, TIntSeq("[-1@2019-09-01, 1@2019-09-02]")),
            (
                tiss,
                tintarg,
                TIntSeqSet("{[-1@2019-09-01, 1@2019-09-02],[0@2019-09-03]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_sub_temporal(self, temporal, argument, expected):
        assert temporal.t_sub(argument) == expected
        assert temporal - argument == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, TIntInst("0@2019-09-01")),
            (tids, 1, TIntSeq("{0@2019-09-01, 1@2019-09-02}")),
            (tis, 1, TIntSeq("[0@2019-09-01, 1@2019-09-02]")),
            (
                tiss,
                1,
                TIntSeqSet("{[0@2019-09-01, 1@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_sub_int_float(self, temporal, argument, expected):
        assert temporal.t_sub(argument) == expected
        assert TInt.t_sub(argument, temporal) == expected.t_mul(-1)
        assert (temporal - argument) == expected
        assert (argument - temporal) == expected.t_mul(-1)

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, tintarg, TIntInst("2@2019-09-01")),
            (tids, tintarg, TIntSeq("{2@2019-09-01, 2@2019-09-02}")),
            (tis, tintarg, TIntSeq("[2@2019-09-01, 2@2019-09-02]")),
            (
                tiss,
                tintarg,
                TIntSeqSet("{[2@2019-09-01, 2@2019-09-02],[1@2019-09-03]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_mul_temporal(self, temporal, argument, expected):
        assert temporal.t_mul(argument) == expected
        assert temporal * argument == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 0, TInt.from_base_temp(0, tii)),
            (tids, 0, TInt.from_base_temp(0, tids)),
            (tis, 0, TInt.from_base_temp(0, tis)),
            (tiss, 0, TInt.from_base_temp(0, tiss)),
            (tii, 1, tii),
            (tids, 1, tids),
            (tis, 1, tis),
            (tiss, 1, tiss),
            (tii, 2, TIntInst("2@2019-09-01")),
            (tids, 2, TIntSeq("{2@2019-09-01, 4@2019-09-02}")),
            (tis, 2, TIntSeq("[2@2019-09-01, 4@2019-09-02]")),
            (
                tiss,
                2,
                TIntSeqSet("{[2@2019-09-01, 4@2019-09-02],[2@2019-09-03, 2@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant 0",
            "Discrete Sequence 0",
            "Sequence 0",
            "SequenceSet 0",
            "Instant 1",
            "Discrete Sequence 1",
            "Sequence 1",
            "SequenceSet 1",
            "Instant 2",
            "Discrete Sequence 2",
            "Sequence 2",
            "SequenceSet 2",
        ],
    )
    def test_temporal_mul_int_float(self, temporal, argument, expected):
        assert temporal.t_mul(argument) == expected
        assert (temporal * argument) == expected
        assert (argument * temporal) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, tintarg, TIntInst("0@2019-09-01")),
            (tids, tintarg, TIntSeq("{0@2019-09-01, 2@2019-09-02}")),
            (tis, tintarg, TIntSeq("[0@2019-09-01, 2@2019-09-02]")),
            (
                tiss,
                tintarg,
                TIntSeqSet("{[0@2019-09-01, 2@2019-09-02],[1@2019-09-03]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_div_temporal(self, temporal, argument, expected):
        assert temporal.t_div(argument) == expected
        assert temporal / argument == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, tii),
            (tids, 1, tids),
            (tis, 1, tis),
            (tiss, 1, tiss),
            (tii, 2, TIntInst("0@2019-09-01")),
            (tids, 2, TIntSeq("{0@2019-09-01, 1@2019-09-02}")),
            (tis, 2, TIntSeq("[0@2019-09-01, 1@2019-09-02]")),
            (
                tiss,
                2,
                TIntSeqSet("{[0@2019-09-01, 1@2019-09-02],[0@2019-09-03, 0@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant 1",
            "Discrete Sequence 1",
            "Sequence 1",
            "SequenceSet 1",
            "Instant 2",
            "Discrete Sequence 2",
            "Sequence 2",
            "SequenceSet 2",
        ],
    )
    def test_temporal_div_int_float(self, temporal, argument, expected):
        assert temporal.t_div(argument) == expected
        assert (temporal / argument) == expected

    @pytest.mark.parametrize(
        "temporal",
        [tii, tids, tis, tiss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_abs(self, temporal):
        assert temporal.abs() == temporal
        assert temporal.t_mul(-1).abs() == temporal

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, None),
            (tids, TIntSeq("{1@2019-09-01, 1@2019-09-02}")),
            (tis, TIntSeq("[1@2019-09-01, 1@2019-09-02)")),
            (
                tiss,
                TIntSeqSet("{[1@2019-09-01, 1@2019-09-02),[0@2019-09-03, 0@2019-09-05)}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_delta_value(self, temporal, expected):
        if expected is None:
            assert temporal.delta_value() is None
        else:
            assert temporal.delta_value() == expected


class TestTIntRestrictors(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    timestamp = datetime(2019, 9, 1)
    timestamp_set = TsTzSet("{2019-09-01, 2019-09-03}")
    tstzspan = TsTzSpan("[2019-09-01, 2019-09-02]")
    tstzspan_set = TsTzSpanSet("{[2019-09-01, 2019-09-02],[2019-09-03, 2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, kind, restrictor, expected",
        [
            (tii, "timestamptz", timestamp, TIntInst("1@2019-09-01")),
            (tii, "tstzset", timestamp_set, TIntInst("1@2019-09-01")),
            (tii, "tstzspan", tstzspan, TIntInst("1@2019-09-01")),
            (tii, "tstzspanset", tstzspan_set, TIntInst("1@2019-09-01")),
            (tids, "timestamptz", timestamp, TIntSeq("{1@2019-09-01}")),
            (tids, "tstzset", timestamp_set, TIntSeq("{1@2019-09-01}")),
            (tids, "tstzspan", tstzspan, TIntSeq("{1@2019-09-01, 2@2019-09-02}")),
            (tids, "tstzspanset", tstzspan_set, TIntSeq("{1@2019-09-01, 2@2019-09-02}")),
            (tis, "timestamptz", timestamp, TIntSeq("[1@2019-09-01]")),
            (tis, "tstzset", timestamp_set, TIntSeq("{1@2019-09-01}")),
            (tis, "tstzspan", tstzspan, TIntSeq("[1@2019-09-01, 2@2019-09-02]")),
            (tis, "tstzspanset", tstzspan_set, TIntSeq("[1@2019-09-01, 2@2019-09-02]")),
            (tiss, "timestamptz", timestamp, TIntSeq("[1@2019-09-01]")),
            (tiss, "tstzset", timestamp_set, TIntSeq("{1@2019-09-01, 1@2019-09-03}")),
            (tiss, "tstzspan", tstzspan, TIntSeqSet("{[1@2019-09-01, 2@2019-09-02]}")),
            (
                tiss,
                "tstzspanset",
                tstzspan_set,
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=[
            "Instant-Timestamp",
            "Instant-TsTzSet",
            "Instant-TsTzSpan",
            "Instant-TsTzSpanSet",
            "Discrete Sequence-Timestamp",
            "Discrete Sequence-TsTzSet",
            "Discrete Sequence-TsTzSpan",
            "Discrete Sequence-TsTzSpanSet",
            "Sequence-Timestamp",
            "Sequence-TsTzSet",
            "Sequence-TsTzSpan",
            "Sequence-TsTzSpanSet",
            "SequenceSet-Timestamp",
            "SequenceSet-TsTzSet",
            "SequenceSet-TsTzSpan",
            "SequenceSet-TsTzSpanSet",
        ],
    )
    def test_at_time(self, temporal, kind, restrictor, expected):
        assert getattr(temporal, "at_" + kind)(restrictor) == expected

    @pytest.mark.parametrize(
        "temporal, kind, restrictor, expected",
        [
            (tii, "value", 1, TIntInst("1@2019-09-01")),
            (tii, "value", 2, None),
            (tii, "values", IntSet(elements=[1, 2]), tii),
            (
                tii,
                "span",
                IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                TIntInst("1@2019-09-01"),
            ),
            (
                tii,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
                TIntInst("1@2019-09-01"),
            ),
            (tids, "value", 1, TIntSeq("{1@2019-09-01}")),
            (tids, "value", 2, TIntSeq("{2@2019-09-02}")),
            (tids, "values", IntSet(elements=[1, 2]), tids),
            (
                tids,
                "span",
                IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                TIntSeq("{1@2019-09-01}"),
            ),
            (
                tids,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
                tids,
            ),
            (tis, "value", 1, TIntSeq("[1@2019-09-01, 1@2019-09-02)")),
            (tis, "value", 2, TIntSeq("[2@2019-09-02]")),
            (tis, "values", IntSet(elements=[1, 2]), tis),
            (
                tis,
                "span",
                IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                TIntSeq("[1@2019-09-01, 1@2019-09-02)"),
            ),
            (
                tis,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
                TIntSeqSet("{[1@2019-09-01, 2@2019-09-02]}"),
            ),
            (
                tiss,
                "value",
                1,
                TIntSeqSet("{[1@2019-09-01, 1@2019-09-02),[1@2019-09-03, 1@2019-09-05]}"),
            ),
            (tiss, "value", 2, TIntSeqSet("{[2@2019-09-02]}")),
            (tiss, "values", IntSet(elements=[1, 2]), tiss),
            (
                tiss,
                "span",
                IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                TIntSeqSet("{[1@2019-09-01, 1@2019-09-02),[1@2019-09-03, 1@2019-09-05]}"),
            ),
            (
                tiss,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
                tiss,
            ),
        ],
        ids=[
            "Instant-1",
            "Instant-2",
            "Instant-Set",
            "Instant-Span",
            "Instant-SpanSet",
            "Discrete Sequence-1",
            "Discrete Sequence-2",
            "Discrete Sequence-Set",
            "Discrete Sequence-Span",
            "Discrete Sequence-SpanSet",
            "Sequence-1",
            "Sequence-2",
            "Sequence-Set",
            "Sequence-Span",
            "Sequence-SpanSet",
            "SequenceSet-1",
            "SequenceSet-2",
            "SequenceSet-Set",
            "SequenceSet-Span",
            "SequenceSet-SpanSet",
        ],
    )
    def test_at_values(self, temporal, kind, restrictor, expected):
        assert getattr(temporal, "at_" + kind)(restrictor) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TIntInst("1@2019-09-01")),
            (tids, TIntSeq("{1@2019-09-01}")),
            (tis, TIntSeqSet("{[1@2019-09-01, 1@2019-09-02)}")),
            (
                tiss,
                TIntSeqSet("{[1@2019-09-01, 1@2019-09-02),[1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_at_min(self, temporal, expected):
        assert temporal.at_min() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TIntInst("1@2019-09-01")),
            (tids, TIntSeq("{2@2019-09-02}")),
            (tis, TIntSeqSet("{[2@2019-09-02]}")),
            (tiss, TIntSeqSet("{[2@2019-09-02]}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_at_max(self, temporal, expected):
        assert temporal.at_max() == expected

    @pytest.mark.parametrize(
        "temporal, kind, restrictor, expected",
        [
            (tii, "timestamptz", timestamp, None),
            (tii, "tstzset", timestamp_set, None),
            (tii, "tstzspan", tstzspan, None),
            (tii, "tstzspanset", tstzspan_set, None),
            (tids, "timestamptz", timestamp, TIntSeq("{2@2019-09-02}")),
            (tids, "tstzset", timestamp_set, TIntSeq("{2@2019-09-02}")),
            (tids, "tstzspan", tstzspan, None),
            (tids, "tstzspanset", tstzspan_set, None),
            (tis, "timestamptz", timestamp, TIntSeqSet("{(1@2019-09-01, 2@2019-09-02]}")),
            (tis, "tstzset", timestamp_set, TIntSeqSet("{(1@2019-09-01, 2@2019-09-02]}")),
            (tis, "tstzspan", tstzspan, None),
            (tis, "tstzspanset", tstzspan_set, None),
            (
                tiss,
                "timestamptz",
                timestamp,
                TIntSeqSet("{(1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}"),
            ),
            (
                tiss,
                "tstzset",
                timestamp_set,
                TIntSeqSet("{(1@2019-09-01, 2@2019-09-02],(1@2019-09-03, 1@2019-09-05]}"),
            ),
            (tiss, "tstzspan", tstzspan, TIntSeqSet("{[1@2019-09-03, 1@2019-09-05]}")),
            (tiss, "tstzspanset", tstzspan_set, None),
        ],
        ids=[
            "Instant-Timestamp",
            "Instant-TsTzSet",
            "Instant-TsTzSpan",
            "Instant-TsTzSpanSet",
            "Discrete Sequence-Timestamp",
            "Discrete Sequence-TsTzSet",
            "Discrete Sequence-TsTzSpan",
            "Discrete Sequence-TsTzSpanSet",
            "Sequence-Timestamp",
            "Sequence-TsTzSet",
            "Sequence-TsTzSpan",
            "Sequence-TsTzSpanSet",
            "SequenceSet-Timestamp",
            "SequenceSet-TsTzSet",
            "SequenceSet-TsTzSpan",
            "SequenceSet-TsTzSpanSet",
        ],
    )
    def test_minus_time(self, temporal, kind, restrictor, expected):
        assert getattr(temporal, "minus_" + kind)(restrictor) == expected

    @pytest.mark.parametrize(
        "temporal, kind, restrictor, expected",
        [
            (tii, "value", 1, None),
            (tii, "value", 2, TIntInst("1@2019-09-01")),
            (tii, "values", IntSet(elements=[1, 2]), None),
            (tii, "span", IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True), None),
            (
                tii,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
                None,
            ),
            (tids, "value", 1, TIntSeq("{2@2019-09-02}")),
            (tids, "value", 2, TIntSeq("{1@2019-09-01}")),
            (tids, "values", IntSet(elements=[1, 2]), None),
            (
                tids,
                "span",
                IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                TIntSeq("{2@2019-09-02}"),
            ),
            (
                tids,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
                None,
            ),
            (tis, "value", 1, TIntSeqSet("{[2@2019-09-02]}")),
            (tis, "value", 2, TIntSeqSet("{[1@2019-09-01, 1@2019-09-02)}")),
            (tis, "values", IntSet(elements=[1, 2]), None),
            (
                tis,
                "span",
                IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                TIntSeqSet("{[2@2019-09-02]}"),
            ),
            (
                tis,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
                None,
            ),
            (tiss, "value", 1, TIntSeqSet("{[2@2019-09-02]}")),
            (
                tiss,
                "value",
                2,
                TIntSeqSet("{[1@2019-09-01, 1@2019-09-02),[1@2019-09-03, 1@2019-09-05]}"),
            ),
            (tiss, "values", IntSet(elements=[1, 2]), None),
            (
                tis,
                "span",
                IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                TIntSeqSet("{[2@2019-09-02]}"),
            ),
            (
                tiss,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
                None,
            ),
        ],
        ids=[
            "Instant-1",
            "Instant-2",
            "Instant-Set",
            "Instant-Span",
            "Instant-SpanSet",
            "Discrete Sequence-1",
            "Discrete Sequence-2",
            "Discrete Sequence-Set",
            "Discrete Sequence-Span",
            "Discrete Sequence-SpanSet",
            "Sequence-1",
            "Sequence-2",
            "Sequence-Set",
            "Sequence-Span",
            "Sequence-SpanSet",
            "SequenceSet-1",
            "SequenceSet-2",
            "SequenceSet-Set",
            "SequenceSet-Span",
            "SequenceSet-SpanSet",
        ],
    )
    def test_minus_values(self, temporal, kind, restrictor, expected):
        if expected is None:
            assert getattr(temporal, "minus_" + kind)(restrictor) is None
        else:
            assert getattr(temporal, "minus_" + kind)(restrictor) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, None),
            (tids, TIntSeq("{1@2019-09-01}")),
            (tis, TIntSeq("[1@2019-09-01, 1@2019-09-02)")),
            (
                tiss,
                TIntSeqSet("{[1@2019-09-01, 1@2019-09-02),[1@2019-09-03, 1@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_minus_max(self, temporal, expected):
        assert temporal.minus_max() == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, None),
            (tids, TIntSeq("{2@2019-09-02}")),
            (tis, TIntSeq("[2@2019-09-02]")),
            (tiss, TIntSeqSet("{[2@2019-09-02]}")),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_minus_min(self, temporal, expected):
        assert temporal.minus_min() == expected

    @pytest.mark.parametrize(
        "temporal, kind, restrictor",
        [
            (tii, "timestamptz", timestamp),
            (tii, "tstzset", timestamp_set),
            (tii, "tstzspan", tstzspan),
            (tii, "tstzspanset", tstzspan_set),
            (tii, "value", 1),
            (tii, "value", 2),
            (tii, "values", IntSet(elements=[1, 2])),
            (tii, "span", IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True)),
            (
                tii,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
            ),
            (tids, "timestamptz", timestamp),
            (tids, "tstzset", timestamp_set),
            (tids, "tstzspan", tstzspan),
            (tids, "tstzspanset", tstzspan_set),
            (tids, "value", 1),
            (tids, "value", 2),
            (tids, "values", IntSet(elements=[1, 2])),
            (tids, "span", IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True)),
            (
                tids,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
            ),
            (tis, "timestamptz", timestamp),
            (tis, "tstzset", timestamp_set),
            (tis, "tstzspan", tstzspan),
            (tis, "tstzspanset", tstzspan_set),
            (tis, "value", 1),
            (tis, "value", 2),
            (tis, "values", IntSet(elements=[1, 2])),
            (tis, "span", IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True)),
            (
                tis,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
            ),
            (tiss, "timestamptz", timestamp),
            (tiss, "tstzset", timestamp_set),
            (tiss, "tstzspan", tstzspan),
            (tiss, "tstzspanset", tstzspan_set),
            (tiss, "value", 1),
            (tiss, "value", 2),
            (tiss, "values", IntSet(elements=[1, 2])),
            (tiss, "span", IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True)),
            (
                tiss,
                "spanset",
                IntSpanSet(
                    span_list=[
                        IntSpan(lower=1, upper=1, lower_inc=True, upper_inc=True),
                        IntSpan(lower=2, upper=2, lower_inc=True, upper_inc=True),
                    ]
                ),
            ),
        ],
        ids=[
            "Instant-Timestamp",
            "Instant-TsTzSet",
            "Instant-TsTzSpan",
            "Instant-TsTzSpanSet",
            "Instant-1",
            "Instant-2",
            "Instant-Set",
            "Instant-Span",
            "Instant-SpanSet",
            "Discrete Sequence-Timestamp",
            "Discrete Sequence-TsTzSet",
            "Discrete Sequence-TsTzSpan",
            "Discrete Sequence-TsTzSpanSet",
            "Discrete Sequence-1",
            "Discrete Sequence-2",
            "Discrete Sequence-Set",
            "Discrete Sequence-Span",
            "Discrete Sequence-SpanSet",
            "Sequence-Timestamp",
            "Sequence-TsTzSet",
            "Sequence-TsTzSpan",
            "Sequence-TsTzSpanSet",
            "Sequence-1",
            "Sequence-2",
            "Sequence-Set",
            "Sequence-Span",
            "Sequence-SpanSet",
            "SequenceSet-Timestamp",
            "SequenceSet-TsTzSet",
            "SequenceSet-TsTzSpan",
            "SequenceSet-TsTzSpanSet",
            "SequenceSet-1",
            "SequenceSet-2",
            "SequenceSet-Set",
            "SequenceSet-Span",
            "SequenceSet-SpanSet",
        ],
    )
    def test_at_minus(self, temporal, kind, restrictor):
        at = getattr(temporal, "at_" + kind)(restrictor)
        minus = getattr(temporal, "minus_" + kind)(restrictor)
        assert TInt.merge_array([r for r in (at, minus) if r is not None]) == temporal

    @pytest.mark.parametrize(
        "temporal",
        [tii, tids, tis, tiss],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_at_minus_min_max(self, temporal):
        assert temporal.at_min().merge(temporal.minus_min()) == temporal
        assert temporal.at_max().merge(temporal.minus_max()) == temporal


class TestTIntTopologicalFunctions(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02], [1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-09-02"), False),
            (tii, TIntInst("2@2019-09-01"), True),
            (tids, TIntInst("1@2019-09-03"), False),
            (tids, TIntInst("3@2019-09-02"), True),
            (tis, TIntInst("1@2019-09-03"), False),
            (tis, TIntInst("3@2019-09-02"), True),
            (tiss, TIntInst("1@2019-09-08"), False),
            (tiss, TIntInst("3@2019-09-02"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_adjacent(self, temporal, argument, expected):
        assert temporal.adjacent(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-09-02"), False),
            (tii, TIntSeq("(1@2019-09-01, 2@2019-09-02]"), True),
            (tids, TIntInst("1@2019-09-03"), False),
            (tids, TIntSeq("(1@2019-09-02, 2@2019-09-03]"), True),
            (tis, TIntInst("1@2019-09-03"), False),
            (tis, TIntSeq("(1@2019-09-02, 2@2019-09-03]"), True),
            (tiss, TIntInst("1@2019-09-08"), False),
            (tiss, TIntSeq("(1@2019-09-05, 2@2019-09-06]"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_temporally_adjacent(self, temporal, argument, expected):
        assert temporal.adjacent(argument.to_tstzspan()) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-09-02"), False),
            (tii, TIntSeq("[1@2019-09-01,2@2019-09-02]"), True),
            (tids, TIntInst("1@2019-09-02"), False),
            (tids, TIntSeq("[1@2019-09-01,2@2019-09-02]"), True),
            (tis, TIntInst("1@2019-09-02"), False),
            (tis, TIntSeq("[1@2019-09-01,2@2019-09-05]"), True),
            (tiss, TIntInst("1@2019-09-02"), False),
            (tiss, TIntSeq("[1@2019-09-01,2@2019-09-05]"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_contained_in_contains(self, temporal, argument, expected):
        assert temporal.contained(argument) == expected
        assert argument.contains(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-09-02"), False),
            (tii, TIntSeq("[1@2019-09-01,2@2019-09-02]"), True),
            (tids, TIntInst("1@2019-09-02"), False),
            (tids, TIntSeq("[1@2019-09-01,2@2019-09-02]"), True),
            (tis, TIntInst("1@2019-09-02"), False),
            (tis, TIntSeq("[1@2019-09-01,2@2019-09-05]"), True),
            (tiss, TIntInst("1@2019-09-02"), False),
            (tiss, TIntSeq("[1@2019-09-01,2@2019-09-05]"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_temporally_contained_in_contains(self, temporal, argument, expected):
        assert temporal.contained(argument.to_tstzspan()) == expected
        assert argument.contains(temporal.to_tstzspan()) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-09-02"), False),
            (tii, TIntSeq("[1@2019-09-01]"), True),
            (tids, TIntInst("3@2019-09-02"), False),
            (tids, TIntSeq("[1@2019-09-01,2@2019-09-02]"), True),
            (tis, TIntInst("3@2019-09-02"), False),
            (tis, TIntSeq("[1@2019-09-01,2@2019-09-02]"), True),
            (tiss, TIntInst("3@2019-09-02"), False),
            (tiss, TIntSeq("[1@2019-09-01,2@2019-09-05]"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_overlaps_is_same(self, temporal, argument, expected):
        assert temporal.overlaps(argument) == expected
        assert temporal.same(argument) == expected


class TestTIntPositionFunctions(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02], [1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-09-01"), False),
            (tii, TIntInst("1@2019-10-01"), True),
            (tids, TIntInst("1@2019-09-01"), False),
            (tids, TIntInst("1@2019-10-01"), True),
            (tis, TIntInst("1@2019-09-01"), False),
            (tis, TIntInst("1@2019-10-01"), True),
            (tiss, TIntInst("1@2019-09-01"), False),
            (tiss, TIntInst("1@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_before_after(self, temporal, argument, expected):
        assert temporal.before(argument) == expected
        assert argument.after(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-08-01"), False),
            (tii, TIntInst("1@2019-10-01"), True),
            (tids, TIntInst("1@2019-08-01"), False),
            (tids, TIntInst("1@2019-10-01"), True),
            (tis, TIntInst("1@2019-08-01"), False),
            (tis, TIntInst("1@2019-10-01"), True),
            (tiss, TIntInst("1@2019-08-01"), False),
            (tiss, TIntInst("1@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_over_or_before(self, temporal, argument, expected):
        assert temporal.overbefore(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-10-01"), False),
            (tii, TIntInst("1@2019-09-01"), True),
            (tids, TIntInst("1@2019-10-01"), False),
            (tids, TIntInst("1@2019-09-01"), True),
            (tis, TIntInst("1@2019-10-01"), False),
            (tis, TIntInst("1@2019-09-01"), True),
            (tiss, TIntInst("1@2019-10-01"), False),
            (tiss, TIntInst("1@2019-09-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_over_or_after(self, temporal, argument, expected):
        assert temporal.overafter(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("1@2019-09-01"), False),
            (tii, TIntInst("3@2019-10-01"), True),
            (tids, TIntInst("1@2019-09-01"), False),
            (tids, TIntInst("3@2019-10-01"), True),
            (tis, TIntInst("1@2019-09-01"), False),
            (tis, TIntInst("3@2019-10-01"), True),
            (tiss, TIntInst("1@2019-09-01"), False),
            (tiss, TIntInst("3@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_left_right(self, temporal, argument, expected):
        assert temporal.left(argument) == expected
        assert argument.right(temporal) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("0@2019-09-01"), False),
            (tii, TIntInst("3@2019-10-01"), True),
            (tids, TIntInst("1@2019-09-01"), False),
            (tids, TIntInst("3@2019-10-01"), True),
            (tis, TIntInst("1@2019-09-01"), False),
            (tis, TIntInst("3@2019-10-01"), True),
            (tiss, TIntInst("1@2019-09-01"), False),
            (tiss, TIntInst("3@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_over_or_left(self, temporal, argument, expected):
        assert temporal.overleft(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("0@2019-09-01"), False),
            (tii, TIntInst("3@2019-10-01"), True),
            (tids, TIntInst("0@2019-09-01"), False),
            (tids, TIntInst("3@2019-10-01"), True),
            (tis, TIntInst("0@2019-09-01"), False),
            (tis, TIntInst("3@2019-10-01"), True),
            (tiss, TIntInst("0@2019-09-01"), False),
            (tiss, TIntInst("3@2019-10-01"), True),
        ],
        ids=[
            "Instant False",
            "Instant True",
            "Discrete Sequence False",
            "Discrete Sequence True",
            "Sequence False",
            "Sequence True",
            "Sequence Set False",
            "Sequence Set True",
        ],
    )
    def test_is_over_or_right(self, temporal, argument, expected):
        assert argument.overright(temporal) == expected


class TestTIntSimilarityFunctions(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02], [1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("3@2019-09-02"), 2.0),
            (tids, TIntInst("3@2019-09-03"), 2.0),
            (tis, TIntInst("3@2019-09-03"), 2.0),
            (tiss, TIntInst("3@2019-09-08"), 2.0),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_frechet_distance(self, temporal, argument, expected):
        assert temporal.frechet_distance(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("3@2019-09-02"), 2.0),
            (tids, TIntInst("3@2019-09-03"), 3.0),
            (tis, TIntInst("3@2019-09-03"), 3.0),
            (tiss, TIntInst("3@2019-09-08"), 7.0),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_dyntimewarp_distance(self, temporal, argument, expected):
        assert temporal.dyn_time_warp_distance(argument) == expected

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, TIntInst("3@2019-09-02"), 2.0),
            (tids, TIntInst("3@2019-09-03"), 2.0),
            (tis, TIntInst("3@2019-09-03"), 2.0),
            (tiss, TIntInst("3@2019-09-08"), 2.0),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "Sequence Set"],
    )
    def test_hausdorff_distance(self, temporal, argument, expected):
        assert temporal.hausdorff_distance(argument) == expected


class TestTIntSplitOperations(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, [TIntInst("1@2019-09-01")]),
            (tids, [TIntSeq("{1@2019-09-01}"), TIntSeq("{2@2019-09-02}")]),
            (tis, [TIntSeq("[1@2019-09-01, 1@2019-09-02)"), TIntSeq("[2@2019-09-02]")]),
            (
                tiss,
                [
                    TIntSeqSet("{[1@2019-09-01, 1@2019-09-02),[1@2019-09-03, 1@2019-09-05]}"),
                    TIntSeq("[2@2019-09-02]"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_value_split(self, temporal, expected):
        fragments = [row.tnumber for row in temporal.value_split(2)]
        assert fragments == expected

    ## The PyMEOS function uses as default origin the initial timestamp of the
    ## temporal value while in MEOS the default origin is Monday Janury 3, 2000
    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, [TIntInst("1@2019-09-01")]),
            (tids, [TIntSeq("{1@2019-09-01,2@2019-09-02}")]),
            (tis, [TIntSeq("[1@2019-09-01, 2@2019-09-02]")]),
            (
                tiss,
                [
                    TIntSeqSet("{[1@2019-09-01, 2@2019-09-02]}"),
                    TIntSeqSet("{[1@2019-09-03, 1@2019-09-05)}"),
                    TIntSeqSet("{[1@2019-09-05]}"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_time_split(self, temporal, expected):
        fragments = [row.temp for row in temporal.time_split(timedelta(days=2), "2019-09-01")]
        assert fragments == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, [TIntInst("1@2019-09-01")]),
            (tids, [TIntSeq("{1@2019-09-01}"), TIntSeq("{2@2019-09-02}")]),
            (tis, [TIntSeq("[1@2019-09-01, 1@2019-09-02)"), TIntSeq("[2@2019-09-02]")]),
            (
                tiss,
                [
                    TIntSeqSet("{[1@2019-09-01, 1@2019-09-02)}"),
                    TIntSeqSet("{[1@2019-09-03, 1@2019-09-05)}"),
                    TIntSeqSet("{[1@2019-09-05]}"),
                    TIntSeqSet("{[2@2019-09-02]}"),
                ],
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_value_time_split(self, temporal, expected):
        fragments = [row.tnumber for row in temporal.value_time_split(2, timedelta(days=2), 0, "2019-09-01")]
        assert fragments == expected


class TestTIntComparisons(TestTInt):
    ti = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    other = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    def test_eq(self):
        _ = self.ti == self.other

    def test_ne(self):
        _ = self.ti != self.other

    def test_lt(self):
        _ = self.ti < self.other

    def test_le(self):
        _ = self.ti <= self.other

    def test_gt(self):
        _ = self.ti > self.other

    def test_ge(self):
        _ = self.ti >= self.other


class TestTIntEverAlwaysComparisons(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, True),
            (tii, 2, False),
            (tids, 1, False),
            (tids, 2, False),
            (tis, 1, False),
            (tis, 2, False),
            (tiss, 1, False),
            (tiss, 2, False),
        ],
        ids=[
            "Instant 1",
            "Instant 2",
            "Discrete Sequence 1",
            "Discrete Sequence 2",
            "Sequence 1",
            "Sequence 2",
            "SequenceSet 1",
            "SequenceSet 2",
        ],
    )
    def test_always_equal_ever_not_equal(self, temporal, argument, expected):
        assert temporal.a_equal(argument) == expected
        assert temporal.e_not_equal(argument) == not_(expected)

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, True),
            (tii, 2, False),
            (tids, 1, True),
            (tids, 2, True),
            (tis, 1, True),
            (tis, 2, True),
            (tiss, 1, True),
            (tiss, 2, True),
        ],
        ids=[
            "Instant 1",
            "Instant 2",
            "Discrete Sequence 1",
            "Discrete Sequence 2",
            "Sequence 1",
            "Sequence 2",
            "SequenceSet 1",
            "SequenceSet 2",
        ],
    )
    def test_ever_equal_always_not_equal(self, temporal, argument, expected):
        assert temporal.e_equal(argument) == expected
        assert temporal.a_not_equal(argument) == not_(expected)

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, False),
            (tii, 2, True),
            (tids, 1, False),
            (tids, 2, False),
            (tis, 1, False),
            (tis, 2, False),
            (tiss, 1, False),
            (tiss, 2, False),
        ],
        ids=[
            "Instant 1",
            "Instant 2",
            "Discrete Sequence 1",
            "Discrete Sequence 2",
            "Sequence 1",
            "Sequence 2",
            "SequenceSet 1",
            "SequenceSet 2",
        ],
    )
    def test_always_less_ever_greater_or_equal(self, temporal, argument, expected):
        assert temporal.a_less_than(argument) == expected
        assert temporal.e_greater_equal(argument) == not_(expected)

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, False),
            (tii, 2, True),
            (tids, 1, False),
            (tids, 2, True),
            (tis, 1, False),
            (tis, 2, True),
            (tiss, 1, False),
            (tiss, 2, True),
        ],
        ids=[
            "Instant 1",
            "Instant 2",
            "Discrete Sequence 1",
            "Discrete Sequence 2",
            "Sequence 1",
            "Sequence 2",
            "SequenceSet 1",
            "SequenceSet 2",
        ],
    )
    def test_ever_less_always_greater_or_equal(self, temporal, argument, expected):
        assert temporal.e_less_than(argument) == expected
        assert temporal.a_greater_equal(argument) == not_(expected)

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, True),
            (tii, 2, True),
            (tids, 1, False),
            (tids, 2, True),
            (tis, 1, False),
            (tis, 2, True),
            (tiss, 1, False),
            (tiss, 2, True),
        ],
        ids=[
            "Instant 1",
            "Instant 2",
            "Discrete Sequence 1",
            "Discrete Sequence 2",
            "Sequence 1",
            "Sequence 2",
            "SequenceSet 1",
            "SequenceSet 2",
        ],
    )
    def test_always_less_or_equal_ever_greater(self, temporal, argument, expected):
        assert temporal.a_less_equal(argument) == expected
        assert temporal.e_greater_than(argument) == not_(expected)

    @pytest.mark.parametrize(
        "temporal, argument, expected",
        [
            (tii, 1, True),
            (tii, 2, True),
            (tids, 1, True),
            (tids, 2, True),
            (tis, 1, True),
            (tis, 2, True),
            (tiss, 1, True),
            (tiss, 2, True),
        ],
        ids=[
            "Instant 1",
            "Instant 2",
            "Discrete Sequence 1",
            "Discrete Sequence 2",
            "Sequence 1",
            "Sequence 2",
            "SequenceSet 1",
            "SequenceSet 2",
        ],
    )
    def test_ever_less_or_equal_always_greater(self, temporal, argument, expected):
        assert temporal.e_less_equal(argument) == expected
        assert temporal.a_greater_than(argument) == not_(expected)


class TestTIntTemporalComparisons(TestTInt):
    tii = TIntInst("1@2019-09-01")
    tids = TIntSeq("{1@2019-09-01, 2@2019-09-02}")
    tis = TIntSeq("[1@2019-09-01, 2@2019-09-02]")
    tiss = TIntSeqSet("{[1@2019-09-01, 2@2019-09-02],[1@2019-09-03, 1@2019-09-05]}")
    argument = TIntSeq("[2@2019-09-01, 1@2019-09-02, 1@2019-09-03]")

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TBoolInst("False@2019-09-01")),
            (tids, TBoolSeq("{False@2019-09-01, False@2019-09-02}")),
            (tis, TBoolSeq("[False@2019-09-01, False@2019-09-02]")),
            (
                tiss,
                TBoolSeqSet("{[False@2019-09-01, False@2019-09-02],[True@2019-09-03]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_equal_temporal(self, temporal, expected):
        assert temporal.t_equal(self.argument) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TBoolInst("True@2019-09-01")),
            (tids, TBoolSeq("{True@2019-09-01, False@2019-09-02}")),
            (tis, TBoolSeq("[True@2019-09-01, False@2019-09-02]")),
            (
                tiss,
                TBoolSeqSet("{[True@2019-09-01, False@2019-09-02],[True@2019-09-03, True@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_equal_int(self, temporal, expected):
        assert temporal.t_equal(1) == expected

        assert temporal.t_equal(2) == expected.t_not()

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TBoolInst("True@2019-09-01")),
            (tids, TBoolSeq("{True@2019-09-01, True@2019-09-02}")),
            (tis, TBoolSeq("[True@2019-09-01, True@2019-09-02]")),
            (
                tiss,
                TBoolSeqSet("{[True@2019-09-01, True@2019-09-02],[False@2019-09-03]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_not_equal_temporal(self, temporal, expected):
        assert temporal.t_not_equal(self.argument) == expected

    @pytest.mark.parametrize(
        "temporal, expected",
        [
            (tii, TBoolInst("False@2019-09-01")),
            (tids, TBoolSeq("{False@2019-09-01, True@2019-09-02}")),
            (tis, TBoolSeq("[False@2019-09-01, True@2019-09-02]")),
            (
                tiss,
                TBoolSeqSet("{[False@2019-09-01, True@2019-09-02],[False@2019-09-03, False@2019-09-05]}"),
            ),
        ],
        ids=["Instant", "Discrete Sequence", "Sequence", "SequenceSet"],
    )
    def test_temporal_not_equal_int(self, temporal, expected):
        assert temporal.t_not_equal(1) == expected

        assert temporal.t_not_equal(2) == expected.t_not()
