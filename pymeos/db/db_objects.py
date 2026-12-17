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

import pymeos


def _named_classes() -> list[type]:
    """The classes of pymeos that name the SQL type their values cross as and read a value
    from its text, each once: those whose own _mobilitydb_name classgen.py writes from the
    catalog, and whose read_from_cursor it writes from the text reader the object model gives
    the class, as #register of a driver registers them."""
    named: dict[str, type] = {}
    for name in pymeos.__all__:
        cls = getattr(pymeos, name, None)
        if isinstance(cls, type) and "_mobilitydb_name" in vars(cls) and hasattr(cls, "read_from_cursor"):
            named.setdefault(cls._mobilitydb_name, cls)
    return list(named.values())


# The classes a driver registers, by the SQL type each names
db_objects = _named_classes()
db_classes = {cls._mobilitydb_name: cls for cls in db_objects}


def mobilitydb_types_query(parameter: str) -> str:
    """The query of the types among the names of ``parameter``, a text array, that an extension
    of MobilityDB created in the database (mobilitydb, mobilitydb_datagen, mobilitydb_mest,
    mobilitydb_pcl), with the oid and the schema of each: a driver registers those classes of
    #db_classes, and leaves the types of PostgreSQL (jsonb) and of other extensions (h3index,
    pcpatch) to the decoding the connection already has."""
    return (
        "SELECT t.typname, t.oid, n.nspname FROM pg_type t "
        "JOIN pg_namespace n ON n.oid = t.typnamespace "
        "JOIN pg_depend d ON d.classid = 'pg_type'::regclass AND d.objid = t.oid AND d.deptype = 'e' "
        "JOIN pg_extension e ON e.oid = d.refobjid "
        f"WHERE starts_with(e.extname, 'mobilitydb') AND t.typname = ANY({parameter})"
    )
