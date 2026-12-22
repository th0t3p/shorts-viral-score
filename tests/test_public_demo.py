"""Keep the public demo internally consistent and safe to embed on GitHub."""
import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

class PublicDemoTests(unittest.TestCase):
    def test_bilingual_json_and_panel_agree(self):
        panels = []
        for name in ('README.md', 'README.zh-CN.md'):
            content = (ROOT / name).read_text()
            self.assertTrue(content.startswith('# Shorts Viral Score\n'))
            self.assertIn('![Shorts Viral Score Example Output](assets/demo-output.svg)', content)
            meta = json.loads(re.search(r'```json\n(.*?)\n```', content, re.S)[1])
            self.assertEqual(meta['frame_timestamps'], [0, .8, 1.5, 7.1, 13.2])
            self.assertEqual(meta['duration_sec'], 14.2)
            self.assertEqual(meta['scene_cuts_total'], 9)
            self.assertEqual(meta['first_1.5s_mean_db'], -14.8)
            self.assertEqual(meta['cuts_per_10s'], round(9 / 1.42, 2))
            self.assertFalse(Path(meta['mp4_path']).is_absolute())
            rows = re.findall(r'^(\w+)\s+(\d/\d/\d/\d)\s+(\d+)\s+(\d)\s+([Y-](?: [Y-]){5})$', content, re.M)
            self.assertEqual(len(rows), 8)
            scores, peaks, counts = [], [], [0] * 6
            for _, dims, score, peak, flags in rows:
                self.assertEqual(sum(a * b for a, b in zip(map(int, dims.split('/')), [4, 3, 2, 1])), int(score))
                scores.append(int(score)); peaks.append(int(peak))
                counts = [a + (b == 'Y') for a, b in zip(counts, flags.split())]
            self.assertEqual(sum(scores) / 8, 81)
            self.assertEqual(sum(peaks) / 8, 7.25)
            self.assertEqual(counts, [7, 5, 4, 3, 4, 5])
            self.assertEqual(4 * 3 + 3 * 4.625 + 2 * 4.125 + 3.875, 38)
            panels.append((meta, rows))
        self.assertEqual(panels[0], panels[1])

    def test_svg_is_self_contained_and_accessible(self):
        raw = (ROOT / 'assets/demo-output.svg').read_text()
        svg = ET.fromstring(raw)
        ns = {'s': 'http://www.w3.org/2000/svg'}
        self.assertEqual(svg.attrib['role'], 'img')
        self.assertTrue(svg.find('s:title', ns).text)
        self.assertIn('Illustrative worked example', svg.find('s:desc', ns).text)
        self.assertNotRegex(raw, r'<(?:script|foreignObject|image)\b|@import|url\(|(?:href|src)=')
        for label in ['0.0s', '0.8s', '1.5s', '50%', 'End-1s', '14.2s · Hook -14.8 dB · 9 cuts', 'Stay 7/8', 'Like 5/8', 'Comment 4/8', 'Save 3/8', 'Follow 4/8', 'Click 5/8']:
            self.assertIn(label, raw)
