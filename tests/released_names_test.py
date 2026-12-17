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

from datetime import datetime, timezone

import pytest

import pymeos
from pymeos import (
    STBox,
    TBoolSeq,
    TBox,
    TFloatInst,
    TFloatSeq,
    TGeogPointInst,
    TGeogPointSeq,
    TGeomPointInst,
    TGeomPointSeq,
    TGeomPointSeqSet,
    TIntSeq,
    TsTzSpan,
)
from tests.conftest import TestPyMEOS

# Each name PyMEOS 1.3.0 gave a member of a temporal class or of a box, the name it has now,
# a value of a class that answers it, and what 1.3.0 answered for it in the time zone of the
# tests, UTC
CASES = [
    (TBoolSeq("[t@2019-09-01, f@2019-09-02]"), "temporal_not", "t_not", TBoolSeq("[f@2019-09-01, t@2019-09-02]")),
    (TBoolSeq("[t@2019-09-01, f@2019-09-02]"), "bounding_box", "to_tstzspan", TsTzSpan("[2019-09-01, 2019-09-02]")),
    (TBoolSeq("[t@2019-09-01, f@2019-09-02]"), "timespan", "to_tstzspan", TsTzSpan("[2019-09-01, 2019-09-02]")),
    (
        TBoolSeq("[t@2019-09-01, f@2019-09-02]"),
        "start_timestamp",
        "start_timestamptz",
        datetime(2019, 9, 1, tzinfo=timezone.utc),
    ),
    (
        TBoolSeq("[t@2019-09-01, f@2019-09-02]"),
        "end_timestamp",
        "end_timestamptz",
        datetime(2019, 9, 2, tzinfo=timezone.utc),
    ),
    (
        TIntSeq("[1@2019-09-01, 2@2019-09-02]"),
        "bounding_box",
        "to_tbox",
        TBox("TBOXINT XT([1, 3),[2019-09-01, 2019-09-02])"),
    ),
    (TIntSeq("[1@2019-09-01, 2@2019-09-02]"), "to_intspan", "to_span", None),
    (TIntSeq("[1@2019-09-01, 2@2019-09-02]"), "value_spans", "valuespans", None),
    (TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-02]"), "time_weighted_average", "tw_avg", 2.0),
    (TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-02]"), "to_floatrange", "to_span", None),
    (TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-02]"), "value_spans", "valuespans", None),
    (TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-02]"), "to_degrees", "degrees", None),
    (TFloatSeq("[1.5@2019-09-01, 2.5@2019-09-02]"), "to_radians", "radians", None),
    (
        TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 3)@2019-09-02]"),
        "bounding_box",
        "to_stbox",
        STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"),
    ),
    (TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 3)@2019-09-02]"), "x", "get_x", None),
    (TGeomPointSeq("[Point(1 1)@2019-09-01, Point(2 3)@2019-09-02]"), "y", "get_y", None),
    (TGeomPointSeq("[Point(1 1 1)@2019-09-01, Point(2 3 4)@2019-09-02]"), "z", "get_z", None),
    (TGeogPointSeq("[Point(1 1)@2019-09-01, Point(2 3)@2019-09-02]"), "bounding_box", "to_stbox", None),
    (STBox("GEODSTBOX ZT(((1,1,1),(2,3,4)),[2019-09-01, 2019-09-02])"), "geodetic", "is_geodetic", True),
    (STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"), "has_xy", "has_x", True),
    (STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"), "quad_split_flat", "quad_split", None),
    (STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"), "xmin", "x_min", 1.0),
    (STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"), "xmax", "x_max", 2.0),
    (STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"), "ymin", "y_min", 1.0),
    (STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"), "ymax", "y_max", 3.0),
    (STBox("STBOX ZT(((1,1,1),(2,3,4)),[2019-09-01, 2019-09-02])"), "zmin", "z_min", 1.0),
    (STBox("STBOX ZT(((1,1,1),(2,3,4)),[2019-09-01, 2019-09-02])"), "zmax", "z_max", 4.0),
    (
        STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"),
        "tmin",
        "t_min",
        datetime(2019, 9, 1, tzinfo=timezone.utc),
    ),
    (
        STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"),
        "tmax",
        "t_max",
        datetime(2019, 9, 2, tzinfo=timezone.utc),
    ),
    (STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02])"), "tmin_inc", "t_min_inc", True),
    (STBox("STBOX XT(((1,1),(2,3)),[2019-09-01, 2019-09-02))"), "tmax_inc", "t_max_inc", False),
    (TBox("TBOXFLOAT XT([1.5, 2.5),[2019-09-01, 2019-09-02])"), "xmin", "x_min", 1.5),
    (TBox("TBOXFLOAT XT([1.5, 2.5),[2019-09-01, 2019-09-02])"), "xmax", "x_max", 2.5),
    (TBox("TBOXFLOAT XT([1.5, 2.5),[2019-09-01, 2019-09-02])"), "xmin_inc", "x_min_inc", True),
    (TBox("TBOXFLOAT XT([1.5, 2.5),[2019-09-01, 2019-09-02])"), "xmax_inc", "x_max_inc", False),
    (
        TBox("TBOXFLOAT XT([1.5, 2.5),[2019-09-01, 2019-09-02])"),
        "tmin",
        "t_min",
        datetime(2019, 9, 1, tzinfo=timezone.utc),
    ),
    (
        TBox("TBOXFLOAT XT([1.5, 2.5),[2019-09-01, 2019-09-02])"),
        "tmax",
        "t_max",
        datetime(2019, 9, 2, tzinfo=timezone.utc),
    ),
    (TBox("TBOXFLOAT XT([1.5, 2.5),[2019-09-01, 2019-09-02])"), "tmin_inc", "t_min_inc", True),
    (TBox("TBOXFLOAT XT([1.5, 2.5),[2019-09-01, 2019-09-02))"), "tmax_inc", "t_max_inc", False),
]
IDS = [f"{type(v).__name__}.{old}" for v, old, _n, _a in CASES]


class TestReleasedNames(TestPyMEOS):
    @pytest.mark.parametrize("value, old, new, released", CASES, ids=IDS)
    def test_released_name(self, value, old, new, released):
        # The name answers what its successor answers, as #test_wkb_deprecated_aliases reads
        # the former names of the binary forms, and warns; where 1.3.0's answer is stated,
        # it is that answer
        with pytest.warns(DeprecationWarning, match=f"{old} is deprecated, use {new}"):
            answer = getattr(value, old)()
        assert answer == getattr(value, new)()
        if released is not None:
            assert answer == released

    # The abstract temporal points of 1.3.0, a value each admits and a class it does not
    POINTS = [
        ("TPointInst", "TInstant", TGeomPointInst("POINT(1 1)@2019-09-01"), TGeogPointSeq),
        ("TPointInst", "TInstant", TGeogPointInst("POINT(1 1)@2019-09-01"), TFloatInst),
        ("TPointSeq", "TSequence", TGeomPointSeq("[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02]"), TFloatSeq),
        ("TPointSeq", "TSequence", TGeogPointSeq("[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02]"), TGeomPointInst),
        (
            "TPointSeqSet",
            "TSequenceSet",
            TGeomPointSeqSet("{[POINT(1 1)@2019-09-01, POINT(2 2)@2019-09-02]}"),
            TGeomPointSeq,
        ),
    ]

    @pytest.mark.parametrize(
        "old, subtype, value, other", POINTS, ids=[f"{p[0]}-{type(p[2]).__name__}" for p in POINTS]
    )
    def test_released_point_class(self, old, subtype, value, other):
        # The class admits the points of its subtype, of either kind, and no other value,
        # and warns naming the classes that state it now, as #test_released_name reads a
        # released member
        with pytest.warns(DeprecationWarning, match=f"{old} is deprecated, use TPoint and {subtype}"):
            cls = getattr(pymeos, old)
        assert isinstance(value, cls)
        assert issubclass(type(value), cls)
        assert not issubclass(other, cls)
