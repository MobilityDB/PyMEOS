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

"""The elements of a list handed to MEOS as an array, and of an array MEOS answers."""

from __future__ import annotations

import weakref
from collections.abc import Sequence
from typing import TypeVar

from pymeos_cffi.functions import _ffi

T = TypeVar("T")


def elements(values: Sequence[T] | None) -> Sequence[T] | None:
    """The values of a list MEOS reads as an array, a None one refused with the error
    MobilityDB raises for a NULL element of an array, as #RefuseNull of MEOS.NET's
    MEOSConvert refuses it. A list MEOS accepts as NULL may be None itself."""
    if values is not None and any(value is None for value in values):
        raise TypeError("null array element not allowed in this context")
    return values


def element_at(block: _ffi.CData, i: int) -> _ffi.CData:
    """The element ``i`` of an array of structs MEOS answers, an address inside the array:
    it holds the array, which is released once no element holds it any more, as the
    elements MEOSFactory of MEOS.NET wraps with #WrapSpanBlock share theirs."""
    element = block + i
    weakref.finalize(element, _release_block, block).atexit = False
    return element


def _release_block(block: _ffi.CData) -> None:
    """Drops the array an element held (#element_at) once the element is collected"""
