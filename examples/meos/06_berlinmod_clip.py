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

"""
MEOS example meos/examples/06_berlinmod_clip.c in PyMEOS: the trips of
data/berlinmod_trips.csv are clipped to the communes of Brussels and to the
outside of the Brussels region, and the distances travelled in each are printed
as a matrix, through the MEOS functions of pymeos_cffi as the C program calls
them.

Run from MobilityDB's meos/examples directory::

    python 06_berlinmod_clip.py
"""

import csv
import sys
import time

from pymeos_cffi import geom_in, temporal_from_hexwkb, tgeo_at_geom, tgeo_minus_geom, tpoint_length

from pymeos import pymeos_finalize, pymeos_initialize

# Number of vehicles
NUM_VEHICLES = 5
# Number of communes
NUM_COMMUNES = 19
# Whether the matrix prints all communes, those no trip crosses included
ALL_COMMUNES = False

pymeos_initialize("UTC")
start = time.process_time()

# A trip is up to 400000 characters of HexWKB, a geometry up to 100000
csv.field_size_limit(400000)

# Read the communes
with open("data/brussels_communes.csv", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # the header line
    communes = [geom_in(geom, -1) for _id, _name, _population, geom in reader]
print(f"{len(communes)} commune records read")

# Read the Brussels region
with open("data/brussels_region.csv", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # the header line
    _name, region_geom = next(reader)
    brussels_region = geom_in(region_geom, -1)
print("Brussels region record read")

# The distance of each vehicle in total, per commune, inside and outside Brussels,
# and the totals of all vehicles in the last row
distance = [[0.0] * (NUM_COMMUNES + 3) for _ in range(NUM_VEHICLES + 1)]
num_records = 0
print("Processing trip records (one '*' marker per trip)")
with open("data/berlinmod_trips.csv", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # the header line
    for _tripid, vehid, _day, _seq, trip_hexwkb in reader:
        num_records += 1
        print("*", end="")
        sys.stdout.flush()
        veh = int(vehid) - 1
        trip = temporal_from_hexwkb(trip_hexwkb)
        # The total distance
        d = tpoint_length(trip, True) / 1000
        distance[veh][0] += d
        distance[NUM_VEHICLES][0] += d
        # The distance in each commune
        for i, commune in enumerate(communes):
            atgeom = tgeo_at_geom(trip, commune)
            if atgeom:
                d = tpoint_length(atgeom, True) / 1000
                distance[veh][i + 1] += d
                distance[veh][NUM_COMMUNES + 1] += d
                distance[NUM_VEHICLES][i + 1] += d
                distance[NUM_VEHICLES][NUM_COMMUNES + 1] += d
        # The distance outside the Brussels region
        minusgeom = tgeo_minus_geom(trip, brussels_region)
        if minusgeom:
            d = tpoint_length(minusgeom, True) / 1000
            distance[veh][NUM_COMMUNES + 2] += d
            distance[NUM_VEHICLES][NUM_COMMUNES + 2] += d
print(f"\n{num_records} trip records read.\n")

# Print the matrix as the C program's matrix_print does: a column is shown when
# ALL_COMMUNES or when some trip travels in it, and each rule spans the shown columns
shown = [ALL_COMMUNES or distance[NUM_VEHICLES][j] != 0 for j in range(NUM_COMMUNES + 3)]
rule_communes = "---------" * sum(shown[1 : NUM_COMMUNES + 2])
rule_all = "---------" * sum(shown)
out = "\n                --" + rule_communes
out += "\n                | Communes"
out += "\n    --------------" + rule_communes
out += "\nVeh | Distance | " + "".join(f"   {j:2d}   " for j in range(1, NUM_COMMUNES + 1) if shown[j])
out += "|  Inside | Outside\n" + rule_all + "\n"
for i in range(NUM_VEHICLES):
    out += f" {i + 1:2d} | {distance[i][0]:8.3f} |"
    out += "".join(f" {distance[i][j]:7.3f}" for j in range(1, NUM_COMMUNES + 1) if shown[j])
    out += "".join(f" | {distance[i][j]:7.3f}" for j in range(NUM_COMMUNES + 1, NUM_COMMUNES + 3))
    out += "\n"
out += rule_all + f"\n    | {distance[NUM_VEHICLES][0]:8.3f} |"
out += "".join(f" {distance[NUM_VEHICLES][j]:7.3f}" for j in range(1, NUM_COMMUNES + 1) if shown[j])
out += "".join(f" | {distance[NUM_VEHICLES][j]:7.3f}" for j in range(NUM_COMMUNES + 1, NUM_COMMUNES + 3) if shown[j])
out += "\n" + rule_all + "\n\n"
print(out, end="")

print(f"The program took {time.process_time() - start:f} seconds to execute")

pymeos_finalize()
