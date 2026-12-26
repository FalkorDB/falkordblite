Using the Valkey Server directly
================================
The `valkey-server` and `valkey-cli` applications that are built by :mod:`redislite` during its installation are
installed into the scripts directory during the installation.  The server is a complete Valkey server and can be used
independent of the :mod:`redislite` module.

Since redislite installs an actual valkey-server it is possible to use the :mod:`redislite` `valkey-server` binary
directly and use more complex configurations than those created automatically by the :class:`redislite.Redis()` and
:class:`redislite.StrictRedis()` classes.

It is also possible to start the `valkey-server` process with no arguments and use it with the unpatched :mod:`redis`
module.

To open a database saved by a Redis-based FalkorDBLite release (0.12.0 through 0.14.0) this way, pass
`--rdb-version-check relaxed` and load the bundled FalkorDB module with `--loadmodule /path/to/redislite/bin/falkordb.so`.
The :mod:`redislite` classes do both for you.  Without them the server refuses the file.  Back up the file first: once
the server saves it, the Redis-based releases can no longer open it.

See the `Valkey documentation <https://valkey.io/docs/>`_ for details about how to configure and run the
`valkey-server` directly.
