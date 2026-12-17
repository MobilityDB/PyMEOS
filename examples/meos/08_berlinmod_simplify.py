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
MEOS example meos/examples/08_berlinmod_simplify.c in PyMEOS: the trips of
data/berlinmod_trips.csv are simplified by the Douglas-Peucker method, with the
spatial and with the synchronized distance.

Run from MobilityDB's meos/examples directory::

    python 08_berlinmod_simplify.py
"""

import csv
import time

from pymeos import Temporal, pymeos_finalize, pymeos_initialize

# The distance below which the Douglas-Peucker method drops a point
DELTA_DISTANCE = 2

pymeos_initialize("UTC")
start = time.process_time()

# A trip is up to 400000 characters of HexWKB
csv.field_size_limit(400000)

# Read the trips, ignoring a record with a missing value as the C program does
trips = []
nulls = 0
with open("data/berlinmod_trips.csv", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # the header line
    for row in reader:
        if len(row) != 5 or "" in row:
            print("Record with missing values ignored")
            nulls += 1
            continue
        _tripid, vehid, day, seq, trip = row
        trips.append((int(vehid), day, int(seq), Temporal.from_hexwkb(trip)))
print(f"\n{len(trips)} records read.\n{nulls} incomplete records ignored.")

# Simplify the trips
for vehid, day, seq, trip in trips:
    trip_dp = trip.douglas_peucker_simplify(DELTA_DISTANCE, False)
    trip_sed = trip.douglas_peucker_simplify(DELTA_DISTANCE, True)
    print(
        f"Vehicle: {vehid}, Date: {day}, Seq: {seq}, No. of instants: {trip.num_instants()}, "
        f"No. of instants DP: {trip_dp.num_instants()}, No. of instants SED: {trip_sed.num_instants()}"
    )

print(f"The program took {time.process_time() - start:f} seconds to execute")

pymeos_finalize()
