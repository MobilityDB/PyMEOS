import warnings


def warn_deprecated(old: str, new: str, stacklevel: int = 3) -> None:
    """Warn that ``old`` is deprecated, naming ``new``, as #deprecated_alias and a
    constructor's former keyword both warn."""
    warnings.warn(
        f"{old} is deprecated, use {new}, the name every MEOS binding gives it",
        DeprecationWarning,
        stacklevel=stacklevel,
    )


class deprecated_alias:
    """
    The former name of a method, kept so code written against it goes on working.

    Placed in a class body as ``as_wkb = deprecated_alias("as_binary")``, it answers the
    method named ``new`` of the instance or of the class it is reached through, so it
    serves instance methods and static readers alike and follows a subclass that
    overrides ``new``, and it warns with a :class:`DeprecationWarning` naming that method.

    A former keyword of a constructor warns through #warn_deprecated; this one is a class-body helper as
    the mixins of :mod:`pymeos.mixins` are (#TComparable).
    """

    def __init__(self, new: str):
        self.new = new
        self.old = new

    def __set_name__(self, owner, name: str) -> None:
        self.old = name

    def __get__(self, obj, objtype=None):
        warn_deprecated(self.old, self.new)
        return getattr(obj if obj is not None else objtype, self.new)
