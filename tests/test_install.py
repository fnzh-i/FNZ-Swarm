import json
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from core import install as install_module
from core.install import Installer

REPO = Path(__file__).resolve().parent.parent


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home, self.skills = self.root/'codex', self.root/'skills'
        self.home.mkdir()
        (self.home/'config.toml').write_text('model = "unchanged"\n')
        (self.home/'AGENTS.md').write_text('existing instructions\n')
        self.skills.mkdir()
        (self.skills/'unrelated').mkdir()
        (self.skills/'unrelated/SKILL.md').write_text('existing skill')
        self.installer = Installer(REPO,self.home,self.skills)

    def test_dry_run_writes_nothing(self):
        before = sorted(str(p) for p in self.root.rglob('*'))
        self.assertTrue(self.installer.plan()['actions'])
        self.assertEqual(before,sorted(str(p) for p in self.root.rglob('*')))

    def test_install_idempotence_and_uninstall_preserve_unrelated(self):
        self.installer.apply()
        self.assertEqual(self.installer.plan()['actions'],[])
        self.installer.apply()
        result = subprocess.run(['python3',str(self.skills/'fnz/scripts/fnz.py'),'route'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.installer.apply('uninstall')
        self.assertFalse((self.skills/'fnz/SKILL.md').exists())
        self.assertEqual((self.home/'config.toml').read_text(),'model = "unchanged"\n')
        self.assertEqual((self.home/'AGENTS.md').read_text(),'existing instructions\n')
        self.assertEqual((self.skills/'unrelated/SKILL.md').read_text(),'existing skill')

    def test_disposable_installed_high_mode_helper_imports_and_previews(self):
        self.installer.apply()
        helper = self.skills/'fnz/scripts/fnz.py'
        result = subprocess.run(['python3','-B',str(helper),'route','--mode','megazerg',
                                 '--agents','128','--host-capacity','6',
                                 '--independent-tasks','128'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        route = json.loads(result.stdout)
        self.assertTrue(route['warning_required'])
        self.assertFalse(route['dispatch_allowed'])
        self.assertEqual(route['effective_parallel_ceiling'],2)
        self.assertTrue((self.skills/'fnz/scripts/core/orchestration.py').is_file())
        self.assertFalse((self.home/'fnz-swarm/resource-consent').exists())
        self.assertEqual(self.installer.plan()['actions'],[])

    def test_refuse_unmanaged_collision_even_identical(self):
        (self.skills/'fnz').mkdir()
        shutil.copyfile(REPO/'skills/fnz/SKILL.md',self.skills/'fnz/SKILL.md')
        with self.assertRaises(ValueError): self.installer.apply()

    def test_user_edits_block_uninstall_and_rollback(self):
        self.installer.apply()
        (self.skills/'fnz/SKILL.md').write_text('human edit')
        with self.assertRaises(ValueError): self.installer.apply('uninstall')
        with self.assertRaises(ValueError): self.installer.rollback()
        self.assertEqual((self.skills/'fnz/SKILL.md').read_text(),'human edit')

    def test_rollback_install(self):
        self.installer.apply()
        self.installer.rollback()
        self.assertFalse((self.skills/'fnz/SKILL.md').exists())
        self.assertFalse(self.installer.read()['files'])

    def test_update_backup_and_rollback(self):
        source = self.root/'source'
        for directory in ('skills','agents','core','scripts'):
            shutil.copytree(REPO/directory,source/directory)
        installer = Installer(source,self.home,self.skills)
        installer.apply()
        old = (self.skills/'fnz/SKILL.md').read_bytes()
        with (source/'skills/fnz/SKILL.md').open('a') as stream: stream.write('\nNew approved version.\n')
        installer.apply('update')
        self.assertNotEqual(old,(self.skills/'fnz/SKILL.md').read_bytes())
        installer.rollback()
        self.assertEqual(old,(self.skills/'fnz/SKILL.md').read_bytes())

    def test_symlink_target_blocked(self):
        (self.skills/'fnz').symlink_to(self.root/'elsewhere')
        with self.assertRaises(ValueError): self.installer.plan()

    def test_uninstall_rollback_restores_owned_bytes(self):
        self.installer.apply()
        before = (self.skills/'fnz/SKILL.md').read_bytes()
        self.installer.apply('uninstall')
        self.installer.rollback()
        self.assertEqual(before,(self.skills/'fnz/SKILL.md').read_bytes())

    def test_installed_update_requires_complete_source(self):
        self.installer.apply()
        target = self.skills/'fnz/scripts/fnz.py'
        result = subprocess.run(['python3',str(target),'update','--skills-dir',str(self.skills),
                                 '--codex-home',str(self.home),'--apply'],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertTrue((self.skills/'fnz/SKILL.md').exists())
        self.assertEqual(self.installer.plan()['actions'],[])
        result = subprocess.run(['python3',str(target),'update','--skills-dir',str(self.skills),
                                 '--codex-home',str(self.home),'--source',str(REPO),'--apply'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_human_file_appearing_during_payload_read_is_preserved(self):
        real_payload = install_module.payload
        calls = []
        def race(*args):
            result = real_payload(*args)
            calls.append(True)
            if len(calls) == 2:
                p = self.skills/'fnz/SKILL.md'
                p.parent.mkdir(parents=True)
                p.write_text('human concurrent write')
            return result
        with patch.object(install_module,'payload',side_effect=race):
            with self.assertRaises(ValueError): self.installer.apply()
        self.assertEqual((self.skills/'fnz/SKILL.md').read_text(),'human concurrent write')

    def test_source_change_after_plan_is_blocked(self):
        real_payload = install_module.payload
        calls = []
        def changed(*args):
            result = real_payload(*args)
            calls.append(True)
            if len(calls) == 2:
                key = next(iter(result))
                result[key] += b'changed source'
            return result
        with patch.object(install_module,'payload',side_effect=changed):
            with self.assertRaises(ValueError): self.installer.apply()
        self.assertFalse((self.skills/'fnz/SKILL.md').exists())

    def test_postwrite_human_change_is_reported_as_failed_readback(self):
        real_write = install_module.atomic_json
        def edit_after_manifest(path, value):
            real_write(path,value)
            if Path(path) == self.installer.state:
                (self.skills/'fnz/SKILL.md').write_text('human postwrite edit')
        with patch.object(install_module,'atomic_json',side_effect=edit_after_manifest):
            with self.assertRaisesRegex(ValueError,'readback failed'): self.installer.apply()
        self.assertEqual((self.skills/'fnz/SKILL.md').read_text(),'human postwrite edit')
