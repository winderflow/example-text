"""Ensure the curated PNG downloads still match their credited originals."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


class PngExports(unittest.TestCase):
    def test_downloads_and_attribution(self):
        manifest = ROOT / 'illustrations/exports-phase-05.json'
        items = json.loads(manifest.read_bytes())
        self.assertEqual(len(items), 28)
        self.assertEqual(len({row['sha256'] for row in items}), len(items))
        with zipfile.ZipFile(ROOT / 'downloads/phase-05-png.zip') as bundle:
            self.assertEqual(bundle.read(manifest.name), manifest.read_bytes())
            index = bundle.read('index.html').decode()
            credits = bundle.read('credits.csv').decode('utf-8-sig')
            for row in items:
                with self.subTest(image=row['title']):
                    png = ROOT / row['path']
                    original = ROOT / row['source_path']
                    self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), row['source_sha256'])
                    data = png.read_bytes()
                    self.assertEqual(hashlib.sha256(data).hexdigest(), row['sha256'])
                    self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
                    self.assertEqual(struct.unpack('>II', data[16:24]), tuple(row['size']))
                    self.assertEqual(data[25], 6)  # RGBA
                    name = png.relative_to(ROOT / 'illustrations').as_posix()
                    self.assertEqual(bundle.read(name), data)
                    self.assertIn(name, index)
                    self.assertIn(row['source'], credits)
                    self.assertIn(row['author'], credits)
                    self.assertIn(row['license_url'], credits)
