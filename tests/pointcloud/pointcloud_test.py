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

from pymeos_cffi.functions import _ffi

from pymeos import PCPatch, PCPoint, PCSchema
from tests.conftest import TestPyMEOS

# The pcpoint of pcid 1 holding X=1 Y=2 Z=3 and the pcpatch of pcid 1 holding the points
# (1,1,1) and (2,2,2), in the hex WKB of pgPointCloud, as MEOS's temporal_value_test reads them
PCPOINT_HEX = "010100000064000000C80000002C010000"
PCPATCH_HEX = "01010000000000000002000000640000006400000064000000C8000000C8000000C8000000"


class TestPointCloud(TestPyMEOS):
    """The classes tools/oo_codegen/classgen.py generates for the POINTCLOUD family,
    tested as #TestJsonb tests the JSON classes: each kind of method the object model
    assigns, on the schema, point and patch of MEOS's temporal_value_test, with the
    answers that test gives."""

    @classmethod
    def setup_class(cls):
        # The schema of pcid 1: three int32_t dimensions X, Y and Z scaled by 0.01,
        # registered as temporal_value_test registers it
        cls.names = [_ffi.new("char[]", n) for n in (b"X", b"Y", b"Z")]
        cls.kind = _ffi.new("char[]", b"int32_t")
        dims = _ffi.new("PCDimensionSpec[3]")
        for i, name in enumerate(cls.names):
            dim = dims[i]
            dim.name = name
            dim.description = _ffi.NULL
            dim.position = i + 1
            dim.interpretation = cls.kind
            dim.scale = 0.01
            dim.offset = 0
            dim.active = True
        assert PCSchema.register_dims(1, 0, "none", dims)

    def test_schema(self):
        assert PCSchema.n_dims(1) == 3
        assert PCSchema.srid(1) == 0
        assert PCSchema.compression(1) == "none"

    def test_point(self):
        point = PCPoint.from_hexwkb(PCPOINT_HEX)
        assert point.get_pcid() == 1
        assert point.get_x() == 1.0
        assert point.get_y() == 2.0
        assert point.get_z() == 3.0
        assert point.get_dim("Y") == 2.0
        assert point.as_hexwkb() == PCPOINT_HEX

    def test_text(self):
        point, patch = PCPoint.from_hexwkb(PCPOINT_HEX), PCPatch.from_hexwkb(PCPATCH_HEX)
        assert PCPoint.from_text(point.as_text(15)).eq(point)
        assert PCPoint(string=point.as_text(15)).eq(point)
        assert PCPatch.from_text(patch.as_text(15)).as_hexwkb() == PCPATCH_HEX

    def test_patch(self):
        patch = PCPatch.from_hexwkb(PCPATCH_HEX)
        assert patch.num_points() == 2
        assert patch.point_n(1).get_x() == 1.0
        assert patch.point_n(2).get_z() == 2.0
        assert [p.get_x() for p in patch.points()] == [patch.point_n(1).get_x(), patch.point_n(2).get_x()]
        assert patch.as_hexwkb() == PCPATCH_HEX

    def test_comparisons(self):
        point = PCPoint.from_hexwkb(PCPOINT_HEX)
        other = PCPatch.from_hexwkb(PCPATCH_HEX).point_n(2)
        assert point.eq(PCPoint.from_hexwkb(PCPOINT_HEX))
        assert point.cmp(PCPoint.from_hexwkb(PCPOINT_HEX)) == 0
        assert point.ne(other)
        assert point.lt(other)
        assert other.gt(point)
        assert point.hash() == PCPoint.from_hexwkb(point.as_hexwkb()).hash()
