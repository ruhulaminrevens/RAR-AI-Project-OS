import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT/'install.py'

class InstallTests(unittest.TestCase):
    def run_install(self, dest, *args):
        return subprocess.run([sys.executable,str(INSTALL),'--target',str(dest),*args],capture_output=True,text=True)
    def git(self, dest, *args):
        return subprocess.run(['git','-C',str(dest),*args],capture_output=True,text=True,check=True)
    def test_preview_and_install_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)
            self.assertEqual(self.run_install(dest).returncode,0)
            self.assertFalse(list(dest.iterdir()))
            result=self.run_install(dest,'--apply'); self.assertEqual(result.returncode,0,result.stdout)
            self.assertTrue((dest/'.rar-ai/PROTOCOL.md').is_file())
            self.assertTrue((dest/'.rar-ai/DESIGN_GUIDE.md').is_file())
            guide = dest/'.rar-ai/USAGE_OPTIMIZATION.md'
            self.assertTrue(guide.is_file())
            self.assertEqual(guide.read_bytes(), (ROOT/'template/.rar-ai/USAGE_OPTIMIZATION.md').read_bytes())
            self.assertIn('USAGE_OPTIMIZATION.md', (dest/'AGENTS.md').read_text(encoding='utf-8'))
            self.assertEqual(len(list((dest/'.agents/skills').glob('*/SKILL.md'))),13)
            self.assertEqual(len(list((dest/'.claude/skills').glob('*/SKILL.md'))),13)
            self.assertEqual(self.run_install(dest,'--apply').returncode,0)
    def test_conflict_no_changes(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d); (dest/'AGENTS.md').write_text('existing instructions')
            self.assertEqual(self.run_install(dest,'--apply').returncode,2)
            self.assertEqual((dest/'AGENTS.md').read_text(),'existing instructions')
            self.assertEqual(list(dest.iterdir()),[dest/'AGENTS.md'])
    def test_existing_repo_main_and_dirty_refused(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d); self.git(dest,'init','-b','main')
            self.assertEqual(self.run_install(dest,'--apply').returncode,2)
            self.git(dest,'checkout','-b','ai/test-setup')
            (dest/'untracked').write_text('keep')
            self.assertEqual(self.run_install(dest,'--apply').returncode,2)
            self.assertFalse((dest/'AGENTS.md').exists())
            self.assertEqual((dest/'untracked').read_text(),'keep')
    def test_clean_task_branch_skip_conflict_preserves_existing(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d); self.git(dest,'init','-b','ai/test-setup')
            (dest/'AGENTS.md').write_text('keep existing')
            self.git(dest,'add','AGENTS.md'); self.git(dest,'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','fixture')
            self.assertEqual(self.run_install(dest,'--apply','--skip-conflicts').returncode,2)
            self.assertEqual((dest/'AGENTS.md').read_text(),'keep existing')
            self.assertTrue((dest/'.rar-ai/PROTOCOL.md').exists())
    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as ext:
            dest=Path(d); outside=Path(ext)
            try: (dest/'.rar-ai').symlink_to(outside,target_is_directory=True)
            except OSError: self.skipTest('symlinks unavailable')
            self.assertEqual(self.run_install(dest,'--apply','--skip-conflicts').returncode,2)
            self.assertFalse(list(outside.iterdir()))
    def test_publisher_preview(self):
        had_git = (ROOT/'.git').exists()
        result=subprocess.run([sys.executable,str(ROOT/'publish.py')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0)
        self.assertIn('PREVIEW ONLY',result.stdout)
        self.assertEqual((ROOT/'.git').exists(),had_git)

    def test_install_ignores_stale_template_bytecode(self):
        cache = ROOT / 'template' / '.rar-ai' / '__pycache__'
        existed = cache.exists()
        cache.mkdir(parents=True, exist_ok=True)
        stale = cache / 'stale_install_fixture.cpython-0.pyc'
        stale.write_bytes(b'stale')
        self.addCleanup(lambda: stale.unlink() if stale.exists() else None)
        if not existed:
            self.addCleanup(lambda: cache.rmdir() if cache.exists() and not any(cache.iterdir()) else None)
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)
            res = self.run_install(dest, '--apply')
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(list(dest.rglob('*.pyc')), [])

    def test_publisher_allowlist_covers_tracked_root_entries(self):
        import ast
        tree = ast.parse((ROOT / 'publish.py').read_text(encoding='utf-8'))
        allowed = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ('expected', 'optional') for t in node.targets):
                if isinstance(node.value, ast.Set):
                    for elt in node.value.elts:
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                            allowed.add(elt.value)
        if (ROOT / '.git').exists():
            tracked = subprocess.check_output(['git', '-C', str(ROOT), 'ls-files'], text=True).splitlines()
            roots = {p.split('/', 1)[0] for p in tracked if p}
            self.assertEqual(roots - allowed, set(), f'Root entries missing from publish.py allowlist: {sorted(roots - allowed)}')

if __name__=='__main__': unittest.main()
