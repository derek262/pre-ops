"""python3 -m unittest discover -s tests"""
import json, os, sys, tempfile, unittest, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from shared import pull

class PullTest(unittest.TestCase):
    D = '1999-01-04'
    def tearDown(self):
        shutil.rmtree(pull.pdir(self.D), ignore_errors=True)
    def _f(self, obj):
        f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump(obj, f); f.close(); return f.name
    def test_netsuite_shape_pages_and_gate(self):
        p0 = self._f({'data': [{'n': i, 'pad': 'x'} for i in range(60)], 'totalResults': 120, 'numberOfPages': 2})
        p1 = self._f({'data': [{'n': i} for i in range(60, 120)], 'totalResults': 120})
        self.assertEqual(pull.save('ns.to_headers', p0, self.D)['gate'], 'partial')
        self.assertRaises(RuntimeError, pull.load, 'ns.to_headers', self.D)
        self.assertEqual(pull.save('ns.to_headers', p1, self.D, page=1)['gate'], 'ok')
        rows = pull.load('ns.to_headers', self.D)
        self.assertEqual(len(rows), 120); self.assertNotIn('pad', rows[0])
    def test_mcp_text_wrapper(self):
        p = self._f([{'type': 'text', 'text': json.dumps({'data': [{'n': 1}], 'totalResults': 1})}])
        self.assertEqual(pull.save('ns.open_to_count', p, self.D)['rows'], 1)
    def test_plan_renders_dates_and_pad(self):
        q = pull.plan('ns.dock_open_tos', '2026-12-21', {})['args']['sqlQuery']
        self.assertIn("TO_DATE('2026-09-12'", q); self.assertNotIn('{', q)
        h = pull.plan('ns.to_headers', '2026-12-21', {'since': '2026-11-02'})['args']['sqlQuery']
        self.assertIn('emp', h); self.assertIn("TO_DATE('2026-11-02'", h)
        self.assertRaises(SystemExit, pull.plan, 'ns.to_headers', '2026-12-21', {})  # window must be computed, never defaulted
    def test_queries_match_sources(self):
        import subprocess
        self.assertEqual(subprocess.call([sys.executable, 'shared/extract_queries.py', '--check'], cwd=ROOT), 0)

if __name__ == '__main__':
    unittest.main()


def test_owlery_dates_to_chicago_iso():
    from shared.adapters import ct
    assert ct('Dec 18, 2026, 09:00 PST') == '2026-12-18 11:00'
    assert ct('Oct 22, 2026, 22:00:00 EDT') == '2026-10-22 21:00'
    assert ct('Dec 11, 2026, 15:27 GMT-5') == '2026-12-11 14:27'
    assert ct('Oct 23, 2026 CDT') == '2026-10-23'
    assert ct('junk') == ''
