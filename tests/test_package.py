import importlib.util
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('renderer', ROOT / 'scripts/render_result.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)

class PackageTests(unittest.TestCase):
    def test_all_catalogue_resources_are_contained_and_readable(self):
        catalog = json.loads((ROOT / 'catalog.json').read_text())
        self.assertEqual(len({x['id'] for x in catalog['masters']}), 15)
        for item in catalog['masters']:
            path = (ROOT / item['path']).resolve()
            self.assertIn(ROOT, path.parents)
            self.assertGreater(len(path.read_text()), 400)

    def test_html_escapes_untrusted_values_and_has_no_remote_assets(self):
        data = json.loads((ROOT / 'demo/comparison.json').read_text())
        data['title'] = '<script>alert(1)</script>'
        data['rows'][0][0] = '<img src=x onerror=alert(1)>'
        result = renderer.render(data)
        self.assertNotIn('<script', result)
        self.assertNotIn('<img', result)
        self.assertIn('&lt;script&gt;', result)
        self.assertNotIn('cdn.', result)
        for url in ['javascript:alert(1)', '//example.com', 'file:///secret', 'https://user:secret@example.com']:
            data['sources'] = [{'url': url, 'title': 'test'}]
            with self.assertRaises(ValueError): renderer.render(data)

    def test_renderer_refuses_overwrite_and_invalid_table(self):
        data = json.loads((ROOT / 'demo/comparison.json').read_text())
        data['rows'][0].pop()
        with self.assertRaises(ValueError): renderer.render(data)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'existing.html';output.write_text('keep')
            result = subprocess.run([sys.executable, str(ROOT/'scripts/render_result.py'),str(ROOT/'demo/comparison.json'), str(output)],capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(output.read_text(), 'keep')

if __name__ == '__main__':unittest.main()
