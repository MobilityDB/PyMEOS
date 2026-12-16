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
