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

import asyncpg

from .db_objects import db_classes, mobilitydb_types_query


class MobilityDB:
    """
    Helper class to register MobilityDB classes to an asyncpg connection and their automatic conversion to
    PyMEOS classes.
    """

    @classmethod
    async def connect(cls, *args, **kwargs) -> asyncpg.connection.Connection:
        """
        A coroutine to establish a connection to a MobilityDB server.

        Refer to :func:`asyncpg.connection.connect` for the list of valid arguments.

        If the connection already exists, see the :func:`~pymeos.db.asyncpg.MobilityDB.register` in this class.

        Args:
            *args: positional arguments that will be passed to :func:`asyncpg.connection.connect`
            **kwargs: keyword arguments that will be passed to :func:`asyncpg.connection.connect`

        Returns:
            A new :class:`asyncpg.connection.Connection` object with the MobilityDB classes registered.

        """
        conn = await asyncpg.connect(*args, **kwargs)
        await cls.register(conn)
        return conn

    @classmethod
    async def register(cls, connection: asyncpg.connection.Connection) -> None:
        """
        Registers to the passed connection the classes of PyMEOS that read a value of a type
        an extension of MobilityDB created in its database (``db_objects``), each under the
        type it names; the types of PostgreSQL and of other extensions keep their decoding.

        Args:
            connection: An :class:`asyncpg.connection.Connection` to register the classes to.
        """
        for name, _, schema in await connection.fetch(mobilitydb_types_query("$1"), list(db_classes)):
            await connection.set_type_codec(name, schema=schema, encoder=str, decoder=db_classes[name].read_from_cursor)
