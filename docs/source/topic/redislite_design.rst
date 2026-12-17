How redislite works
===================

:mod:`redislite` provides enhanced versions of the :class:`redis.Redis()` and
:class:`redis.StrictRedis()` classes.

These enhanced classes accept the same arguments as the corresponding redis
classes.

Both enhanced classes accept one additional optional argument, which is the
filename to use for the server's RDB file.

These enhanced classes provide the following additional functionality:

* They configure and start an embedded Valkey server that communicates over a
  Unix domain socket in the redislite temporary directory.
* TCP communication is disabled by default, unless server settings are passed
  to enable it.
* The classes have two additional attributes:
    * db - The path to the backing file for the instance.
    * pid - The process ID of the embedded Valkey server.
* If the db argument is passed and there is another redislite object using
  that db, it will create a new connection to that redislite instance.
* The server for a redislite object is shut down and its configuration
  is deleted when the last redislite connection to the server is terminated.
* If an RDB filename is specified, the cleanup will not delete the RDB
  file so it can be used again.
