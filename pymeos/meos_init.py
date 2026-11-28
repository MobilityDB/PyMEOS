from typing import Any

from pymeos_cffi import (
    meos_finalize,
    meos_full_version,
    meos_initialize,
    meos_set_datestyle,
    meos_set_intervalstyle,
)
from pymeos_cffi.functions import _ffi


def pymeos_initialize(
    timezone: str | None = None,
    date_style: None | str | tuple[str, Any] = None,
    interval_style: None | str | tuple[str, int] = None,
) -> None:
    """
    Initializes the underlying MEOS platform.
    Must be called before any other PyMEOS function.

    Args:
        timezone: :class:`str` indicating the desired timezone to be used. Defaults to system timezone.
        date_style: :class:`str` indicating the desired date style to be used.
        interval_style: :class:`str` indicating the desired interval style to be used.

    MEOS Functions:
        meos_initialize, meos_set_datestyle, meos_set_intervalstyle
    """
    meos_initialize(timezone)

    if date_style is not None:
        if isinstance(date_style, str):
            meos_set_datestyle(date_style, _ffi.NULL)
        else:
            meos_set_datestyle(*date_style)

    if interval_style is not None:
        if isinstance(interval_style, str):
            meos_set_intervalstyle(interval_style, 0)
        else:
            meos_set_intervalstyle(*interval_style)


def pymeos_finalize() -> None:
    """
    Cleans up the underlying MEOS platform.
    Should be called at the end after PyMEOS is no longer used.

    MEOS Functions:
        meos_finalize
    """
    meos_finalize()


def pymeos_version() -> str:
    """
    Returns the version of PyMEOS, its name first, as #meos_version answers
    the version of MEOS.

    MEOS Functions:
        none
    """
    from . import __version__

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
