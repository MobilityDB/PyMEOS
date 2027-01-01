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

"""The committed modules of the catalog-driven class generator are its output.

``tools/oo_codegen/classgen.py`` reads the meos-idl.json catalog of the MEOS the package
builds against (``tools/meos-idl.json``, where the refresh and the test workflow stage it)
through the pymeos_cffi the package is built over, and writes the classes of each family
as one module, ``pymeos/<family>/<family>.py``: the temporal lattice (TEMPORAL), the
collections, the boxes and the families after 1.3. The tests call the generator's own
#Generator and #format_mixin rather than restating them.

    python3 -m pytest tests/test_oo_codegen_coverage.py
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools" / "oo_codegen"
sys.path.insert(0, str(TOOLS))

import classgen as clg  # noqa: E402  (the generator, found through the path set above)

# The catalog the generator reads by default (#main of classgen.py)
CATALOG = TOOLS.parent / "meos-idl.json"


def _idl():
    """The catalog the generator reads."""
    if not CATALOG.is_file():
        raise RuntimeError(
            f"no catalog at {CATALOG}: tools/refresh-from-master.sh stages the meos-idl.json"
            " of the MEOS the package builds against there"
        )
    return json.loads(CATALOG.read_text())


class GeneratedClasses(unittest.TestCase):
    """The committed module of each family is #main of classgen.py's output."""

    # The families classgen.py writes a module for
    FAMILIES = [
        "TEMPORAL",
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
        "VALUE",
    ]

    def test_committed_matches_generator(self):
        import pymeos_cffi

        import pymeos

        idl = _idl()
        for family in self.FAMILIES:
            path = clg.module_path(family)
            with self.subTest(family=family):
                gen = clg.Generator(clg.Model(idl, pymeos_cffi, pymeos), family)
                self.assertEqual(
                    path.read_text(),
                    clg.generated_module(gen.emit(), path),
                    f"{path.name} is not the generator's output: run classgen.py --family {family}",
                )

    def test_no_member_is_named_by_its_role(self):
        """A reader or writer has the portable name of its format (#format_name), never the
        role the object model names it by."""
        import pymeos_cffi

        import pymeos

        roles = {clg.snake(role) for role in clg.ROLE_NAMES} | {"in_"}
        idl = _idl()
        for family in self.FAMILIES:
            gen = clg.Generator(clg.Model(idl, pymeos_cffi, pymeos), family)
            gen.emit()
            self.assertTrue(gen.classes)
            for cls in gen.classes:
                with self.subTest(cls=cls):
                    self.assertEqual(roles & set(gen.class_members(cls)), set())

    def test_committed_package_matches_generator(self):
        """The __init__.py of each family's package is #package_module's output, as
        #test_committed_matches_generator checks the module beside it."""
        for family in self.FAMILIES:
            path = clg.module_path(family).parent / "__init__.py"
            with self.subTest(family=family):
                self.assertEqual(
                    path.read_text(),
                    clg.generated_module(clg.package_module(family), path),
                    f"{path} is not the generator's output: run classgen.py --family {family}",
                )

    def test_committed_released_package_matches_generator(self):
        """The __init__.py of each package of PyMEOS 1.3.0 holding no module of its own is
        #released_package's output, as #test_committed_package_matches_generator checks the
        package of each family."""
        released, idl = clg.released_modules(), _idl()
        for package in clg.released_packages():
            path = clg.ROOT.joinpath(*package.split("."), "__init__.py")
            with self.subTest(package=package):
                self.assertEqual(
                    path.read_text(),
                    clg.generated_module(clg.released_package(package, idl, released), path),
                    f"{path} is not the generator's output: run classgen.py --released",
                )

    def test_committed_root_matches_generator(self):
        """pymeos/__init__.py is #root_package's output, as
        #test_committed_released_package_matches_generator checks the packages it imports."""
        path = clg.ROOT / "pymeos" / "__init__.py"
        self.assertEqual(
            path.read_text(),
            clg.generated_module(clg.root_package(clg.released_modules()), path),
            f"{path} is not the generator's output: run classgen.py --released",
        )

    def test_committed_version_matches_generator(self):
        """pymeos/version.py is #version_module's output, as
        #test_committed_root_matches_generator checks the root that imports it."""
        path = clg.ROOT / "pymeos" / "version.py"
        self.assertEqual(
            path.read_text(),
            clg.generated_module(clg.version_module(), path),
            f"{path} is not the generator's output: run classgen.py --released",
        )

    def test_committed_factory_matches_generator(self):
        """pymeos/factory.py is #factory_module's output, as #test_committed_matches_generator
        reads each family module."""
        import pymeos_cffi

        import pymeos

        path = clg.ROOT / "pymeos" / "factory.py"
        model = clg.Model(_idl(), pymeos_cffi, pymeos)
        self.assertEqual(
            path.read_text(),
            clg.generated_module(clg.factory_module(model), path),
            "factory.py is not the generator's output: run classgen.py --factory",
        )

    def test_every_collection_has_its_class(self):
        """Every concrete set, span and span set of the catalog is wrapped in its class, a
        name of pymeos, as #test_every_generated_class_is_a_name_of_pymeos reads the classes
        of the family modules."""
        import pymeos
        from pymeos.factory import _COLLECTION

        leaves = {
            cls
            for cls, node in _idl()["objectModel"]["companions"]["Collection"]["nodes"].items()
            if isinstance(node, dict) and node.get("kind") == "leaf"
        }
        self.assertEqual({cls.__name__ for cls in _COLLECTION.values()}, leaves)
        for cls in _COLLECTION.values():
            with self.subTest(name=cls.__name__):
                self.assertIs(getattr(pymeos, cls.__name__), cls)

    def test_every_generated_class_is_a_name_of_pymeos(self):
        """A class a family module exports is reached as ``pymeos.<name>``, as the
        generated modules call one another's classes (``pymeos.BigIntSpan``). It reads
        the modules #test_committed_matches_generator reads, through #module_path."""
        import importlib

        import pymeos

        for family in self.FAMILIES:
            path = clg.module_path(family)
            module = importlib.import_module(".".join(path.relative_to(path.parents[2]).with_suffix("").parts))
            for name in module.__all__:
                with self.subTest(family=family, name=name):
                    self.assertIn(name, pymeos.__all__)
                    self.assertIs(getattr(pymeos, name), getattr(module, name))


class KeptAnswers(unittest.TestCase):
    """An object the catalog states MEOS keeps is answered by no member, and the generator reports
    it, as #GeneratedClasses reads the generator's output."""

    def test_schema_of_the_cache_is_left_out(self):
        import pymeos_cffi

        import pymeos

        gen = clg.Generator(clg.Model(_idl(), pymeos_cffi, pymeos), "POINTCLOUD")
        gen.emit()
        self.assertIn(("PCSchema", "get", "meos_pc_schema answers a value MEOS keeps"), gen.deferred)
        self.assertFalse(hasattr(pymeos.PCSchema, "get"))
        self.assertTrue(hasattr(pymeos.PCSchema, "from_dims"))
        # The text of a schema is copied into a str, so its member stays
        self.assertTrue(hasattr(pymeos.PCSchema, "compression"))
        self.assertTrue(hasattr(pymeos_cffi, "meos_pc_schema"))


class GeneratedIntervals(unittest.TestCase):
    """An interval crosses a generated class as a timedelta, as it crosses the hand classes:
    the TBox and TsTzSpan classgen.py writes answer as the core's on the same values."""

    def test_interval_arguments_and_answers(self):
        from datetime import timedelta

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
