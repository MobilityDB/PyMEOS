from .aggregator import BaseAggregator


class TemporalAndAggregator(BaseAggregator):
    """Temporal "and" of temporal booleans: deprecated alias of ``TBool.t_and_agg`` (#BaseAggregator)."""

    _successor = "TBool.t_and_agg"
    _member = "t_and_agg"


class TemporalOrAggregator(BaseAggregator):
    """Temporal "or" of temporal booleans: deprecated alias of ``TBool.t_or_agg`` (#BaseAggregator)."""

    _successor = "TBool.t_or_agg"
    _member = "t_or_agg"
