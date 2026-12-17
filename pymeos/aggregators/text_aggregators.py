from .aggregator import BaseAggregator


class TemporalTextMaxAggregator(BaseAggregator):
    """Temporal maximum of temporal texts: deprecated alias of ``TText.t_max_agg`` (#BaseAggregator)."""

    _successor = "TText.t_max_agg"
    _member = "t_max_agg"


class TemporalTextMinAggregator(BaseAggregator):
    """Temporal minimum of temporal texts: deprecated alias of ``TText.t_min_agg`` (#BaseAggregator)."""

    _successor = "TText.t_min_agg"
    _member = "t_min_agg"
