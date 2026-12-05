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

# The manylinux_2_34 image's GCC (AlmaLinux 9) targets x86-64-v2 by default, which
# auditwheel rightly refuses for a manylinux x86_64 wheel. It would also break CPUs
# and VMs (e.g. QEMU's qemu64 model) without SSE4.2. Build redis for the baseline.
# Redis passes CFLAGS/LDFLAGS on to its bundled deps (LTO needs it at link time too).
if [ "$(uname -m)" = "x86_64" ]; then
    export CFLAGS="${CFLAGS:-} -march=x86-64 -mtune=generic"
    export LDFLAGS="${LDFLAGS:-} -march=x86-64 -mtune=generic"
fi

# A build tree left by another Python or platform would leak into the wheel.
rm -rf build "src/falkordblite.egg-info"
mkdir -p dist wheelhouse.tmp

"$PYTHON" -m pip install --quiet --upgrade pip setuptools wheel
"$PYTHON" setup.py build
"$PYTHON" setup.py bdist_wheel --dist-dir wheelhouse.tmp
auditwheel repair --plat "$PLAT" --wheel-dir dist wheelhouse.tmp/*.whl
rm -rf wheelhouse.tmp
ls -l dist/*"${TAG}"*"${PLAT}"*.whl
