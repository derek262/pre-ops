import json, os, subprocess, sys, unittest, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, '.claude/hooks/publish_gate_hook.py')
LOG = os.path.join(ROOT, 'state/guard/publish_log.jsonl')

def hook(tool, ti):
    keep = open(LOG).read() if os.path.exists(LOG) else None
    r = subprocess.run([sys.executable, HOOK], input=json.dumps({'tool_name': 'mcp__claude-artifacts__' + tool, 'tool_input': ti}), capture_output=True, text=True)
    if keep is None:
        os.path.exists(LOG) and os.remove(LOG)
    else:
        open(LOG, 'w').write(keep)  # tests never pollute the real publish log
    return r.returncode

class GateTest(unittest.TestCase):
    V1 = '54a6e8ec-ac9e-474f-8393-5625537fb384'
    def setUp(self):
        self.rec = os.path.join(ROOT, 'state/guard/closeout-tracker.json')
        self.saved = open(self.rec).read() if os.path.exists(self.rec) else None
    def tearDown(self):
        if self.saved is None:
            os.path.exists(self.rec) and os.remove(self.rec)
        else:
            open(self.rec, 'w').write(self.saved)
    def test_replace_blocked(self):
        self.assertEqual(hook('publish_files', {'slug': self.V1, 'mode': 'replace', 'files': []}), 2)
    def test_publish_version_on_app_blocked(self):
        self.assertEqual(hook('publish_version', {'slug': self.V1, 'content': '<!DOCTYPE html>'}), 2)
    def test_no_guard_record_blocked(self):
        os.path.exists(self.rec) and os.remove(self.rec)
        self.assertEqual(hook('publish_files', {'slug': '8d0c6bf6-031a-4cdd-9c5f-bea022e31829', 'files': [{'as': 'index.html', 'path': os.path.join(ROOT, 'apps/closeout-tracker/index.html')}]}), 2)
    def test_guarded_files_allowed_and_tamper_blocked(self):
        out = os.path.join(ROOT, 'apps/closeout-tracker')
        self.assertEqual(subprocess.call([sys.executable, os.path.join(ROOT, 'tools/publish_gate.py'), 'closeout-tracker', out], stdout=subprocess.DEVNULL), 0)
        f = {'as': 'index.html', 'path': os.path.join(out, 'index.html')}
        self.assertEqual(hook('publish_files', {'slug': '8d0c6bf6-031a-4cdd-9c5f-bea022e31829', 'files': [f]}), 0)
        self.assertEqual(hook('publish_files', {'slug': '8d0c6bf6-031a-4cdd-9c5f-bea022e31829', 'files': [{'as': 'index.html', 'path': os.path.join(out, 'build/tpl.html.txt')}]}), 2)
    def test_unregistered_artifact_passes(self):
        self.assertEqual(hook('publish_version', {'slug': 'some-other-artifact', 'content': 'x'}), 0)

if __name__ == '__main__':
    unittest.main()
