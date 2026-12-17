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
import tempfile
import unittest
from pathlib import Path

import redislite


# noinspection PyPep8Naming
class TestRedisliteSlave(unittest.TestCase):

    def test_slave(self):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            port = listener.getsockname()[1]
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        master = redislite.Redis(
            dbfilename=str(directory / 'master.rdb'),
            serverconfig={
                'bind': '127.0.0.1',
                'port': str(port),
                'repl-diskless-sync-delay': '0',
            },
        )
        self.addCleanup(master._cleanup)
        replica = redislite.Redis(
            dbfilename=str(directory / 'replica.rdb'),
            serverconfig={'replicaof': f'127.0.0.1 {port}'},
        )
        self.addCleanup(replica._cleanup)
        master.set('key', 'value')
        self.assertEqual(master.wait(1, 5000), 1)
        self.assertEqual(replica.get('key'), b'value')
