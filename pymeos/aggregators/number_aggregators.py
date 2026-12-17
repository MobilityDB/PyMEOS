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

from .aggregator import BaseAggregator


class TemporalAverageAggregator(BaseAggregator):
    """Temporal average of temporal numbers: deprecated alias of their class's ``t_avg`` (#BaseAggregator)."""

    _successor = "TFloat.t_avg"
    _member = "t_avg"


class TemporalNumberExtentAggregator(BaseAggregator):
    """Value and time extent of temporal numbers, a TBox: deprecated alias of their class's ``extent`` (#BaseAggregator)."""

    _successor = "TFloat.extent"
    _member = "extent"


class TemporalIntMaxAggregator(BaseAggregator):
    """Temporal maximum of temporal integers: deprecated alias of ``TInt.t_max_agg`` (#BaseAggregator)."""

    _successor = "TInt.t_max_agg"
    _member = "t_max_agg"


class TemporalIntMinAggregator(BaseAggregator):
    """Temporal minimum of temporal integers: deprecated alias of ``TInt.t_min_agg`` (#BaseAggregator)."""

    _successor = "TInt.t_min_agg"
    _member = "t_min_agg"


class TemporalIntSumAggregator(BaseAggregator):
    """Temporal sum of temporal integers: deprecated alias of ``TInt.t_sum`` (#BaseAggregator)."""

    _successor = "TInt.t_sum"
    _member = "t_sum"


class TemporalFloatMaxAggregator(BaseAggregator):
    """Temporal maximum of temporal floats: deprecated alias of ``TFloat.t_max_agg`` (#BaseAggregator)."""

    _successor = "TFloat.t_max_agg"
    _member = "t_max_agg"


class TemporalFloatMinAggregator(BaseAggregator):
    """Temporal minimum of temporal floats: deprecated alias of ``TFloat.t_min_agg`` (#BaseAggregator)."""

    _successor = "TFloat.t_min_agg"
    _member = "t_min_agg"


class TemporalFloatSumAggregator(BaseAggregator):
    """Temporal sum of temporal floats: deprecated alias of ``TFloat.t_sum`` (#BaseAggregator)."""

    _successor = "TFloat.t_sum"
    _member = "t_sum"
