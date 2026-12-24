"""The retired engineering-drawing bank must not break existing offline clients."""
import hashlib
import json
from pathlib import Path
import re
import unittest

from test_server import ServerProcess

ROOT = Path(__file__).resolve().parents[1]
ACTIVE = ('marx', 'physics', 'probability', 'shezhi', 'yingyu')
LEGACY_ROUTE = '/exam/gongtu.html'


class RetiredSubjectTests(unittest.TestCase):
    def test_active_homepage_and_subject_menus_exclude_gongtu(self):
        shell = (ROOT / 'web/index.html').read_text(encoding='utf8')
        self.assertNotIn('gongtu', shell)
        self.assertEqual(set(re.findall(r'data-page="([a-z]+)"', shell)), set(ACTIVE))
        self.assertFalse((ROOT / 'bank-data/gongtu.json').exists())
        for s in ACTIVE:
            html = (ROOT / 'web/exam' / f'{s}.html').read_text(encoding='utf8')
            self.assertNotIn("requestSubject('gongtu')", html)
            match = re.search(r'<script id="' + s + r'-data" type="application/json">(.*?)</script>', html, re.S)
            self.assertIsNotNone(match)
            count = len(json.loads(match.group(1))['questions'])
            self.assertGreater(count, 0)
            button = re.search(r'<button[^>]*data-page="' + s + r'"[^>]*>(.*?)</button>', shell, re.S)
            self.assertIsNotNone(button)
            self.assertIn(f'{count} 道题', button.group(1))

    def test_retired_page_stays_in_legacy_manifest_without_questions(self):
        server = ServerProcess()
        self.addCleanup(server.close)
        tombstone = (ROOT / 'web/exam/gongtu.html').read_bytes()
        self.assertNotIn(b'gongtu-data', tombstone)
        self.assertNotIn(b'application/json', tombstone)
        (server.web / 'exam/gongtu.html').write_bytes(tombstone)
        server.start()
        status, manifest = server.request('GET', '/api/manifest')
        self.assertEqual(status, 200)
        self.assertEqual(manifest['files'][LEGACY_ROUTE]['sha256'], hashlib.sha256(tombstone).hexdigest())
        self.assertEqual(server.request('GET', LEGACY_ROUTE), (200, tombstone))
        self.assertIn('已下架', tombstone.decode('utf8'))


if __name__ == '__main__':
    unittest.main()
