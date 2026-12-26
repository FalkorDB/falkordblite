#!/bin/bash
# Build a manylinux_2_34 wheel for one Python version, inside the matching
# quay.io/pypa/manylinux_2_34_<arch> image (glibc 2.34, so the wheel installs and
# runs on Ubuntu 22.04, Debian 12, RHEL 9, Amazon Linux 2023 and newer):
#
#   docker run --rm -v "$PWD:/io" -w /io quay.io/pypa/manylinux_2_34_x86_64 \
#       build_scripts/build_manylinux_wheel.sh 3.12
#
# The repaired wheel lands in dist/.
set -euo pipefail

PY_VERSION="${1:?usage: $0 <python version, e.g. 3.12>}"
TAG="cp${PY_VERSION/./}"
PYTHON="/opt/python/${TAG}-${TAG}/bin/python"
PLAT="manylinux_2_34_$(uname -m)"

if [ ! -x "$PYTHON" ]; then
    echo "No $PYTHON: run this inside a quay.io/pypa/manylinux_2_34 image" >&2
    exit 1
fi

# The manylinux_2_34 image (AlmaLinux 9) targets x86-64-v2 by default, which auditwheel
# rightly refuses for a manylinux x86_64 wheel: it would break CPUs and VMs (e.g. QEMU's
# qemu64 model) without SSE4.2. So build valkey for the baseline. Valkey passes
# CFLAGS/LDFLAGS on to its bundled deps (LTO needs them at link time too).
#
# glibc's startup objects (crt1.o and friends) carry an "ISA needed: x86-64-v2" note
# only because of how glibc was built: their code uses no v2 instructions. The linker
# merges that note into every executable, so link against copies with the note
# stripped. (ld's own -z x86-64-baseline crashes in this binutils.)
if [ "$(uname -m)" = "x86_64" ]; then
    STARTFILES="$(mktemp -d)"
    for f in crt1.o Scrt1.o rcrt1.o gcrt1.o grcrt1.o; do
        if [ -f "/usr/lib64/$f" ]; then
            objcopy --remove-section .note.gnu.property "/usr/lib64/$f" "$STARTFILES/$f"
        fi
    done
    export CFLAGS="${CFLAGS:-} -march=x86-64 -mtune=generic"
    export LDFLAGS="${LDFLAGS:-} -march=x86-64 -mtune=generic -B$STARTFILES"
fi

# A build tree left by another Python or platform would leak into the wheel. That
# includes valkey objects built on the host: valkey rebuilds when its flags change,
# not when the compiler or glibc does.
rm -rf build falkordblite.egg-info
if [ -f valkey.submodule/Makefile ]; then
    make -C valkey.submodule distclean >/dev/null
fi
rm -rf wheelhouse.tmp  # a failed earlier run may have left a wheel there
mkdir -p dist wheelhouse.tmp

"$PYTHON" -m pip install --quiet --upgrade pip setuptools wheel
"$PYTHON" setup.py build
"$PYTHON" setup.py bdist_wheel --dist-dir wheelhouse.tmp
auditwheel repair --plat "$PLAT" --wheel-dir dist wheelhouse.tmp/*.whl
rm -rf wheelhouse.tmp
ls -l dist/*"${TAG}"*"${PLAT}"*.whl
