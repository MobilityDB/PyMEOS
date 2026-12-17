from .aggregator import BaseAggregator


class TemporalPointExtentAggregator(BaseAggregator):
    """Spatiotemporal extent of temporal points, an STBox: deprecated alias of their class's ``extent`` (#BaseAggregator)."""

    _successor = "TGeomPoint.extent"
    _member = "extent"
