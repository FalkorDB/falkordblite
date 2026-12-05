The Linux wheels now work on Ubuntu 22.04, Debian 12, RHEL 9 and Amazon Linux 2023. They
used to need glibc 2.39 and the C++ runtime of GCC 13, so pip fell back to the source
distribution there and the server then failed to load the FalkorDB module
(`GLIBCXX_3.4.31 not found`). The wheels are now built for `manylinux_2_34` and bundle
the RHEL 9 build of the FalkorDB module, which needs only glibc 2.34.
