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

from datetime import date, datetime

from ...collection.collection import DateSet, DateSpan, DateSpanSet, TsTzSet, TsTzSpan, TsTzSpanSet

Time = datetime | TsTzSet | TsTzSpan | TsTzSpanSet
"""
Union type that includes all Time types related to timestamps in PyMEOS:

- :class:`~datetime.datetime` for timestamps
- :class:`~pymeos.time.tstzset.TsTzSet` for sets of timestamps
- :class:`~pymeos.time.tstzspan.TsTzSpan` for spans of time
- :class:`~pymeos.time.tstzspanset.TsTzSpanSet` for sets of spans of time
"""

TimeDate = date | DateSet | DateSpan | DateSpanSet

"""
Union type that includes all Time types related to dates in PyMEOS:

- :class:`~datetime.date` for dates
- :class:`~pymeos.time.dateset.DateSet` for sets of dates
- :class:`~pymeos.time.datespan.DateSpan` for spans of dates
- :class:`~pymeos.time.datespanset.DateSpanSet` for sets of spans of dates
"""
