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
MEOS example meos/examples/03_ais_assemble.c in PyMEOS: the AIS instants of
data/ais_instants.csv are assembled into one trip and one speed over ground (SOG)
sequence per ship, written to data/ais_trips_new.csv.

Run from MobilityDB's meos/examples directory::

    python 03_ais_assemble.py
"""

import csv
import sys
import time

from pymeos_cffi import temporal_out

from pymeos import TFloatInst, TFloatSeq, TGeogPointInst, TGeogPointSeq, pymeos_finalize, pymeos_initialize

# One '*' marker is printed every NUM_INSTS_BATCH instants
NUM_INSTS_BATCH = 10000
# The number of ships in the input file
MAX_TRIPS = 5

pymeos_initialize("UTC")
start = time.process_time()

# The instants of each ship, by MMSI in the order the ships first appear
trip_instants: dict[int, list[TGeogPointInst]] = {}
sog_instants: dict[int, list[TFloatInst]] = {}
num_records = 0
num_nulls = 0
print(f"Reading the instants (one '*' marker every {NUM_INSTS_BATCH} instants)")
with open("data/ais_instants.csv", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # the header line
    for row in reader:
        if len(row) != 5 or "" in row:
            print("Record with missing values ignored")
            num_nulls += 1
            continue
        num_records += 1
        if num_records % NUM_INSTS_BATCH == 0:
            print("*", end="")
            sys.stdout.flush()
        # The coordinates are WGS84 longitude and latitude, and the timestamps are in UTC
        t, mmsi, latitude, longitude, sog = row
        mmsi = int(mmsi)
        if mmsi not in trip_instants:
            if len(trip_instants) == MAX_TRIPS:
                print(f"The maximum number of ships in the input file is bigger than {MAX_TRIPS}", end="")
                sys.exit(1)
            trip_instants[mmsi] = []
            sog_instants[mmsi] = []
        trip_instants[mmsi].append(TGeogPointInst(f"SRID=4326;Point({longitude} {latitude})@{t}"))
        sog_instants[mmsi].append(TFloatInst(f"{sog}@{t}"))
print(f"\n{num_records} records read.\n{num_nulls} incomplete records ignored.")
print(f"{len(trip_instants)} trips read.")

# Construct the trips
trips = {}
for mmsi, instants in trip_instants.items():
    trip = TGeogPointSeq.make(instants, True, True, "Linear", True)
    sog = TFloatSeq.make(sog_instants[mmsi], True, True, "Linear", True)
    trips[mmsi] = (trip, sog)
    print(f"MMSI: {mmsi}, Number of input instants: {len(instants)}")
    print(f"  Trip -> Number of instants: {trip.num_instants()}, Distance travelled {trip.length():f}")
    print(f"  SOG -> Number of instants: {sog.num_instants()}, Time-weighted average {sog.tw_avg():f}")

# Write the trips
with open("data/ais_trips_new.csv", "w") as file:
    file.write("mmsi,trip,sog\n")
    for mmsi, (trip, sog) in trips.items():
        file.write(f"{mmsi},{temporal_out(trip._inner, 6)},{temporal_out(sog._inner, 6)}\n")

print(f"The program took {time.process_time() - start:f} seconds to execute")

pymeos_finalize()
