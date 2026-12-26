# Copyright (c) 2015, Yahoo Inc.
# Copyrights licensed under the New BSD License
# See the accompanying LICENSE.txt file for terms.
"""
This module provides access to a Valkey server embedded in the module.  It
provides enhanced redis bindings that are able to configure, run, and cleanup
the server when they are accessed.

Attributes:
    __version__(str):
        The version of the redislite module.

    __redis_executable__(str):
        The full path to the embedded valkey-server executable.

    __redis_server_version__(str):
        The version of the embedded valkey-server built into the module.

    __git_source_url__(str):
        The github web url for the source code used to generate this module.
        This will be an empty string if the module was not built from a github
        repo.

    __git_version__(str):
        Version number derived from the number of git revisions.
        This will be an empty string if not built from a git repo.

    __git_origin__(str):
        The git origin of the source repository the module was built from.
        This will be an empty string if not built from a git repo.

    __git_branch__(str):
        The git branch the module was built from.  This will be an empty string
        if not built from a git repo.

    __git_hash__(str):
        The git hash value for the code used to build this module.

Example:
  To access redis using a newly installed and configured redis server, then
  set and retrieve some data:

      >>> import redislite
      >>> connection = redislite.Redis()
      >>> connection.set('key', 'value')
      True
      >>> connection.get('key')
      'value'
      >>>
"""
import json
import os
from importlib.metadata import PackageNotFoundError, version


__version__ = str('0.0.0')
__git_version__ = str("")
__git_origin__ = str("")
__git_branch__ = str("")
__git_hash__ = str("")
__source_url__ = str('')
__redis_server_info__ = {}
__redis_executable__ = str('')
__redis_server_version__ = str('')
__falkordb_module__ = str('')

try:
    __git_version__ = version("falkordblite")
    __version__ = __git_version__
except PackageNotFoundError:  # pragma: no cover
    pass
    

_metadata_file = os.path.join(
    os.path.dirname(__file__),
    'package_metadata.json'
)


if os.path.exists(_metadata_file):  # pragma: no cover
    with open(_metadata_file) as fh:
        _package_metadata = json.load(fh)
        __git_origin__ = str(_package_metadata['git_origin'])
        __git_branch__ = str(_package_metadata['git_branch'])
        __git_hash__ = str(_package_metadata['git_hash'])
        __git_base_url__ = 'https://github.com/yahoo/redislite'
        if __git_origin__.endswith('.git'):  # pragma: no cover
            __git_base_url__ = __git_origin__[:-4].strip('/')
        __source_url__ = __git_base_url__ + '/tree/' + __git_hash__
        # Don't use redis_bin from metadata as it's an absolute build-time path
        # __redis_executable__ = str(_package_metadata['redis_bin'])
        __redis_server_info__ = _package_metadata.get('redis_server', {})
        __redis_server_version__ = __redis_server_info__.get('v', str(''))

# Auto-copy binaries from build directory for editable installs
def _ensure_binaries():
    """Ensure Valkey binaries and falkordb.so are in redislite/bin/ for editable installs."""
    bin_dir = os.path.join(os.path.dirname(__file__), 'bin')
    
    def has(directory, *binaries):
        return all(os.path.exists(os.path.join(directory, b)) for b in binaries)

    # The server and the module must come from the same build.
    pair = ('valkey-server', 'falkordb.so')
    if has(bin_dir, *pair, 'valkey-cli'):
        return  # All good

    base_dir = os.path.dirname(os.path.dirname(__file__))
    python_version = __import__('sys').version_info
    build_dirs = [
        os.path.join(base_dir, 'build', f'scripts-{python_version.major}.{python_version.minor}'),
        os.path.join(base_dir, 'build', 'scripts'),
    ]

    # Replace the pair unless both are there; the CLI can come from any build.
    sources = {}
    pair_dir = None
    if not has(bin_dir, *pair):
        pair_dir = next((d for d in build_dirs if has(d, *pair)), None)
        if pair_dir is None:
            return
        sources.update((binary, pair_dir) for binary in pair)
    if pair_dir or not has(bin_dir, 'valkey-cli'):
        cli_dirs = [pair_dir, *build_dirs] if pair_dir else build_dirs
        cli_dir = next((d for d in cli_dirs if has(d, 'valkey-cli')), None)
        if cli_dir:
            sources['valkey-cli'] = cli_dir
    if not sources:
        return

    import shutil
    import tempfile
    os.makedirs(bin_dir, 0o755, exist_ok=True)
    # Copy everything before replacing anything, so a failed copy changes nothing.
    with tempfile.TemporaryDirectory(dir=bin_dir, prefix='.install-') as staging:
        for binary, build_dir in sources.items():
            shutil.copy2(os.path.join(build_dir, binary), os.path.join(staging, binary))
        for binary in sources:
            os.replace(os.path.join(staging, binary), os.path.join(bin_dir, binary))

try:
    _ensure_binaries()
except Exception:  # pragma: no cover
    pass  # Don't fail import if binary copy fails

if os.path.exists(os.path.join(os.path.dirname(__file__), "bin/valkey-server")):
    __redis_executable__ = os.path.join(
        os.path.dirname(__file__),
        'bin/valkey-server'
    )  # pragma: no cover

# Check for FalkorDB module in multiple locations
_falkordb_locations = [
    os.path.join(os.path.dirname(__file__), "bin/falkordb.so"),  # Installed location
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "falkordb.so"),  # Source/build location
]
for _location in _falkordb_locations:
    if os.path.exists(_location):
        __falkordb_module__ = _location
        break  # pragma: no cover

__all__ = [
    'client', 'configuration', 'debug', 'patch', 'falkordb_client',
    'async_client', 'async_falkordb_client'
]

from .client import Redis, StrictRedis  # NOQA
from .falkordb_client import FalkorDB, Graph  # NOQA
from .async_client import AsyncRedis, AsyncStrictRedis  # NOQA
from .async_falkordb_client import AsyncFalkorDB, AsyncGraph, AsyncQueryResult  # NOQA
