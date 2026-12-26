#!/usr/bin/env python3
"""Download the Valkey source pinned in versions.cfg into valkey.submodule"""
import importlib.util
import pathlib


if __name__ == "__main__":
    setup_path = pathlib.Path(__file__).resolve().parent.parent / 'setup.py'
    spec = importlib.util.spec_from_file_location('falkordblite_setup', setup_path)
    setup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(setup)
    setup.download_valkey_submodule()
