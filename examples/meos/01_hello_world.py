"""
MEOS example meos/examples/01_hello_world.c in PyMEOS: each temporal point is
read from its WKT and printed as its WKT and its MF-JSON.

Run from MobilityDB's meos/examples directory::

    python 01_hello_world.py
"""

from pymeos import TGeomPointInst, TGeomPointSeq, TGeomPointSeqSet, pymeos_finalize, pymeos_initialize

pymeos_initialize("UTC")

# Input temporal points in WKT format
inst_wkt = "POINT(1 1)@2000-01-01"
seq_disc_wkt = "{POINT(1 1)@2000-01-01, POINT(2 2)@2000-01-02}"
seq_linear_wkt = "[POINT(1 1)@2000-01-01, POINT(2 2)@2000-01-02]"
seq_step_wkt = "Interp=Step;[POINT(1 1)@2000-01-01, POINT(2 2)@2000-01-02]"
ss_linear_wkt = "{[POINT(1 1)@2000-01-01, POINT(2 2)@2000-01-02],[POINT(3 3)@2000-01-03, POINT(3 3)@2000-01-04]}"
ss_step_wkt = (
    "Interp=Step;{[POINT(1 1)@2000-01-01, POINT(2 2)@2000-01-02],[POINT(3 3)@2000-01-03, POINT(3 3)@2000-01-04]}"
)

# Read WKT into temporal point objects of the subtype each WKT states, and print
# each with its MF-JSON
for cls, title, wkt in [
    (TGeomPointInst, "--------------------\n| Temporal Instant |\n--------------------\n", inst_wkt),
    (
        TGeomPointSeq,
        "-------------------------------------------------\n"
        "| Temporal Sequence with Discrete Interpolation |\n"
        "-------------------------------------------------",
        seq_disc_wkt,
    ),
    (
        TGeomPointSeq,
        "-----------------------------------------------\n"
        "| Temporal Sequence with Linear Interpolation |\n"
        "-----------------------------------------------",
        seq_linear_wkt,
    ),
    (
        TGeomPointSeq,
        "--------------------------------------------\n"
        "| Temporal Sequence with Step Interpolation |\n"
        "--------------------------------------------",
        seq_step_wkt,
    ),
    (
        TGeomPointSeqSet,
        "---------------------------------------------------\n"
        "| Temporal Sequence Set with Linear Interpolation |\n"
        "---------------------------------------------------",
        ss_linear_wkt,
    ),
    (
        TGeomPointSeqSet,
        "------------------------------------------------\n"
        "| Temporal Sequence Set with Step Interpolation |\n"
        "------------------------------------------------",
        ss_step_wkt,
    ),
]:
    mfjson = cls(wkt).as_mfjson(True, 3, 6, None)
    print(f"\n{title}\nWKT:\n----\n{wkt}\n\nMF-JSON:\n--------\n{mfjson}")

pymeos_finalize()
