from ..temporal import TPoint, TSequenceSet
from .point_sequence_plotter import TemporalPointSequencePlotter


class TemporalPointSequenceSetPlotter:
    """
    Plotter for temporal point sequence set and lists of temporal point sequence.
    """

    @staticmethod
    def plot_xy(sequence_set: TPoint | list[TPoint], *args, **kwargs):
        """
        Plot a temporal point sequence set or a list of temporal point sequences on the given axes. Every sequence in the set will be plotted with the
        same color.

        Params:
            sequence_set: The temporal point sequence set or list of temporal point sequence to plot.
            *args: Additional arguments to pass to the plot function.
            **kwargs: Additional keyword arguments to pass to the plot function.

        Returns:
            List of lists with the plotted elements of each sequence.

        See Also:
            :func:`~pymeos.plotters.point_sequence_plotter.TemporalPointSequencePlotter.plot_xy`,
            :func:`~pymeos.plotters.point_sequence_plotter.TemporalPointSequencePlotter.plot_sequences_xy`
        """
        seqs = sequence_set.sequences() if isinstance(sequence_set, TSequenceSet) else sequence_set
        plots = [TemporalPointSequencePlotter.plot_xy(seqs[0], *args, **kwargs)]
        if "color" not in kwargs:
            kwargs["color"] = plots[0][0][0].get_color()
        kwargs.pop("label", None)
        for seq in seqs[1:]:
            plots.append(TemporalPointSequencePlotter.plot_xy(seq, *args, **kwargs))
        return plots
