Using the Valkey server directly
================================

FalkorDBLite installs ``valkey-server`` and ``valkey-cli`` in the Python
environment's scripts directory. You can run them independently of
:mod:`redislite` or use ``valkey-cli -s /path/to/redis.socket`` to connect to
an embedded instance.

See the `Valkey documentation <https://valkey.io/topics/>`_ for server
configuration. The unpatched :mod:`redis` Python client still works with
Valkey.