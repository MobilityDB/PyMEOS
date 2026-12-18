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

"""Write tests/released_surface.tsv, the public surface of PyMEOS 1.3.0, read from its source.

The surface is every name of the __all__ of each package, at that package, and every public
member of each exported class a user instantiates (one no class of the release derives from),
with the members it inherits. Each row is the package, the name, the member (empty for a name)
and, for a member no call of 1.3.0 answers, the error every call raised, then, for a name
that is a class stating its SQL type, that type (#sql_types).
tests/released_surface_test.py checks that PyMEOS answers each other row.

    pip download --no-deps pymeos==1.3.0 -d <dir> && unzip <dir>/pymeos-1.3.0-*.whl -d <dir>
    python tools/released_surface.py <dir>/pymeos > tests/released_surface.tsv

No tool of this tree reads the source of a release; this one sits beside tools/compare_examples.py
(#printed), which reads what a release prints.
"""

import ast
import pathlib
import sys

# The members of 1.3.0 that raised on every call, each with the error it raised: no name of
# a later release answers them
UNANSWERED = {
    ("TextSet", "distance"): "TypeError: Operation not supported with type TextSet",
    **{
        (point, member): f"TypeError: '{op}' not supported between instances of 'Point' and 'Point'"
        for point in (
            "TGeomPointInst",
            "TGeomPointSeq",
            "TGeomPointSeqSet",
            "TGeogPointInst",
            "TGeogPointSeq",
            "TGeogPointSeqSet",
        )
        for member, op in (("max_value", ">"), ("min_value", "<"))
    },
}


def classes(src: pathlib.Path) -> dict:
    """Each class of the release: its bases and its public members (methods and class attributes)."""
    out = {}
    for f in sorted(src.rglob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ClassDef):
                continue
            bases = []
            for b in node.bases:
                b = b.value if isinstance(b, ast.Subscript) else b
                if isinstance(b, (ast.Name, ast.Attribute)):
                    bases.append(b.id if isinstance(b, ast.Name) else b.attr)
            members = set()
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    members.add(item.name)
                elif isinstance(item, ast.Assign):
                    members.update(t.id for t in item.targets if isinstance(t, ast.Name))
            out[node.name] = (bases, {m for m in members if not m.startswith("_")})
    return out


def sql_types(src: pathlib.Path) -> dict:
    """The SQL type of each class of the release that names one: the string its body
    assigns to ``_mobilitydb_name``, which a generated class of a later release states too.
    It walks the class bodies as #classes walks them."""
    out = {}
    for f in sorted(src.rglob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ClassDef):
                continue
            for item in node.body:
                if (
                    isinstance(item, ast.Assign)
                    and any(getattr(t, "id", "") == "_mobilitydb_name" for t in item.targets)
                    and isinstance(item.value, ast.Constant)
                ):
                    out[node.name] = item.value.value
    return out


def inherited(all_classes: dict, name: str, seen: frozenset = frozenset()) -> set:
    """The public members of the class name, its own and those of its bases (#classes)."""
    if name in seen or name not in all_classes:
        return set()
    bases, own = all_classes[name]
    return own.union(*(inherited(all_classes, b, seen | {name}) for b in bases))


def exports(src: pathlib.Path) -> dict:
    """The __all__ of each package of the release, by the package's dotted name."""
    out = {}
    for f in sorted(src.rglob("__init__.py")):
        package = ".".join(("pymeos", *f.parent.relative_to(src).parts))
        for node in ast.parse(f.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "__all__":
                out[package] = ast.literal_eval(node.value)
    return out


def main(src: pathlib.Path) -> None:
    """Print the rows of the surface of the release whose package source is src (#exports, #inherited)."""
    all_classes, packages, types = classes(src), exports(src), sql_types(src)
    derived = {b for bases, _ in all_classes.values() for b in bases}
    print("package\tname\tmember\tunanswered\ttype")
    home = {}
    for package, names in packages.items():
        for name in names:
            print(f"{package}\t{name}\t\t\t{types.get(name, '')}")
            home.setdefault(name, package)
    for name in sorted(n for n in all_classes if n in home and n not in derived):
        for member in sorted(inherited(all_classes, name)):
            print(f"{home[name]}\t{name}\t{member}\t{UNANSWERED.get((name, member), '')}\t")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
