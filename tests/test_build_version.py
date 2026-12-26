# Copyright (c) 2024, FalkorDB
# Copyrights licensed under the New BSD License
# See the accompanying LICENSE.txt file for terms.
"""Tests for FalkorDB build-time version selection."""
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from setuptools import Distribution


def load_setup():
    spec = importlib.util.spec_from_file_location(
        'falkordblite_setup', Path(__file__).resolve().parents[1] / 'setup.py'
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestFalkorDBBuildVersion(unittest.TestCase):
    def test_cached_artifacts_with_different_versions_are_refreshed(self):
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valkey_path = root / 'valkey.submodule'
            valkey_path.mkdir()
            (valkey_path / 'FALKORDBLITE_VERSION').write_text('old\n', encoding='utf-8')
            module_path = root / 'falkordb.so'
            module_path.write_bytes(b'old module')
            (root / 'falkordb.version').write_text('old\n', encoding='utf-8')

            def refresh_valkey():
                (valkey_path / 'FALKORDBLITE_VERSION').write_text(
                    setup.VALKEY_VERSION + '\n', encoding='utf-8'
                )

            def refresh_falkordb():
                module_path.write_bytes(b'new module')
                (root / 'falkordb.version').write_text(
                    setup._falkordb_module_marker() + '\n', encoding='utf-8'
                )

            with patch.object(setup, 'BASEPATH', directory), \
                    patch.object(setup, 'VALKEY_PATH', str(valkey_path)), \
                    patch.object(setup, 'download_valkey_submodule', side_effect=refresh_valkey) as valkey, \
                    patch.object(setup, 'download_falkordb_module', side_effect=refresh_falkordb) as falkordb:
                setup.ensure_build_sources()

            valkey.assert_called_once_with()
            falkordb.assert_called_once_with()
            self.assertEqual(module_path.read_bytes(), b'new module')

    def test_matching_cached_artifacts_are_reused(self):
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valkey_path = root / 'valkey.submodule'
            valkey_path.mkdir()
            (valkey_path / 'FALKORDBLITE_VERSION').write_text(
                setup.VALKEY_VERSION + '\n', encoding='utf-8'
            )
            module_path = root / 'falkordb.so'
            module_path.write_bytes(b'module')
            (root / 'falkordb.version').write_text(
                setup._falkordb_module_marker() + '\n', encoding='utf-8'
            )

            with patch.object(setup, 'BASEPATH', directory), \
                    patch.object(setup, 'VALKEY_PATH', str(valkey_path)), \
                    patch.object(setup, 'download_valkey_submodule') as valkey, \
                    patch.object(setup, 'download_falkordb_module') as falkordb:
                setup.ensure_build_sources()

            valkey.assert_not_called()
            falkordb.assert_not_called()

    def test_matching_cached_module_gets_owner_execute_permission(self):
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valkey_path = root / 'valkey.submodule'
            valkey_path.mkdir()
            (valkey_path / 'FALKORDBLITE_VERSION').write_text(
                setup.VALKEY_VERSION + '\n', encoding='utf-8'
            )
            module_path = root / 'falkordb.so'
            module_path.write_bytes(b'module')
            module_path.chmod(0o640)
            (root / 'falkordb.version').write_text(
                setup._falkordb_module_marker() + '\n', encoding='utf-8'
            )

            with patch.object(setup, 'BASEPATH', directory), \
                    patch.object(setup, 'VALKEY_PATH', str(valkey_path)), \
                    patch.object(setup, 'download_valkey_submodule'), \
                    patch.object(setup, 'download_falkordb_module'):
                setup.ensure_build_sources()

            self.assertEqual(module_path.stat().st_mode & 0o777, 0o740)

    def test_executable_cached_module_is_not_chmodded(self):
        # A module owned by another user (root, after a container build) can't be.
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valkey_path = root / 'valkey.submodule'
            valkey_path.mkdir()
            (valkey_path / 'FALKORDBLITE_VERSION').write_text(
                setup.VALKEY_VERSION + '\n', encoding='utf-8'
            )
            module_path = root / 'falkordb.so'
            module_path.write_bytes(b'module')
            module_path.chmod(0o755)
            (root / 'falkordb.version').write_text(
                setup._falkordb_module_marker() + '\n', encoding='utf-8'
            )

            with patch.object(setup, 'BASEPATH', directory), \
                    patch.object(setup, 'VALKEY_PATH', str(valkey_path)), \
                    patch.object(Path, 'chmod', side_effect=PermissionError):
                setup.ensure_build_sources()

    def test_cached_module_of_another_flavor_is_refreshed(self):
        # A cache from before the switch to the RHEL 9 Linux builds holds the generic
        # module under the same release: its marker names no (or another) flavor, so
        # it must be replaced, not reused.
        setup = load_setup()
        for stale in (setup.FALKORDB_VERSION, f'{setup.FALKORDB_VERSION} falkordb-x64.so'):
            with self.subTest(stale=stale), tempfile.TemporaryDirectory() as directory, \
                    patch('platform.system', return_value='Linux'), \
                    patch('platform.machine', return_value='x86_64'):
                root = Path(directory)
                valkey_path = root / 'valkey.submodule'
                valkey_path.mkdir()
                (valkey_path / 'FALKORDBLITE_VERSION').write_text(
                    setup.VALKEY_VERSION + '\n', encoding='utf-8'
                )
                module_path = root / 'falkordb.so'
                module_path.write_bytes(b'generic module')
                (root / 'falkordb.version').write_text(stale + '\n', encoding='utf-8')

                def refresh_falkordb():
                    module_path.write_bytes(b'rhel9 module')
                    (root / 'falkordb.version').write_text(
                        setup._falkordb_module_marker() + '\n', encoding='utf-8'
                    )

                with patch.object(setup, 'BASEPATH', directory), \
                        patch.object(setup, 'VALKEY_PATH', str(valkey_path)), \
                        patch.object(setup, 'download_valkey_submodule') as valkey, \
                        patch.object(setup, 'download_falkordb_module',
                                     side_effect=refresh_falkordb) as falkordb:
                    setup.ensure_build_sources()

                valkey.assert_not_called()
                falkordb.assert_called_once_with()
                self.assertEqual(module_path.read_bytes(), b'rhel9 module')
                self.assertEqual(
                    (root / 'falkordb.version').read_text(encoding='utf-8').strip(),
                    f'{setup.FALKORDB_VERSION} falkordb-rhel9-x64.so',
                )

    def test_prerelease_tag_uses_recorded_source_tag_not_version_header(self):
        with patch.dict(os.environ, {'VALKEY_VERSION': '9.0.0-rc1'}, clear=True):
            setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valkey_path = root / 'valkey.submodule'
            valkey_path.mkdir()
            (valkey_path / 'FALKORDBLITE_VERSION').write_text('9.0.0-rc1\n', encoding='utf-8')
            (valkey_path / 'src').mkdir()
            (valkey_path / 'src' / 'version.h').write_text(
                '#define VALKEY_VERSION "8.9.240"\n', encoding='utf-8'
            )
            (root / 'falkordb.so').write_bytes(b'module')
            (root / 'falkordb.version').write_text(
                setup._falkordb_module_marker() + '\n', encoding='utf-8'
            )

            with patch.object(setup, 'BASEPATH', directory), \
                    patch.object(setup, 'VALKEY_PATH', str(valkey_path)), \
                    patch.object(setup, 'download_valkey_submodule') as valkey:
                setup.ensure_build_sources()

            valkey.assert_not_called()

    def test_failed_module_refresh_invalidates_old_version_marker(self):
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / 'falkordb.version'
            marker.write_text('old\n', encoding='utf-8')
            with patch.object(setup, 'BASEPATH', directory), \
                    patch.object(setup, 'get_ssl_context', return_value=None), \
                    patch('platform.system', return_value='Linux'), \
                    patch('platform.machine', return_value='x86_64'), \
                    patch.object(setup.urllib.request, 'urlopen', side_effect=OSError('download failed')):
                with self.assertRaises(OSError):
                    setup.download_falkordb_module()
            self.assertFalse(marker.exists())

    def test_notice_uses_the_selected_source_tags(self):
        overrides = {'VALKEY_VERSION': '9-test', 'FALKORDB_VERSION': 'v-test'}
        for env in ({}, overrides):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True), \
                    tempfile.TemporaryDirectory() as directory:
                setup = load_setup()
                repo_notice = Path(setup.BASEPATH) / 'NOTICE'
                versions = setup._read_versions_cfg() | env
                with patch.object(setup, 'BASEPATH', directory):
                    setup.write_license_notice()
                notice = (Path(directory) / 'NOTICE').read_text(encoding='utf-8')
                valkey = versions['VALKEY_VERSION']
                falkordb = versions['FALKORDB_VERSION']
                self.assertIn(f'Source: https://github.com/valkey-io/valkey/tree/{valkey}\n', notice)
                self.assertIn(f'Source: https://github.com/FalkorDB/FalkorDB/tree/{falkordb}\n', notice)
                self.assertIn(f'https://github.com/FalkorDB/FalkorDB/tree/{falkordb}/deps\n', notice)
                if not env:
                    self.assertEqual(notice, repo_notice.read_text(encoding='utf-8'))

    def test_selected_version_is_used_on_all_platforms(self):
        platforms = (
            ('Darwin', 'arm64', 'falkordb-macos-arm64v8.so'),
            ('Linux', 'x86_64', 'falkordb-rhel9-x64.so'),
            ('Linux', 'aarch64', 'falkordb-rhel9-arm64v8.so'),
        )
        for override in (None, 'v-test'):
            with self.subTest(override=override), patch.dict(
                os.environ, {'FALKORDB_VERSION': override} if override else {}, clear=True
            ):
                setup = load_setup()
                version = override or setup._read_versions_cfg()['FALKORDB_VERSION']
                for system, machine, asset in platforms:
                    with self.subTest(system=system, machine=machine), \
                            tempfile.TemporaryDirectory() as directory, \
                            patch('platform.system', return_value=system), \
                            patch('platform.machine', return_value=machine), \
                            patch.object(setup, 'BASEPATH', directory), \
                            patch.object(setup, 'get_ssl_context', return_value=None), \
                            patch.object(setup.urllib.request, 'urlopen', return_value=io.BytesIO(b'module')) as urlopen:
                        setup.download_falkordb_module()
                        urlopen.assert_called_once_with(
                            f'https://github.com/FalkorDB/FalkorDB/releases/download/{version}/{asset}',
                            context=None,
                        )
                        self.assertEqual((Path(directory) / 'falkordb.so').read_bytes(), b'module')

    def test_source_distribution_excludes_cached_platform_binaries(self):
        setup = load_setup()
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('setup.py', 'setup.cfg', 'pyproject.toml', 'MANIFEST.in',
                         'README.md', 'versions.cfg', 'LICENSE.txt'):
                shutil.copy2(source / name, root / name)
            for name in ('LICENSES', 'src'):
                shutil.copytree(source / name, root / name)

            valkey = root / 'valkey.submodule'
            (valkey / 'bin').mkdir(parents=True)
            (valkey / 'src').mkdir()
            (valkey / 'deps' / 'lua' / 'src').mkdir(parents=True)
            (valkey / 'FALKORDBLITE_VERSION').write_text(setup.VALKEY_VERSION + '\n')
            (valkey / 'src' / 'server.c').write_text('/* Valkey source */')
            (valkey / 'bin' / 'valkey-server').write_bytes(b'cached server')
            (valkey / 'src' / 'valkey-server').write_bytes(b'cached server')
            (valkey / 'src' / 'server.o').write_bytes(b'cached object')
            (valkey / 'src' / '.make-settings').write_text('cached settings')
            (valkey / 'deps' / 'lua' / 'src' / 'liblua.a').write_bytes(b'cached library')
            (valkey / 'deps' / 'lua' / 'src' / 'lua').write_bytes(b'cached executable')
            (root / 'falkordb.so').write_bytes(b'cached module')
            (root / 'falkordb.version').write_text(setup.FALKORDB_VERSION + '\n')
            package = root / 'redislite'
            (package / 'bin').mkdir(parents=True)
            (package / '__init__.py').write_text('')
            (package / 'package_metadata.json').write_text('{}')
            (package / 'bin' / 'valkey-server').write_bytes(b'cached server')
            (package / 'bin' / 'falkordb.so').write_bytes(b'cached module')
            test_data = root / 'tests' / 'data'
            test_data.mkdir(parents=True)
            for name in ('redis-8.10.2.rdb', 'redis-8.10.2-stream.rdb'):
                shutil.copy2(source / 'tests' / 'data' / name, test_data / name)

            subprocess.run(
                [sys.executable, 'setup.py', 'sdist', '--dist-dir', 'dist'],
                cwd=root, check=True, capture_output=True, text=True,
            )
            with tarfile.open(next((root / 'dist').glob('*.tar.gz'))) as archive:
                paths = {
                    Path(*Path(name).parts[1:]).as_posix()
                    for name in archive.getnames()
                }
            self.assertIn('valkey.submodule/FALKORDBLITE_VERSION', paths)
            self.assertIn('valkey.submodule/src/server.c', paths)
            for path in ('valkey.submodule/bin/valkey-server',
                         'valkey.submodule/src/valkey-server',
                         'valkey.submodule/src/server.o',
                         'valkey.submodule/src/.make-settings',
                         'valkey.submodule/deps/lua/src/liblua.a',
                         'valkey.submodule/deps/lua/src/lua'):
                self.assertNotIn(path, paths)
            self.assertNotIn('falkordb.so', paths)
            self.assertNotIn('falkordb.version', paths)
            self.assertFalse(any(path.startswith('redislite/bin/') for path in paths))
            self.assertIn('tests/data/redis-8.10.2.rdb', paths)
            self.assertIn('tests/data/redis-8.10.2-stream.rdb', paths)

    def test_legacy_redis_binaries_are_removed_from_build_staging(self):
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_bin = root / 'redislite' / 'bin'
            build_scripts = root / 'build' / 'scripts'
            build_lib_bin = root / 'build' / 'lib' / 'redislite' / 'bin'
            for path in (source_bin, build_scripts, build_lib_bin):
                path.mkdir(parents=True)
                for binary in ('redis-server', 'redis-cli'):
                    (path / binary).write_text('legacy binary')
                (path / 'valkey-server').write_text('current binary')

            command = setup.BuildValkey(Distribution())
            command.build_scripts = str(build_scripts)
            command.build_lib = str(build_lib_bin.parents[1])
            with patch.object(setup, 'BASEPATH', directory):
                command._remove_legacy_redis_binaries()

            for path in (source_bin, build_scripts, build_lib_bin):
                self.assertFalse((path / 'redis-server').exists())
                self.assertFalse((path / 'redis-cli').exists())
                self.assertTrue((path / 'valkey-server').exists())

            for path in (source_bin, build_scripts, build_lib_bin):
                (path / 'redis-server').write_text('legacy binary')
                (path / 'redis-cli').write_text('legacy binary')
            command.dry_run = True
            with patch.object(setup, 'BASEPATH', directory):
                command._remove_legacy_redis_binaries()
            for path in (source_bin, build_scripts, build_lib_bin):
                self.assertTrue((path / 'redis-server').exists())
                self.assertTrue((path / 'redis-cli').exists())

    def test_editable_install_repairs_missing_valkey_cli(self):
        import redislite

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / 'redislite'
            bin_dir = package / 'bin'
            build_scripts = root / 'build' / 'scripts'
            bin_dir.mkdir(parents=True)
            build_scripts.mkdir(parents=True)
            (bin_dir / 'valkey-server').write_bytes(b'existing server')
            (bin_dir / 'falkordb.so').write_bytes(b'existing module')
            versioned_build = root / 'build' / 'scripts-3.12'
            versioned_build.mkdir(parents=True)
            (versioned_build / 'valkey-server').write_bytes(b'versioned server')
            (versioned_build / 'falkordb.so').write_bytes(b'versioned module')
            for binary in ('valkey-server', 'valkey-cli', 'falkordb.so'):
                source = build_scripts / binary
                source.write_bytes(f'built {binary}'.encode())
                source.chmod(0o755 if binary != 'falkordb.so' else 0o644)

            version_info = type('VersionInfo', (), {'major': 3, 'minor': 12})()
            with patch.object(redislite, '__file__', str(package / '__init__.py')), \
                    patch.object(sys, 'version_info', version_info):
                def fail_after_partial_copy(source, destination):
                    Path(destination).write_bytes(b'partial')
                    raise OSError('copy interrupted')

                with patch('shutil.copy2', side_effect=fail_after_partial_copy), \
                        self.assertRaises(OSError):
                    redislite._ensure_binaries()
                self.assertFalse((bin_dir / 'valkey-cli').exists())
                redislite._ensure_binaries()

            self.assertEqual((bin_dir / 'valkey-cli').read_bytes(), b'built valkey-cli')
            self.assertEqual((bin_dir / 'valkey-cli').stat().st_mode & 0o777, 0o755)

    def test_editable_install_finds_cli_missing_from_the_chosen_build(self):
        import redislite

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            versioned = root / 'build' / 'scripts-3.12'
            unversioned = root / 'build' / 'scripts'
            for path in (versioned, unversioned):
                path.mkdir(parents=True)
                for binary in ('valkey-server', 'falkordb.so'):
                    (path / binary).write_text(path.name)
            (unversioned / 'valkey-cli').write_text('scripts')

            version_info = type('VersionInfo', (), {'major': 3, 'minor': 12})()
            with patch.object(redislite, '__file__',
                              str(root / 'redislite' / '__init__.py')), \
                    patch.object(sys, 'version_info', version_info):
                redislite._ensure_binaries()

            bin_dir = root / 'redislite' / 'bin'
            self.assertEqual(
                {path.name: path.read_text() for path in bin_dir.iterdir()},
                {'valkey-server': 'scripts-3.12', 'falkordb.so': 'scripts-3.12',
                 'valkey-cli': 'scripts'}
            )

    def test_editable_install_does_not_mix_builds(self):
        import redislite

        pair = ('valkey-server', 'falkordb.so')
        # (already in bin, in scripts-3.12, in scripts) -> build the pair comes from
        cases = (
            ((), ('valkey-server',), pair, 'scripts'),
            ((), pair, pair, 'scripts-3.12'),
            (('falkordb.so',), pair, (), 'scripts-3.12'),
            ((), ('valkey-server',), ('falkordb.so',), None),
        )
        version_info = type('VersionInfo', (), {'major': 3, 'minor': 12})()
        for installed, versioned, unversioned, expected in cases:
            with self.subTest(installed=installed, versioned=versioned,
                              unversioned=unversioned), \
                    tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                bin_dir = root / 'redislite' / 'bin'
                for path, binaries in ((bin_dir, installed),
                                       (root / 'build' / 'scripts-3.12', versioned),
                                       (root / 'build' / 'scripts', unversioned)):
                    path.mkdir(parents=True)
                    for binary in binaries:
                        (path / binary).write_text(path.name)

                with patch.object(redislite, '__file__',
                                  str(root / 'redislite' / '__init__.py')), \
                        patch.object(sys, 'version_info', version_info):
                    redislite._ensure_binaries()

                self.assertEqual(
                    {path.name: path.read_text() for path in bin_dir.iterdir()},
                    {binary: expected for binary in pair} if expected else {}
                )

    def test_valkey_compile_failure_stops_binary_copy(self):
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            command = setup.BuildValkey(Distribution())
            command.build_scripts = directory
            command.build_lib = directory
            command.verbose = 0
            command.dry_run = False

            with patch.object(setup.build, 'run'), \
                    patch.object(command, '_remove_legacy_redis_binaries'), \
                    patch.object(command, 'execute',
                                 side_effect=lambda function, args, message: function(*args)), \
                    patch.object(command, 'mkpath'), \
                    patch.object(setup, 'VALKEY_PATH', directory), \
                    patch.object(setup, 'check_call',
                                 side_effect=subprocess.CalledProcessError(2, ['make'])), \
                    patch.object(command, 'copy_file') as copy_file:
                with self.assertRaises(subprocess.CalledProcessError):
                    command.run()

            copy_file.assert_not_called()

    def test_editable_build_preserves_binary_permissions(self):
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_scripts = root / 'build' / 'scripts'
            build_scripts.mkdir(parents=True)
            for binary in ('valkey-server', 'valkey-cli', 'falkordb.so'):
                source = build_scripts / binary
                source.write_bytes(b'built binary')
                source.chmod(0o755 if binary != 'falkordb.so' else 0o644)
            command = setup.PostBuildCopyBinaries()
            build = type('BuildCommand', (), {'build_scripts': str(build_scripts)})()

            with patch.object(setup, 'BASEPATH', directory), \
                    patch.object(command, 'get_finalized_command', return_value=build, create=True):
                command.copy_binaries_to_source()

            for binary in ('valkey-server', 'valkey-cli', 'falkordb.so'):
                mode = (root / 'redislite' / 'bin' / binary).stat().st_mode & 0o777
                self.assertEqual(
                    mode, 0o755 if binary != 'falkordb.so' else 0o644
                )

    def test_arm_macos_wheels_do_not_claim_intel_support(self):
        setup = load_setup()
        command = setup.BdistWheel(Distribution())
        platforms = (
            ('macosx_10_13_universal2', 'macosx_12_0_arm64'),
            ('macosx_12_0_universal2', 'macosx_12_0_arm64'),
            ('macosx_13_0_universal2', 'macosx_13_0_arm64'),
            ('macosx_11_0_arm64', 'macosx_12_0_arm64'),
            ('macosx_12_0_arm64', 'macosx_12_0_arm64'),
        )
        for original, expected in platforms:
            with self.subTest(original=original), \
                    patch.object(setup.bdist_wheel, 'get_tag',
                                 return_value=('cp315', 'cp315', original)), \
                    patch.object(sys, 'platform', 'darwin'), \
                    patch('platform.machine', return_value='arm64'):
                self.assertEqual(command.get_tag(), ('cp315', 'cp315', expected))

    def test_intel_macos_source_build_fails_before_download(self):
        setup = load_setup()
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(setup, 'BASEPATH', directory), \
                patch('platform.system', return_value='Darwin'), \
                patch('platform.machine', return_value='x86_64'), \
                patch.object(setup.urllib.request, 'urlopen') as urlopen:
            with self.assertRaisesRegex(RuntimeError, 'macOS.*x86_64'):
                setup.download_falkordb_module()
            urlopen.assert_not_called()

    def test_intel_macos_build_rejects_cached_module(self):
        setup = load_setup()
        for machine in ('x86_64', 'amd64'):
            with self.subTest(machine=machine), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                valkey_path = root / 'valkey.submodule'
                valkey_path.mkdir()
                (valkey_path / 'FALKORDBLITE_VERSION').write_text(setup.VALKEY_VERSION + '\n')
                (root / 'falkordb.so').write_bytes(b'cached module')
                (root / 'falkordb.version').write_text(setup.FALKORDB_VERSION + '\n')
                with patch.object(setup, 'BASEPATH', directory), \
                        patch.object(setup, 'VALKEY_PATH', str(valkey_path)), \
                        patch('platform.system', return_value='Darwin'), \
                        patch('platform.machine', return_value=machine), \
                        patch.object(setup, 'download_valkey_submodule') as valkey, \
                        patch.object(setup, 'download_falkordb_module') as falkordb:
                    with self.assertRaisesRegex(RuntimeError, 'macOS.*x86_64'):
                        setup.ensure_build_sources()
                    valkey.assert_not_called()
                    falkordb.assert_not_called()
