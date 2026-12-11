"""Coverage and backing gate of the catalog-driven OO method-family generator.

``tools/oo_codegen/codegen.py`` reads the meos-idl.json catalog of the MEOS the
package builds against (``tools/meos-idl.json``, where the refresh and the test workflow stage it)
and accounts for every catalogued function: emitted as a regular method or
counted under a named exclusion, none unaccounted, all seven temporal type
families present.  The mixins committed in ``pymeos/main/_generated/`` are the
generator's output on that catalog as #format_mixin lays it out, and every MEOS function they call is a
function of the catalog.  The tests call the generator's own #collect and
#emit_faithful_mixin rather than restating them.  The module ``classgen.py`` writes for a family
the core has no module for (JSON: ``pymeos/json/json.py``, POINTCLOUD: ``pymeos/pointcloud/pointcloud.py``, RASTER: ``pymeos/raster/raster.py``) is likewise its output on that
catalog, read through the pymeos_cffi the package is built over.

    python3 -m pytest tests/test_oo_codegen_coverage.py
"""

import ast
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools" / "oo_codegen"
sys.path.insert(0, str(TOOLS))

import codegen as cg  # noqa: E402  (the generator, found through the path set above)

IN_SCOPE = ["cbuffer", "cell", "geo", "npoint", "pose", "rgeo", "temporal"]
# The conversions the binding owns, which the mixins call beside MEOS.
BINDING_CONVERSIONS = {
    "datetime_to_timestamptz",
    "geo_to_gserialized",
    "geometry_to_gserialized",
    "gserialized_to_shapely_geometry",
}


def _idl():
    """The catalog the generator reads (#CATALOG of codegen.py), as #collect reads it."""
    if not cg.CATALOG.is_file():
        raise RuntimeError(
            f"no catalog at {cg.CATALOG}: tools/refresh-from-master.sh stages the meos-idl.json"
            " of the MEOS the package builds against there"
        )
    return json.loads(cg.CATALOG.read_text())


def _called_names(tree):
    """The names of the plain functions a module calls, as #emit_faithful_mixin writes them."""
    return {node.func.id for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}


class CoverageAccounting(unittest.TestCase):
    """The accounting #collect states."""

    def test_zero_unaccounted(self):
        idl = _idl()
        _, st = cg.collect(idl)
        accounted = st.emitted_overloads + st.datum + st.irregular + st.out_of_scope
        self.assertEqual(len(idl["functions"]) - accounted, 0)

    def test_all_families_present(self):
        fams, _ = cg.collect(_idl())
        self.assertEqual(sorted(fams), IN_SCOPE)


class BackingValidity(unittest.TestCase):
    """The committed mixins are #emit_faithful_mixin's output and call catalog functions."""

    def test_committed_matches_generator(self):
        fams, _ = cg.collect(_idl())
        for family in cg.FAMILY_MODEL:
            path = cg.mixin_path(family)
            with self.subTest(family=family):
                generated = cg.format_mixin(
                    cg.emit_faithful_mixin(family, fams[cg.FAMILY_MODEL[family].get("catalog_family", family)]), path
                )
                self.assertEqual(
                    path.read_text(),
                    generated,
                    f"{path.name} is not the generator's output: run codegen.py --mixin {family}",
                )

    def test_every_called_function_is_in_the_catalog(self):
        names = {f["name"] for f in _idl()["functions"]}
        for family in cg.FAMILY_MODEL:
            path = cg.mixin_path(family)
            called = _called_names(ast.parse(path.read_text()))
            meos = {n for n in called if "_" in n and n.islower()} - BINDING_CONVERSIONS
            with self.subTest(module=path.name):
                self.assertEqual(sorted(meos - names), [])


class GeneratedClasses(unittest.TestCase):
    """The committed module of a family the core has no module for is #main of classgen.py's
    output."""

    # The families classgen.py writes a module for
    FAMILIES = [
        "BOX",
        "CBUFFER",
        "COLLECTION",
        "H3",
        "JSON",
        "NPOINT",
        "POINTCLOUD",
        "POSE",
        "QUADBIN",
        "RASTER",
        "S2CELL",
    ]

    def test_committed_matches_generator(self):
        import classgen as clg
        import pymeos_cffi

        import pymeos

        idl = _idl()
        for family in self.FAMILIES:
            path = clg.module_path(family)
            with self.subTest(family=family):
                gen = clg.Generator(clg.Model(idl, pymeos_cffi, pymeos), family)
                self.assertEqual(
                    path.read_text(),
                    cg.format_mixin(gen.emit(), path),
                    f"{path.name} is not the generator's output: run classgen.py --family {family}",
                )

    def test_every_generated_class_is_a_name_of_pymeos(self):
        """A class a family module exports is reached as ``pymeos.<name>``, as the
        generated modules call one another's classes (``pymeos.BigIntSpan``). It reads
        the modules #test_committed_matches_generator reads, through #module_path."""
        import importlib

        import classgen as clg

        import pymeos

        for family in self.FAMILIES:
            path = clg.module_path(family)
            module = importlib.import_module(".".join(path.relative_to(path.parents[2]).with_suffix("").parts))
            for name in module.__all__:
                with self.subTest(family=family, name=name):
                    self.assertIn(name, pymeos.__all__)
                    self.assertIs(getattr(pymeos, name), getattr(module, name))


class GeneratedIntervals(unittest.TestCase):
    """An interval crosses a generated class as a timedelta, as it crosses the hand classes:
    the TBox and TsTzSpan classgen.py writes answer as the core's on the same values."""

    def test_interval_arguments_and_answers(self):
        from datetime import timedelta

        import classgen as clg
        import pymeos_cffi

        import pymeos

        gen = clg.Generator(clg.Model(_idl(), pymeos_cffi, pymeos), "JSON")
        gen.classes = ["TBox", "TsTzSpan"]
        # Run inside a package of PyMEOS, where the module's relative imports resolve.
        module = {"__name__": "pymeos.json._intervals", "__package__": "pymeos.json"}
        exec(compile(gen.emit(), "classgen", "exec"), module)
        span = pymeos.TsTzSpan("[2020-01-01, 2020-01-03]")
        made = module["TsTzSpan"](_inner=span._inner)
        self.assertEqual(made.duration(), span.duration())
        self.assertEqual(made.duration(), timedelta(days=2))
        self.assertEqual(made.shift(timedelta(days=1)), span.shift(timedelta(days=1)))
        box = pymeos.TBox("TBOXFLOAT XT([1, 2],[2020-01-01, 2020-01-02])")
        made = module["TBox"](_inner=box._inner)
        expanded = pymeos.TBox(_inner=made.expand_time(timedelta(hours=1))._inner)
        self.assertEqual(expanded, box.expand_time(timedelta(hours=1)))
        shifted = pymeos.TBox(_inner=made.shift_time(timedelta(days=1))._inner)
        self.assertEqual(shifted, box.shift_time(timedelta(days=1)))


if __name__ == "__main__":
    unittest.main()
