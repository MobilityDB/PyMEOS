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
MEOS example meos/examples/02_ais_read.c in PyMEOS: the AIS records of
data/ais_instants.csv are read, and one in every thousand is printed as a temporal
point and a temporal float holding its location and its speed over ground (SOG).

Run from MobilityDB's meos/examples directory::

    python 02_ais_read.py
"""

import csv

from pymeos import TFloatInst, TGeogPointInst, pymeos_finalize, pymeos_initialize

# One record is printed every NUM_RECORDS_BATCH records
NUM_RECORDS_BATCH = 1000

pymeos_initialize("UTC")

num_records = 0
num_nulls = 0
with open("data/ais_instants.csv", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # the header line
    for row in reader:
        if len(row) != 5 or "" in row:
            print("Record with missing values ignored")
            num_nulls += 1
            continue
        num_records += 1
        if num_records % NUM_RECORDS_BATCH == 0:
            # The coordinates are WGS84 longitude and latitude, and the timestamps are in UTC
            t, mmsi, latitude, longitude, sog = row
            location = TGeogPointInst(f"SRID=4326;Point({longitude} {latitude})@{t}")
            speed = TFloatInst(f"{sog}@{t}")
            print(f"MMSI: {mmsi}, Location: {location.as_text(2)} SOG : {speed.as_text(2)}")

print(f"\n{num_records} records read.\n{num_nulls} incomplete records ignored.")

pymeos_finalize()
