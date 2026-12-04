"""
MEOS example meos/examples/ais_transform.c in PyMEOS: a trip read in SRID 4326
is transformed to SRID 25832.

Run from MobilityDB's meos/examples directory::

    python ais_transform.py
"""

from pymeos import TGeomPointSeq, pymeos_finalize, pymeos_initialize

pymeos_initialize("UTC")

# Input trip in SRID 4326
trip_str = (
    "SRID=4326;[POINT(6.369747 55.209627)@2023-01-08 18:21:44+01,"
    "POINT(6.368953 55.210777)@2023-01-08 18:22:55+01,"
    "POINT(6.368603 55.211165)@2023-01-08 18:23:15+01,"
    "POINT(6.367535 55.212192)@2023-01-08 18:23:44+01,"
    "POINT(6.36672 55.21301)@2023-01-08 18:24:05+01,"
    "POINT(6.355373 55.22781)@2023-01-08 18:30:15+01,"
    "POINT(6.35513 55.228128)@2023-01-08 18:30:25+01,"
    "POINT(6.352437 55.23207)@2023-01-08 18:32:54+01,"
    "POINT(6.352097 55.232548)@2023-01-08 18:33:15+01,"
    "POINT(6.351793 55.23299)@2023-01-08 18:33:34+01]"
)
trip = TGeomPointSeq(trip_str)
print("----------------------------")
print(" Original trip in SRID 4326")
print(f"----------------------------\n{trip.as_ewkt(6)}")

trip_out = trip.transform(25832)
print("--------------------------------")
print(" Transformed trip in SRID 25832")
print(f"--------------------------------\n{trip_out.as_ewkt(6)}")

pymeos_finalize()
