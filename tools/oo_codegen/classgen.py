#!/usr/bin/env python3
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

# Catalog-driven generator of the classes of a MEOS family, the temporal
# lattice (TEMPORAL), the collections, the boxes and the families after 1.3.
#
# BINDING-HEADER-PARSE-OK: this generator reads only the meos-idl.json catalog
# and the signatures pymeos_cffi exports, never a MEOS header.
#
# The classes are the catalog's own: the nodes of the Value companion of the
# object model whose `conditional` names the family (RASTER gives Raster,
# RaQuet and BandStats). Each class gets every method and operator
# objectModel.classes.<C> assigns it and every aggregate of the catalog over
# its values, as MEOS.NET's tools/objectgen.py projects them. A method is named
# snake(ooName), PyMEOS's case of the object model's language-neutral name. How
# each argument and answer crosses is read off the signature pymeos_cffi
# exports for the function: a struct pointer whose type is a class's cType
# crosses as that object's _inner, a list of them as a list of _inner, and an
# answer of a generated class is wrapped in it. A member no rule reads is
# reported and left out, never hand-written.
#
# Usage:
#   python3 tools/oo_codegen/classgen.py --idl <meos-idl.json> --family RASTER

from __future__ import annotations

import argparse
import copy
import functools
import itertools
import json
import keyword
import re
import subprocess
import typing
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The repository the generated modules are committed in
ROOT = HERE.parent.parent
# The licence banner every source file of the repository opens with: the root LICENSE
# as Python comments, as MEOS.NET's tools/codegen.py #write_source keeps its banner once
LICENSE_BANNER = "".join(
    f"# {line}\n" if line else "#\n" for line in (ROOT / "LICENSE").read_text(encoding="utf-8").splitlines()
)


def generated_module(src: str, path: Path) -> str:
    """The committed text of a generated module: #LICENSE_BANNER, one empty line, then
    the module as #format_mixin lays it out, as MEOS.NET's #write_source writes a file."""
    return LICENSE_BANNER + "\n" + format_mixin(src, path)


def write_module(path: Path, src: str) -> None:
    """Write #generated_module of ``src`` at ``path``."""
    path.write_text(generated_module(src, path), encoding="utf-8")


def format_mixin(src: str, path: Path) -> str:
    """A module as the repository's ruff configuration writes it: its imports sorted and
    its unused ones dropped by ``ruff check --fix``, then laid out by ``ruff format``, so
    the committed file is the generator's output and passes the ruff workflow unchanged."""
    for cmd in (["ruff", "check", "--fix", "--quiet", "--exit-zero"], ["ruff", "format", "--quiet"]):
        src = subprocess.run(
            cmd + ["--stdin-filename", str(path), "-"],
            input=src,
            capture_output=True,
            text=True,
            check=True,
            cwd=ROOT,
        ).stdout
    return src


def snake(oo_name: str) -> str:
    """The snake case of an ooName, as #_arg_token reads a C member name into a
    token: the inverse of how MEOS-API camel-cases it, a word starting at each
    capital and a run of capitals one word, and a hex format one word with its format
    (``asHexWKB`` is ``as_hexwkb``), as the I/O plan of MobilityDB names the portable readers
    and writers in Python (``as_hexwkb``, ``as_hexewkb``)."""
    words = re.findall(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z0-9]+|[A-Z]+[0-9]*", oo_name)
    for i in range(len(words) - 1, 0, -1):
        if words[i - 1] == "Hex" and words[i].isupper():
            words[i - 1 : i + 1] = [words[i - 1] + words[i]]
    name = "_".join(w.lower() for w in words) if words else oo_name.lower()
    return name + "_" if keyword.iskeyword(name) else name


def with_readable_names(om: dict) -> dict:
    """The object model with each member the catalog gives a `readableName`
    (`everLessThan` on `eLessThan`, `temporalDwithin` on `tDwithin`) also stated
    under that name, so a generated class carries the method of each name, built
    as #member builds every member and dispatched with the overloads of its name.
    The catalog states the names (parser/readable.py of MEOS-API); the binding
    keeps no rule of its own, as #with_readable_names of MEOS.NET's
    tools/objectgen.py reads them."""
    classes = {}
    for cls, spec in (om.get("classes") or {}).items():
        spec = dict(spec)
        for kind in ("methods", "operators"):
            members = spec.get(kind) or []
            spec[kind] = members + [dict(e, ooName=e["readableName"]) for e in members if e.get("readableName")]
        classes[cls] = spec
    return dict(om, classes=classes)


def with_pair_names(om: dict) -> dict:
    """The object model with each pair of an operator's `instantiations` that
    names its own operation (`ooName`: `left_span_span` on two timestamptz spans
    is `before`, as SQL spanBefore names it) also stated on the pair's receiver
    class under that name, its other operand of the pair's class, calling the
    entry's function. The member under the entry's name stays, as the readable
    names do (#with_readable_names). As #_instantiate of MEOS.NET's
    tools/objectgen.py reads a named pair."""
    classes = {cls: dict(spec) for cls, spec in (om.get("classes") or {}).items()}
    for spec in list(classes.values()):
        for e in spec.get("operators") or []:
            for pair in e.get("instantiations") or []:
                name, receiver = pair.get("ooName"), pair.get("receiverClass")
                if not name or name == e["ooName"] or receiver not in classes:
                    continue
                named = {k: v for k, v in e.items() if k not in ("instantiations", "readableName")}
                target = classes[receiver]
                target["operators"] = list(target.get("operators") or []) + [
                    dict(named, ooName=name, pairClass=pair.get("otherClass"), pairOf=e["ooName"])
                ]
    return dict(om, classes=classes)


# The C types of an array element read as the Python value CFFI gives on
# indexing, as the hand classes read `values[i]` of tint_values.
SCALAR_ELEMENTS = {"int32_t": "int", "int64_t": "int", "uint32_t": "int", "double": "float", "bool": "bool"}

# The fixed-width type each spelling of an integer C type names, the one key
# #clean reads a slot's width by: C's int is the int32 of PostgreSQL's c.h, which
# MEOS builds on, and a PostgreSQL name (int32, uint8) is the stdint type its
# typedef states. The catalog and pymeos_cffi spell one slot int, int32 or int32_t
INTEGER_WIDTHS = {
    "int": "int32_t",
    "int8": "int8_t",
    "int16": "int16_t",
    "int32": "int32_t",
    "int64": "int64_t",
    "uint8": "uint8_t",
    "uint16": "uint16_t",
    "uint32": "uint32_t",
    "uint64": "uint64_t",
}

# The C types of an array element a pymeos function converts, as the hand
# classes read text_to_cstring(values[i]) and a geometry through shapely, and a C
# string through #string of pymeos/_elements.py.
CONVERTED_ELEMENTS = {
    "text*": "text_to_cstring",
    "GSERIALIZED*": "gserialized_to_shapely_geometry",
    "char*": "string",
}

# The C type of a geometry or geography, which crosses as a shapely geometry as an
# element of CONVERTED_ELEMENTS does
GEOMETRY = "GSERIALIZED*"


# The C types of a time argument and the pymeos_cffi function crossing it from
# its Python type, as the hand classes pass datetime_to_timestamptz(t)
TIME_ARGUMENTS = {"TimestampTz": ("datetime", "datetime_to_timestamptz"), "DateADT": ("date", "date_to_date_adt")}

# The C types of a time answer and the function reading it, with its Python type
TIME_ANSWERS = {"TimestampTz": ("datetime", "timestamptz_to_datetime"), "DateADT": ("date", "date_adt_to_date")}

# A name a released PyMEOS gave a member and the name it has now, kept one
# release as a deprecated alias (pymeos/_deprecated.py)
RENAMED = {
    "as_wkb": "as_binary",
    "from_wkb": "from_binary",
}

# The families of the core classes no family conditions, each the object-model
# companion whose nodes it emits: the sets, spans and span sets, the boxes, and the
# other values MEOS answers by a pointer, its indexes and its statistics among them.
# A node of one of them that a family conditions (NPointSet, TPCBox) belongs to
# that family, as #family_classes reads it
CORE_FAMILIES = {
    "COLLECTION": "Collection",
    "BOX": "Box",
    "VALUE": "Value",
}

# The suffix of a concrete temporal class per template subtype, as SUBTYPE_SUFFIX of MEOS.NET's
# tools/objectgen.py names them: TIntSeq is TInt in a TSequence
SUBTYPE_SUFFIX = {"TInstant": "Inst", "TSequence": "Seq", "TSequenceSet": "SeqSet"}

# The names the collections of a released PyMEOS gave a member and the names
# they have now, kept one release as deprecated aliases of the COLLECTION
# family, whose classes that release has: those collections spelled the position
# and topological predicates as questions and named a set's values its elements
RENAMED_COLLECTION = {
    "is_adjacent": "adjacent",
    "is_after": "after",
    "is_before": "before",
    "is_contained_in": "contained",
    "is_left": "left",
    "is_over_or_after": "overafter",
    "is_over_or_before": "overbefore",
    "is_over_or_left": "overleft",
    "is_over_or_right": "overright",
    "is_right": "right",
    "is_same": "same",
    "element_n": "value_n",
    "elements": "values",
    "end_element": "end_value",
    "num_elements": "num_values",
    "start_element": "start_value",
}

# A name PyMEOS 1.3.0 gave one member taking a value, a time or a box, which is now
# split into one member for each, stated (class, name, members): kept one release as a
# deprecated member over those members, which #joined writes
RELEASED_JOINED = [
    (
        "Temporal",
        "at",
        [
            "at_timestamptz",
            "at_tstzset",
            "at_tstzspan",
            "at_tstzspanset",
            "at_value",
            "at_values",
            "at_span",
            "at_spanset",
            "at_tbox",
            "at_stbox",
            "at_geometry",
        ],
    ),
    (
        "Temporal",
        "minus",
        [
            "minus_timestamptz",
            "minus_tstzset",
            "minus_tstzspan",
            "minus_tstzspanset",
            "minus_value",
            "minus_values",
            "minus_span",
            "minus_spanset",
            "minus_tbox",
            "minus_stbox",
            "minus_geometry",
        ],
    ),
    ("Temporal", "delete", ["delete_timestamptz", "delete_tstzset", "delete_tstzspan", "delete_tstzspanset"]),
    # A temporal point is restricted to a geometry, a point included, by at_geometry, which
    # 1.3.0 called for every geometry but a point, and at_value of a point answers the same
    (
        "TPoint",
        "at",
        ["at_timestamptz", "at_tstzset", "at_tstzspan", "at_tstzspanset", "at_values", "at_stbox", "at_geometry"],
    ),
    (
        "TPoint",
        "minus",
        [
            "minus_timestamptz",
            "minus_tstzset",
            "minus_tstzspan",
            "minus_tstzspanset",
            "minus_values",
            "minus_stbox",
            "minus_geometry",
        ],
    ),
    # A temporal geography point is restricted to a point by at_value, as 1.3.0 restricted
    # it, at_geometry taking no geography
    (
        "TGeogPoint",
        "at",
        ["at_timestamptz", "at_tstzset", "at_tstzspan", "at_tstzspanset", "at_values", "at_stbox", "at_value"],
    ),
    (
        "TGeogPoint",
        "minus",
        [
            "minus_timestamptz",
            "minus_tstzset",
            "minus_tstzspan",
            "minus_tstzspanset",
            "minus_values",
            "minus_stbox",
            "minus_value",
        ],
    ),
]

# The temporal classes and boxes of PyMEOS 1.3.0, the classes a released name is kept in
RELEASED_CLASSES = {
    "STBox",
    "TBool",
    "TBoolInst",
    "TBoolSeq",
    "TBoolSeqSet",
    "TBox",
    "TFloat",
    "TFloatInst",
    "TFloatSeq",
    "TFloatSeqSet",
    "TGeogPoint",
    "TGeogPointInst",
    "TGeogPointSeq",
    "TGeogPointSeqSet",
    "TGeomPoint",
    "TGeomPointInst",
    "TGeomPointSeq",
    "TGeomPointSeqSet",
    "TInstant",
    "TInt",
    "TIntInst",
    "TIntSeq",
    "TIntSeqSet",
    "TNumber",
    "TPoint",
    "TSequence",
    "TSequenceSet",
    "TText",
    "TTextInst",
    "TTextSeq",
    "TTextSeqSet",
    "Temporal",
}

# A keyword a released constructor took and the keyword it has now, where the
# released class named no member so: a span set's span_list its spans
RENAMED_KEYWORD = {"span_list": "spans"}

# A name a released class gave a member and the name it has now, where another
# class answers that name with another meaning or the name is that class's alone:
# kept one release as a deprecated alias of that class and its subclasses, stated
# (class, name, name now)
RENAMED_IN = [
    ("TextSet", "lowercase", "lower"),
    ("TextSet", "uppercase", "upper"),
    ("TsTzSpanSet", "start_timestamp", "start_timestamptz"),
    ("TsTzSpanSet", "end_timestamp", "end_timestamptz"),
    ("TsTzSpanSet", "timestamp_n", "timestamptz_n"),
    ("TsTzSpanSet", "to_tstzspan", "span"),
    ("SpanSet", "to_span", "span"),
    # The members of the temporal classes and the boxes of PyMEOS 1.3.0 whose name now answers
    # what they answered on the same call: the bounding box of a value is the STBox of a spatial
    # value (1.3.0's TPoint), the TBox of a number and the time span of every other value
    ("Temporal", "bounding_box", "to_tstzspan"),
    ("TNumber", "bounding_box", "to_tbox"),
    ("TSpatial", "bounding_box", "to_stbox"),
    ("Temporal", "end_timestamp", "end_timestamptz"),
    ("Temporal", "start_timestamp", "start_timestamptz"),
    ("Temporal", "timespan", "to_tstzspan"),
    ("TBool", "temporal_not", "t_not"),
    ("TNumber", "time_weighted_average", "tw_avg"),
    ("TFloat", "to_degrees", "degrees"),
    ("TFloat", "to_floatrange", "to_span"),
    ("TFloat", "to_radians", "radians"),
    ("TFloat", "value_spans", "valuespans"),
    ("TInt", "to_intspan", "to_span"),
    ("TInt", "value_spans", "valuespans"),
    ("TPoint", "x", "get_x"),
    ("TPoint", "y", "get_y"),
    ("TPoint", "z", "get_z"),
    ("STBox", "geodetic", "is_geodetic"),
    ("STBox", "has_xy", "has_x"),
    ("STBox", "quad_split_flat", "quad_split"),
    ("STBox", "tmax", "t_max"),
    ("STBox", "tmax_inc", "t_max_inc"),
    ("STBox", "tmin", "t_min"),
    ("STBox", "tmin_inc", "t_min_inc"),
    ("STBox", "xmax", "x_max"),
    ("STBox", "xmin", "x_min"),
    ("STBox", "ymax", "y_max"),
    ("STBox", "ymin", "y_min"),
    ("STBox", "zmax", "z_max"),
    ("STBox", "zmin", "z_min"),
    ("TBox", "tmax", "t_max"),
    ("TBox", "tmax_inc", "t_max_inc"),
    ("TBox", "tmin", "t_min"),
    ("TBox", "tmin_inc", "t_min_inc"),
    ("TBox", "xmax", "x_max"),
    ("TBox", "xmax_inc", "x_max_inc"),
    ("TBox", "xmin", "x_min"),
    ("TBox", "xmin_inc", "x_min_inc"),
    ("Temporal", "as_wkt", "as_text"),
    ("Temporal", "tstzspan", "to_tstzspan"),
    ("Temporal", "dyntimewarp_distance", "dyn_time_warp_distance"),
    ("Temporal", "from_merge_array", "merge_array"),
    ("Temporal", "append_sequence", "append_tsequence"),
    ("Temporal", "to_instant", "as_tinstant"),
    ("Temporal", "is_after", "after"),
    ("Temporal", "is_before", "before"),
    ("Temporal", "is_over_or_after", "overafter"),
    ("Temporal", "is_over_or_before", "overbefore"),
    ("Temporal", "is_adjacent", "adjacent"),
    ("Temporal", "is_contained_in", "contained"),
    ("Temporal", "is_same", "same"),
    ("TBool", "ever_eq", "ever_equal"),
    ("TBool", "always_eq", "always_equal"),
    ("TBool", "temporal_and", "t_and"),
    ("TBool", "temporal_or", "t_or"),
    ("TBool", "from_base_temporal", "from_base_temp"),
    ("TInt", "from_base_temporal", "from_base_temp"),
    ("TInt", "value_span", "to_span"),
    ("TInt", "nearest_approach_distance", "nad"),
    ("TFloat", "from_base_temporal", "from_base_temp"),
    ("TFloat", "value_span", "to_span"),
    ("TFloat", "nearest_approach_distance", "nad"),
    ("TText", "from_base_temporal", "from_base_temp"),
    ("TNumber", "add", "t_add"),
    ("TNumber", "sub", "t_sub"),
    ("TNumber", "mul", "t_mul"),
    ("TNumber", "div", "t_div"),
    ("TNumber", "distance", "t_distance"),
    ("TNumber", "is_left", "left"),
    ("TNumber", "is_right", "right"),
    ("TNumber", "is_over_or_left", "overleft"),
    ("TNumber", "is_over_or_right", "overright"),
    ("TNumber", "ever_greater", "ever_greater_than"),
    ("TNumber", "ever_greater_or_equal", "ever_greater_equal"),
    ("TNumber", "ever_less", "ever_less_than"),
    ("TNumber", "ever_less_or_equal", "ever_less_equal"),
    ("TNumber", "always_greater", "always_greater_than"),
    ("TNumber", "always_greater_or_equal", "always_greater_equal"),
    ("TNumber", "always_less", "always_less_than"),
    ("TNumber", "always_less_or_equal", "always_less_equal"),
    ("TNumber", "temporal_greater", "t_greater_than"),
    ("TNumber", "temporal_greater_or_equal", "t_greater_equal"),
    ("TNumber", "temporal_less", "t_less_than"),
    ("TNumber", "temporal_less_or_equal", "t_less_equal"),
    ("TText", "ever_greater", "ever_greater_than"),
    ("TText", "ever_greater_or_equal", "ever_greater_equal"),
    ("TText", "ever_less", "ever_less_than"),
    ("TText", "ever_less_or_equal", "ever_less_equal"),
    ("TText", "always_greater", "always_greater_than"),
    ("TText", "always_greater_or_equal", "always_greater_equal"),
    ("TText", "always_less", "always_less_than"),
    ("TText", "always_less_or_equal", "always_less_equal"),
    ("TText", "temporal_greater", "t_greater_than"),
    ("TText", "temporal_greater_or_equal", "t_greater_equal"),
    ("TText", "temporal_less", "t_less_than"),
    ("TText", "temporal_less_or_equal", "t_less_equal"),
    ("TGeomPoint", "from_base_temporal", "from_base_temp"),
    ("TGeomPoint", "to_geographic", "to_tgeogpoint"),
    ("TGeogPoint", "to_geometric", "to_tgeompoint"),
    ("TPoint", "is_ever_disjoint", "ever_disjoint"),
    ("TPoint", "nearest_approach_instant", "nai"),
    ("TPoint", "nearest_approach_distance", "nad"),
    ("TPoint", "is_left", "left"),
    ("TPoint", "is_right", "right"),
    ("TPoint", "is_over_or_left", "overleft"),
    ("TPoint", "is_over_or_right", "overright"),
    ("TPoint", "is_above", "above"),
    ("TPoint", "is_below", "below"),
    ("TPoint", "is_over_or_above", "overabove"),
    ("TPoint", "is_over_or_below", "overbelow"),
    ("TPoint", "is_front", "front"),
    ("TPoint", "is_behind", "back"),
    ("TPoint", "is_over_or_front", "overfront"),
    ("TPoint", "is_over_or_behind", "overback"),
    ("STBox", "nearest_approach_distance", "nad"),
    ("STBox", "is_adjacent", "adjacent"),
    ("STBox", "is_contained_in", "contained"),
    ("STBox", "is_same", "same"),
    ("STBox", "is_left", "left"),
    ("STBox", "is_right", "right"),
    ("STBox", "is_over_or_left", "overleft"),
    ("STBox", "is_over_or_right", "overright"),
    ("STBox", "is_above", "above"),
    ("STBox", "is_below", "below"),
    ("STBox", "is_over_or_above", "overabove"),
    ("STBox", "is_over_or_below", "overbelow"),
    ("STBox", "is_front", "front"),
    ("STBox", "is_behind", "back"),
    ("STBox", "is_over_or_front", "overfront"),
    ("STBox", "is_over_or_behind", "overback"),
    ("STBox", "is_after", "after"),
    ("STBox", "is_before", "before"),
    ("STBox", "is_over_or_after", "overafter"),
    ("STBox", "is_over_or_before", "overbefore"),
    ("TBox", "is_adjacent", "adjacent"),
    ("TBox", "is_contained_in", "contained"),
    ("TBox", "is_same", "same"),
    ("TBox", "is_left", "left"),
    ("TBox", "is_right", "right"),
    ("TBox", "is_over_or_left", "overleft"),
    ("TBox", "is_over_or_right", "overright"),
    ("TBox", "is_after", "after"),
    ("TBox", "is_before", "before"),
    ("TBox", "is_over_or_after", "overafter"),
    ("TBox", "is_over_or_before", "overbefore"),
]

# The annotations of an argument crossing as a Python value rather than a class of the package
PYTHON_ARGUMENTS = ("bool", "str", "bytes", "int", "float", "date", "datetime", "timedelta", "shpb.BaseGeometry")

# The roles the object model names a reader and a writer of a type by, each with the verb of
# its portable names and the keys of typeEncodings naming its functions by SQL type and by C type
ROLE_NAMES = {
    "in": ("from", "readers", "decoders"),
    "hexIn": ("from", "readers", "decoders"),
    "out": ("as", "writers", "encoders"),
    "hexOut": ("as", "writers", "encoders"),
}

# The portable spelling of each encoding of typeEncodings, in the order a function serving
# several is named by: geomset_in reads the text and the EWKT, so it is from_text
FORMATS = {
    "text": "text",
    "ewkt": "ewkt",
    "wkb": "binary",
    "hexwkb": "hexwkb",
    "ewkb": "ewkb",
    "hexewkb": "hexewkb",
    "mfjson": "mfjson",
}

# The comparisons a class answers as Python's operators, by the name of the
# member answering each
OPERATORS = {"eq": "__eq__", "ne": "__ne__", "lt": "__lt__", "le": "__le__", "gt": "__gt__", "ge": "__ge__"}

# The Python operator of a binary SQL operator symbol the catalog states (``sqlop``), and
# the operator of its reflected form, which Python calls when the left operand is a plain
# value (``1 - t``): ``s - t`` is ``s.minus(t)`` as ``s - t`` is spanMinus in SQL. SQL's
# concatenation ``||`` is Python's ``+``, which it takes on a class whose ``+`` answers no
# other operation (a text set's ``+`` is its union)
SQL_OPERATORS = {
    "+": ("__add__", "__radd__"),
    "-": ("__sub__", "__rsub__"),
    "*": ("__mul__", "__rmul__"),
    "/": ("__truediv__", "__rtruediv__"),
    "&": ("__and__", "__rand__"),
    "|": ("__or__", "__ror__"),
    "||": ("__add__", "__radd__"),
}

# The Python operator of a unary SQL operator symbol the catalog states: ``~t`` is SQL's
# ``~t``, the temporal not of a temporal boolean
SQL_UNARY_OPERATORS = {"~": "__invert__"}


def sql_literal(sql: str | None) -> str | None:
    """The Python literal of a default the catalog's SQL signature states, or None
    when it states none a Python literal writes."""
    if sql == "''":
        return '""'
    if sql is not None and re.fullmatch(r"-?\d+(\.\d+)?", sql):
        return sql
    # A SQL keyword is read in any case, so `DEFAULT FALSE` is `DEFAULT false`
    if sql is not None and sql.lower() in ("true", "false"):
        return sql.lower().capitalize()
    return None


def clean(ctype: str) -> str:
    """A C type without its qualifiers and spaces, an integer read as the
    fixed-width type of its width (INTEGER_WIDTHS), the key #collect matches on."""
    bare = re.sub(r"\b(const|struct)\b", "", ctype).replace(" ", "")
    stem = bare.rstrip("*")
    return INTEGER_WIDTHS.get(stem, stem) + bare[len(stem) :]


class Slot:
    """How one argument or answer of a pymeos_cffi function crosses, as #Method
    records an overload: the C type its annotation states, whether it is a list
    of them and whether it is optional."""

    def __init__(self, hint):
        """Read a pymeos_cffi annotation as #_arg_token reads a C member name."""
        self.optional = False
        self.is_list = False
        # Whether a None element of the list crosses, the NULL element MEOS reads
        self.null_elements = False
        self.boxed = False
        self.ctype = None
        # The annotation a scalar keeps, the Python type pymeos_cffi states.
        self.python = getattr(hint, "__name__", None) if hint in (int, float, bool, str, bytes) else "typing.Any"
        args = typing.get_args(hint)
        if typing.get_origin(hint) is typing.Union or type(hint).__name__ == "UnionType":
            rest = [a for a in args if a is not type(None)]
            self.optional = len(rest) < len(args)
            hint = rest[0] if len(rest) == 1 else hint
            args = typing.get_args(hint)
        if typing.get_origin(hint) is list and args:
            self.is_list = True
            hint = args[0]
            args = typing.get_args(hint)
            if type(None) in args:
                # A list MEOS reads a NULL element of (jsonb_make(keys_vals: list[str | None])),
                # the JSON null of an object being built
                self.null_elements = True
                hint = next(a for a in args if a is not type(None))
                args = typing.get_args(hint)
            if hint in (int, float, bool, str, bytes):
                # A list of scalars pymeos_cffi takes as it is (floatset_make(values: list[float]))
                self.python = f"list[{hint.__name__}{' | None' if self.null_elements else ''}]"
        if typing.get_origin(hint) is typing.Annotated and len(args) > 1 and isinstance(args[1], str):
            self.ctype = clean(args[1])
            if args[0] in (int, float, bool, str, bytes):
                # A scalar stating its C type (Annotated[int, 'TimestampTz']) is the scalar
                self.python = args[0].__name__
            # Only a CFFI pointer needs a class: a string or a list the flat
            # layer already reads (`Annotated[str, 'char *']`) crosses as it is.
            self.raw = args[0].__name__ in ("_CDataBase", "CData")
            if args[0] is list and self.ctype.endswith("**"):
                self.is_list, self.raw, self.ctype = True, True, self.ctype[:-1]
                # As an answer, the box of the one value an out-parameter writes, which
                # the hand classes read at [0] (poseset_value_n(s, n)[0])
                self.boxed = True
        else:
            self.raw = False


class Model:
    """The catalog and pymeos_cffi together, as #collect reads the catalog."""

    def __init__(self, idl: dict, cffi, pymeos):
        """The catalog, pymeos_cffi and the PyMEOS core, whose classes an answer
        reuses through the tables of #_temporal and #_collection."""
        self.idl = idl
        self.cffi = cffi
        self.pymeos = pymeos
        self.om = with_pair_names(with_readable_names(idl["objectModel"]))
        self.functions = {f["name"]: f for f in idl["functions"]}
        # The C type of each field of a struct, by the names the catalog gives both
        self.struct_fields = {
            s["name"]: {f["name"]: clean(f["cType"]) for f in s.get("fields") or []} for s in idl["structs"]
        }
        # A C type several classes share (Temporal for TInt, TFloat, ...) names
        # the class of its own name, the one the others descend from.
        self.class_of_ctype = {}
        for cls, spec in self.om["classes"].items():
            ctype = clean(spec.get("cType") or "")
            if ctype and (ctype + "*" not in self.class_of_ctype or cls == ctype):
                self.class_of_ctype[ctype + "*"] = cls

        # A class MEOS passes by value (a cell, a uint64) is the class of the
        # typedef a slot states, as the catalog marks the class byValue
        self.by_value = {spec["cType"]: cls for cls, spec in self.om["classes"].items() if spec.get("byValue")}

        # A base C type (TimestampTz) names the set class the catalog builds from a
        # value of it (timestamptz_to_set, a fromBase constructor of TsTzSet), built
        # beside #class_of_ctype and #by_value, which name the class of a pointer
        # type and of a by-value typedef
        self.set_of_base = {}
        for cls, spec in self.om["classes"].items():
            for m in spec.get("methods") or []:
                backing = m.get("backing") or ""
                via = (self.om["functionToClass"].get(backing) or {}).get("via")
                params = (self.functions.get(backing) or {}).get("params") or []
                if backing.endswith("_to_set") and via == "fromBase" and len(params) == 1:
                    self.set_of_base[clean(params[0]["canonical"])] = cls

    def slots(self, fname: str, count: int) -> list[dict] | None:
        """The catalog's parameters of a function, those pymeos_cffi takes: all but its
        out parameters and the length of an array it takes as a list (the count of
        dateset_make, which PyMEOS-CFFI's #apply_input_arrays derives for a public
        function from shape.inputArrays), when as many as the names it exports. An out
        parameter pymeos_cffi takes is one the caller makes and the function fills (the
        array of rtree_search_stbox)."""
        f = self.functions.get(fname)
        if f is None:
            return None
        shape = f.get("shape") or {}
        out = set(shape.get("outParams") or []) - set(self.signature(fname)[1])
        if f.get("api") == "public":
            out |= {
                a["lengthFrom"]["name"]
                for a in shape.get("inputArrays") or []
                if (a.get("lengthFrom") or {}).get("kind") == "param"
            }
        params = [p for p in f["params"] if p["name"] not in out]
        return params if len(params) == count else None

    def in_c_order(self, f: dict, sig: dict, values: list, names: list[str]) -> list:
        """What a SQL signature states of each argument (``args``, ``argDefaults``), in the
        order of the C parameters ``names``. The catalog states the parameter each SQL
        argument is where the two orders differ (``sqlArgParams``, of the signature or of
        every signature of the function): ``eraster_value`` takes the band before the span
        and ``eValue`` after it, with a default."""
        order = sig.get("sqlArgParams") or (f.get("shape") or {}).get("sqlArgParams")
        if not order or len(order) != len(values) or sorted(order) != sorted(names):
            return values
        stated = dict(zip(order, values, strict=True))
        return [stated[n] for n in names]

    def sql_arguments(self, fname: str, count: int) -> tuple[list, list]:
        """The SQL types and defaults of a function's arguments, from its SQL signature
        of as many arguments as it takes."""
        f = self.functions.get(fname) or {}
        for sig in f.get("sqlSignatures") or []:
            if len(sig.get("args") or []) == count:
                slots = [p["name"] for p in (self.slots(fname, count) or [])]
                types = self.in_c_order(f, sig, list(sig["args"]), slots)
                defaults = self.in_c_order(f, sig, list(sig.get("argDefaults") or [None] * count), slots)
                # An argument a shorter SQL signature binds (spaceTiles(stbox, float, ...)
                # binds ysize and zsize to 0) is the literal it binds when not given, as
                # long as every argument after it has a default too
                bound = {}
                for other in f.get("sqlSignatures") or []:
                    for name, value in (other.get("boundArgs") or {}).items():
                        bound.setdefault(name, value)
                names = [p["name"] for p in (self.slots(fname, count) or [])] if bound else []
                for i in range(len(names) - 1, -1, -1):
                    if defaults[i] is None:
                        if names[i] not in bound:
                            break
                        defaults[i] = bound[names[i]]
                return types, defaults
        # A parameter every SQL wrapper binds (shape.boundArgs: union_stbox_stbox's strict
        # is true in stboxUnion) takes the literal bound as its default, the others the
        # SQL signature without it, as #sql_literal reads a SQL default
        bound = dict((f.get("shape") or {}).get("boundArgs") or {})
        # A parameter every SQL signature binds to one literal (temporal_as_mfjson's srs,
        # NULL in each asMFJSON) is bound as shape.boundArgs states it; one the signatures
        # bind apart (REST_AT in atValues, REST_MINUS in minusValues) is no default
        sigs = f.get("sqlSignatures") or []
        if sigs and all(sig.get("boundArgs") for sig in sigs):
            for name, value in sigs[0]["boundArgs"].items():
                if name not in bound and all((sig.get("boundArgs") or {}).get(name) == value for sig in sigs):
                    bound[name] = value
        params = self.slots(fname, count) if bound else None
        if params:
            for sig in f.get("sqlSignatures") or []:
                args = list(sig.get("args") or [])
                if len(args) != count - len(bound):
                    continue
                defaults = list(sig.get("argDefaults") or [None] * len(args))
                free = [p["name"] for p in params if p["name"] not in bound]
                args = self.in_c_order(f, sig, args, free)
                defaults = self.in_c_order(f, sig, defaults, free)
                types, values = [], []
                for p in params:
                    if p["name"] in bound:
                        types.append(None)
                        values.append(bound[p["name"]])
                    else:
                        types.append(args.pop(0))
                        values.append(defaults.pop(0))
                return types, values
        return [None] * count, [None] * count

    def sql_types_at(self, fname: str, count: int, i: int) -> set[str]:
        """The SQL types argument ``i`` of a function takes over all its SQL signatures
        of as many arguments, where #sql_arguments reads the first: ``pose(geometry,
        float)`` and ``geodpose(geography, float)`` give ``{geometry, geography}``. A
        signature reordering the C arguments (``sqlArgParams``) states another order. A
        signature binding arguments (``boundArgs``) states its own at the C arguments it
        leaves free: ``nearestApproachDistance(stbox, geometry)``, binding ``spheroid``,
        gives ``nad_stbox_geo``'s ``gs`` a geometry beside its geography."""
        f = self.functions.get(fname) or {}
        names = [p["name"] for p in f.get("params") or []]
        out = set()
        for sig in f.get("sqlSignatures") or []:
            args = list(sig.get("args") or [])
            if sig.get("sqlArgParams"):
                continue
            bound = sig.get("boundArgs") or {}
            if bound and len(names) == count and len(args) + len(bound) == count:
                free = iter(args)
                args = [None if n in bound else next(free) for n in names]
            if len(args) == count and args[i] is not None:
                out.add(args[i])
        return out

    def sql_classes(self, fname: str, pname: str) -> list[str] | None:
        """The classes of the SQL types a function's parameter takes over all its SQL
        signatures, each the class whose node names that type's MeosType
        (``T_INTSPAN`` is ``intspan``, the class IntSpan): ``overlaps_tbox_numspan``'s
        ``s`` takes an IntSpan, a BigIntSpan or a FloatSpan, where its C type, a Span,
        is that of ``overlaps_tbox_tstzspan``'s too. None where a type names no class,
        as #sql_types_at reads the signatures of as many arguments."""
        f = self.functions.get(fname) or {}
        names = [p["name"] for p in f.get("params") or []]
        if pname not in names:
            return None
        kinds = set()
        for sig in f.get("sqlSignatures") or []:
            args = sig.get("args") or []
            if len(args) == len(names) and not sig.get("sqlArgParams"):
                kinds.add(args[names.index(pname)])
        classes = [self.sql_class.get(kind) for kind in sorted(kinds)]
        return classes if classes and None not in classes else None

    @functools.cached_property
    def sql_class(self) -> dict[str, str]:
        """The class of each SQL type, read off the MeosType each node of the object
        model names (``temptype`` of a companion node, ``temptypes`` of a lattice node)."""
        out = {}
        nodes = [self.companion_nodes(c) for c in (*CORE_FAMILIES.values(), "Value")]
        nodes.append({c: n for c, n in self.om["lattice"].items() if isinstance(n, dict)})
        for group in nodes:
            for cls, node in group.items():
                # An abstract lattice node (TNumber) lists the MeosTypes of its leaves
                types = [node.get("temptype")]
                if node.get("kind") == "leaf":
                    types += node.get("temptypes") or []
                for t in types:
                    if t and t.startswith("T_"):
                        out.setdefault(t[2:].lower(), cls)
        return out

    def sql_name(self, cls: str) -> str | None:
        """The SQL type of a class, the one type #sql_class reads as of the class, by
        which a database driver registers it; None for a class of no type or of several."""
        names = [name for name, c in self.sql_class.items() if c == cls]
        return names[0] if len(names) == 1 else None

    def is_temporal(self, cls: str) -> bool:
        """Whether a class is of the temporal lattice, as #_family_of reads a
        temporal function's family: a node of the lattice, a template subtype or
        a concrete class (#temporal_classes)."""
        return cls in self.om["lattice"] or cls in self.temporal_classes()[1]

    def temporal_types(self) -> list[tuple[str, int, str]]:
        """(temptype, subtype, class) of each concrete temporal class, as the
        MeosType of MEOS.NET's Model reads a leaf's one temptype: the leaf's
        temptype, the value of its template subtype on the subtype axis, and the
        class #temporal_classes names for the pair."""
        lattice = self.om["lattice"]
        values = {v["class"]: v["value"] for v in self.om["axes"]["subtype"]["values"] if v.get("class")}
        out = []
        for cls, bases in self.temporal_classes()[1].items():
            if len(bases) == 2 and len(lattice[bases[0]].get("temptypes") or []) == 1:
                out.append((lattice[bases[0]]["temptypes"][0], values[bases[1]], cls))
        return out

    def collection_types(self) -> list[tuple[str, str, str]]:
        """(MEOS type, class, family) of each concrete set, span and span set, as
        #temporal_types reads each concrete temporal class: the leaves of the
        Collection companion, each of the family that conditions it or of COLLECTION."""
        nodes = self.companion_nodes("Collection")
        return sorted(
            (n["temptype"], cls, n.get("conditional") or "COLLECTION")
            for cls, n in nodes.items()
            if n.get("kind") == "leaf"
        )

    def is_collection(self, cls: str) -> bool:
        """Whether a class is of the Collection companion, a set, span or span set."""
        node = self.om["companions"]["Collection"]
        return cls in (node.get("nodes") or node)

    def temporal_classes(self) -> tuple[list[str], dict[str, list[str]]]:
        """The classes of the temporal lattice and the bases of each, as #_build of
        MEOS.NET's tools/objectgen.py reads them: the lattice, each parent before its
        children; the template subtypes of the subtype axis (TInstant, TSequence,
        TSequenceSet) under Temporal; and each concrete class `<leaf><Inst|Seq|SeqSet>`
        objectModel.classes states, after the leaves, with its leaf and its subtype as
        bases, Python taking both where C# spends its one base on the leaf."""
        lattice = self.om["lattice"]
        order = sorted(lattice, key=lambda n: (lattice[n].get("depth", 0), n))
        bases = {n: [lattice[n]["parent"]] if lattice[n].get("parent") else [] for n in order}
        subtypes = [v["class"] for v in self.om["axes"]["subtype"]["values"] if v.get("class")]
        for sub in subtypes:
            bases[sub] = [order[0]]
        concrete = []
        for leaf in (n for n in order if lattice[n]["kind"] == "leaf"):
            for sub in subtypes:
                cls = leaf + SUBTYPE_SUFFIX[sub]
                if cls in self.om["classes"]:
                    bases[cls] = [leaf, sub]
                    concrete.append(cls)
        return order[:1] + subtypes + order[1:] + concrete, bases

    def bases(self, cls: str) -> list[str]:
        """The bases of a class: the two of a concrete temporal class
        (#temporal_classes), else its one #parent."""
        temporal = self.temporal_classes()[1]
        if cls in temporal:
            return temporal[cls]
        parent = self.parent(cls)
        return [parent] if parent else []

    def ancestors(self, cls: str) -> list[str]:
        """The ancestors of a class nearest first, in the order Python resolves a
        member through its #bases (the C3 linearization of its method resolution
        order), so TIntSeq reads TInt, TNumber, TSequence, then Temporal."""

        def merge(seqs: list[list[str]]) -> list[str]:
            out = []
            seqs = [list(q) for q in seqs if q]
            while seqs:
                for q in seqs:
                    head = q[0]
                    if not any(head in r[1:] for r in seqs):
                        break
                else:
                    raise ValueError(f"no consistent order for the bases of {cls}")
                out.append(head)
                seqs = [[x for x in q if x != head] for q in seqs]
                seqs = [q for q in seqs if q]
            return out

        def mro(c: str) -> list[str]:
            bs = self.bases(c)
            return [c] + merge([mro(b) for b in bs] + [bs])

        return mro(cls)[1:]

    def family_classes(self, family: str) -> list[str]:
        """The classes of a family, read off the catalog as #_family_of reads a
        function's family: the Value companion nodes the family conditions, or,
        for a family of #CORE_FAMILIES, the nodes of its companion no family
        conditions (the concrete sets, spans and span sets for COLLECTION), or,
        for TEMPORAL, #temporal_classes. A text and a geometry have no class,
        since they cross as Python values (#CONVERTED_ELEMENTS)."""
        if family == "TEMPORAL":
            return self.temporal_classes()[0]
        if family in CORE_FAMILIES:
            nodes = self.companion_nodes(CORE_FAMILIES[family])
            # Each parent before its children, as #emit declares a class after its base
            return sorted(
                (
                    cls
                    for cls, n in nodes.items()
                    if not n.get("conditional")
                    and n.get("kind") != "root"
                    and clean(self.om["classes"].get(cls, {}).get("cType") or "") + "*" not in CONVERTED_ELEMENTS
                ),
                key=lambda cls: (nodes[cls].get("depth", 0), cls),
            )
        nodes = self.om["companions"]["Value"]["nodes"]
        values = sorted(cls for cls, node in nodes.items() if node.get("conditional") == family)
        # The sets and the boxes the family conditions follow its values, as
        # MEOS.NET's Model reads the nodes of every companion
        for companion in ("Collection", "Box"):
            nodes = self.companion_nodes(companion)
            values += sorted(
                (cls for cls, n in nodes.items() if n.get("conditional") == family),
                key=lambda cls: (nodes[cls].get("depth", 0), cls),
            )
        return values

    def companion_nodes(self, companion: str) -> dict[str, dict]:
        """The nodes of an object-model companion, as #family_classes reads the Value companion's."""
        node = self.om["companions"][companion]
        return {cls: n for cls, n in (node.get("nodes") or node).items() if isinstance(n, dict)}

    def parent(self, cls: str) -> str | None:
        """The parent the catalog names for a class, in a companion of #CORE_FAMILIES,
        as #family_classes reads their nodes; for a class of the temporal lattice its
        first base (#temporal_classes)."""
        temporal = self.temporal_classes()[1]
        if cls in temporal:
            return (temporal[cls] or [None])[0]
        for companion in CORE_FAMILIES.values():
            node = self.companion_nodes(companion).get(cls)
            if node:
                return node.get("parent")
        return None

    def signature(self, fname: str):
        """The type hints and argument names pymeos_cffi exports for a function,
        the flat signature #emit_faithful_mixin calls through."""
        fn = getattr(self.cffi, fname, None)
        if fn is None:
            return None
        return typing.get_type_hints(fn, include_extras=True), fn.__code__.co_varnames[: fn.__code__.co_argcount]

    def aggregate_class(self, agg: dict, value_ctype: str) -> str | None:
        """The class of an aggregate, as #_family_of reads a function's family
        off its prefix: the leaf whose prefix is the SQL type of its values, else
        the class of the C type its transition takes them as, else, for the values
        of a base type (TimestampTz), the set class the catalog builds from one
        (``set_of_base``, TsTzSet)."""
        sql = (agg.get("args") or [None])[0]
        for name, node in self.om["lattice"].items():
            if node.get("kind") == "leaf" and sql in (node.get("prefixes") or []):
                return name
        ctype = clean(value_ctype)
        return self.class_of_ctype.get(ctype) or self.set_of_base.get(ctype)


class Generator:
    """The classes of one family, as #emit_faithful_mixin writes one mixin."""

    def __init__(self, model: Model, family: str):
        self.m = model
        self.family = family
        self.classes = model.family_classes(family)
        self.deferred: list[tuple[str, str, str]] = []
        # record -> its (field, annotation) per column and the SQL type or function it is a
        # row of, for each record a member answers the rows of (#rows)
        self.records: dict[str, tuple[list[tuple[str, str]], str]] = {}
        # class -> the members a class above hands down because its signatures name several
        # records, each class below answering its own (#rows)
        self.handed: dict[str, list[dict]] = {}

    def defer(self, cls: str, member: str, why: str) -> None:
        """Count a member left out, as #Stats counts a function not emitted."""
        self.deferred.append((cls, member, why))

    def held(self, slot: Slot) -> str | None:
        """The class a raw pointer slot holds, when this module emits it or the
        PyMEOS core defines it, as #_faithful_overloads unwraps an argument."""
        cls = self.m.class_of_ctype.get(slot.ctype or "") if slot.raw else None
        if cls and (cls in self.classes or hasattr(self.m.pymeos, cls)):
            return cls
        return None

    def by_value(self, param: dict | None) -> str | None:
        """The by-value class a catalog slot holds, when this module emits it or
        the PyMEOS core defines it."""
        cls = self.m.by_value.get((param or {}).get("typedef"))
        if cls and (cls in self.classes or hasattr(self.m.pymeos, cls)):
            return cls
        return None

    def argument(
        self,
        name: str,
        slot: Slot,
        param: dict | None = None,
        sql_type: str | None = None,
        geodetic: str = "False",
    ) -> tuple[str, ...] | None:
        """(annotation, expression[, name]) of one argument, as #_faithful_overloads
        unwraps an argument to its _inner; a by-value class, a time and a WKB
        variant as the catalog states them, the variant under the name of the
        byte order it is read from, a geometry as a shapely geometry read as a
        geography when ``geodetic``, a Python expression, holds. The items of a list
        are read through #elements of pymeos/_elements.py, which refuses a None one. A None
        given for a value MEOS takes by pointer is the NULL: MEOS answers its error for an
        argument it needs, and reads one its annotation states as optional."""
        cls = self.by_value(param)
        if cls and slot.is_list:
            # An array of by-value elements (h3indexset_make's values, typedef H3Index) takes
            # the value each holds, as a list of a held class below takes each _inner
            expr = f"[x._inner for x in elements({name})]"
            return f"list[{cls}]", (f"{expr} if {name} is not None else None" if slot.optional else expr)
        if cls:
            return cls, f"{name}._inner"
        base = clean((param or {}).get("cType") or "")
        if base in TIME_ARGUMENTS:
            python, convert = TIME_ARGUMENTS[base]
            if sql_type is None:
                # A function no SQL signature states reads a text by the text decoder the
                # catalog states for the C type (typeEncodings: timestamptz_in for TimestampTz)
                return python, self.text_or(base, name, f"{convert}({name})")
            return self.read_text(sql_type, name, python, f"{convert}({name})")
        if slot.is_list and base.endswith("*") and base[:-1] in TIME_ARGUMENTS:
            # An array of time values (dateset_make's const DateADT *) takes each element
            # as a time argument is taken, its text included, as #element reads each element
            # of a time array
            python, convert = TIME_ARGUMENTS[base[:-1]]
            return f"list[{python}]", f"[{self.text_or(base[:-1], 'x', f'{convert}(x)')} for x in elements({name})]"
        element = self.m.class_of_ctype.get(f"{slot.ctype}*") if slot.is_list and slot.raw else None
        if element and not slot.ctype.endswith("*") and (element in self.classes or hasattr(self.m.pymeos, element)):
            # An array of values one after another (spanset_make's Span *) takes the value
            # each element holds, as #element reads such an array by the address of one
            return f"list[{element}]", f"[x._inner[0] for x in elements({name})]"
        if slot.is_list and slot.raw and slot.ctype == GEOMETRY:
            # An array of geometries (geoset_make) takes each as a geometry argument is taken,
            # its text included
            return "list[shpb.BaseGeometry]", f"[{self.geometry('x', geodetic)} for x in elements({name})]"
        if (param or {}).get("name") == "variant" and sql_type == "text":
            # The SQL function takes the byte order, named as the hand classes name it
            # in as_hexwkb(endian), read through wkb_variant_from_endian(endian)
            return "str", "wkb_variant_from_endian(endian)", "endian"
        cls = self.held(slot)
        if cls and slot.is_list:
            expr = f"[x._inner for x in elements({name})]"
            return f"list[{cls}]", (f"{expr} if {name} is not None else None" if slot.optional else expr)
        if cls:
            return cls, f"{name}._inner if {name} is not None else None"
        if slot.raw and slot.ctype == "Interval*" and not slot.is_list:
            # An interval crosses as a timedelta, as the hand classes pass timedelta_to_interval(delta),
            # or as its text, read by the text decoder the catalog states (interval_in)
            expr = self.text_or("Interval", name, f"timedelta_to_interval({name})")
            return "timedelta", f"{expr} if {name} is not None else None"
        if slot.raw and slot.ctype == GEOMETRY and not slot.is_list:
            expr = self.geometry(name, geodetic)
            return "shpb.BaseGeometry", f"{expr} if {name} is not None else None"
        if slot.raw and slot.ctype and slot.ctype.endswith("*"):
            return None
        text = self.enum_text(base)
        if text and not slot.is_list:
            # An enumeration MEOS reads as text (enums[].text: interpType's interptype_from_string)
            # crosses as the text the SQL functions take ('linear'), read by MEOS's own function,
            # as #enum_text of MEOS.NET's tools/objectgen.py reads it
            expr = f"{text['fromString']}({name})"
            return "str", (f"{expr} if {name} is not None else None" if slot.optional else expr)
        if slot.is_list:
            # An array of base values crosses as the list itself, its elements read as they are
            if slot.null_elements:
                return self.read_text(sql_type, name, slot.python, name)
            return self.read_text(sql_type, name, slot.python, f"elements({name})")
        return self.read_text(sql_type, name, slot.python, name)

    def geometry(self, name: str, geodetic: str) -> str:
        """The expression reading the geometry ``name``: a shapely geometry, as the hand
        classes pass geo_to_gserialized(geom, geodetic), geodetic the flag #member decides,
        or its text, read by the text reader the catalog states for a geometry and for a
        geography (typeEncodings readers.text: geom_from_ewkt, geog_from_ewkt), the one the
        same geodetic decision picks, as #read_text reads a base value's text."""
        expr = f"geo_to_gserialized({name}, {geodetic})"
        readers = (
            ((self.m.idl.get("typeEncodings") or {}).get(clean(GEOMETRY).rstrip("*")) or {}).get("readers") or {}
        ).get("text") or {}
        geom, geog = readers.get("geometry"), readers.get("geography")
        if geom and geog and hasattr(self.m.cffi, geom) and hasattr(self.m.cffi, geog):
            text = {"False": f"{geom}({name})", "True": f"{geog}({name})"}.get(
                geodetic, f"({geog}({name}) if {geodetic} else {geom}({name}))"
            )
            expr = f"({text} if isinstance({name}, str) else {expr})"
        return expr

    def text_or(self, ctype: str, name: str, expr: str) -> str:
        """The expression reading ``name`` by the text decoder the catalog states for
        ``ctype`` (typeEncodings decoders.text and decoderAux: interval_in(name, -1) for
        an Interval) when it is a text, by ``expr`` otherwise; ``expr`` alone when the
        catalog states no decoder pymeos_cffi exports."""
        enc = (self.m.idl.get("typeEncodings") or {}).get(ctype) or {}
        decoder = (enc.get("decoders") or {}).get("text")
        if not decoder or not hasattr(self.m.cffi, decoder):
            return expr
        aux = "".join(f", {a['default']}" for a in (enc.get("decoderAux") or {}).get("text") or [])
        return f"({decoder}({name}{aux}) if isinstance({name}, str) else {expr})"

    def enum_text(self, ctype: str) -> dict | None:
        """The text pair (name, fromString) the catalog states for an enumeration, when
        pymeos_cffi exports both functions, or None."""
        for e in self.m.idl.get("enums") or []:
            text = e.get("text") or {}
            if e["name"] == ctype and all(hasattr(self.m.cffi, text.get(k) or "") for k in ("name", "fromString")):
                return text
        return None

    def read_text(self, sql_type: str | None, name: str, python: str, expr: str) -> tuple[str, str]:
        """(annotation, expression) of a base value that may also be given as its text,
        read by the text reader the catalog states for its SQL type (``sqlTypes``,
        ``element.codec.decoder``: ``int32_in`` for an integer, ``timestamptz_in`` for
        a timestamptz), as the hand classes read ``IntSpan(lower="7", ...)`` through
        int_in and a TsTzSpan's bounds through pg_timestamptz_in."""
        element = ((self.m.idl.get("sqlTypes") or {}).get(sql_type or "") or {}).get("element") or {}
        codec = element.get("codec") or {}
        if python == "str" or codec.get("kind") != "text" or not codec.get("decoder") or not element.get("byValue"):
            return python, expr
        if not hasattr(self.m.cffi, codec["decoder"]):
            return python, expr
        aux = "".join(f", {a['default']}" for a in codec.get("decoderAux") or [])
        # The annotation stays the value's own: #dispatcher tells overloads apart by it
        return python, f"({codec['decoder']}({name}{aux}) if isinstance({name}, str) else {expr})"

    def answer(self, hint: typing.Any, expr: str, ret: dict | None = None) -> str | None:
        """The expression of one answer, as #_result_return post-processes one:
        a class this module emits is wrapped in it, a temporal value and a
        collection as the PyMEOS core's factories wrap them, and another class
        of the core by its own constructor."""
        slot = hint if isinstance(hint, Slot) else Slot(hint)
        if slot.boxed:
            one = copy.copy(slot)
            one.is_list, one.boxed = False, False
            # A boxed text is read as a text element is (#element)
            inner = "text_to_cstring(_v)" if one.ctype == "text*" else self.answer(one, "_v", ret)
            if inner is None:
                return None
            return f"(lambda _v: {inner})({expr}[0]) if {expr} is not None else None"
        held = self.by_value(ret)
        if held:
            return f"_wrap({held}, {expr})" if held in self.classes else f"_wrap(pymeos.{held}, {expr})"
        # The type answered: the C type pymeos_cffi states, which is the value an
        # out-parameter writes (a DateADT of dateset_value_n), else the C return
        base = slot.ctype if slot.ctype in TIME_ANSWERS else clean((ret or {}).get("c") or "")
        if base in TIME_ANSWERS:
            return f"{TIME_ANSWERS[base][1]}({expr}) if {expr} is not None else None"
        cls = self.held(slot)
        if cls and self.m.is_collection(cls) and self.m.companion_nodes("Collection")[cls].get("kind") != "leaf":
            # A set, span or span set of a class with subclasses is the class of the
            # type its header carries, as MEOS.NET's MEOSFactory answers it
            return f"_collection({expr})"
        if cls and self.family == "TEMPORAL" and self.m.is_temporal(cls):
            # A temporal value is the class of its type and subtype, as the
            # module's table (#emit) reads them
            return f"_temporal({expr})"
        if cls in self.classes:
            return f"_wrap({cls}, {expr})"
        if cls and self.m.is_temporal(cls):
            return f"_temporal({expr})"
        if cls and self.m.is_collection(cls):
            return f"_collection({expr})"
        if cls:
            return f"_wrap(pymeos.{cls}, {expr})"
        if slot.raw and slot.ctype == "Interval*":
            # An interval answers a timedelta, as the hand classes read interval_to_timedelta(...).
            return f"interval_to_timedelta({expr}) if {expr} is not None else None"
        if slot.raw and slot.ctype == GEOMETRY:
            # A geometry answers a shapely geometry, as #element reads one of an array.
            return f"None if {expr} is None or {expr} == _ffi.NULL else gserialized_to_shapely_geometry({expr})"
        if slot.raw and slot.ctype and slot.ctype.endswith("*"):
            return None
        return expr

    def element(self, slot: Slot, expr: str) -> str | None:
        """The expression of one element of an array answer, read as the hand
        classes read ``elems[i]``: a scalar as CFFI gives it, a text or a
        geometry through its conversion, a pointer as #answer reads one."""
        ctype = slot.ctype[:-1]
        if ctype in SCALAR_ELEMENTS:
            return expr
        if ctype in CONVERTED_ELEMENTS:
            return f"{CONVERTED_ELEMENTS[ctype]}({expr})"
        if ctype in TIME_ANSWERS:
            # A time element is read as a time answer is, as #map_array_item of
            # MEOS.NET's tools/objectgen.py reads a TimestampTz or a DateADT array
            return f"{TIME_ANSWERS[ctype][1]}({expr})"
        if not ctype.endswith("*"):
            if f"{ctype}*" in self.m.class_of_ctype and expr.endswith("[i]"):
                # Values one after another in one block (spanset_spans) are each the
                # address of one, holding the block (#element_at of pymeos/_elements.py),
                # as MEOS.NET's ReleaseTests read spanset_spans
                one = copy.copy(slot)
                one.ctype, one.is_list = f"{ctype}*", False
                return self.answer(one, f"element_at({expr[:-3]}, i)")
            # A Datum states no type to read it as.
            return None
        one = copy.copy(slot)
        one.ctype, one.is_list = ctype, False
        return self.answer(one, expr)

    def array(self, hints: tuple, over: str | None = None) -> tuple[str, str] | None:
        """(expression over ``_r``, annotation) of an answer that is an array
        and its count, as the hand classes read ``elems, count = f(...)`` into
        ``[... elems[i] ... for i in range(count)]``. An array of one element for each
        value of the argument ``over`` (`tspatialarr_as_text`) is answered without a count."""
        if over is None and (len(hints) != 2 or Slot(hints[1]).ctype != "int32_t"):
            return None
        elems, count = ("_r[0]", "_r[1]") if over is None else ("_r", f"len({over})")
        slot = Slot(hints[0])
        if not (slot.raw and slot.ctype and slot.ctype.endswith("*")):
            return None
        one = self.element(slot, f"{elems}[i]")
        if one is None:
            return None
        ctype = slot.ctype[:-1]
        cls = self.m.class_of_ctype.get(ctype)
        if ctype in SCALAR_ELEMENTS:
            annotation = f"list[{SCALAR_ELEMENTS[ctype]}]"
        elif ctype in ("text*", "char*"):
            annotation = "list[str]"
        elif ctype in TIME_ANSWERS:
            annotation = f"list[{TIME_ANSWERS[ctype][0]}]"
        elif cls in self.classes:
            annotation = f"list[{cls}]"
        else:
            annotation = "list"
        return f"[{one} for i in range({count})] if {elems} is not None else None", f"{annotation} | None"

    def arrays(self, hints: tuple, entry: dict) -> tuple[str, str] | None:
        """(expression over ``_r``, annotation) of an array answer beside the parallel
        arrays it fills (shape.outputArrays: the bins of tfloat_value_split), as
        #map_tuple_return of MEOS.NET's tools/objectgen.py reads them: a tuple of
        the answered array, then each filled one in the catalog's order (#array_items).
        A filled array flagging the absent elements of the answered one
        (``arrayShape.nulls``: the nodata pixels of dumpValues) is read into it, a flagged
        element None, as the arrays of values MEOS takes hold one."""
        items = self.array_items(hints, entry)
        if items is None:
            return None
        parts, annotations = zip(*items, strict=True)
        flags = {(s.get("arrayShape") or {}).get("nulls") for s in entry.get("sqlSignatures") or []}
        if [a["param"] for a in entry["shape"]["outputArrays"]] == [*(flags - {None})]:
            one = parts[0].removeprefix("[").removesuffix(" for i in range(_r[-1])]")
            return (
                f"[None if _r[1] and _r[1][i] else {one} for i in range(_r[-1])] if _r[0] is not None else None",
                f"{annotations[0][:-1]} | None] | None",
            )
        return (
            f"({', '.join(parts)}) if _r[0] is not None else None",
            f"tuple[{', '.join(annotations)}] | None",
        )

    def array_items(self, hints: tuple, entry: dict) -> list[tuple[str, str]] | None:
        """(expression over ``_r``, annotation) of the array a function answers, then of each
        one it fills in the catalog's order, each a list read as #array reads one over the one
        count. An array MEOS leaves NULL (the z coordinates of a point without Z) is an empty
        list."""
        shape = entry.get("shape") or {}
        outputs = shape.get("outputArrays") or []
        if not (shape.get("arrayReturn") and outputs) or len(hints) != len(outputs) + 2:
            return None
        if Slot(hints[-1]).ctype != "int32_t":
            return None
        parts, annotations = [], []
        # A filled array `TYPE **bins` is read off the catalog's parameter, one star off
        # for the handle MEOS writes through, as #map_tuple_return takes two off for
        # TYPE (pymeos_cffi annotates bins `double *` but values of jsonb_each `Jsonb ***`)
        params = {q["name"]: q for q in entry.get("params") or []}
        filled = [clean(params.get(a["param"], {}).get("canonical") or "")[:-1] for a in outputs]
        for k, hint in enumerate(hints[:-1]):
            slot = Slot(hint)
            count = f"_r[-1] if _r[{k}] else 0" if k > 0 else "_r[-1]"
            if k > 0:
                param = params.get(outputs[k - 1]["param"])
                held = self.by_value(param)
                if held:
                    # A filled array of by-value elements (th3index_unnest's H3Index values)
                    # is a list of each held in its class, as #returned reads h3indexset_values
                    parts.append(f"[{self.answer(None, f'_r[{k}][i]', param)} for i in range({count})]")
                    annotations.append(f"list[{held}]" if held in self.classes else f"list[pymeos.{held}]")
                    continue
                slot = copy.copy(slot)
                slot.ctype, slot.is_list, slot.boxed = filled[k - 1] or None, False, False
            if not (slot.ctype and slot.ctype.endswith("*")):
                return None
            one = self.element(slot, f"_r[{k}][i]")
            if one is None:
                return None
            ctype = slot.ctype[:-1]
            cls = self.m.class_of_ctype.get(ctype)
            if ctype in SCALAR_ELEMENTS:
                annotations.append(f"list[{SCALAR_ELEMENTS[ctype]}]")
            elif ctype == "text*":
                annotations.append("list[str]")
            elif ctype in TIME_ANSWERS:
                annotations.append(f"list[{TIME_ANSWERS[ctype][0]}]")
            elif ctype == GEOMETRY:
                annotations.append("list[shpb.BaseGeometry]")
            elif cls in self.classes:
                annotations.append(f"list[{cls}]")
            elif cls:
                annotations.append(f"list[pymeos.{cls}]")
            else:
                annotations.append("list")
            parts.append(f"[{one} for i in range({count})]")
        return list(zip(parts, annotations, strict=True))

    # -- rows ---------------------------------------------------------------

    def has_rows(self, fname: str) -> bool:
        """Whether a signature of the function states the columns of the rows it answers."""
        f = self.m.functions.get(fname) or {}
        return any(s.get("columns") for s in f.get("sqlSignatures") or [])

    @staticmethod
    def sql_fn(f: dict, sig: dict) -> str:
        """The SQL name of the function a signature of f states."""
        return sig.get("sqlName") or f.get("sqlfn") or ""

    def at_or_above(self, above: str, cls: str) -> bool:
        """Whether ``above`` is the class or one of its ancestors."""
        return above == cls or above in self.m.ancestors(cls)

    def column_class(self, types: list[str]) -> str | None:
        """The nearest class above the classes of a column's SQL types over the signatures
        (``tint`` and ``tfloat`` give TNumber), or None when one of them has no class."""
        common = None
        for t in types:
            cls = self.m.sql_class.get(t)
            if cls is None:
                return None
            if common is None:
                common = cls
                continue
            common = next((c for c in [common, *self.m.ancestors(common)] if self.at_or_above(c, cls)), None)
            if common is None:
                return None
        return common

    def row_signatures(self, f: dict, name: str, receiver: int, cls: str) -> list[dict]:
        """The signatures stating the rows a member of the class answers: those over the
        class, a class above it or a class below it, or every one when none is over a type
        of a class (a raster); of these, when they are of several SQL functions
        (``valueCount`` and ``valuePercent`` over ``raster_value_count``), those of the SQL
        function the member is named as."""
        sigs = [s for s in f.get("sqlSignatures") or [] if s.get("columns")]

        def over(s: dict) -> str | None:
            args = s.get("args") or []
            return self.m.sql_class.get(args[receiver]) if 0 <= receiver < len(args) else None

        classed = any(over(s) for s in f.get("sqlSignatures") or [])
        out = [
            s
            for s in sigs
            if receiver < 0
            or not classed
            or (over(s) and (self.at_or_above(cls, over(s)) or self.at_or_above(over(s), cls)))
        ]
        if len({self.sql_fn(f, s) for s in out}) > 1:
            out = [s for s in out if snake(self.sql_fn(f, s)) == name]
        return out

    def row_name(self, f: dict, sig: dict) -> str:
        """The name of the record a row of the signature is: its SQL type (``ret``), each
        word spelled as the class of that name spells it (``int_tstzspanset`` is
        IntTsTzSpanSet) or the struct (``geomval`` is GeomVal), else the SQL name of the function when the type is ``record``
        (``jsonbEach`` is JsonbEach)."""
        ret = sig.get("ret") or "record"
        if ret == "record":
            n = self.sql_fn(f, sig)
            return n[:1].upper() + n[1:]
        spelled = {c.lower(): c for c in [*self.m.struct_fields, *self.m.om["classes"], *self.m.om["lattice"]]}
        return "".join(spelled.get(w, w[:1].upper() + w[1:]) for w in ret.split("_"))

    @staticmethod
    def field_name(column: str) -> str:
        """The name of the field of a column in the Python idiom: ``frame_id`` stays, ``W`` is ``w``."""
        return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", column).lower()

    def element_annotation(self, ctype: str) -> str:
        """The annotation of one element of an array of C type ``ctype`` (pointer to it),
        as #array and #arrays annotate the list of them."""
        cls = self.m.class_of_ctype.get(ctype)
        if ctype in SCALAR_ELEMENTS:
            return SCALAR_ELEMENTS[ctype]
        if ctype == "text*":
            return "str"
        if ctype in TIME_ANSWERS:
            return TIME_ANSWERS[ctype][0]
        if ctype == GEOMETRY:
            return "shpb.BaseGeometry"
        if cls in self.classes:
            return cls
        if cls:
            return f"pymeos.{cls}"
        return "typing.Any"

    def row_items(self, ret, entry: dict) -> tuple[list[dict], str, str] | None:
        """The pieces of an answer of rows: for each array MEOS answers or fills, the
        expression of its element ``i`` and its annotation, and for a value answered beside
        them the value itself; then the count of the rows and the test that MEOS answered.
        Each piece is read as #array and #arrays read it, over the one count MEOS writes."""
        args = typing.get_args(ret) if typing.get_origin(ret) is tuple else ()
        if not args or Slot(args[-1]).ctype not in ("int32_t", "int"):
            return None
        shape = entry.get("shape") or {}
        outputs = shape.get("outputArrays") or []
        params = {q["name"]: q for q in entry.get("params") or []}
        items = []
        for k, hint in enumerate(args[:-1]):
            slot = Slot(hint)
            array = k > 0 or shape.get("arrayReturn")
            if not array:
                # A value answered beside the arrays it fills (tpoint_as_mvtgeom's geometry)
                one = self.answer(hint, "_r[0]")
                if one is None:
                    return None
                items.append({"expr": one, "ann": self.element_annotation(slot.ctype or ""), "array": False})
                continue
            if k > 0:
                # A filled array `TYPE **bins` is read off the catalog's parameter, as #arrays reads it
                out = outputs[k - 1]
                param = params.get(out["param"])
                held = self.by_value(param)
                if held:
                    one = self.answer(None, f"_r[{k}][i]", param)
                    items.append(
                        {
                            "expr": one,
                            "ann": held if held in self.classes else f"pymeos.{held}",
                            "array": True,
                            "param": out["param"],
                        }
                    )
                    continue
                slot = copy.copy(slot)
                slot.ctype = clean((param or {}).get("canonical") or "")[:-1] or None
                slot.is_list, slot.boxed = False, False
            if not (slot.ctype and slot.ctype.endswith("*")):
                return None
            struct = self.m.struct_fields.get(slot.ctype[:-1])
            if k == 0 and struct and f"{slot.ctype[:-1]}*" not in self.m.class_of_ctype:
                # An array of structs no class holds (raster_dump_as_polygons's GeomVal) is
                # read by the fields its columns name (#row_column)
                items.append({"slot": slot, "fields": struct, "array": True})
                continue
            one = self.element(slot, f"_r[{k}][i]")
            if one is None:
                return None
            item = {"expr": one, "ann": self.element_annotation(slot.ctype[:-1]), "array": True}
            if k > 0:
                item["param"] = outputs[k - 1]["param"]
            items.append(item)
        return items, f"_r[{len(args) - 1}]", "_r[0] is not None"

    def row_column(
        self, entry: dict, col: dict, types: list[str], items: list[dict], count: str, ret_set: bool
    ) -> tuple[str, str] | None:
        """The annotation of a column of the rows of a function and the expression of its
        value in row ``i``, as the catalog states the column's source (``from``): the row's
        number (``ordinal``); an element of the array the function answers, a value of a
        group of its elements (``element``, ``offset``); an element of an output array, or
        the whole of it for the one row of a function answering one."""
        src = col["from"]
        shape = entry.get("shape") or {}
        if src == "ordinal":
            return "int", "i + 1" if ret_set else "1"
        if "field" in col:
            # A field of the struct in row ``i`` (the ``val`` of a GeomVal), read as an element
            # of an array of its C type is, as #blockFields of MEOS.js reads one
            ctype = items[0].get("fields", {}).get(col["field"]) if src == "return" and ret_set else None
            if ctype is None:
                return None
            slot = copy.copy(items[0]["slot"])
            slot.ctype = f"{ctype}*"
            one = self.element(slot, f"_r[0][i].{col['field']}")
            return (self.element_annotation(ctype), one) if one is not None else None
        if any("fields" in it for it in items):
            return None
        if src == "return":
            item = items[0]
        else:
            item = next((it for it in items if it.get("param") == src), None)
            if item is None:
                return None
        expr, ann = item["expr"], item["ann"]
        if not item["array"]:
            if ret_set:
                return None
        elif "element" in col:
            g = (shape.get("arrayReturn") or {}).get("groupSize")
            k = col["element"]
            idx = f"i * {g} + {k}" if ret_set and g else None if ret_set else str(k)
            if idx is None:
                return None
            expr = re.sub(r"\[i\]", f"[{idx}]", expr)
            if "offset" in col:
                expr = f"{expr} + {col['offset']}"
        elif not ret_set:
            listed = any(a["param"] == src and a.get("lengthFrom") for a in shape.get("outputArrays") or [])
            if not listed:
                return None
            return f"list[{ann}]", f"[{expr} for i in range({count})]"
        narrow = self.column_class(types)
        held = ann.removeprefix("pymeos.")
        if (
            narrow
            and narrow != held
            and self.at_or_above(held, narrow)
            and ("_temporal(" in expr or "_collection(" in expr)
        ):
            ann = narrow if narrow in self.classes else f"pymeos.{narrow}"
        return ann, expr

    def record(self, entry: dict, hints, fname: str) -> tuple[str, str] | None:
        """(expression over ``_r``, annotation) of a member answering a record the object
        model states (``record``: the IndexNeighbor of rtree_nn_cursor_next), each field
        the result or the out parameter it names, as #rows answers the record of one row.
        A ``bool`` result no field reads says whether there is a record. The fields of a
        function answering parallel arrays (the PointCoords of tpoint_coords) are the lists
        #array_items reads."""
        f = self.m.functions.get(fname) or {}
        out = (f.get("shape") or {}).get("outParams") or []
        parts = typing.get_args(hints.get("return"))
        items = self.array_items(parts, f)
        if items is not None:
            at = [None, *(a["param"] for a in f["shape"]["outputArrays"])]
            read = [items[at.index(x.get("param"))] for x in entry["record"]["fields"]]
            rec = entry["record"]["name"]
            names = [self.field_name(x["name"]) for x in entry["record"]["fields"]]
            self.records[rec] = ([(n, a) for n, (_, a) in zip(names, read, strict=True)], fname)
            return f"{rec}({', '.join(e for e, _ in read)}) if _r[0] is not None else None", f"{rec} | None"
        if len(parts) != len(out) + 1:
            return None
        rec = entry["record"]["name"]
        fields, exprs = [], []
        for f in entry["record"]["fields"]:
            at = 0 if f.get("result") else 1 + out.index(f["param"])
            # An out parameter MEOS may leave unwritten is one pymeos_cffi may answer None,
            # which a record that is there does not hold
            hint = next(iter(a for a in typing.get_args(parts[at]) if a is not type(None)), None)
            slot = Slot(parts[at] if typing.get_origin(parts[at]) is typing.Annotated else hint)
            python = SCALAR_ELEMENTS.get(slot.ctype)
            if python is None:
                return None
            fields.append((self.field_name(f["name"]), python))
            exprs.append(f"_r[{at}]")
        self.records[rec] = (fields, fname)
        whole = any(f.get("result") for f in entry["record"]["fields"])
        make = f"{rec}({', '.join(exprs)})"
        return (make, rec) if whole else (f"{make} if _r[0] else None", f"{rec} | None")

    def rows(self, cls: str, entry: dict, hints, fname: str, receiver: int) -> tuple[str, str] | None:
        """(expression over ``_r``, annotation) of a member answering the rows of a
        function, as the catalog's signatures over the class state them: a list of records,
        one a row, or the record of the one row a signature not ``retSet`` answers. The
        record is named as #row_name names it, and its fields are the columns, in their
        order. A member over a class whose signatures name several records goes to the
        classes below it, each answering the record its own signatures name."""
        f = self.m.functions.get(fname) or {}
        handed = entry in self.handed.get(cls, [])
        if handed and receiver < 0:
            # A member handed down is a member of the classes whose values it is called
            # on; a template subtype below Temporal is none of them.
            return None
        name = snake(entry["ooName"])
        sigs = self.row_signatures(f, name, receiver, cls)
        names = sorted({self.row_name(f, s) for s in sigs})
        if len(names) > 1:
            below = [c for c in self.classes if self.m.parent(c) == cls]
            for c in below:
                self.handed.setdefault(c, []).append(entry)
            if not below:
                self.defer(cls, entry["ooName"], f"{fname} answers the rows of {', '.join(names)}")
            return None
        if not names:
            if not handed:
                self.defer(cls, entry["ooName"], f"no signature of {fname} states its rows")
            return None
        rec = names[0]
        if rec in self.m.om["classes"] or rec in self.m.om["lattice"]:
            self.defer(cls, entry["ooName"], f"the record {rec} of {fname} is the name of a class")
            return None
        sig = sigs[0]
        ret_set = bool(sig.get("retSet"))
        got = self.row_items(hints.get("return"), f)
        if got is None:
            self.defer(cls, entry["ooName"], f"{fname} answers arrays no row reads")
            return None
        items, count, guard = got
        fields, exprs = [], []
        for k, col in enumerate(sig["columns"]):
            types = []
            for s in sigs:
                other = (s.get("columns") or [{}] * (k + 1))[k] if k < len(s.get("columns") or []) else {}
                if other.get("name") != col["name"] or other.get("from") != col["from"]:
                    self.defer(cls, entry["ooName"], f"the columns of {rec} differ between its signatures")
                    return None
                types.append(other.get("type"))
            got = self.row_column(f, col, types, items, count, ret_set)
            if got is None:
                self.defer(cls, entry["ooName"], f"column {col['name']} of {rec} from {fname}")
                return None
            fields.append((self.field_name(col["name"]), got[0]))
            exprs.append(got[1])
        known = self.records.get(rec)
        if known is not None and known[0] != fields:
            self.defer(cls, entry["ooName"], f"the record {rec} has other fields elsewhere")
            return None
        of = self.sql_fn(f, sig) if (sig.get("ret") or "record") == "record" else sig["ret"]
        self.records[rec] = (fields, of)
        make = f"{rec}({', '.join(exprs)})"
        g = (f.get("shape") or {}).get("arrayReturn", {}).get("groupSize")
        n = f"{count} // {g}" if g and any("element" in c for c in sig["columns"]) else count
        if ret_set:
            return f"[{make} for i in range({n})] if {guard} else None", f"list[{rec}] | None"
        return f"{make} if {guard} else None", f"{rec} | None"

    def returned(self, hints, fname: str | None = None) -> tuple[str, str] | None:
        """(expression over ``_r``, annotation) of a function's answer."""
        catalog = (self.m.functions.get(fname) or {}).get("returnType") if fname else None
        # A predicate MEOS answers as an int of three values, its SQL function a boolean,
        # is a bool or None, as the PostgreSQL wrapper writes NULL for a negative answer
        rets = {s.get("ret") for s in (self.m.functions.get(fname) or {}).get("sqlSignatures") or []}
        if clean((catalog or {}).get("c") or "") == "int32_t" and rets == {"boolean"}:
            return "None if _r < 0 else _r > 0", "bool | None"
        entry = self.m.functions.get(fname) or {}
        shape = entry.get("shape") or {}
        held = self.by_value(catalog)
        if held and shape.get("arrayReturn"):
            # An array of by-value elements (h3indexset_values, typedef H3Index) is the
            # list of each held in its class, as #array reads an array and its count
            one = self.answer(None, "_r[0][i]", catalog)
            return f"[{one} for i in range(_r[1])] if _r[0] is not None else None", f"list[{held}] | None"
        if held:
            return self.answer(None, "_r", catalog), self.annotation(held)
        # The value an out-parameter of a by-value type writes (h3indexset_value_n's
        # result, typedef H3Index) is held in its class, as a by-value answer above
        written = [p for p in entry.get("params") or [] if p.get("name") in (shape.get("outParams") or [])]
        held = self.by_value(written[0]) if len(written) == 1 and shape.get("nullableResult") else None
        if held:
            return self.answer(None, "_r", written[0]), self.annotation(held)
        if clean((catalog or {}).get("c") or "") in TIME_ANSWERS:
            return self.answer(None, "_r", catalog), f"{TIME_ANSWERS[clean(catalog['c'])][0]} | None"
        ret = hints.get("return")
        # pymeos_cffi states a void answer Annotated[None, 'void']
        if ret is None or ret is type(None) or typing.get_args(ret)[:1] == (type(None),):
            return "None", "None"
        if typing.get_origin(ret) is tuple and self.array(typing.get_args(ret)):
            return self.array(typing.get_args(ret))
        if typing.get_origin(ret) is tuple and self.arrays(typing.get_args(ret), entry):
            return self.arrays(typing.get_args(ret), entry)
        if typing.get_origin(ret) is tuple:
            parts = [self.answer(h, f"_r[{i}]") for i, h in enumerate(typing.get_args(ret))]
            if any(p is None for p in parts):
                return None
            return "(" + ", ".join(parts) + ")", "tuple"
        # An array as long as an array the function takes
        length = (shape.get("arrayReturn") or {}).get("lengthFrom") or {}
        taken = [a["param"] for a in shape.get("inputArrays") or [] if a.get("lengthFrom") == length]
        if length.get("kind") == "param" and len(taken) == 1:
            return self.array((ret,), taken[0])
        one = self.answer(ret, "_r")
        if one is None:
            return None
        slot = Slot(ret)
        if slot.ctype == "Interval*":
            return one, "timedelta | None"
        if slot.ctype == GEOMETRY:
            return one, "shpb.BaseGeometry | None"
        if slot.ctype in TIME_ANSWERS:
            return one, f"{TIME_ANSWERS[slot.ctype][0]} | None"
        cls = self.held(slot)
        if cls:
            return one, self.annotation(cls)
        # A scalar answers the Python type pymeos_cffi states (Annotated[bool, 'bool']),
        # None when it may be missing (a value an out-parameter writes)
        return one, slot.python + (" | None" if slot.optional else "")

    def annotation(self, cls: str) -> str:
        """The annotation of an answer of a class, as #answer wraps it: a class this
        module emits by its name, a class of the PyMEOS core by ``pymeos.<name>``."""
        return f"{cls} | None" if cls in self.classes else f"pymeos.{cls} | None"

    def blocks(self, fname: str) -> tuple[dict[str, dict], dict[str, tuple[str, str]]]:
        """The blocks of values a function takes, as #blocks of GoMEOS's tools/objectgen.py
        reads them: an array the catalog lays out (``sqlSignatures[].inputShape``) with rows
        or columns is one list of rows to the caller, and to MEOS its elements row by row,
        its rows, its columns and either its NULL flags or the value a NULL element passes
        (``raster_set_values`` takes the pixels of a block and the pixels it leaves). Answers
        the blocks by the parameter holding their elements and, by parameter, the block each
        part is of and the field of #block of pymeos/_elements.py stating it."""
        blocks: dict[str, dict] = {}
        parts: dict[str, tuple[str, str]] = {}
        for sig in (self.m.functions.get(fname) or {}).get("sqlSignatures") or []:
            for lay in (sig.get("inputShape") or {}).values():
                if not (lay.get("rows") or lay.get("columns")):
                    continue
                name = lay["values"]
                blocks[name] = {"null": lay.get("nullElement"), "signature": sig}
                parts[name] = (name, "values")
                for part, field in (("rows", "height"), ("columns", "width"), ("nulls", "nulls")):
                    if lay.get(part):
                        parts[lay[part]] = (name, field)
        return blocks, parts

    def block_argument(self, name: str, hint, field: str, block: str, null: str | None, first: bool) -> str:
        """The expression of one part of a block (#blocks): the block is laid out by the first
        part the call reads and held under its name for the others."""
        slot = Slot(hint)
        held = f"_{block}"
        optional = ", optional=True" if null is not None else ""
        read = f"({held} := block({block!r}, {block}, {(null or '0').capitalize()}{optional}))" if first else held
        if field == "values" and not slot.is_list:
            # An array pymeos_cffi takes by its pointer (raster_set_values's noset)
            return f"_ffi.new('{slot.ctype[:-1]}[]', {held}.values) if {read}.values else None"
        return f"{read}.{field}"

    def member(self, cls: str, entry: dict) -> dict | None:
        """One method or operator of the object model, as #emit_faithful_mixin
        writes one member: the receiver is the argument of the class's own type,
        the second for an operator the model reflects onto its right operand."""
        fname = entry["function"]
        sig = self.m.signature(fname)
        if sig is None:
            self.defer(cls, entry["ooName"], f"{fname} is not in pymeos_cffi")
            return None
        hints, names = sig
        spec = self.m.om["classes"][cls]
        slots = self.m.slots(fname, len(names)) or [None] * len(names)
        sql_types, sql_defaults = self.m.sql_arguments(fname, len(names))
        at = 1 if entry.get("receiver") == "right" else 0
        if spec.get("byValue"):
            receiver = names[at] if len(names) > at and (slots[at] or {}).get("typedef") == spec["cType"] else None
        else:
            receiver_ctype = clean(spec["cType"]) + "*"
            receiver = names[at] if len(names) > at and Slot(hints.get(names[at])).ctype == receiver_ctype else None
        if receiver is not None and Slot(hints.get(receiver)).is_list:
            # A function of an array of values is static: temporal_merge_array merges the
            # values it is given, as Temporal.merge_array([a, b])
            receiver = None
        if receiver is not None and entry.get("role") == "constructor":
            # A constructor of a value from another one of the same C type is static: the
            # SQL signature tells them apart (tcbuffer_make reads a tgeompoint and a tfloat)
            rets = {sig.get("ret") for sig in self.m.functions.get(fname, {}).get("sqlSignatures") or []}
            if len(rets) == 1 and sql_types[at] is not None and sql_types[at] not in rets:
                receiver = None
        params, args = [], []
        blocks, parts = self.blocks(fname)
        whole = [n for n in names if n not in parts or n in blocks]
        laid = next((b["signature"] for b in blocks.values()), {})
        if blocks and len(laid["args"]) == len(whole):
            # The SQL signature takes each block as one argument
            stated = dict(zip(whole, zip(laid["args"], laid["argDefaults"], strict=True), strict=True))
            sql_types = [stated.get(n, (None, None))[0] for n in names]
            sql_defaults = [stated.get(n, (None, None))[1] for n in names]
        held_blocks = set()
        # The one operand of an operator is the other value, as the hand classes name it (cmp(other))
        operand = "operator" in (entry.get("ooSugar") or []) and receiver is not None and len(names) == 2
        flag = None
        constructor = entry.get("role") == "constructor"
        for i, (name, slot, sql_type, sql_default) in enumerate(
            zip(names, slots, sql_types, sql_defaults, strict=True)
        ):
            if name == receiver:
                args.append("self._inner")
                continue
            if name in parts:
                of, field = parts[name]
                null = blocks[of]["null"]
                args.append(self.block_argument(name, hints.get(name), field, of, null, of not in held_blocks))
                if of not in held_blocks:
                    held_blocks.add(of)
                    item = SCALAR_ELEMENTS[
                        clean(next(s for n, s in zip(names, slots, strict=True) if n == of)["cType"])[:-1]
                    ]
                    rows = f"list[list[{item} | None]]"
                    default = "None" if sql_defaults[names.index(of)] == "NULL" else None
                    params.append((of, f"{rows} | None" if null is not None else rows, default, whole.index(of)))
                continue
            # A geometry is a geography where the SQL function takes only one; where it
            # takes either, one when the temporal receiver is geodetic (tgeogpoint pairs a
            # geography), and for a value made from one (pose and geodpose) as the caller
            # states by the geodetic flag the hand constructors take; otherwise a geometry.
            # Each SQL type by its name, without its typmod (geography(Point) is a geography)
            kinds = {k.split("(")[0] for k in self.m.sql_types_at(fname, len(names), i) or ()}
            if not kinds and constructor and Slot(hints.get(name)).ctype == GEOMETRY:
                # A constructor no SQL signature states takes either, as its C type does
                kinds = {"geometry", "geography"}
            geodetic = "True" if kinds == {"geography"} else "False"
            # The value of the class among the arguments decides, the receiver or, for a
            # static member other than a constructor (whose temporal argument is the time
            # it is made over), the operand of the class's C type
            operands = [
                n
                for n in names
                if Slot(hints.get(n)).ctype == clean(spec["cType"]) + "*" and not Slot(hints.get(n)).is_list
            ]
            own = receiver or (None if constructor else next(iter(operands), None))
            if {"geometry", "geography"} <= kinds and own is not None:
                if clean(spec["cType"]) == "Temporal":
                    value = "self" if own == receiver else own
                    geodetic = f"tgeodetic_type({value}._inner.temptype)"
            elif {"geometry", "geography"} <= kinds and receiver is None and "geodetic" not in names:
                geodetic = flag = "geodetic"
            arg = self.argument(name, Slot(hints.get(name)), slot, sql_type, geodetic)
            if arg is not None and operand:
                arg = (arg[0], re.sub(rf"\b{re.escape(name)}\b", "other", arg[1]), "other")
            # The other operand of a named pair is of the pair's class (#with_pair_names)
            if arg is not None and arg[0] in self.classes and entry.get("pairClass") in self.classes:
                arg = (entry["pairClass"], *arg[1:])
            if arg is None:
                self.defer(cls, entry["ooName"], f"argument {name} of {fname}")
                return None
            # An argument crossing as another value takes the name of that value
            default = sql_literal(sql_default)
            # A NULL a SQL signature binds to a parameter the catalog states nullable
            # (shape.nullable: temporal_as_mfjson's srs) is None
            nullable = ((self.m.functions.get(fname) or {}).get("shape") or {}).get("nullable") or []
            if default is None and sql_default == "NULL" and name in nullable:
                default = "None"
            # A quoted SQL default (the origin timeTiles defaults to) is the text the
            # argument's own reader takes, where the argument reads one (#read_text), and
            # the value of an argument that is a text itself (the zone of timeTiles)
            if (
                default is None
                and sql_default
                and re.fullmatch(r"'[^']*'", sql_default)
                and (arg[0] == "str" or f"isinstance({name}, str)" in arg[1])
            ):
                default = repr(sql_default[1:-1])
            params.append((arg[2] if len(arg) > 2 else name, arg[0], default))
            args.append(arg[1])
        if blocks:
            # A block stands where SQL takes it, not where the call first reads a part of it
            at_of = {n: k for k, n in enumerate(whole)}
            params = [p[:3] for p in sorted(params, key=lambda p: at_of[p[0]])]
        # The flag of a temporal class defaults to the class's own answer, geodetic where every
        # value of the class is (#_geodetic_class: TGeogPointInst.make makes a geography, as
        # the receiver of a member decides above), so the member reads its class; a value of
        # another family (a box, a pose) is a geometry unless the caller states otherwise
        classflag = flag if flag and self.family == "TEMPORAL" and self.m.is_temporal(cls) else None
        if flag:
            params.append((flag, "bool | None", "None") if classflag else (flag, "bool", "False"))
        # A default holds only where every later argument has one, as Python requires
        for i in range(len(params) - 1, -1, -1):
            if params[i][2] is None:
                params[:i] = [(n, t, None) for n, t, _ in params[:i]]
                break
        if entry.get("record"):
            ret = self.record(entry, hints, fname)
        elif self.has_rows(fname):
            # The arrays MEOS answers in step are the columns of rows (#rows)
            ret = self.rows(cls, entry, hints, fname, at if receiver is not None else -1)
            if ret is None:
                return None
        else:
            ret = self.returned(hints, fname)
        if ret is None:
            self.defer(cls, entry["ooName"], f"answer of {fname}")
            return None
        # A result MEOS keeps (the catalog's ownership is borrowed) is no value of this layer,
        # whose values their owner releases: the member stays in pymeos_cffi
        kept = (self.m.functions.get(fname) or {}).get("ownership") == "borrowed"
        if kept and re.match(r"_(wrap|temporal|collection)\(", ret[0]):
            self.defer(cls, entry["ooName"], f"{fname} answers a value MEOS keeps")
            return None
        return {
            "name": self.name(entry),
            "static": receiver is None,
            "params": params,
            "call": f"{fname}({', '.join(args)})",
            "fname": fname,
            "role": entry.get("role"),
            "sugar": entry.get("ooSugar") or [],
            "args": args,
            "answer": ret[0],
            "returns": ret[1],
            "doc": f"MEOS function: {fname}",
            "pairOf": entry.get("pairOf"),  # the operation a pair of #with_pair_names is named after
            "classflag": classflag,  # the geodetic flag the class answers when not given
            # A call that frees its receiver leaves it the NULL MEOS refuses (rtree_free)
            "frees": receiver is not None
            and any(
                p["name"] == receiver and p.get("ownership") == "freed"
                for p in (self.m.functions.get(fname) or {}).get("params") or []
            ),
        }

    def name(self, entry: dict) -> str:
        """The name of a member: snake(ooName), or for the text reader and writer the
        portable name its SQL function has (``asText`` is ``as_text``,
        ``h3indexFromText`` is ``from_text``), as the I/O plan of MobilityDB names them.
        The names are those of the SQL signatures other than the type's input and output
        functions (``typeSupport``), which ``CREATE TYPE`` binds and the dialect never names:
        ``quadbin_in`` reaches ``quadbin_in(cstring)`` and ``quadbinFromText(text)``."""
        f = self.m.functions.get(entry["function"]) or {}
        sqlfns = [
            s.get("sqlName") or f.get("sqlfn") or "" for s in f.get("sqlSignatures") or [] if not s.get("typeSupport")
        ]
        sqlfns = sqlfns or [f.get("sqlfn") or ""]
        if "io" in (entry.get("ooSugar") or []):
            if entry.get("role") == "output" and "asText" in sqlfns:
                return "as_text"
            # A writer of another format is named by the SQL function it backs, as
            # #reader_names names a reader: stbox_out backs asEWKT, so it is as_ewkt
            written = [n for n in sqlfns if re.fullmatch(r"as[A-Z][A-Za-z0-9]*", n)]
            if entry.get("role") == "output" and len(written) == 1:
                return "as_" + written[0][2:].lower()
            if entry.get("role") == "constructor" and any(n.endswith("FromText") for n in sqlfns):
                return "from_text"
        if entry["ooName"] in ROLE_NAMES:
            return self.format_name(entry)
        return snake(entry["ooName"])

    def format_name(self, entry: dict) -> str | None:
        """The portable name of a reader or writer the object model names by its role
        (#ROLE_NAMES), as #take_portable_names of MEOS.NET's tools/objectgen.py gives it:
        the one of the first format, in the order of #FORMATS, the catalog's typeEncodings
        reads or writes with its function for any type (``pcpoint_hex_in`` is ``from_text``),
        and None where it serves none: pose_out writes the PostgreSQL wire form, which
        ``Pose.from_text`` reads."""
        verb, by_type, by_class = ROLE_NAMES[entry["ooName"]]
        encodings = (self.m.idl.get("typeEncodings") or {}).values()
        for form, spelling in FORMATS.items():
            for enc in encodings:
                typed = ((enc.get(by_type) or {}).get(form) or {}).values()
                if entry["function"] in typed or (enc.get(by_class) or {}).get(form) == entry["function"]:
                    return f"{verb}_{spelling}"
        return None

    def reader_names(self, entry: dict) -> list[str]:
        """The names of a reader under each SQL function it backs, as #name reads the
        SQL names of its signatures: ``pose_from_text`` backs ``poseFromText`` and
        ``poseFromEWKT``, so it is ``from_text`` and ``from_ewkt``; ``HexEWKB`` is one
        word, as ``as_hexewkb`` writes it."""
        f = self.m.functions.get(entry["function"]) or {}
        out = []
        for s in f.get("sqlSignatures") or []:
            hit = re.fullmatch(r"[a-z0-9]+From([A-Z][A-Za-z0-9]*)", s.get("sqlName") or "")
            if hit and not s.get("typeSupport") and f"from_{hit.group(1).lower()}" not in out:
                out.append(f"from_{hit.group(1).lower()}")
        return out

    def cast_names(self, entry: dict) -> list[str]:
        """The names of a cast under each SQL type it casts to, as #reader_names reads
        the SQL names of a reader: ``pose_to_point`` backs ``geometry(pose)`` and
        ``point(pose)``, so it is also ``to_geometry`` and ``to_point``. A SQL name
        that is a type's is one word in lower case, where a function's (``cellToPoint``)
        is not."""
        if "cast" not in (entry.get("ooSugar") or []):
            return []
        f = self.m.functions.get(entry["function"]) or {}
        out = []
        for s in f.get("sqlSignatures") or []:
            sql = s.get("sqlName") or f.get("sqlfn") or ""
            if re.fullmatch(r"[a-z][a-z0-9]*", sql) and not s.get("typeSupport") and f"to_{sql}" not in out:
                out.append(f"to_{sql}")
        return out

    def casts_into(self, cls: str) -> list[dict]:
        """The casts of the object model into a class from a geometry, which PyMEOS holds as a
        shapely geometry and gives no class: ``geom_to_cbuffer``, a member of the companion
        Geometry, makes a CBuffer."""
        out = []
        for spec in self.m.om["classes"].values():
            for entry in spec.get("methods") or []:
                f = self.m.functions.get(entry["function"]) or {}
                params = f.get("params") or []
                if (
                    "cast" in (entry.get("ooSugar") or [])
                    and any(r.get("returnClass") == cls for r in entry.get("returnInstantiations") or [])
                    and len(params) == 1
                    and clean(params[0]["cType"]) == GEOMETRY
                ):
                    out.append(entry)
        return out

    def from_names(self, entry: dict) -> list[str]:
        """The names of a cast into a class under each SQL type it casts from, as
        #cast_names reads those it casts to: a SQL function of one argument named
        after the type it returns is a cast, so ``geom_to_cbuffer``, backing
        ``cbuffer(geometry)``, is ``from_geometry``, and so is ``geompoint_to_npoint``,
        backing ``npoint(geometry)``."""
        f = self.m.functions.get(entry["function"]) or {}
        out = []
        for s in f.get("sqlSignatures") or []:
            args = s.get("args") or []
            sql = s.get("sqlName") or f.get("sqlfn") or ""
            if (
                len(args) == 1
                and sql == s.get("ret")
                and not s.get("typeSupport")
                and re.fullmatch(r"[a-z][a-z0-9]*", args[0])
                and f"from_{args[0]}" not in out
            ):
                out.append(f"from_{args[0]}")
        return out

    def aggregates(self, cls: str) -> list[dict]:
        """Every aggregate of the catalog over the values of a class, a static
        method threading the transition from a NULL state into the final
        function, which frees the state, as #emit_faithful_mixin writes a member.
        An aggregate the catalog states without a final function (``extent``)
        answers its state, as PostgreSQL answers an aggregate with no FINALFUNC:
        the value the transition returns."""
        out, seen = [], set()
        for agg in self.m.idl.get("aggregates") or []:
            transition = (agg.get("transition") or {}).get("meos")
            final = (agg.get("final") or {}).get("meos")
            f = self.m.functions.get(transition or "")
            if not f or len(f.get("params", [])) < 2:
                continue
            if self.m.aggregate_class(agg, f["params"][1]["canonical"]) != cls:
                continue
            name = snake(agg.get("altSqlName") or agg["sqlName"])
            if name in seen:
                continue
            seen.add(name)
            tsig = self.m.signature(transition)
            fsig = self.m.signature(final) if final else tsig
            if tsig is None or fsig is None:
                self.defer(cls, name, f"{transition} or {final} is not in pymeos_cffi")
                continue
            hints, names = tsig
            # The values are of the class, read by their _inner, or, for a base type
            # (a datetime, #set_of_base), of the Python type #argument reads one as
            value_ctype = clean(f["params"][1]["canonical"])
            element, value = cls, "_v._inner"
            if value_ctype not in self.m.class_of_ctype and value_ctype in self.m.set_of_base:
                arg = self.argument("_v", Slot(hints.get(names[1])), f["params"][1])
                if arg is None:
                    self.defer(cls, name, f"{transition}: no Python type reads its values")
                    continue
                element, value = arg[0], arg[1]
            params, args = [], ["_state", value]
            for pname in names[2:]:
                arg = self.argument(pname, Slot(hints.get(pname)))
                if arg is None:
                    params = None
                    break
                params.append((pname, arg[0], None))
                args.append(arg[1])
            ret = self.returned(fsig[0]) if final else self.returned(tsig[0], transition)
            if params is None or ret is None:
                self.defer(cls, name, f"{transition} / {final}")
                continue
            out.append(
                {
                    "name": name,
                    "static": True,
                    "params": [("values", f"list[{element}]", None), *params],
                    "aggregate": (transition, ", ".join(args), final),
                    "answer": ret[0],
                    "returns": ret[1],
                    "doc": f"Aggregate {agg['sqlName']}: MEOS {transition} over the values, then {final}"
                    if final
                    else f"Aggregate {agg['sqlName']}: MEOS {transition} over the values, its state the answer",
                }
            )
        return out

    def dispatcher(self, cls: str, name: str, overloads: list[dict]) -> list[str] | None:
        """One method for the overloads of one name, as #emit_faithful_mixin
        writes an isinstance ladder: each overload is tried in turn on the type
        of the arguments where the overloads differ. Overloads no argument type
        tells apart are left out.

        A member the object model makes static because its operator has no
        commutator (``receiver: none``, MEOS-API's #_reflected_by_commutator) is
        named as the forward member and takes the operands in SQL order, so
        ``BigIntSet.minus(5, s)`` is SQL's ``5 - s`` beside ``s.minus(5)``. A
        Python class holds one function under one name, and that function,
        called on the class, receives the left operand as ``self``: the method
        answers the forward overloads when ``self`` is of the class and the
        static ones otherwise, where MEOS.js declares a static and an instance
        member of the one name."""
        forward = [o for o in overloads if not o["static"]]
        static = [o for o in overloads if o["static"]]
        first = overloads[0]
        if forward and static:
            # The forward overloads take the later arguments of static ones that each have
            # a default, as #padded brings shorter overloads to the longest's shape:
            # edwithin_geo_tgeo(gs, temp, dist, spheroid) beside edwithin_tgeo_geo(temp, gs, dist)
            arity = {len(o["params"]) for o in forward}
            longest = max(static, key=lambda o: len(o["params"]))
            if len(arity) == 1 and len(longest["params"]) > (n := arity.pop()) + 1:
                tail = longest["params"][n + 1 :]
                if all(p[2] is not None for p in tail):
                    forward = [
                        {**o, "params": [*o["params"], *tail], "absent": [(p[0], p[2]) for p in tail]} for o in forward
                    ]
                    static = self.padded(static)
                    overloads = forward + static
        if forward and static:
            names = [n for n, *_ in forward[0]["params"]]
            if any(len(o["params"]) != len(names) for o in forward) or any(
                len(o["params"]) != len(names) + 1 for o in static
            ):
                self.defer(cls, name, "overloads of different shapes")
                return None
            mine = self.ladder(cls, name, forward, names, "            ")
            theirs = self.ladder(cls, name, static, ["self", *names], "        ")
            if mine is None or theirs is None:
                return None
            (mine, first_differ), (theirs, _) = mine, theirs
            if first_differ is not None:
                # An instance no forward overload takes never reaches the static ones
                mine.append(
                    f"            raise TypeError(f'{name} of {cls} takes no {{type({names[first_differ]}).__name__}}')"
                )

            # Each argument takes what a forward overload takes there or a static one takes
            # one place on, after the operand self is (#union)
            # An argument every overload gives a default (a padded one, #padded) takes it
            def default(i: int) -> str:
                ds = {o["params"][i][2] for o in forward} | {o["params"][i + 1][2] for o in static}
                return f" = {ds.pop()}" if len(ds) == 1 and None not in ds else ""

            params = ", ".join(
                f"{n}: {self.union([o['params'][i][1] for o in forward] + [o['params'][i + 1][1] for o in static])}"
                + default(i)
                for i, n in enumerate(names)
            )
            doc = "MEOS functions: " + ", ".join(o.get("fname") or o["aggregate"][0] for o in overloads)
            # A lone static overload is called as it is, so nothing follows it
            close = (
                [f"        raise TypeError(f'{name} of {cls} takes no {{type(self).__name__}}')"]
                if len(static) > 1
                else []
            )
            returns = self.union([o["returns"] for o in overloads])
            return [
                f"    def {name}(self{', ' if params else ''}{params}) -> {returns}:",
                f'        """{doc}"""',
                f"        if isinstance(self, {cls}):",
                *mine,
                *theirs,
                *close,
            ]
        overloads = self.padded(overloads)
        first = overloads[0]
        if any(o["static"] != first["static"] or len(o["params"]) != len(first["params"]) for o in overloads):
            self.defer(cls, name, "overloads of different shapes")
            return None
        names = [n for n, *_ in first["params"]]
        body = self.ladder(cls, name, overloads, names, "        ")
        if body is None:
            return None
        body, first_differ = body
        # Each argument takes what any overload takes there (#union), and the default
        # every overload gives it where each later argument has one too
        defaults: list[str | None] = []
        for i in range(len(names) - 1, -1, -1):
            given = {o["params"][i][2] for o in overloads}
            one = given.pop() if len(given) == 1 else None
            if one is None:
                defaults = [None] * (i + 1) + defaults
                break
            defaults.insert(0, one)
        params = ", ".join(
            f"{n}: {self.union([o['params'][i][1] for o in overloads])}"
            + (f" = {defaults[i]}" if defaults[i] is not None else "")
            for i, n in enumerate(names)
        )
        flags = {o.get("classflag") for o in overloads}
        if len(flags) > 1:
            self.defer(cls, name, "overloads of which only some read the geodetic flag off the class")
            return None
        flag = flags.pop()
        head, lines = self.head(name, params, first["static"], flag)
        doc = "MEOS functions: " + ", ".join(o.get("fname") or o["aggregate"][0] for o in overloads)
        lines += [
            f"    {head} -> {self.union([o['returns'] for o in overloads])}:",
            f'        """{doc}"""',
            *self.class_answer(flag),
            *body,
        ]
        if first_differ is not None:
            lines.append(
                f"        raise TypeError(f'{name} of {cls} takes no {{type({names[first_differ]}).__name__}}')"
            )
        return lines

    @staticmethod
    def padded(overloads: list[dict]) -> list[dict]:
        """The overloads of one name brought to the shape of the longest, where each
        shorter one takes the same leading arguments and the longest's later ones
        each have a default: ``nad_stbox_trgeometry(bbox, temp)`` beside
        ``nad_stbox_stbox(box1, box2, spheroid)``, whose ``spheroid`` SQL defaults to
        true. An argument an overload does not take is ``absent`` from its call,
        which refuses any value but the default. Overloads of other shapes are
        returned as they are, for #dispatcher to leave out."""
        longest = max(overloads, key=lambda o: len(o["params"]))
        out = []
        for o in overloads:
            tail = longest["params"][len(o["params"]) :]
            if not tail:
                out.append(o)
                continue
            if o["static"] != longest["static"] or any(p[2] is None for p in tail):
                return overloads
            out.append({**o, "params": [*o["params"], *tail], "absent": [(p[0], p[2]) for p in tail]})
        return out

    @staticmethod
    def union(annotations: list[str]) -> str:
        """The annotation of a member answering or taking any of several, as the hand
        classes annotated a dispatched member (``is_adjacent(self, other: Union[Span,
        SpanSet, ...]) -> bool`` of the removed pymeos/collections/base/span.py): each
        one once, in order, None last, and typing.Any when one of them is"""
        parts = list(dict.fromkeys(p for a in annotations for p in a.split(" | ")))
        if "typing.Any" in parts:
            return "typing.Any"
        return " | ".join([p for p in parts if p != "None"] + (["None"] if "None" in parts else []))

    def c_param(self, o: dict, i: int) -> str | None:
        """The name the catalog gives the C parameter of a member's ``i``-th argument:
        the argument's own name, or, for the one operand an operator renames ``other``
        (#member), the C parameter its call passes in that place."""
        f = self.m.functions.get(o["fname"]) or {}
        names = [p["name"] for p in f.get("params") or []]
        if o["params"][i][0] in names:
            return o["params"][i][0]
        passed = [j for j, a in enumerate(o["args"]) if a != "self._inner"]
        return names[passed[i]] if len(o["args"]) == len(names) and i < len(passed) else None

    def type_test(self, ann, var: str) -> str | None:
        """The test #ladder reads an argument's annotation by: an isinstance of the class
        or Python type it names, or, for a list (the values of an aggregate, ``list[Set]``
        against ``list[datetime]``), the test of its element on every item other than
        None, a NULL, which an empty list passes. None when no test tells the annotation apart."""
        if isinstance(ann, tuple):
            held = ", ".join(c if c in self.classes else f"pymeos.{c}" for c in ann)
            return f"isinstance({var}, ({held},))"
        if ann.startswith("list[") and ann.endswith("]"):
            item = self.type_test(ann[5:-1].removesuffix(" | None"), "_v")
            return f"all(_v is None or {item} for _v in {var})" if item else None
        if ann in ("int", "float"):
            return f"isinstance({var}, (int, float))"
        if ann in ("bool", "str", "bytes", "date", "datetime", "timedelta", "shpb.BaseGeometry") or ann in self.classes:
            return f"isinstance({var}, {ann})"
        if ann != "typing.Any" and hasattr(self.m.pymeos, ann):
            return f"isinstance({var}, pymeos.{ann})"
        return None

    def ladder(
        self, cls: str, name: str, overloads: list[dict], names: list[str], indent: str
    ) -> tuple[list[str], int | None] | None:
        """The tests and calls of #dispatcher for overloads of one shape, their
        parameters renamed to ``names``: each overload is tried on the type of
        the arguments where the overloads differ, and a lone overload is called
        as it is. With them, the first argument the tests read, which a caller
        names when no test holds, or None where one overload is called as it is."""
        kinds = [[p[1] for p in o["params"]] for o in overloads]
        # An argument whose class several overloads share is told apart by the classes
        # of its SQL types (#sql_classes): a span of numbers from a span of timestamps.
        # A type no class of the package holds is no argument Python can pass, and an
        # overload taking only such types is left out, the member keeping the others
        unreachable = set()
        for i in range(len(names)):
            for n, (k, o) in enumerate(zip(kinds, overloads, strict=True)):
                # A value crossing as a Python value (a str, a shapely geometry) is told
                # apart by no class of the package: the overloads differ elsewhere
                if k[i] in PYTHON_ARGUMENTS:
                    continue
                if sum(other[i] == k[i] for other in kinds) > 1:
                    classes = self.m.sql_classes(o["fname"], self.c_param(o, i))
                    held = [c for c in classes or [] if c in self.classes or hasattr(self.m.pymeos, c)]
                    if held:
                        k[i] = tuple(held)
                    elif classes:
                        unreachable.add(n)
                        self.defer(cls, name, f"overload {o['fname']}: no class holds {', '.join(classes)}")
        if unreachable:
            overloads = [o for n, o in enumerate(overloads) if n not in unreachable]
            kinds = [k for n, k in enumerate(kinds) if n not in unreachable]
            if not overloads:
                return None
        differ = [i for i in range(len(names)) if len({k[i] for k in kinds}) > 1]
        tests, seen = [], set()
        for k in kinds:
            if len(overloads) == 1:
                tests.append(None)
                break
            parts = []
            for i in differ:
                part = self.type_test(k[i], names[i])
                if part is None:
                    parts = None
                    break
                parts.append(part)
            key = " and ".join(parts) if parts else None
            if not key or key in seen:
                self.defer(cls, name, "overloads no argument type tells apart")
                return None
            seen.add(key)
            tests.append(key)
        lines = []
        for test, o in zip(tests, overloads, strict=True):
            mapping = {old: new for (old, *_), new in zip(o["params"], names, strict=True)}
            if "aggregate" in o:
                # An aggregate's overload threads its own values, as #emit_member does
                call = [*self.aggregate_body(o, mapping[o["params"][0][0]]), f"return {o['answer']}"]
                if test is None:
                    lines += [indent + c for c in call]
                else:
                    lines += [f"{indent}if {test}:", *(indent + "    " + c for c in call)]
                continue
            args = [re.sub(r"\b\w+\b", lambda w, mp=mapping: mp.get(w.group(0), w.group(0)), a) for a in o["args"]]
            if test is not None:
                # No None passes the test of a branch, so what #argument writes for one goes
                for n in (names[i] for i in differ):
                    args = [a.replace(f" if {n} is not None else None", "") for a in args]
            # An argument no isinstance test of the ladder reads is tested by #guards
            absent = {n for n, _ in o.get("absent") or []}
            kept = [
                (names[i], *p[1:])
                for i, p in enumerate(o["params"])
                if (test is None or i not in differ) and p[0] not in absent
            ]
            # An argument the overload does not take (#padded) holds its default, a
            # singleton (True, False, None) compared by identity
            refuse = [
                line
                for n, d in o.get("absent") or []
                for line in (
                    f"if {mapping[n]} {'is not' if d in ('True', 'False', 'None') else '!='} {d}:",
                    f"    raise TypeError('{name} of {cls} takes no {mapping[n]} with this operand')",
                )
            ]
            call = [
                *refuse,
                *(g[len(indent) :] for g in self.guards(cls, name, kept, args, indent)),
                f"_r = {o['fname']}({', '.join(args)})",
                f"return {o['answer']}",
            ]
            if test is None:
                lines += [indent + c for c in call]
            else:
                lines += [f"{indent}if {test}:", *(indent + "    " + c for c in call)]
        return lines, (differ[0] if differ and len(overloads) > 1 else None)

    def forms(self, cls: str, one: dict[str, dict]) -> list[dict]:
        """The constructors of a class: its static members answering it whose SQL
        function is named after its SQL type, as ``pose(geometry, float)`` is
        pose_make_point2d, so that ``Pose(gs=..., theta=...)`` reaches it as
        ``pose(...)`` does in SQL. Two forms a set of keywords could both reach leave
        every form out, as #dispatcher leaves out overloads no argument tells apart."""
        node = self.m.om["companions"]["Value"]["nodes"].get(cls) or {}
        types = set(node.get("prefixes") or [])
        # A constructor only an ancestor declares, answering the class its header
        # carries (spanset_make for every span set, read by _collection), makes the
        # class too: #inherited joins a name the class declares, never one it lacks
        one = dict(one)
        for ancestor in self.m.ancestors(cls):
            if ancestor not in self.every:
                break
            for n, ms in self.every[ancestor].items():
                if (
                    n not in one
                    and len(ms) == 1
                    and ms[0].get("role") == "constructor"
                    and ms[0]["static"]
                    and ms[0]["answer"] == "_collection(_r)"
                ):
                    one[n] = ms[0]
        out = []
        for name in sorted(one):
            m = one[name]
            f = self.m.functions.get(m.get("fname") or "") or {}
            sql = {s.get("sqlName") or f.get("sqlfn") for s in f.get("sqlSignatures") or [] if not s.get("typeSupport")}
            # One function under two names (from_geompoint, from_geometry) is one form
            if any(o["fname"] == m.get("fname") for o in out):
                continue
            # A constructor the object model states other than a reader, as
            # span(lower, upper, ...) is intspan_make, is a form as one named after
            # the SQL type is
            made = sql & types or (m.get("role") == "constructor" and "io" not in m.get("sugar", []))
            # intspan_make answers a Span, which #answer reads by its header (_collection)
            answers = {f"_wrap({cls}, _r)", "_collection(_r)"}
            if m["static"] and m["params"] and made and m["answer"] in answers:
                out.append(m)
        for a, b in itertools.combinations(out, 2):
            need = {n for n, _, d in a["params"] if d is None} | {n for n, _, d in b["params"] if d is None}
            if need <= {n for n, *_ in a["params"]} & {n for n, *_ in b["params"]}:
                self.defer(cls, "__init__", f"keywords of {a['name']} and {b['name']}")
                return []
        return out

    def constructor(self, cls: str, reader: dict, forms: list[dict]) -> list[str]:
        """``__init__`` of a class with constructors (#forms): from its text as #protocol
        writes it, or from the keywords of the one form they fill, its arguments
        without a default given and no keyword it does not take."""
        kinds: dict[str, set[str]] = {}
        for m in forms:
            for n, t, _ in m["params"]:
                kinds.setdefault(n, set()).add(t)
        keywords = "".join(
            f"{n}: {next(iter(t)) if len(t) == 1 else 'typing.Any'} | None = None, " for n, t in kinds.items()
        )
        # A keyword a released collection named otherwise (#RENAMED_COLLECTION, a set's
        # elements its values, or #RENAMED_KEYWORD, a span set's span_list its spans) is
        # kept one release, typed as the keyword it is now, warning as #deprecated_alias does
        renamed = {**RENAMED_COLLECTION, **RENAMED_KEYWORD} if self.family == "COLLECTION" else {}
        former = {old: new for old, new in renamed.items() if new in kinds}
        keywords += "".join(
            f"{old}: {next(iter(kinds[new])) if len(kinds[new]) == 1 else 'typing.Any'} | None = None, "
            for old, new in former.items()
        )
        given = ", ".join(f'"{n}": {n}' for n in kinds)
        lines = [
            f"    def __init__(self, string: str | None = None, *, {keywords}_inner=None):",
            '        """The value a text writes, the value a constructor makes of the keywords',
            '        given, or the value around a MEOS one."""',
        ]
        for old, new in former.items():
            lines += [
                f"        if {old} is not None:",
                f'            warn_deprecated("{old}", "{new}")',
                f"            {new} = {old}",
            ]
        lines += [
            f"        _kw = {{k: v for k, v in {{{given}}}.items() if v is not None}}",
            "        if (string is not None) + (_inner is not None) + bool(_kw) != 1:",
            '            raise ValueError("Either string, _inner or the keywords of a constructor must be given")',
            "        if _inner is not None:",
            "            self._inner = _inner",
            "        elif string is not None:",
            f"            self._inner = {reader['fname']}(string)",
        ]
        for m in forms:
            need = "{" + ", ".join(f'"{n}"' for n, _, d in m["params"] if d is None) + "}"
            allowed = "{" + ", ".join(f'"{n}"' for n, *_ in m["params"]) + "}"
            lines += [
                f"        elif {need} <= _kw.keys() <= {allowed}:",
                f"            self._inner = {cls}.{m['name']}(**_kw)._inner",
            ]
        lines += [
            "        else:",
            f"            raise ValueError(f\"No constructor of {cls} takes the keywords {{', '.join(_kw)}}\")",
            "",
            "    @staticmethod",
            "    def read_from_cursor(value, _=None):",
            '        """The value a database cursor reads, None for SQL NULL."""',
            f"        return {cls}(string=value) if value else None",
            "",
        ]
        return lines

    def protocol(self, cls: str, members: dict[str, list[dict]]) -> list[str]:
        """The Python protocol of a class, read off its members as the object model
        assigns them, as the hand classes of the core answer it (#read_from_cursor
        of their database adapter, #deprecated_alias of a former name): the
        constructor from its text reader (``ooSugar`` io), ``str`` its text writer,
        the comparison operators its comparisons (``ooSugar`` operator), ``hash``
        its hash, ``len`` the count of its members (``ooSugar`` size), ``copy.copy`` its
        copy, and each name of #RENAMED a deprecated alias."""
        one = {name: o[0] for name, o in members.items() if len(o) == 1}
        reader = one.get("from_text")
        forms = self.forms(cls, one)
        if self.family == "TEMPORAL" and any(b in self.classes for b in self.m.bases(cls)):
            # A class of the lattice below its root takes the root's constructor
            lines = []
        elif self.family == "TEMPORAL":
            # The root of the lattice reads a text with the text reader of the class called
            # (TInt.from_text for TIntSeq), whose answer is the class of the value's type and
            # subtype (#_temporal): the constructor answers that class, and refuses a text
            # whose value is of another one, as MEOS.NET's TInt.FromText answers the
            # concrete class through its factory
            lines = [
                "    def __new__(cls, string: str | None = None, *, _inner=None):",
                '        """The value a text writes, or the value around a MEOS one."""',
                "        if (string is None) == (_inner is None):",
                '            raise ValueError("Either string or _inner must be given")',
                "        if _inner is not None:",
                "            value = object.__new__(cls)",
                "            value._inner = _inner",
                "            return value",
                "        value = cls.from_text(string)",
                "        if not isinstance(value, cls):",
                '            raise TypeError(f"{cls.__name__} reads no {type(value).__name__}")',
                "        return value",
                "",
                "    def __init__(self, string: str | None = None, *, _inner=None):",
                "        pass",
                "",
                "    @classmethod",
                "    def read_from_cursor(cls, value, _=None):",
                '        """The value a database cursor reads, None for SQL NULL."""',
                "        return cls(string=value) if value else None",
                "",
            ]
        elif reader and reader["static"] and len(reader["params"]) == 1 and forms:
            lines = self.constructor(cls, reader, forms)
        elif reader and reader["static"] and len(reader["params"]) == 1:
            lines = [
                "    def __init__(self, string: str | None = None, *, _inner=None):",
                '        """The value a text writes, or the value around a MEOS one."""',
                "        if (string is None) == (_inner is None):",
                '            raise ValueError("Either string or _inner must be given")',
                f"        self._inner = _inner if _inner is not None else {reader['fname']}(string)",
                "",
                "    @staticmethod",
                "    def read_from_cursor(value, _=None):",
                '        """The value a database cursor reads, None for SQL NULL."""',
                f"        return {cls}(string=value) if value else None",
                "",
            ]
        else:
            lines = ["    def __init__(self, *, _inner):", "        self._inner = _inner", ""]
        writer = one.get("as_text")
        if writer and not writer["static"] and all(d is not None for *_, d in writer["params"]):
            lines += [
                "    def __str__(self):",
                "        return self.as_text()",
                "",
                "    def __repr__(self):",
                '        return f"{self.__class__.__name__}({self})"',
                "",
            ]
        for name, dunder in OPERATORS.items():
            m = one.get(name)
            if m and not m["static"] and len(m["params"]) == 1 and m["params"][0][1] == cls:
                lines += [
                    f"    def {dunder}(self, other):",
                    f"        return self.{name}(other) if isinstance(other, {cls}) else NotImplemented",
                    "",
                ]
        lines += self.sql_operators(cls, members)
        digest = one.get("hash")
        if digest and not digest["static"] and not digest["params"]:
            lines += ["    def __hash__(self):", "        return self.hash()", ""]
        if any(not o["static"] for o in members.get("contains") or []):
            # ``x in value`` is value.contains(x), as the hand classes' __contains__ answers it
            lines += ["    def __contains__(self, item):", "        return self.contains(item)", ""]
        # len(value) is the count of its members, the member the object model marks
        # ``ooSugar`` size (a set's values, a span set's spans), keeping its MEOS name
        sized = sorted(
            n
            for n, ms in members.items()
            if any(not o["static"] and not o["params"] and "size" in o["sugar"] for o in ms)
        )
        if len(sized) > 1:
            raise ValueError(f"{cls}: the object model marks {len(sized)} members size: {', '.join(sized)}")
        if sized:
            lines += ["    def __len__(self):", f"        return self.{sized[0]}()", ""]
        duplicate = one.get("copy")
        if duplicate and not duplicate["static"] and not duplicate["params"]:
            # copy.copy(value) is its copy, as the hand classes' __copy__ answers pose_copy
            lines += ["    def __copy__(self):", "        return self.copy()", ""]
        lines += self.dataframe(cls)
        renamed = {**RENAMED, **RENAMED_COLLECTION} if self.family == "COLLECTION" else RENAMED
        # A pair of the class named by its own operation (#with_pair_names: a time span's
        # left is its before) answers the former name of the operation it pairs
        paired = {m["pairOf"]: n for n, ms in members.items() for m in ms if m.get("pairOf")}
        for old, new in renamed.items():
            if new in paired and old not in members:
                lines += [f"    {old} = deprecated_alias({paired[new]!r})", ""]
            elif new in members and old not in members:
                lines += [f"    {old} = deprecated_alias({new!r})", ""]
        for _c, old, new in (r for r in RENAMED_IN if r[0] == cls):
            # The class or an ancestor answers the name the alias calls, as
            # #inherited follows the parent edges
            chain = [cls] + self.m.ancestors(cls)
            ancestor = next((a for a in chain if a not in self.every or new in self.every[a]), None)
            if ancestor in self.every and old not in members:
                lines += [f"    {old} = deprecated_alias({new!r})", ""]
        return lines

    def dataframe(self, cls: str) -> list[str]:
        """``to_dataframe`` of a leaf of the temporal lattice, read off the catalog's
        ``temporalTypes`` entry of its one temptype as #temporal_types reads that
        temptype: the instants indexed by time, through the thin layer's
        pymeos.io.dataframe.frame, a GeoDataFrame in the value's SRID with the column
        ``geometry`` where the base type is a geometry or a geography, whose values are
        shapely geometries, else a DataFrame with the column ``value``."""
        node = self.m.om["lattice"].get(cls) or {}
        if self.family != "TEMPORAL" or node.get("kind") != "leaf" or len(node.get("temptypes") or []) != 1:
            return []
        entry = self.m.idl["temporalTypes"][node["temptypes"][0].removeprefix("T_").lower()]
        geographic = entry["base"] in ("geometry", "geography")
        column, what = ("geometry", "GeoDataFrame") if geographic else ("value", "DataFrame")
        return [
            "    def to_dataframe(self):",
            f'        """The instants of the value as a {what} indexed by time, the values in the column',
            f'        ``{column}``{" in the SRID of the value" if geographic else ""}; a sequence set is also indexed by its sequence."""',
            "        from ..io.dataframe import frame",
            "",
            f"        return frame(self, {column!r}, {geographic})",
            "",
        ]

    def guards(self, cls: str, name: str, params: list, args: list[str], indent: str) -> list[str]:
        """The test of each argument a call reads through its ``_inner``: an object of
        another class raises the TypeError #dispatcher raises, where the call would pass
        its pointer on. PyMEOS-CFFI casts every pointer to the C type of the parameter,
        so a span set reaching same_span_span is read as a span. A None the call passes
        as the NULL (``x._inner if x is not None else None``) is left to MEOS."""
        out = []
        for n, ann, *_ in params:
            if not any(re.search(rf"(?<![\w.]){re.escape(n)}\._inner\b", a) for a in args):
                continue
            if ann in self.classes or (ann.startswith("pymeos.") and hasattr(self.m.pymeos, ann[len("pymeos.") :])):
                typ = ann
            elif hasattr(self.m.pymeos, ann):
                typ = f"pymeos.{ann}"
            else:
                continue
            passed = any(f"{n}._inner if {n} is not None" in a for a in args)
            test = f"not isinstance({n}, {typ})" + (f" and {n} is not None" if passed else "")
            out += [
                f"{indent}if {test}:",
                f"{indent}    raise TypeError(f'{name} of {cls} takes no {{type({n}).__name__}}')",
            ]
        return out

    @staticmethod
    def aggregate_body(m: dict, values: str) -> list[str]:
        """The lines of an aggregate member before its return, which #emit_member and
        #ladder indent: the transition threaded from a NULL state over ``values``,
        then the final function, or the state itself when the catalog states none. A None
        value is a NULL row, which an aggregate of MobilityDB skips."""
        transition, args, final = m["aggregate"]
        return [
            "_state = None",
            f"for _v in {values}:",
            "    if _v is not None:",
            f"        _state = {transition}({args})",
            f"_r = {final}(_state)" if final else "_r = _state",
        ]

    def joined(self, cls: str, members: dict[str, list[dict]]) -> list[str]:
        """The released names of #RELEASED_JOINED a class answers: each one member over the
        overloads of the members it was split into, as #dispatcher joins the overloads of one
        name, warning as #deprecated_alias warns. A class writes one where the row is its
        own or where it declares one of those members itself, so that TFloat's ``at`` takes
        a float beside the time Temporal's takes."""
        out = []
        if cls not in RELEASED_CLASSES:
            return out
        chain = [cls] + self.m.ancestors(cls)

        def rows_of(classes: list[str]) -> dict[str, tuple[str, list[str]]]:
            # Of the rows of one name, the row of the class first in classes, which
            # #ancestors orders nearest first, as #inherited reads the nearest declaration
            out = {}
            for row, old, news in RELEASED_JOINED:
                if row in classes and (old not in out or classes.index(row) < classes.index(out[old][0])):
                    out[old] = (row, news)
            return out

        inherited = rows_of(chain[1:])
        for old, (row, news) in sorted(rows_of(chain).items()):
            if old in members:
                continue
            # A class writes the member of its own row, of a row its parent's does not
            # answer, or where it declares one of the members itself
            if row != cls and not any(n in self.every[cls] for n in news) and inherited.get(old, (None,))[0] == row:
                continue
            # A member the class inherits is read from the nearest ancestor declaring it,
            # as #inherited follows the parent edges
            found = {}
            for n in news:
                if n in members:
                    found[n] = members[n]
                else:
                    a = next((a for a in chain if n in self.every.get(a, {})), None)
                    if a is not None:
                        found[n] = self.every[a][n]
            present = list(found)
            overloads = [{**o, "name": old} for n in present for o in found[n]]
            if not overloads:
                continue
            lines = self.dispatcher(cls, old, overloads) if len(overloads) > 1 else self.emit_member(overloads[0], cls)
            if not lines:
                continue
            at = next(i for i, line in enumerate(lines) if line.startswith('        """')) + 1
            lines.insert(at, f"        warn_deprecated({old!r}, {' or '.join(present)!r})")
            out += lines + [""]
        return out

    @staticmethod
    def head(name: str, params: str, static: bool, classflag: str | None) -> tuple[str, list[str]]:
        """The signature of a member and its decorator, as #emit_member and #dispatcher lay
        them out: a static member reading a flag off its class (#class_answer) takes it as a
        class method does."""
        if classflag:
            return f"def {name}(cls{', ' if params else ''}{params})", ["    @classmethod"]
        if static:
            return f"def {name}({params})", ["    @staticmethod"]
        return f"def {name}(self{', ' if params else ''}{params})", []

    @staticmethod
    def class_answer(classflag: str | None) -> list[str]:
        """The line giving a geodetic flag the caller leaves out the answer of the class the
        member is called on (_geodetic_class of the temporal module, #emit)."""
        if not classflag:
            return []
        return [f"        if {classflag} is None:", f"            {classflag} = _geodetic_class(cls)"]

    def emit_member(self, m: dict, cls: str) -> list[str]:
        """The lines of one member, as #emit_faithful_mixin lays out one, each argument
        read through its ``_inner`` tested first (#guards)."""
        params = ", ".join(f"{n}: {t}" + (f" = {d}" if d is not None else "") for n, t, d in m["params"])
        head, lines = self.head(m["name"], params, m["static"], m.get("classflag"))
        lines += [f"    {head} -> {m['returns']}:", f'        """{m["doc"]}"""', *self.class_answer(m.get("classflag"))]
        if "aggregate" in m:
            lines += ["        " + line for line in self.aggregate_body(m, "values")]
        else:
            lines += self.guards(cls, m["name"], m["params"], m["args"], "        ")
            lines.append(f"        _r = {m['call']}")
        if m.get("frees"):
            lines.append("        self._inner = _ffi.NULL")
        lines.append(f"        return {m['answer']}")
        return lines

    def sql_operators(self, cls: str, members: dict[str, list[dict]]) -> list[str]:
        """The Python operators of a class, each the member answering the SQL operator its
        function states (``sqlop``, #SQL_OPERATORS) when one member answers it. The
        reflected operator (``1 - t``) is the member's static overloads, which take the
        operands in SQL order (#dispatcher), and of a commutative operator the member
        itself, the catalog leaving out the reflected entry as the forward one answers it
        (``ooExclude``, ``receiver`` right)."""

        def sqlop(o: dict) -> str | None:
            return (self.m.functions.get(o.get("fname") or "") or {}).get("sqlop")

        def answering(symbol: str, static: bool) -> list[str]:
            # one operand, the parameters a SQL wrapper binds taking their default
            # (stbox + stbox is union_stbox_stbox with strict true, #sql_arguments)
            return sorted(
                n
                for n, ms in members.items()
                if any(
                    o["static"] == static
                    and len(o["params"]) >= (2 if static else 1)
                    and all(d is not None for *_, d in o["params"][(2 if static else 1) :])
                    and sqlop(o) == symbol
                    for o in ms
                )
            )

        spec = self.m.om["classes"].get(cls, {})
        commutative = {
            (self.m.functions.get(e.get("function") or "") or {}).get("sqlop")
            for e in spec.get("operators") or []
            if e.get("ooExclude") and e.get("receiver") == "right"
        }
        lines: list[str] = []
        taken: set[str] = set()
        for symbol, (dunder, reflected) in SQL_OPERATORS.items():
            named = answering(symbol, False)
            if len(named) != 1 or dunder in taken:
                continue
            taken.add(dunder)
            lines += [f"    def {dunder}(self, other):", f"        return self.{named[0]}(other)", ""]
            static = answering(symbol, True)
            if static == named:
                lines += [
                    f"    def {reflected}(self, other):",
                    f"        return type(self).{named[0]}(other, self)",
                    "",
                ]
            elif not static and symbol in commutative:
                lines += [f"    def {reflected}(self, other):", f"        return self.{named[0]}(other)", ""]
        for symbol, dunder in SQL_UNARY_OPERATORS.items():
            named = sorted(
                n
                for n, ms in members.items()
                if any(not o["static"] and not o["params"] and sqlop(o) == symbol for o in ms)
            )
            if len(named) == 1:
                lines += [f"    def {dunder}(self):", f"        return self.{named[0]}()", ""]
        return lines

    def class_members(self, cls: str) -> dict[str, list[dict]]:
        """The members a class declares, by name: its methods and operators as
        #member builds each, the casts named after a SQL type, the casts into it
        and its aggregates, as #emit wrote them for each class."""
        spec = self.m.om["classes"].get(cls, {})
        members: dict[str, list[dict]] = {}
        casts: list[tuple[dict, dict]] = []
        casts_in: list[tuple[dict, dict]] = []
        # A member the catalog states on a value of a type the package keeps no class for,
        # a text or a geometry, which crosses as a Python str or a shapely geometry, is a
        # static member of the class of its other operand taking the operands in SQL order,
        # as a member on a number is (``receiver`` none): TText.t_concat("a", t) is SQL's
        # 'a' || t, TGeo.e_contains(geom, t) is eContains(geom, t)
        foreign = [
            dict(entry, receiver="none")
            for other, ospec in self.m.om["classes"].items()
            if other not in self.classes and not hasattr(self.m.pymeos, other)
            for entry in (ospec.get("methods") or []) + (ospec.get("operators") or [])
            if entry.get("otherClass") == cls
        ]
        # The members a class above hands down, each answering the rows its own signatures
        # name (#rows)
        handed = self.handed.get(cls, [])
        entries = (spec.get("methods") or []) + (spec.get("operators") or []) + foreign + handed
        # A reader or writer the object model names by its role comes last: it takes a portable
        # name (#format_name) no other member has (Jsonb.from_text is jsonb_from_text, which
        # reads what jsonb_in reads), and leaves the class where it serves no portable format
        for entry in sorted(entries, key=lambda e: e["ooName"] in ROLE_NAMES):
            if entry.get("ooExclude"):
                continue
            if entry["ooName"] in ROLE_NAMES and (self.name(entry) is None or self.name(entry) in members):
                continue
            m = self.member(cls, entry)
            if m:
                members.setdefault(m["name"], []).append(m)
                for other in self.reader_names(entry) if m["static"] else []:
                    if other != m["name"]:
                        members.setdefault(other, []).append({**m, "name": other})
                if m["static"]:
                    casts_in.append((entry, m))
                if not m["static"] and not m["params"]:
                    casts.append((entry, m))
        # A cast takes the name of a SQL type no member of the class already has
        for entry, m in casts:
            for other in self.cast_names(entry):
                if other not in members:
                    members[other] = [{**m, "name": other}]
        # A cast into the class, from a geometry or another value, is a static member of the class
        for entry in self.casts_into(cls):
            m = self.member(cls, entry)
            if m and m["static"]:
                casts_in.append((entry, m))
        for entry, m in casts_in:
            for other in self.from_names(entry):
                if other not in members:
                    members[other] = [{**m, "name": other}]
        for m in self.aggregates(cls):
            members.setdefault(m["name"], []).append(m)
        return members

    def inherited(self, cls: str, every: dict[str, dict[str, list[dict]]]) -> dict[str, list[dict]]:
        """The members a class defines: each of its own names followed by the
        overloads its ancestors in the family declare under that name, so
        ``IntSet.minus`` takes an int and then any Set, as the hand IntSet.minus
        falls back to Set.minus, and #dispatcher tells them apart by the operand.
        A name only an ancestor declares is inherited. Where the forward or the
        static overloads joined differ in arity the class keeps its own, overriding
        the ancestor's.
        No sibling joins a hierarchy: the families before COLLECTION are flat."""
        out = {}

        def takes(o: dict) -> tuple:
            # What an overload takes, each argument by the classes of its SQL types where
            # the catalog states them (#ladder tells them apart so): a span of numbers is
            # not a span of timestamps
            return (
                o["static"],
                tuple(
                    p[1]
                    if p[1] in PYTHON_ARGUMENTS
                    else (o.get("fname") and tuple(sorted(self.m.sql_classes(o["fname"], self.c_param(o, i)) or ())))
                    or p[1]
                    for i, p in enumerate(o["params"])
                ),
            )

        for name, overloads in every[cls].items():
            joined, seen = list(overloads), {o.get("fname") or o["doc"] for o in overloads}
            # An overload taking what one nearer the class takes is overridden by it:
            # SpatialSet.as_text (spatialset_as_text) is Set.as_text (set_out) for a set of geometries
            taken = {takes(o) for o in overloads}
            for ancestor in self.m.ancestors(cls):
                if ancestor not in every:
                    break
                more = [
                    o
                    for o in every[ancestor].get(name, [])
                    if (o.get("fname") or o["doc"]) not in seen and takes(o) not in taken
                ]
                joined += more
                seen |= {o.get("fname") or o["doc"] for o in more}
                taken |= {takes(o) for o in more}
            # #dispatcher tells the forward overloads from the static ones of an
            # operator without a commutator, so each kind keeps one arity
            shapes = {(o["static"], len(o["params"])) for o in joined}
            out[name] = joined if len(shapes) == len({static for static, _n in shapes}) else overloads
        out.update(self.subtype_members(cls, every, out))
        return out

    def subtype_members(
        self, cls: str, every: dict[str, dict[str, list[dict]]], own: dict[str, list[dict]]
    ) -> dict[str, list[dict]]:
        """The members of a class of the lattice whose name Python would resolve to an
        overload answering another subtype: TGeomPointSeq reaches TPoint.make, which
        answers an instant (tpointinst_make), before TSequence.make, as its base type
        comes before its subtype among its bases. The class states the overloads of the
        name its ancestors declare that answer its own subtype or any temporal value."""
        subtype = next((b for b in self.m.bases(cls) if b in ("TInstant", "TSequence", "TSequenceSet")), None)
        if self.family != "TEMPORAL" or subtype is None:
            return {}

        def answers(o: dict) -> str:
            ret = (self.m.functions.get(o.get("fname") or "") or {}).get("returnType") or {}
            return clean(ret.get("c") or "")

        others = {f"{s}*" for s in ("TInstant", "TSequence", "TSequenceSet")} - {f"{subtype}*"}
        out: dict[str, list[dict]] = {}
        ancestors = [a for a in self.m.ancestors(cls) if a in every]
        for name in sorted({n for a in ancestors for n in every[a]} - set(own)):
            first = next(a for a in ancestors if name in every[a])
            if not all(answers(o) in others for o in every[first][name]):
                continue
            kept = [o for a in ancestors for o in every[a].get(name, []) if answers(o) not in others]
            if kept:
                out[name] = kept
        return out

    def emit(self) -> str:
        """The module of the family's classes, as #emit_faithful_mixin writes a
        mixin; members of one name that no argument tells apart are left out."""
        out = [
            "# Code generated by tools/oo_codegen/classgen.py from meos-idl.json. DO NOT EDIT.",
            "from __future__ import annotations",
            "",
            "import typing",
            "",
            "from pymeos_cffi import *",
            "from pymeos_cffi.functions import _ffi",
            "",
            "import pymeos",
            "",
            f"__all__ = {self.classes!r}",
            "",
            "",
            "def _wrap(cls, inner):",
            '    """The object of a class around a MEOS pointer, None for NULL."""',
            "    return None if inner is None or inner == _ffi.NULL else cls(_inner=inner)",
            "",
            "",
            "def _temporal(inner):",
            '    """The temporal value of a MEOS pointer, by the table of the generated temporal classes,',
            '    reached when called since those classes import this module while they load."""',
            "    from ..temporal.temporal import _temporal",
            "",
            "    return _temporal(inner)",
            "",
            "",
            "def _collection(inner):",
            '    """The set, span or span set of a MEOS pointer, by the table of the factory module,',
            '    reached when called since the classes of that table import this module while they load."""',
            "    from ..factory import _collection",
            "",
            "    return _collection(inner)",
            "",
        ]
        if self.family == "TEMPORAL":
            # The temporal value of a pointer is the class of its type and subtype,
            # read off the table the module ends with
            at = out.index("def _temporal(inner):")
            out[at : at + 6] = [
                "def _temporal(inner):",
                '    """The temporal value of a MEOS pointer: the class of its type and subtype."""',
                "    if inner is None or inner == _ffi.NULL:",
                "        return None",
                "    return _TEMPORAL[(inner.temptype, inner.subtype)](_inner=inner)",
                "",
                "",
                "def _geodetic_class(cls) -> bool:",
                '    """Whether every value of a temporal class is geodetic, as tgeodetic_type answers',
                "    for the type of each class of the table under it: the geodetic flag a constructor of",
                '    the class defaults to (TGeogPointInst.make makes a geography, TPoint.make a geometry)."""',
                "    types = [t for (t, _), c in _TEMPORAL.items() if issubclass(c, cls)]",
                "    return bool(types) and all(tgeodetic_type(t) for t in types)",
                "",
            ]
        # A parent of the COLLECTION family is imported from its module
        core = [] if self.family == "COLLECTION" else self.m.family_classes("COLLECTION")
        imported = sorted({p for p in map(self.m.parent, self.classes) if p in core})
        if imported:
            out[out.index("import pymeos") + 1 : out.index("import pymeos") + 1] = [
                f"from ..collection.collection import {', '.join(imported)}"
            ]
        # A class above is read first, so the members it hands down reach each class below
        every = {cls: self.class_members(cls) for cls in sorted(self.classes, key=lambda c: len(self.m.ancestors(c)))}
        every = self.every = {cls: every[cls] for cls in self.classes}
        if self.records:
            # The record a row of each set-returning member is, its fields the columns
            at = out.index("def _wrap(cls, inner):")
            records = []
            for rec, (fields, of) in sorted(self.records.items()):
                # A record the object model states has its own doc (#record)
                said = (self.m.om.get("records") or {}).get(rec, {}).get("doc") or f"A row of ``{of}``."
                records += ["", f"class {rec}(typing.NamedTuple):", f'    """{said}"""', ""]
                records += [f"    {name}: {ann}" for name, ann in fields] + ["", ""]
            out[at:at] = records[1:]
            out[out.index(f"__all__ = {self.classes!r}")] = f"__all__ = {self.classes + sorted(self.records)!r}"
        for cls in self.classes:
            members = self.inherited(cls, every)
            doc = (self.m.om["companions"]["Value"]["nodes"].get(cls) or {}).get("doc") or f"A MEOS {cls}."
            bases = [b for b in self.m.bases(cls) if b in self.classes or b in imported]
            if bases:
                out += ["", f"class {cls}({', '.join(bases)}):", f'    """{doc}"""', "", "    __slots__ = ()", ""]
            else:
                out += ["", f"class {cls}:", f'    """{doc}"""', "", '    __slots__ = ["_inner"]', ""]
            sql = self.m.sql_name(cls)
            if sql:
                # The SQL type the database drivers of pymeos.db register the class under
                out += [f"    _mobilitydb_name = {sql!r}", ""]
            out += self.protocol(cls, members)
            for name in sorted(members):
                overloads = members[name]
                if len(overloads) > 1:
                    lines = self.dispatcher(cls, name, overloads)
                    if lines:
                        out += lines + [""]
                    continue
                out += self.emit_member(overloads[0], cls) + [""]
            out += self.joined(cls, members)
        if self.family == "TEMPORAL":
            out += ["", "# The class of each MEOS temporal type and subtype, read by _temporal", "_TEMPORAL = {"]
            out += [f"    (_lib.{t}, {sub}): {cls}," for t, sub, cls in self.m.temporal_types()]
            out.insert(out.index("from pymeos_cffi.functions import _ffi") + 1, "from _meos_cffi import lib as _lib")
            out += ["}"]
        text = "\n".join(out)
        times = [t for t in ("date", "datetime", "timedelta") if re.search(rf"\b{t}\b", text)]
        if times:
            # The Python types a time crosses as, as the hand classes import them.
            out.insert(out.index("import typing") + 1, f"from datetime import {', '.join(times)}")
        if "shpb." in text:
            # A geometry is a shapely geometry.
            out.insert(out.index("import typing") + 1, "")
            out.insert(out.index("import typing") + 2, "import shapely.geometry.base as shpb")
        used = [name for name in ("deprecated_alias", "warn_deprecated") if f"{name}(" in text]
        if used:
            out.insert(out.index("import pymeos") + 1, f"from .._deprecated import {', '.join(used)}")
        used = [name for name in ("block", "element_at", "elements", "string") if re.search(rf"\b{name}\(", text)]
        if used:
            out.insert(out.index("import pymeos") + 1, f"from .._elements import {', '.join(used)}")
        if any("gserialized_to_shapely_geometry(" in line for line in out):
            # The shapely geometry of an answer is PyMEOS's, as #emit_faithful_mixin imports it.
            out.insert(
                out.index("from pymeos_cffi.functions import _ffi") + 1,
                "from ..geometry import gserialized_to_shapely_geometry",
            )
        return "\n".join(out) + "\n"


# The field of each collection struct that carries its MEOS type, as the discriminator of
# MEOS.NET's tools/objectgen.py names them
TYPE_FIELD = {"Set": "settype", "Span": "spantype", "SpanSet": "spansettype"}


def factory_module(model: Model) -> str:
    """The module that wraps a MEOS set, span or span set in the class of the MEOS type
    its header carries, as #emit ends the TEMPORAL module with the table of the temporal
    classes, over every concrete collection #collection_types reads."""
    fields = {st["name"]: {f["name"] for f in st.get("fields", [])} for st in model.idl["structs"]}
    for struct, field in TYPE_FIELD.items():
        assert field in fields.get(struct, ()), f"the catalog's {struct} has no field {field}"
    types = model.collection_types()
    by_module: dict[str, list[str]] = {}
    for _, cls, family in types:
        by_module.setdefault(family.lower(), []).append(cls)
    out = [
        "# Code generated by tools/oo_codegen/classgen.py from meos-idl.json. DO NOT EDIT.",
        '"""The class of a MEOS set, span or span set, by the MEOS type its header carries."""',
        "",
        "from _meos_cffi import lib as _lib",
        "from pymeos_cffi.functions import _ffi",
        "",
    ]
    out += [f"from .{m}.{m} import {', '.join(sorted(cs))}" for m, cs in sorted(by_module.items())]
    out += [
        "",
        "# The field of each collection struct that carries its MEOS type",
        "_TYPE_FIELD = {",
        *(f'    "{struct}": "{field}",' for struct, field in TYPE_FIELD.items()),
        "}",
        "",
        "# The class of each MEOS collection type, read by _collection",
        "_COLLECTION = {",
        *(f"    _lib.{t}: {cls}," for t, cls, _ in types),
        "}",
        "",
        "",
        "def _collection(inner):",
        '    """The set, span or span set of a MEOS pointer: the class of its MEOS type."""',
        "    if inner is None or inner == _ffi.NULL:",
        "        return None",
        "    field = _TYPE_FIELD[_ffi.typeof(inner).item.cname]",
        "    return _COLLECTION[getattr(inner, field)](_inner=inner)",
    ]
    return "\n".join(out) + "\n"


def module_path(family: str) -> Path:
    """The module the package commits for the classes of a family."""
    return ROOT / "pymeos" / family.lower() / f"{family.lower()}.py"


def package_module(family: str) -> str:
    """The ``__init__.py`` of the package of a family: it exports what #module_path of the
    family exports, and answers the classes of PyMEOS 1.3.0 the package exported as the
    pymeos package answers its own (#released_class of pymeos/_released.py), which refuses
    every name a package of 1.3.0 did not export."""
    stem = family.lower()
    return (
        "# Code generated by tools/oo_codegen/classgen.py from meos-idl.json. DO NOT EDIT.\n"
        f"from .{stem} import *\n"
        f"from .{stem} import __all__ as __all__\n"
        "\n\n"
        "def __getattr__(name: str):\n"
        '    """The classes of PyMEOS 1.3.0 this package exported, kept one release and warning, as\n'
        '    #__getattr__ of the pymeos package answers its own (#released_class)."""\n'
        "    from .._released import released_class\n"
        "\n"
        "    return released_class(__name__, name)\n"
    )


# The public surface of PyMEOS 1.3.0 (tools/released_surface.py), whose packages
# #released_package writes
SURFACE = ROOT / "tests" / "released_surface.tsv"

# The unions of PyMEOS 1.3.0 over the collections of one base type, with the Python type
# of that base: the classes are those typeRelations.byBase of the catalog states for it
RELEASED_TIME_UNIONS = {"Time": ("timestamptz", "datetime"), "TimeDate": ("date", "date")}


def surface_names(package: str) -> list[tuple[str, str]]:
    """The names the package of PyMEOS 1.3.0 exported, each with the SQL type it states
    (#SURFACE), in the order of its ``__all__``."""
    import csv

    with SURFACE.open(newline="") as f:
        return [
            (r["name"], r["type"])
            for r in csv.DictReader(f, delimiter="\t")
            if r["package"] == package and not r["member"]
        ]


def released_packages() -> list[str]:
    """The packages of PyMEOS 1.3.0 whose ``__init__.py`` is all they hold: every package of
    #SURFACE but pymeos itself and those holding a module of their own (a family's generated
    module, the aggregators, the plotters)."""
    import csv

    with SURFACE.open(newline="") as f:
        packages = dict.fromkeys(r["package"] for r in csv.DictReader(f, delimiter="\t"))
    out = []
    for package in packages:
        folder = ROOT.joinpath(*package.split("."))
        if package != "pymeos" and not any(p.name != "__init__.py" for p in folder.glob("*.py")):
            out.append(package)
    return out


def released_modules() -> dict[str, tuple[str, ...]]:
    """RELEASED_MODULES of pymeos/_released.py, each package of PyMEOS 1.3.0 with the
    classes #released_class answers for it, read from the module's source, as
    #generated_classes reads the family modules, so no pymeos import is needed."""
    import ast

    tree = ast.parse((ROOT / "pymeos" / "_released.py").read_text(encoding="utf-8"))
    return next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "RELEASED_MODULES"
    )


def generated_classes() -> dict[str, tuple[str, str]]:
    """Each class the family modules declare, with the family's package and the SQL type
    the class names (``_mobilitydb_name``), read from the modules #module_path writes."""
    import ast

    out = {}
    for path in sorted((ROOT / "pymeos").glob("*/*.py")):
        if path.stem != path.parent.name:
            continue
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.ClassDef):
                sql = next(
                    (
                        item.value.value
                        for item in node.body
                        if isinstance(item, ast.Assign)
                        and any(getattr(t, "id", "") == "_mobilitydb_name" for t in item.targets)
                        and isinstance(item.value, ast.Constant)
                    ),
                    "",
                )
                out[node.name] = (path.parent.name, sql)
    return out


def released_package(package: str, idl: dict, released: dict) -> str:
    """The ``__init__.py`` of a package of PyMEOS 1.3.0 (#released_packages): each name it
    exported, answered by a generated class of that name, else by the generated class of
    its SQL type under its 1.3.0 name, else by a union of PyMEOS 1.3.0 (the leaves of a
    companion of the object model, #RELEASED_TIME_UNIONS), else by the datetime module,
    else by #released_class of pymeos/_released.py, which warns. ``released`` holds
    RELEASED_MODULES of pymeos/_released.py."""
    import datetime

    classes = generated_classes()
    by_type = {sql: name for name, (_, sql) in classes.items() if sql}
    up = "." * package.count(".") + "."
    imports: dict[str, list[str]] = {}
    lines, exported, lazy = [], [], []
    companions = idl["objectModel"]["companions"]
    by_base = idl["typeRelations"]["byBase"]

    def need(name: str) -> str:
        imports.setdefault(f"{up}{classes[name][0]}", []).append(name)
        return name

    for name, sql in surface_names(package):
        if name in classes:
            need(name)
        elif sql in by_type:
            lines.append(f"{name} = {need(by_type[sql])}")
        elif name in companions:
            leaves = [n for n, node in companions[name]["nodes"].items() if node["kind"] == "leaf" and n in classes]
            lines.append(f"{name} = {' | '.join(need(n) for n in leaves)}")
        elif name in RELEASED_TIME_UNIONS:
            base, python = RELEASED_TIME_UNIONS[name]
            imports.setdefault("datetime", []).append(python)
            kinds = [by_base[base][k] for k in ("set", "span", "spanset")]
            members = [next(c for c, (_, s) in classes.items() if s == k) for k in kinds]
            lines.append(f"{name} = {' | '.join([python, *(need(c) for c in members)])}")
        elif hasattr(datetime, name):
            imports.setdefault("datetime", []).append(name)
        elif name in released.get(package, ()):
            lazy.append(name)
            continue
        else:
            raise SystemExit(f"{package}.{name}: no generated class, union or released class answers it")
        exported.append(name)
    out = [
        "# Code generated by tools/oo_codegen/classgen.py from meos-idl.json and tests/released_surface.tsv. DO NOT EDIT."
    ]
    out.append(f'"""The names the package {package} of PyMEOS 1.3.0 exported, kept one release."""')
    out.append("")
    for module, names in sorted(imports.items()):
        out.append(f"from {module} import {', '.join(sorted(set(names)))}")
    out += ["", *lines, "", f"__all__ = {exported!r}"]
    if lazy:
        out += [
            "",
            "",
            "def __getattr__(name: str):",
            '    """The classes of PyMEOS 1.3.0 this package exported that no generated class answers,',
            f'    {", ".join(lazy)}, kept one release and warning (#released_class)."""',
            f"    from {up}_released import released_class",
            "",
            "    return released_class(__name__, name)",
        ]
    return "\n".join(out) + "\n"


def cffi_exceptions(path: Path) -> list[str]:
    """MeosException and the class of each MEOS error code, which pymeos_cffi's errors.py
    states directly under it, read from its source without importing it, as #literal_all
    reads ``__all__``."""
    import ast

    tree = ast.parse(path.read_text(encoding="utf-8"))
    return ["MeosException"] + [
        node.name
        for node in tree.body
        if isinstance(node, ast.ClassDef) and any(getattr(b, "id", "") == "MeosException" for b in node.bases)
    ]


def literal_all(path: Path) -> list[str]:
    """The ``__all__`` a module states as a literal, read from its source without importing
    it, as #released_modules reads RELEASED_MODULES."""
    import ast

    tree = ast.parse(path.read_text(encoding="utf-8"))
    return next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "__all__"
    )


def public_functions(path: Path) -> list[str]:
    """The functions a module of the hand layer defines for its users, each top-level
    function whose name has no leading underscore, read from its source."""
    import ast

    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]


def public_imports(path: Path) -> list[str]:
    """The names a module imports at its top level with no leading underscore, those a
    star import of a module without ``__all__`` binds beside #public_functions, read from
    its source as #public_functions reads them."""
    import ast

    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = [alias.asname or alias.name for n in tree.body if isinstance(n, ast.ImportFrom) for alias in n.names]
    return [name for name in names if not name.startswith("_")]


# The name of this binding, from which #binding_version_names and #version_module derive the names
# of its version pair
BINDING = "PyMEOS"


def binding_version_names() -> tuple[str, str]:
    """The names of the version pair of this binding, from #BINDING lower-cased, each run of
    characters a Python name cannot hold read as one underscore: ``pymeos_version`` and
    ``pymeos_full_version``, as builder/build_pymeos_functions.py of PyMEOS-CFFI names
    ``pymeos_cffi_version`` and ``pymeos_cffi_full_version``."""
    lower = re.sub(r"[^a-z0-9]+", "_", BINDING.lower()).strip("_")
    return f"{lower}_version", f"{lower}_full_version"


def version_module() -> str:
    """pymeos/version.py: the version pair of this binding under its own name, beside the
    version pair of the MEOS it links (``meos_version`` and ``meos_full_version`` of
    pymeos_cffi, generated from the catalog), as #version_module of PyMEOS-CFFI writes
    pymeos_cffi/version.py: its names from #binding_version_names, the text it answers from
    #BINDING, and the version ``__version__`` of pymeos/meos_init.py states, which
    pyproject.toml reads."""
    version, full = binding_version_names()
    return f'''# Code generated by tools/oo_codegen/classgen.py from the binding's name. DO NOT EDIT.
"""The version of {BINDING}, under its own name, beside the version of the MEOS
library it links under MEOS's name: meos_version and meos_full_version of pymeos_cffi."""

from pymeos_cffi import meos_full_version

from .meos_init import __version__


def {version}() -> str:
    """
    Returns the version of {BINDING}, its name first, as #meos_version answers
    the version of MEOS.

    MEOS Functions:
        none
    """
    return f"{BINDING} {{__version__}}"


def {full}() -> str:
    """
    Returns the version of {BINDING} followed by the versions of the MEOS library
    it links and of MEOS's dependencies, as #pymeos_initialize sits beside
    #meos_initialize.

    MEOS Functions:
        meos_full_version
    """
    return f"{{{version}()}}, {{meos_full_version()}}"
'''


def root_package(released: dict) -> str:
    """The ``__init__.py`` of pymeos: the names PyMEOS 1.3.0 exported at its root
    (#surface_names), then those of every generated family's package, then the functions
    of pymeos/meos_init.py, the version pair of pymeos/version.py (#version_module), and the
    exception of each MEOS error code (#cffi_exceptions).
    Each comes from the module that answers it: a family's
    package, a package of PyMEOS 1.3.0 (#released_packages), pymeos/meos_init.py,
    pymeos/aggregators, or pymeos_cffi, whose exceptions the package raises; a class only
    pymeos/_released.py answers is read through #released_class, which warns. The package
    imports that module, so each class has its members of PyMEOS 1.3.0. A name none
    of them answers stops the generator. ``released`` holds RELEASED_MODULES of
    pymeos/_released.py."""
    import importlib.util

    pkg = ROOT / "pymeos"
    families = sorted({family for family, _ in generated_classes().values()})
    sources: dict[str, list[str]] = {}
    for family in families:
        # a family's package exports what its module exports
        sources[f".{family}"] = literal_all(pkg / family / f"{family}.py")
    for package in released_packages():
        sources["." + package.removeprefix("pymeos.")] = literal_all(ROOT.joinpath(*package.split("."), "__init__.py"))
    sources[".meos_init"] = public_functions(pkg / "meos_init.py")
    sources[".version"] = list(binding_version_names())
    sources[".aggregators"] = literal_all(pkg / "aggregators" / "__init__.py")
    cffi = importlib.util.find_spec("pymeos_cffi")
    sources["pymeos_cffi"] = literal_all(Path(cffi.submodule_search_locations[0]) / "__init__.py")
    home = {}
    for module, names in sources.items():
        for name in names:
            home.setdefault(name, module)

    order = [name for name, _ in surface_names("pymeos")]
    # the exceptions the package raises, one for each MEOS error code
    order += cffi_exceptions(Path(cffi.submodule_search_locations[0]) / "errors.py")
    for family in families:
        order += sources[f".{family}"]
    order += sources[".meos_init"]
    order += sources[".version"]
    imports: dict[str, list[str]] = {}
    exported, lazy = [], []
    for name in dict.fromkeys(order):
        if name in home:
            imports.setdefault(home[name], []).append(name)
            exported.append(name)
        elif name in released.get("pymeos", ()):
            lazy.append(name)
        else:
            raise SystemExit(f"pymeos.{name}: no package or module of PyMEOS answers it")
    # The root of PyMEOS 1.3.0 also answered, outside its __all__, each name its packages
    # exported (TimeDate, date, ...) and each name pymeos/meos_init.py imports, through its
    # star import of each
    unlisted = [
        (name, "." + p.removeprefix("pymeos."))
        for p in released_packages()
        for name in sources["." + p.removeprefix("pymeos.")]
    ]
    unlisted += [(name, ".meos_init") for name in public_imports(pkg / "meos_init.py")]
    for name, module in unlisted:
        source = home.get(name, module)
        if name not in exported and name not in imports.get(source, []):
            # the redundant alias marks a re-export __all__ leaves out
            imports.setdefault(source, []).append(f"{name} as {name}")
    out = [
        "# Code generated by tools/oo_codegen/classgen.py from meos-idl.json and tests/released_surface.tsv. DO NOT EDIT.",
        '"""PyMEOS: the classes of every MEOS family, the names PyMEOS 1.3.0 exported at its root, kept one release, and the',
        'initialization of MEOS."""',
        "",
    ]
    for module in sorted(imports, key=lambda m: (not m.startswith("pymeos_cffi"), m)):
        out.append(f"from {module} import {', '.join(sorted(imports[module]))}")
    out += ["from .meos_init import __version__ as __version__"]
    # the module attaches the members of PyMEOS 1.3.0 to the generated classes as it loads
    out += ["from . import _released as _released", "", f"__all__ = {exported!r}"]
    if lazy:
        out += [
            "",
            "",
            "def __getattr__(name: str):",
            '    """The classes of PyMEOS 1.3.0 that no generated class answers,',
            f'    {", ".join(lazy)}, kept one release and warning (#released_class)."""',
            "    from ._released import released_class",
            "",
            "    return released_class(__name__, name)",
        ]
    return "\n".join(out) + "\n"


def main() -> int:
    """Write the module of a family and the __init__.py of its package."""
    ap = argparse.ArgumentParser(description=__doc__)
    # The catalog tools/refresh.conf stages
    ap.add_argument("--idl", default=str(HERE.parent / "meos-idl.json"))
    ap.add_argument("--family", default="RASTER")
    ap.add_argument("--factory", action="store_true", help="write pymeos/factory.py instead of a family")
    ap.add_argument(
        "--released",
        action="store_true",
        help="write the __init__.py of the packages of PyMEOS 1.3.0 and pymeos/version.py instead of a family",
    )
    args = ap.parse_args()
    if args.released:
        released, idl = released_modules(), json.loads(Path(args.idl).read_text())
        for package in released_packages():
            path = ROOT.joinpath(*package.split("."), "__init__.py")
            write_module(path, released_package(package, idl, released))
            print(path.relative_to(ROOT))
        path = ROOT / "pymeos" / "version.py"
        write_module(path, version_module())
        print(path.relative_to(ROOT))
        # the root last, as it imports the packages above
        path = ROOT / "pymeos" / "__init__.py"
        write_module(path, root_package(released))
        print(path.relative_to(ROOT))
        return 0
    import pymeos_cffi

    import pymeos

    if args.factory:
        model = Model(json.loads(Path(args.idl).read_text()), pymeos_cffi, pymeos)
        path = ROOT / "pymeos" / "factory.py"
        write_module(path, factory_module(model))
        print(f"{path.relative_to(ROOT)}: {len(model.collection_types())} collection types")
        return 0
    gen = Generator(Model(json.loads(Path(args.idl).read_text()), pymeos_cffi, pymeos), args.family)
    path = module_path(args.family)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_module(path, gen.emit())
    write_module(path.parent / "__init__.py", package_module(args.family))
    # the root names the classes of every family and the next family is written importing it, so it
    # follows the classes this one exports, one of which the catalog may leave out
    write_module(ROOT / "pymeos" / "__init__.py", root_package(released_modules()))
    print(f"{path.relative_to(ROOT)}: {len(gen.classes)} classes, {len(gen.deferred)} members left out")
    for cls, member, why in gen.deferred:
        print(f"  {cls}.{member}: {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
