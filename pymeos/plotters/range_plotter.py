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

from matplotlib import pyplot as plt

from pymeos import FloatSpan, IntSpan


class SpanPlotter:
    """
    Plotter for :class:`FloatSpan` and :class:`IntSpan` objects.
    """

    @staticmethod
    def plot_span(span: IntSpan | FloatSpan, *args, axes=None, **kwargs):
        """
        Plot a :class:`FloatSpan` or :class:`IntSpan` on the given axes.

        Params:
            span: The :class:`FloatSpan` or :class:`IntSpan` to plot.
            axes: The axes to plot on. If None, the current axes are used.
            *args: Additional arguments to pass to the plot function.
            **kwargs: Additional keyword arguments to pass to the plot function.

        Returns:
            List with the plotted elements.
        """
        base = axes or plt.gca()
        ll = base.axhline(span.lower(), *args, linestyle="-" if span.lower_inc() else "--", **kwargs)
        kwargs.pop("label", None)
        ul = base.axhline(span.upper(), *args, linestyle="-" if span.upper_inc() else "--", **kwargs)
        s = base.axhspan(span.lower(), span.upper(), *args, alpha=0.3, **kwargs)
        return [ll, ul, s]
