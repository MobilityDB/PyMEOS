Temporal
=======================

Temporal
-------------------------------

.. automodule:: pymeos.temporal.temporal
   :members:
   :undoc-members:
   :show-inheritance:

TInstant
-------------------------------

.. automodule:: pymeos.temporal.tinstant
   :members:
   :undoc-members:
   :show-inheritance:

TSequence
--------------------------------

.. automodule:: pymeos.temporal.tsequence
   :members:
   :undoc-members:
   :show-inheritance:

TSequenceSet
-----------------------------------

.. automodule:: pymeos.temporal.tsequenceset
   :members:
   :undoc-members:
   :show-inheritance:

Interpolation
------------------------------------

An interpolation is the text MEOS writes for it, ``'None'``, ``'Discrete'``,
``'Step'`` or ``'Linear'``, as in the SQL functions and in every binding: a
method takes the text, read without regard to case, and
:meth:`~pymeos.temporal.temporal.Temporal.interpolation` answers it.

