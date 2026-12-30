# PyMEOS generation

PyMEOS is a projection of the MEOS-API catalog (`meos-idl.json`), derived from MobilityDB, over the
low-level layer PyMEOS-CFFI generates from the same catalog. This document states the rule every
MobilityDB binding follows, as MobilityDB's
[`doc/contributing/generation/BINDINGS.md`](https://github.com/MobilityDB/MobilityDB/blob/master/doc/contributing/generation/BINDINGS.md)
writes it, and how PyMEOS meets each part of it.

## The generators

- `tools/oo_codegen/classgen.py` writes the object layer, the classes of each MEOS family as one
  module of the package, `pymeos/<family>/<family>.py`: the temporal lattice (`TEMPORAL`), the sets,
  spans and span sets (`COLLECTION`), `TBox` and `STBox` (`BOX`), the indexes, the statistics and the
  arrays of MEOS (`VALUE`), and the families after 1.3 (`JSON`,
  `POINTCLOUD`, `RASTER`, `CBUFFER`, `H3`, `NPOINT`, `POSE`, `QUADBIN`, `S2CELL`); with `--factory` it
  writes `pymeos/factory.py`. Beside each module it writes the `__init__.py` of its package, which
  exports what the module exports and answers the 1.3.0 names of the package through
  `pymeos/_released.py`. With `--released` it writes the `__init__.py` of each package of PyMEOS
  1.3.0 holding no module of its own (`pymeos/main`, `pymeos/boxes`, `pymeos/collections` and its
  packages, `pymeos/mixins`): each name the package exported, as `tests/released_surface.tsv` records
  it, answered by the generated class of that name or of its SQL type, by a union of the classes the
  catalog relates (`Box`, `Time`, `TimeDate`) or by `pymeos/_released.py`; then the `__init__.py`
  of `pymeos`, which exports the names PyMEOS 1.3.0 exported at its root and those of every family,
  each imported from the package or module that answers it. `tools/oo_codegen/README.md` describes
  it and its options.
- `tools/refresh.conf` lists the families in the order the package regenerates them (`GEN_CMD`) and
  the 38 files they write (`GEN_PATHS`). The test workflow derives the catalog from the MobilityDB
  branch the package version names, as PyMEOS-CFFI does, and stages it at `tools/meos-idl.json`
  (`CATALOG_DEST`), where the generator and pytest read it.
  `.github/workflows/meos-surface-refresh.yml` runs `GEN_CMD` daily against the catalog of MobilityDB
  master and opens a pull request when the committed surface drifted.

## The rule, part by part

1. **A binding binds every catalog function of an enabled family.** PyMEOS-CFFI binds every
   function; PyMEOS reaches them through its classes. A member no rule of `classgen.py` reads is
   reported and left out, never hand-written.
2. **A binding has two layers.** PyMEOS is the object layer and leaves out the functions of the
   `meos_internal` group, which PyMEOS-CFFI binds below it.
3. **A function is declared from its catalog signature.** In PyMEOS-CFFI's cdef; PyMEOS calls the
   functions `pymeos_cffi` exports and reads no header.
4. **A binding generates from the catalog of the MEOS it builds against.** The same derivation as
   PyMEOS-CFFI's, from the branch the package version names.
5. **A binding's object layer is generated from the catalog's object model.** `classgen.py` writes
   the modules of `GEN_PATHS` from `objectModel`: each class gets every method and operator the
   object model assigns it, named in snake case after the object model's name, and every aggregate
   of the catalog over its values. `tests/test_oo_codegen_coverage.py` checks that every committed
   module is the generator's output on the derived catalog.
   A `None` element of a list a method hands MEOS as an array is a NULL, refused with the error
   MobilityDB raises for one, `null array element not allowed in this context` (`elements` of
   `pymeos/_elements.py`), and an aggregate skips a `None` value, as it skips a NULL row.
   A `None` given for an argument is a NULL as well: MEOS answers its error for an argument it
   needs, and reads one whose NULL has a meaning (`shape.nullable`). A method of several overloads
   refuses it with a `TypeError`, since `None` states no type to choose one by.
   A function whose catalog signatures state the columns of its rows (`sqlSignatures[].columns`)
   answers a list of records, one a row, or the record of its one row, as every binding does: the
   record is a `typing.NamedTuple` whose fields are the columns, in their order, in snake case
   (`W` is `w`); it is named after the SQL type of the row (`time_tfloat` is `TimeTFloat`,
   `int_tstzspanset` is `IntTsTzSpanSet`), each word spelled as the class of that name spells it,
   or after the SQL function where the row is a `record` (`jsonbEach` is `JsonbEach`). A member
   whose signatures over a class name several records goes to the classes below it, each
   answering its own (`TFloat.time_split` answers `list[TimeTFloat]`). The modules write 63
   records (`classgen.py` #rows).

## What is written by hand

`pymeos/meos_init.py`, `pymeos/geometry.py`, the database adapters of `pymeos/db/` (they register
each generated class that names its SQL type and reads it from text, for the types an extension of
MobilityDB created in the database), the readers and writers of `pymeos/io/`, the plotters of
`pymeos/plotters/`, the aggregators of `pymeos/aggregators/`, the 1.3.0 names
`pymeos/_released.py` and `pymeos/_deprecated.py` keep one release, and the `__init__.py` of
the packages of the hand-written parts above. `pymeos/meos_init.py` states the version of the
package, `__version__`, which `pyproject.toml` and the workflows read, and which `pymeos_version`
and `pymeos_full_version` answer under the binding's name from `pymeos/version.py`, which
`classgen.py --released` writes.
