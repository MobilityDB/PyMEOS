# PyMEOS class generator

`classgen.py` reads the `meos-idl.json` catalog of the MEOS the package builds
against, the catalog the [MEOS-API](https://github.com/MobilityDB/MEOS-API)
parser derives from the installed MEOS headers, and writes the classes of each
MEOS family as one module of the package, `pymeos/<family>/<family>.py`, and
beside it the `__init__.py` of the package, which exports what the module
exports:

- `TEMPORAL`: the temporal lattice (Temporal, TInstant, TSequence,
  TSequenceSet, TNumber, TInt, TFloat, TBool, TText, TPoint, TGeomPoint, ...)
  and its concrete classes, each the class of a temporal type in a subtype
  (TIntSeq is TInt in a TSequence), with the table answering the class of a
  MEOS temporal value by its type and subtype;
- `COLLECTION`: the sets, spans and span sets;
- `BOX`: TBox and STBox;
- `VALUE`: the other values MEOS answers by a pointer: the indexes RTree and
  SPTree and the walks of their nearest neighbors, the statistics SpanStats,
  TemporalStats and NDStats, the state of an aggregate, SkipList, and MeosArray,
  the array an index search fills;
- the families after 1.3: `JSON`, `POINTCLOUD`, `RASTER`, `CBUFFER`, `H3`,
  `NPOINT`, `POSE`, `QUADBIN`, `S2CELL`.

Each class gets every method and operator the catalog's object model assigns
it, named in snake case after the object model's name, and every aggregate of
the catalog over its values. How each argument and answer crosses is read off
the signature `pymeos_cffi` exports for the function. A member no rule reads is
reported and left out, never hand-written, and so is one answering an object the
catalog states MEOS keeps (`ownership` borrowed): `pymeos_cffi` has its function.

## Running

```
python3 tools/oo_codegen/classgen.py --idl tools/meos-idl.json --family TEMPORAL
```

writes one family through `ruff check --fix` and `ruff format`, so the
committed file is the generator's output and passes the repository's ruff
workflow. `tools/refresh.conf` lists the families in the order the package
regenerates them.

```
python3 tools/oo_codegen/classgen.py --idl tools/meos-idl.json --released
```

writes the `__init__.py` of each package of PyMEOS 1.3.0 holding no module of
its own (`pymeos/main`, `pymeos/boxes`, `pymeos/collections` and its packages,
`pymeos/mixins`), read from the committed family modules, the catalog and
`tests/released_surface.tsv`: each name the package exported is the generated
class of that name, or the generated class of the SQL type it states
(`GeometrySet` is `GeomSet`), or a union of the classes the catalog relates
(`Box` the leaves of the object model's `Box`, `Time` and `TimeDate` the
classes `typeRelations.byBase` states for `timestamptz` and `date`), or a
datetime name, or a class `pymeos/_released.py` answers with a warning. A
name none of them answers stops the generator. It then writes
`pymeos/version.py`, the version pair of PyMEOS under its own name,
`pymeos_version` and `pymeos_full_version`, both derived from the binding's
name, `PyMEOS`, as PyMEOS-CFFI derives `pymeos_cffi_version`, and last
`pymeos/__init__.py`: its `__all__` holds the names PyMEOS 1.3.0 exported at
its root, then those of every family's module, then the functions of
`pymeos/meos_init.py` and the version pair, each imported from the family, the
1.3.0 package, `pymeos/meos_init.py`, `pymeos/version.py`,
`pymeos/aggregators` or `pymeos_cffi` (the exceptions) that exports it. The root also answers, outside its `__all__`, what the root of
PyMEOS 1.3.0 answered through its star imports: the names of its packages and
the imports of `pymeos/meos_init.py`.

The test workflow derives the catalog from the MobilityDB branch the package
version names and stages it at `tools/meos-idl.json`, which the generator and
pytest read.
