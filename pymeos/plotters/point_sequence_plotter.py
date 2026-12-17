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

import matplotlib.pyplot as plt

from ..temporal import TPoint, TSequence


class TemporalPointSequencePlotter:
    """
    Plotter for temporal point sequence and lists of temporal point instant.
    """

    @staticmethod
    def plot_xy(
        sequence: TPoint | list[TPoint],
        *args,
        axes=None,
        show_markers=True,
        show_grid=True,
        **kwargs,
    ):
        """
        Plot a temporal point sequence or a list of temporal point instants on the given axes. The actual plot function is chosen
        based on the interpolation of the sequence.

        Params:
            sequence: The temporal point sequence or list of temporal point instant to plot.
            axes: The axes to plot on. If None, the current axes are used.
            show_markers: Whether to show markers at the start and end of the sequence. The marker will be filled if the
            sequence is inclusive at that end, and empty otherwise.
            show_grid: Whether to show a grid.
            *args: Additional arguments to pass to the plot function.
            **kwargs: Additional keyword arguments to pass to the plot function.

        Returns:
            List with the plotted elements.
        """
        base = axes or plt.gca()
        linear = False
        if isinstance(sequence, list):
            plot_func = base.scatter
        elif sequence.interp() == "Linear":
            plot_func = base.plot
            linear = True
        else:
            plot_func = base.scatter

        ins: list[TPoint] = sequence.instants() if isinstance(sequence, TSequence) else sequence
        x = [i.get_x().value() for i in ins]
        y = [i.get_y().value() for i in ins]

        base.set_axisbelow(True)

        if show_grid:
            base.grid(zorder=0.5)
        plots = [plot_func(x, y, *args, **kwargs)]

        if linear and show_markers:
            color = plots[0][0].get_color()
            plots.append(
                base.scatter(
                    x[0],
                    y[0],
                    s=80,
                    marker="o",
                    facecolors=color if sequence.lower_inc() else "none",
                    edgecolors=color,
                    zorder=2 if sequence.lower_inc() else 3,
                )
            )
            plots.append(
                base.scatter(
                    x[-1],
                    y[-1],
                    s=80,
                    marker="o",
                    facecolors=color if sequence.upper_inc() else "none",
                    edgecolors=color,
                    zorder=2 if sequence.upper_inc() else 3,
                )
            )

        base.tick_params(axis="x", rotation=45)

        return plots

    @staticmethod
    def plot_sequences_xy(sequences: list[TPoint], *args, **kwargs):
        """
        Plot a list of temporal point sequences on the given axes. Every sequence will be plotted in a different color.

        Params:
            sequences: The list of temporal point sequence to plot.
            *args: Additional arguments to pass to the plot function.
            **kwargs: Additional keyword arguments to pass to the plot function.

        Returns:
            List of lists with the plotted elements of each sequence.

        See Also:
            :func:`~pymeos.plotters.point_sequence_plotter.TemporalPointSequencePlotter.plot_xy`,
            :meth:`~pymeos.plotters.point_sequenceset_plotter.TemporalPointSequenceSetPlotter.plot_xy`
        """
        plots = []
        for seq in sequences:
            plots.append(TemporalPointSequencePlotter.plot_xy(seq, *args, **kwargs))
        return plots
