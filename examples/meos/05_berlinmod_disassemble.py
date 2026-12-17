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
MEOS example meos/examples/05_berlinmod_disassemble.c in PyMEOS: the trips of
data/berlinmod_trips.csv are disassembled into their instants, written to
data/berlinmod_instants.csv in timestamp order.

Run from MobilityDB's meos/examples directory::

    python 05_berlinmod_disassemble.py
"""

import csv
import heapq
import time

from pymeos_cffi import geo_as_ewkt, temporal_start_timestamptz, tgeo_start_value, timestamptz_out

from pymeos import Temporal, pymeos_finalize, pymeos_initialize

pymeos_initialize("UTC")
start = time.process_time()

# A trip is up to 400000 characters of HexWKB
csv.field_size_limit(400000)

# Read the trips
trips = []
with open("data/berlinmod_trips.csv", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # the header line
    for tripid, vehid, day, seq, trip in reader:
        trips.append((int(tripid), int(vehid), day, int(seq), Temporal.from_hexwkb(trip).instants()))
records_in = len(trips)

# Write the instants of all trips in timestamp order, the earlier trip first on a tie
records_out = 0
with open("data/berlinmod_instants.csv", "w", newline="") as file:
    file.write("tripid,vehid,day,seqno,geom,t\n")
    heap = [(temporal_start_timestamptz(t[4][0]._inner), i, 0) for i, t in enumerate(trips)]
    heapq.heapify(heap)
    while heap:
        ts, i, n = heapq.heappop(heap)
        tripid, vehid, day, seq, instants = trips[i]
        geom = geo_as_ewkt(tgeo_start_value(instants[n]._inner), 6)
        file.write(f"{tripid},{vehid},{day},{seq},{geom},{timestamptz_out(ts)}\n")
        records_out += 1
        if n + 1 < len(instants):
            heapq.heappush(heap, (temporal_start_timestamptz(instants[n + 1]._inner), i, n + 1))

print(f"{records_in} trip records read from file 'berlinmod_trips.csv'.")
print(f"{records_out} observation records written in file 'berlinmod_instants.csv'.")
print(f"The program took {time.process_time() - start:f} seconds to execute")

pymeos_finalize()
