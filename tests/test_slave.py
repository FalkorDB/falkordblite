# Copyright (c) 2015, Yahoo Inc.
# Copyrights licensed under the New BSD License
# See the accompanying LICENSE.txt file for terms.
"""
test_redislite
----------------------------------

Tests for `redislite` module.
"""
from __future__ import print_function
import socket
import time
import redislite
import unittest


def _free_port():
    with socket.socket() as sock:
        sock.bind(('localhost', 0))
        return sock.getsockname()[1]


# noinspection PyPep8Naming
class TestRedisliteSlave(unittest.TestCase):

    def test_slave(self):
        port = str(_free_port())
        master = redislite.Redis(serverconfig={'port': port})
        slave = redislite.Redis(serverconfig={'slaveof': 'localhost ' + port})
        master.set('key', 'value')
        # The initial sync takes a few seconds.
        deadline = time.monotonic() + 30
        value = slave.get('key')
        while value is None and time.monotonic() < deadline:
            time.sleep(.1)
            value = slave.get('key')
        self.assertEqual(value, b'value')
