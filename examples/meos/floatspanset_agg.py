"""
MEOS example meos/examples/floatspanset_agg.c in PyMEOS: the float span sets of
data/floatspanset.csv are read and their union is aggregated in 10 groups, with
the MEOS aggregate functions spanset_union_transfn and spanset_union_finalfn as
pymeos.aggregators.TimeContinuousUnionAggregator calls them.

Run from MobilityDB's meos/examples directory::

    python floatspanset_agg.py
"""

import csv
import time

from pymeos_cffi import spanset_union_finalfn, spanset_union_transfn

from pymeos import FloatSpanSet, pymeos_finalize, pymeos_initialize

NUM_GROUPS = 10

pymeos_initialize("UTC")
start = time.process_time()

# State values for aggregating the span sets of each group
state = [None] * NUM_GROUPS
num_records = 0
num_nulls = 0
with open("data/floatspanset.csv", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # the header line
    for row in reader:
        if len(row) != 2 or not row[0] or not row[1]:
            print("Record with missing values ignored")
            num_nulls += 1
            continue
        num_records += 1
        k = int(row[0])
        spanset = FloatSpanSet(row[1])
        state[k % NUM_GROUPS] = spanset_union_transfn(state[k % NUM_GROUPS], spanset._inner)
        # Output the float span set value read
        print(f"k: {k}, spanset: {spanset.as_text(3)}")

print(f"\n{num_records} records read.\n{num_nulls} incomplete records ignored.")

# Compute the final result of each group
for i in range(NUM_GROUPS):
    final = FloatSpanSet(_inner=spanset_union_finalfn(state[i]))
    print("----------")
    print(f"Group: {i + 1}")
    print("----------")
    print(f"spanset: {final.as_text(3)}")

print(f"The program took {time.process_time() - start:f} seconds to execute")

pymeos_finalize()
