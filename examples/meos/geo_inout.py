"""
MEOS example meos/examples/geo_inout.c in PyMEOS: each geometry is written as
WKT, GeoJSON and HexEWKB and read back, through the MEOS functions of
pymeos_cffi.

Run from MobilityDB's meos/examples directory::

    python geo_inout.py
"""

from pymeos_cffi import (
    geo_as_geojson,
    geo_as_hexewkb,
    geo_as_text,
    geo_from_geojson,
    geo_from_text,
    geo_same,
    geom_from_hexewkb,
    wkb_variant_from_endian,
)

from pymeos import pymeos_finalize, pymeos_initialize

pymeos_initialize("UTC")

# Input geometries in WKT format
wkts = {
    "point": "POINT(1 1)",
    "linestring": "Linestring(1 1,2 2,1 1)",
    "polygon": "Polygon((1 1,1 2,2 2,2 1,1 1))",
}
names = list(wkts)

# Read WKT into geometries in SRID 4326, the one a GeoJSON geometry is in
geos = {n: geo_from_text(wkts[n], 4326) for n in names}

# Convert geometries to WKT, and read them back in the SRID WKT does not state
texts = {n: geo_as_text(geos[n], 6) for n in names}
for n in names:
    if not geo_same(geos[n], geo_from_text(texts[n], 4326)):
        print(f"ERROR: Distinct input and output geometries in WKT\n{wkts[n]}\n{texts[n]}")

# Convert geometries to GeoJSON and read them back
geojsons = {n: geo_as_geojson(geos[n], 1, 6, None) for n in names}
for n in names:
    if not geo_same(geos[n], geo_from_geojson(geojsons[n])):
        print(f"ERROR: Distinct input and output geometries in GeoJSON\n{wkts[n]}\n{geojsons[n]}")

# Convert geometries to HexEWKB and read them back
xdr = wkb_variant_from_endian("XDR")
hexwkbs = {n: geo_as_hexewkb(geos[n], xdr) for n in names}
for n in names:
    if not geo_same(geos[n], geom_from_hexewkb(hexwkbs[n])):
        print(f"ERROR: Distinct input and output geometries in HexEWKB\n{wkts[n]}\n{hexwkbs[n]}")

# Print results
for n, title in [
    ("point", "--------\n| Point |\n--------"),
    ("linestring", "-------------\n| Linestring |\n-------------"),
    ("polygon", "----------\n| Polygon |\n----------"),
]:
    print(
        f"\n{title}\n\nWKT:\n----\n{wkts[n]}\n\nText:\n-----\n{texts[n]}\n\n"
        f"GeoJSON:\n--------\n{geojsons[n]}\nHexWKB:\n-------\n{hexwkbs[n]}"
    )

pymeos_finalize()
