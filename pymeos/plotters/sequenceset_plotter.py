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

from .. import TSequence
from ..temporal import TSequenceSet
from .sequence_plotter import TemporalSequencePlotter


class TemporalSequenceSetPlotter:
    """
    Plotter for :class:`TSequenceSet` and lists of :class:`TSequence`.
    """

    @staticmethod
    def plot(sequence_set: TSequenceSet | list[TSequence], *args, **kwargs):
        """
        Plot a :class:`TSequenceSet` or a list of :class:`TSequence` on the given axes. Every sequence in the set will be
        plotted with the same color.

        Params:
            sequence_set: The :class:`TSequenceSet` or list of :class:`TSequence` to plot.
            *args: Additional arguments to pass to the plot function.
            **kwargs: Additional keyword arguments to pass to the plot function.

        Returns:
            List with the plotted elements.

        See Also:
            :func:`~pymeos.plotters.sequence_plotter.TemporalSequencePlotter.plot`

        """
        seqs = sequence_set.sequences() if isinstance(sequence_set, TSequenceSet) else sequence_set
        plots = [TemporalSequencePlotter.plot(seqs[0], *args, **kwargs)]
        if "color" not in kwargs:
            pl = plots[0]
            while isinstance(pl, list):
                pl = pl[0]
            kwargs["color"] = pl.get_color()
        kwargs.pop("label", None)
        for seq in seqs[1:]:
            plots.append(TemporalSequencePlotter.plot(seq, *args, **kwargs))
        return plots
