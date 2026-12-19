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

"""The version of PyMEOS, under its own name, beside the version of the MEOS
library it links under MEOS's name: meos_version and meos_full_version of pymeos_cffi."""

from pymeos_cffi import meos_full_version

from .meos_init import __version__


def pymeos_version() -> str:
    """
    Returns the version of PyMEOS, its name first, as #meos_version answers
    the version of MEOS.

    MEOS Functions:
        none
    """
    return f"PyMEOS {__version__}"


def pymeos_full_version() -> str:
    """
    Returns the version of PyMEOS followed by the versions of the MEOS library
    it links and of MEOS's dependencies, as #pymeos_initialize sits beside
    #meos_initialize.

    MEOS Functions:
        meos_full_version
    """
    return f"{pymeos_version()}, {meos_full_version()}"
