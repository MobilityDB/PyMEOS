# PyMEOS generation

PyMEOS is the object layer of the Python binding, over the low-level layer PyMEOS-CFFI generates from
the MEOS-API catalog `meos-idl.json`. The rule every binding follows is stated in MobilityDB's
[generation plan](https://github.com/MobilityDB/MobilityDB/blob/master/doc/contributing/generation/BINDINGS.md);
this document states how PyMEOS follows each part of it.

## The catalog

The test workflow derives the catalog from the MobilityDB branch the package version names, as
PyMEOS-CFFI does, and stages it at `tools/meos-idl.json`, where `tools/refresh.conf`'s
`CATALOG_DEST` stages it locally: the generators and pytest read it there, as every binding reads
its catalog at its own `CATALOG_DEST`.

## The rule

1. **Every catalog function of an enabled family is bound.** PyMEOS-CFFI binds every function; PyMEOS
   reaches them through its classes. `tools/oo_codegen/codegen.py --check` fails on a catalogued
   function of a temporal family that is neither emitted nor counted under a named exclusion.
2. **Two layers.** PyMEOS is the object layer and leaves out the functions of the `meos_internal`
   group, which PyMEOS-CFFI binds below it.
3. **A function is declared from its catalog signature.** In PyMEOS-CFFI's cdef; PyMEOS calls the
   functions `pymeos_cffi` exports and reads no header.
4. **The catalog of the MEOS the binding builds against.** The same derivation as PyMEOS-CFFI's, from
   the branch the package version names.
5. **The object layer from the object model.** `tools/oo_codegen/codegen.py` writes the regular method
   families of the temporal classes (comparison, spatial relationship, distance, restriction) as the
   mixins `pymeos/main/_generated/<module>_methods.py`, and `tools/oo_codegen/classgen.py` writes the
   classes of a family the core has no module for (RASTER: `Raster`, `RaQuet`, `BandStats` in
   `pymeos/raster/raster.py`) from the catalog's `objectModel`. The core classes (sets, spans, span sets, boxes) and the irregular members
   of the temporal classes (constructors, conversions, accessors, transforms, input and output) are
   written by hand; generating them is item B23 of the generation plan.
   `tests/test_oo_codegen_coverage.py` checks that every committed mixin is the generator's output on
   the derived catalog, that every function a mixin calls is a catalog function, and that
   `pymeos/raster/raster.py` is `classgen.py`'s output on that catalog.

## Regenerating by hand

```console
python3 tools/oo_codegen/codegen.py --check
python3 tools/oo_codegen/codegen.py --all
python3 tools/oo_codegen/classgen.py --family RASTER
```

`.github/workflows/meos-surface-refresh.yml` runs the last two daily against the catalog of
MobilityDB master, as `tools/refresh.conf`'s `GEN_CMD` states them, and opens a pull request when
the committed surface drifted.

`tools/oo_codegen/README.md` describes each generator and its options.
