# FalkorDBLite

[![CI](https://github.com/FalkorDB/falkordblite/actions/workflows/ci.yml/badge.svg)](https://github.com/FalkorDB/falkordblite/actions/workflows/ci.yml)
[![Publish to PyPI](https://github.com/FalkorDB/falkordblite/actions/workflows/publish.yml/badge.svg)](https://github.com/FalkorDB/falkordblite/actions/workflows/publish.yml)
[![Coverage](https://codecov.io/gh/FalkorDB/falkordblite/branch/master/graph/badge.svg)](https://codecov.io/gh/FalkorDB/falkordblite)
[![License](https://img.shields.io/pypi/l/falkordblite.svg)](https://pypi.python.org/pypi/falkordblite/)
[![Python](https://img.shields.io/pypi/pyversions/falkordblite.svg)](https://pypi.python.org/pypi/falkordblite/)

## Description

FalkorDBLite is a self-contained Python interface to the FalkorDB graph database.

It provides enhanced versions of the Redis-Py Python bindings with FalkorDB graph database functionality.  Key features include:

* **Easy to use** - It provides a built-in [Valkey](https://valkey.io/) server with FalkorDB module that is automatically installed, configured and managed when the bindings are used.
* **Graph Database** - Full support for FalkorDB graph operations using Cypher queries through a simple Python API.
* **Flexible** - Create a single server shared by multiple programs or multiple independent servers with graph capabilities.
* **Compatible** - Provides both Redis key-value operations and FalkorDB graph operations in a unified interface.
* **Secure** - Uses a secure default server configuration that is only accessible by the creating user on the computer system it is run on.

## Installation

To install falkordblite, simply:

```console
$ pip install falkordblite
```

### Verifying Installation

After installation, you can verify that everything is working correctly:

```console
$ python verify_install.py
```

This will test:
- Package imports
- FalkorDB instance creation
- Basic graph operations

## Quick Start

> **Note:** The package installs as `falkordblite` but the import path uses the `redislite` module name:

```python
from redislite.falkordb_client import FalkorDB

db = FalkorDB('/tmp/my.db')
g = db.select_graph('mygraph')
g.query('CREATE (n:Person {name: "Alice"}) RETURN n')
result = g.query('MATCH (n:Person) RETURN n.name')
print(result.result_set)  # [['Alice']]
```

## Requirements

The falkordblite module requires **Python 3.12 or higher**. Python 3.12 through
3.15 are tested.

Wheels are provided for Linux x86_64 and ARM64 with glibc 2.34 or later
(Ubuntu 22.04, Debian 12, RHEL 9, Amazon Linux 2023 and newer), and macOS 12 or later
on Apple Silicon with a native ARM64 Python. Windows and Intel macOS are not
supported. Building from source requires a C compiler and `make`, and downloads
the platform-specific FalkorDB module from GitHub.

### Runtime Requirements

The package requires the following Python packages (automatically installed with pip):
- `redis>=4.5` - Redis Python client
- `psutil` - Process and system utilities
- `setuptools>38.0` - Build system

### macOS Runtime Requirements

**Important:** The FalkorDB module requires the OpenMP runtime library (`libomp`). 
If you encounter an error like `Library not loaded: /opt/homebrew/opt/libomp/lib/libomp.dylib`, 
install it using Homebrew:

```bash
brew install libomp
```


## Getting Started

FalkorDBLite provides multiple interfaces:

1. **FalkorDB Graph API** - A graph database interface using Cypher queries
2. **Redis API** - Traditional Redis key-value operations (via redislite compatibility)
3. **Async API** - Asynchronous versions of both FalkorDB and Redis interfaces for async/await usage

The package includes both the Valkey server and the FalkorDB module, automatically configured and managed.
    
## Examples

Here are some examples of using the falkordblite module.

For a complete runnable workflow (create DB → create graph → add nodes/edges → parameterized queries → persistence verification → multi-graph isolation → cleanup), see [`examples/complete_workflow.py`](examples/complete_workflow.py).

### Using FalkorDB Graph Database

Here we create a graph database, add some nodes and relationships, and query them using Cypher:

```python
from redislite.falkordb_client import FalkorDB

# Create a FalkorDB instance with embedded Valkey + FalkorDB
db = FalkorDB('/tmp/falkordb.db')

# Select a graph
g = db.select_graph('social')

# Create nodes with Cypher
result = g.query('CREATE (p:Person {name: "Alice", age: 30}) RETURN p')
result = g.query('CREATE (p:Person {name: "Bob", age: 25}) RETURN p')

# Create a relationship
result = g.query('''
    MATCH (a:Person {name: "Alice"}), (b:Person {name: "Bob"})
    CREATE (a)-[r:KNOWS]->(b)
    RETURN r
''')

# Query the graph
result = g.query('MATCH (p:Person) RETURN p.name, p.age')
for row in result.result_set:
    print(row)

# Read-only query
result = g.ro_query('MATCH (p:Person)-[r:KNOWS]->(f) RETURN p.name, f.name')

# Delete the graph when done
g.delete()
```

### Using Redis Key-Value Operations

You can still use traditional Redis operations alongside graph operations:

```python
from redislite import Redis

redis_connection = Redis('/tmp/redis.db')
redis_connection.keys()
# []
redis_connection.set('key', 'value')
# True
redis_connection.get('key')
# b'value'
```

### Persistence

FalkorDB data persists between sessions. Open the same database file to access previously stored graphs:

```python
from redislite.falkordb_client import FalkorDB

# Open the same database
db = FalkorDB('/tmp/falkordb.db')
g = db.select_graph('social')

# Data from previous session is still there
result = g.query('MATCH (p:Person) RETURN p.name')
for row in result.result_set:
    print(row)
```

### Upgrading a database from FalkorDBLite 0.14.0 and earlier

Releases from 1.0.0 on bundle Valkey; earlier releases bundled Redis. A
database saved by **0.12.0 through 0.14.0** opens directly in the new release,
unless it holds [Redis data Valkey does not
support](#redis-data-and-commands-valkey-does-not-support);
it is converted to Valkey's format on the next save, after which those older
releases can no longer open it. Back up the database before opening it; restore
that backup if you need to return to an older release.

A database saved by **0.1.0 through 0.11.0** does not open directly. Releases
0.1.0 to 0.9.0 wrote graphs in an encoding the current FalkorDB module no longer
reads, and 0.10.0 and 0.11.0 also saved FalkorDB's internal telemetry streams in
a Redis format Valkey cannot read. Open and save the file once with 0.11.0 and
then once with 0.14.0, each in a temporary virtual environment, before opening
it with the new release. With the database closed, and a Python 3.12 to 3.14
interpreter:

```bash
(
set -e
DB=/path/to/your.db
if [ -e "$DB.bak" ]; then
    echo "$DB.bak already exists; move it away first" >&2
    exit 1
fi
work=$(mktemp -d)
cp "$DB" "$work/upgrade.db"  # convert a copy; $DB stays untouched until the end
for v in 0.11.0 0.14.0; do
    python3 -m venv "$work/venv-$v"
    "$work/venv-$v/bin/pip" install --quiet "falkordblite==$v"
    "$work/venv-$v/bin/python" -c '
import sys
from redislite.falkordb_client import FalkorDB
db = FalkorDB(sys.argv[1])
db.client.save()
db.close()
' "$work/upgrade.db"
done
cp "$DB" "$DB.bak"  # keep a backup
cp "$work/upgrade.db" "$DB"
rm -rf "$work"
)
```

If the conversion fails, your database is unchanged and you can run the block
again.

This carries over graph data: nodes, relationships, their properties, indexes
and constraints. Other Redis data in the file is not covered.

#### Redis data and commands Valkey does not support

The server stops with a `RedisLiteServerStartError` if a database saved by an
earlier release holds any of these. Export or delete those keys with the earlier
release before upgrading:

- streams (`XADD`)
- hashes with per-field expiration (`HEXPIRE`)
- vector sets (`VADD`)
- arrays (`ARSET`)

Streams and per-field hash expiration work in new databases. These commands from
the Redis 8.10.2 server in 0.14.0 are no longer available:

- all vector set commands (`VADD`, `VSIM`, `VREM` and the other `V*` commands)
- all array commands (`ARSET`, `ARGET` and the other `AR*` commands)
- `LMOVEM`, `BLMOVEM`, `SDIFFCARD`, `SUNIONCARD`, `DIGEST`, `HIMPORT`
- `XCFGSET`, `XIDMPRECORD`, `XNACK`
- `BACKUP`, `HOTKEYS START`, `HOTKEYS STOP`, `TRIMSLOTS`, `CLUSTER MIGRATION`

## Compatibility

It's possible to MonkeyPatch the normal Redis classes to allow modules 
that use Redis to use the redislite classes.  Here we patch Redis and use the 
redis_collections module.

```python
import redislite.patch
redislite.patch.patch_redis()
import redis_collections

td = redis_collections.Dict()
td['foo'] = 'bar'
td.keys()
# ['foo']
```

## Running and using Multiple servers

Redislite will start a new server if the redis rdb filename isn't specified or is new.  In this example we start 10 separate redis servers and set the value of the key 'servernumber' to a different value in each server.  

Then we access the value of 'servernumber' and print it.

```python
import redislite

servers = {}
for redis_server_number in range(10):
    servers[redis_server_number] = redislite.Redis()
    servers[redis_server_number].set('servernumber', redis_server_number)

for redis_server in servers.values():
    print(redis_server.get('servernumber'))
# b'0'
# b'1'
# b'2'
# b'3'
# b'4'
# b'5'
# b'6'
# b'7'
# b'8'
# b'9'
```

## Multiple Servers with different configurations in the same script

It's possible to spin up multiple instances with different
configuration settings for the Valkey server.  Here is an example that sets up 2
redis server instances.  One instance is configured to listen on port 8002, the
second instance is a read-only slave of the first instance.


```python
import redislite

master = redislite.Redis(serverconfig={'port': '8002'})
slave = redislite.Redis(serverconfig={'slaveof': "127.0.0.1 8002"})
slave.keys()
# []
master.set('key', 'value')
# True
master.keys()
# ['key']
slave.keys()
# ['key']
```

## FalkorDB-Specific Features

### Graph Database with Cypher Queries

FalkorDBLite provides full support for graph database operations using Cypher queries:

```python
from redislite.falkordb_client import FalkorDB

db = FalkorDB('/tmp/graphs.db')
g = db.select_graph('social')

# Create a graph with nodes and relationships
g.query('''
    CREATE (alice:Person {name: "Alice", age: 30}),
           (bob:Person {name: "Bob", age: 25}),
           (carol:Person {name: "Carol", age: 28}),
           (alice)-[:KNOWS]->(bob),
           (bob)-[:KNOWS]->(carol),
           (alice)-[:KNOWS]->(carol)
''')

# Find all friends of Alice
result = g.query('''
    MATCH (p:Person {name: "Alice"})-[:KNOWS]->(friend)
    RETURN friend.name, friend.age
''')
for row in result.result_set:
    print(f"Friend: {row[0]}, Age: {row[1]}")
```

### Multiple Graphs

Work with multiple independent graphs in the same database:

```python
from redislite.falkordb_client import FalkorDB

db = FalkorDB('/tmp/multi.db')

# Create different graphs for different domains
users = db.select_graph('users')
products = db.select_graph('products')
transactions = db.select_graph('transactions')

# Each graph is independent
users.query('CREATE (u:User {name: "Alice"})')
products.query('CREATE (p:Product {name: "Laptop"})')

# List all graphs
all_graphs = db.list_graphs()
print(all_graphs)
```

## Async API

FalkorDBLite provides async/await support for non-blocking operations. This is particularly useful for web applications, concurrent workloads, and high-performance scenarios.

### Async FalkorDB Graph Operations

Use `AsyncFalkorDB` and `AsyncGraph` for asynchronous graph database operations:

```python
import asyncio
from redislite.async_falkordb_client import AsyncFalkorDB

async def main():
    # Create an async FalkorDB instance
    db = AsyncFalkorDB('/tmp/falkordb_async.db')
    
    # Select a graph
    g = db.select_graph('social')
    
    # Create nodes asynchronously using parameterized queries
    await g.query(
        'CREATE (p:Person {name: $name, age: $age}) RETURN p',
        params={'name': 'Alice', 'age': 30}
    )
    await g.query(
        'CREATE (p:Person {name: $name, age: $age}) RETURN p',
        params={'name': 'Bob', 'age': 25}
    )
    
    # Create a relationship using parameterized queries
    await g.query(
        '''
        MATCH (a:Person {name: $name_a}), (b:Person {name: $name_b})
        CREATE (a)-[r:KNOWS]->(b)
        RETURN r
        ''',
        params={'name_a': 'Alice', 'name_b': 'Bob'}
    )
    
    # Query the graph asynchronously
    result = await g.query('MATCH (p:Person) RETURN p.name, p.age')
    for row in result.result_set:
        print(row)
    
    # Read-only query
    result = await g.ro_query('MATCH (p:Person)-[r:KNOWS]->(f) RETURN p.name, f.name')
    
    # Clean up
    await g.delete()
    await db.close()

# Run the async function
asyncio.run(main())
```

### Async Redis Operations

Use `AsyncRedis` for asynchronous Redis key-value operations:

```python
import asyncio
from redislite.async_client import AsyncRedis

async def main():
    # Create an async Redis connection
    redis_conn = AsyncRedis('/tmp/redis_async.db')
    
    # Async set and get
    await redis_conn.set('key', 'value')
    value = await redis_conn.get('key')
    print(value)  # b'value'
    
    # Multiple operations concurrently
    await asyncio.gather(
        redis_conn.set('key1', 'value1'),
        redis_conn.set('key2', 'value2'),
        redis_conn.set('key3', 'value3'),
    )
    
    # Get all keys
    keys = await redis_conn.keys()
    print(keys)
    
    await redis_conn.close()

asyncio.run(main())
```

### Async Context Manager

Both `AsyncFalkorDB` and `AsyncRedis` support async context managers for automatic cleanup:

```python
import asyncio
from redislite.async_falkordb_client import AsyncFalkorDB

async def main():
    async with AsyncFalkorDB('/tmp/falkordb.db') as db:
        g = db.select_graph('social')
        result = await g.query(
            'CREATE (n:Person {name: $name}) RETURN n',
            params={'name': 'Alice'}
        )
        print(result.result_set)
    # Connection is automatically closed

asyncio.run(main())
```

### Concurrent Graph Operations

The async API enables efficient concurrent operations:

```python
import asyncio
from redislite.async_falkordb_client import AsyncFalkorDB

async def create_person(graph, name, age):
    """Create a person node asynchronously"""
    query = 'CREATE (p:Person {name: $name, age: $age}) RETURN p'
    return await graph.query(query, params={'name': name, 'age': age})

async def main():
    db = AsyncFalkorDB('/tmp/social.db')
    g = db.select_graph('social')
    
    # Create multiple nodes concurrently
    people = [
        ('Alice', 30),
        ('Bob', 25),
        ('Carol', 28),
        ('Dave', 35),
    ]
    
    # Execute all creates concurrently
    await asyncio.gather(
        *[create_person(g, name, age) for name, age in people]
    )
    
    # Query all people
    result = await g.query('MATCH (p:Person) RETURN p.name, p.age ORDER BY p.name')
    for row in result.result_set:
        print(f"{row[0]}, age {row[1]}")
    
    await g.delete()
    await db.close()

asyncio.run(main())
```

For complete async API documentation including web framework integration, see [docs/ASYNC_API.md](docs/ASYNC_API.md).

## Testing with FalkorDBLite

FalkorDBLite works well in test suites. Here's a recommended pattern using pytest with session-scoped fixtures and per-test graph isolation:

```python
import uuid
import pytest
from redislite.falkordb_client import FalkorDB

@pytest.fixture(scope="session")
def db(tmp_path_factory):
    """Session-scoped FalkorDB instance shared across all tests."""
    db_path = str(tmp_path_factory.mktemp("data") / "test.db")
    instance = FalkorDB(db_path)
    yield instance

@pytest.fixture
def graph(db):
    """Per-test isolated graph with a unique name."""
    graph_name = f"test_{uuid.uuid4().hex[:8]}"
    g = db.select_graph(graph_name)
    yield g
    g.delete()

def test_create_node(graph):
    graph.query('CREATE (n:Person {name: "Alice"})')
    result = graph.query('MATCH (n:Person) RETURN n.name')
    assert result.result_set == [["Alice"]]

def test_parameterized_query(graph):
    graph.query('CREATE (n:Item {name: $name})', params={"name": "Widget"})
    result = graph.query('MATCH (n:Item) RETURN n.name')
    assert result.result_set == [["Widget"]]
```

Key points:
- **Session-scoped DB fixture** avoids spinning up a new Redis server for each test
- **UUID-based graph names** ensure complete isolation between tests
- **`g.delete()` cleanup** removes graph data after each test
- Use `tmp_path_factory` so database files are automatically cleaned up

## More Information

FalkorDBLite combines the Valkey server and the FalkorDB graph database in an embedded Python package.

- FalkorDB: https://www.falkordb.com/
- FalkorDB Documentation: https://docs.falkordb.com/
- FalkorDB Python Client: https://github.com/FalkorDB/falkordb-py

## Licensing

The FalkorDBLite Python wrapper is licensed under the [BSD 3-Clause License](https://github.com/FalkorDB/falkordblite/blob/master/LICENSE.txt).
It runs Valkey as a separate process and communicates with it over a socket.
The bundled binaries retain their own licenses:

| Component | License |
| --- | --- |
| Valkey (`valkey-server`, `valkey-cli`) | BSD-3-Clause. See the [Valkey license](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/Valkey-COPYING); a few source files carry MIT, CC0-1.0, Zlib, ISC, or BSD-2-Clause terms, listed in [Valkey-REUSE.toml](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/Valkey-REUSE.toml). |
| libvalkey (bundled in `valkey-cli`) | BSD-3-Clause. See the [libvalkey license](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/Valkey-libvalkey-COPYING). |
| Valkey-linked libraries | Lua (MIT), linenoise (BSD-2-Clause), LZ4 (BSD-2-Clause), fpconv (BSL-1.0), fast_float (MIT), and hdr_histogram (CC0-1.0 and BSD-2-Clause); see the corresponding `LICENSES/Valkey-*` files. |
| FalkorDB module (`falkordb.so`) | Your choice of [SSPLv1](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/FalkorDB-LICENSE-SSPL) or [AGPLv3](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/FalkorDB-LICENSE-AGPL). See the [upstream license notice](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/FalkorDB-LICENSE). |
| OpenSSL 3 (`libssl`, `libcrypto`), where bundled | [Apache License 2.0](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/OpenSSL-LICENSE.txt). |
| GCC OpenMP runtime (`libgomp`), where bundled | [GPLv3 or later](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/GCC-COPYING3) with the [GCC Runtime Library Exception 3.1](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/GCC-COPYING.RUNTIME). |
| LLVM OpenMP runtime (`libomp`, statically linked into the macOS FalkorDB module) | [Apache-2.0 with LLVM exception](https://github.com/FalkorDB/falkordblite/blob/master/LICENSES/LLVM-LICENSE.txt). |

The separate Python dependency [psutil](https://github.com/giampaolo/psutil/blob/master/LICENSE) is licensed under BSD-3-Clause.
The wheel includes the full texts and a `NOTICE` with the exact upstream source tags and third-party notices under `.dist-info/licenses/`.

## Building from Source

If you want to build FalkorDBLite from source instead of using the PyPI package, follow these instructions.

### System Requirements for Building

#### Linux

Make sure Python development headers and build tools are available when building from source.

On Ubuntu/Debian systems, install them with:

```bash
apt-get install python3-dev build-essential
```

On Redhat/Fedora systems, install them with:

```bash
yum install python3-devel gcc make
```

#### macOS

To build FalkorDBLite on macOS from the sdist package, you will need
the XCode command line utilities installed. If you do not have xcode
installed on recent macOS releases, they can be installed by running:

```bash
xcode-select --install
```

#### Windows

Redislite can be installed on newer releases of Windows 10 under the Bash on Ubuntu shell.

Install it using the instructions at https://msdn.microsoft.com/commandline/wsl/install_guide 

Then start the bash shell and install the python-dev package as follows:

`apt-get install python-dev`

### Building and Installing

When updating the Valkey or FalkorDB pins in `versions.cfg`, review the license
expression in `setup.cfg`, the upstream texts in `LICENSES/`, and the licensing
table above in the same change. The build regenerates `NOTICE` from the selected
versions; commit the refreshed notice for the default pins. `VALKEY_VERSION`
accepts Valkey release or prerelease tags; the build records the selected tag
alongside the source so it can validate cached sources without assuming the
tag matches Valkey's internal version string. Valkey reports itself to modules
as `redis_version:7.2.4`, so `FALKORDB_VERSION` must be a v6 release: FalkorDB
v4 refuses to load on a server older than Redis 8.

To build from source:

```console
$ pip install -r requirements.txt
$ python setup.py install
```

### Development Installation

For development or working from source in a virtual environment:

```console
# Create and activate a virtual environment
$ python3 -m venv venv
$ source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install build dependencies
$ pip install setuptools wheel

# Install runtime dependencies
$ pip install -r requirements.txt

# Build the project (this compiles Valkey and copies binaries automatically)
$ python setup.py build

# Install in editable mode for development
$ pip install -e .
```

**Note:** Editable installs (`pip install -e .`) require running `python setup.py build` first to compile Valkey and download the FalkorDB module binaries. Running `pip install -e .` without the build step will fail because the required binaries won't be present.

The `python setup.py build` command will:
- Compile Valkey from source
- Download the FalkorDB module
- Automatically copy binaries to `redislite/bin/` with proper permissions

**Note:** If you encounter issues, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for details.
