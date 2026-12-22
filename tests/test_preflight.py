"""Permanent regressions; the integration suite requires real FFmpeg, as does CI."""
import contextlib
import importlib.util
import io
import json
import math
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('prep', Path(__file__).resolve().parents[1] / 'scripts' / 'shorts_preflight_prep.py')
prep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prep)


class PlanningTests(unittest.TestCase):
    def test_fast_timestamps(self):
        self.assertEqual(prep.sample_plan(12, 'game-promo'),
                         ('game-promo', '1x5', [0, .8, 1.5, 6, 11], '1.5'))

    def test_explainer_timestamps(self):
        self.assertEqual(prep.sample_plan(60, 'culture-explainer'),
                         ('culture-explainer', '4x2', [0, 1.5, 3, 10.8, 21.6, 33.6, 46.8, 58], '3.0'))

    def test_auto_boundary(self):
        self.assertEqual(prep.sample_plan(35, 'auto')[:2], ('game-promo', '1x5'))
        self.assertEqual(prep.sample_plan(35.01, 'auto')[:2], ('culture-explainer', '4x2'))

    def test_explicit_general_short_route(self):
        self.assertEqual(prep.sample_plan(60, 'general-short')[0], 'general-short')
        self.assertEqual(prep.sample_plan(60, 'general-short')[3], '3.0')

    def test_long_game_uses_grid(self):
        self.assertEqual(prep.sample_plan(40, 'game-promo')[1], '4x2')

    def test_forced_short_explainer_uses_grid(self):
        self.assertEqual(len(prep.sample_plan(5, 'culture-explainer')[2]), 8)

    def test_subsecond_clamps_all_timestamps(self):
        for genre in prep.GENRES:
            times = prep.sample_plan(.2, genre)[2]
            self.assertTrue(all(0 <= t <= .1 for t in times))

    def test_invalid_durations(self):
        for duration in [0, -1, math.inf, math.nan]:
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                prep.sample_plan(duration, 'auto')

    def test_invalid_genre(self):
        with self.assertRaisesRegex(ValueError, 'Unknown genre'):
            prep.sample_plan(5, 'other')


class ErrorTests(unittest.TestCase):
    def test_missing_tools_help(self):
        with patch.object(prep.shutil, 'which', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'ffmpeg, ffprobe.*Install FFmpeg'):
                prep.require_tools()

    def test_only_ffprobe_missing(self):
        with patch.object(prep.shutil, 'which', side_effect=lambda n: '/bin/ffmpeg' if n == 'ffmpeg' else None):
            with self.assertRaisesRegex(RuntimeError, r'Missing required tool\(s\): ffprobe'):
                prep.require_tools()

    def test_volume_parsing(self):
        self.assertEqual(prep.parse_volume('mean_volume: -21.4 dB', 'mean_volume'), -21.4)

    def test_silent_audio_stays_json_safe(self):
        self.assertIsNone(prep.parse_volume('mean_volume: -inf dB', 'mean_volume'))
        self.assertIsNone(prep.parse_volume('', 'mean_volume'))

    def test_missing_input(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(FileNotFoundError, 'Input video'):
                prep.analyze_video(Path(root) / 'missing.mp4')

    def test_help_without_dependencies(self):
        with patch.object(prep.shutil, 'which', return_value=None), contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as exc:
                prep.main(['--help'])
        self.assertEqual(exc.exception.code, 0)
        self.assertIn('--out-dir', out.getvalue())
        self.assertIn('duration only', out.getvalue())

    def test_cli_missing_tool_has_no_traceback(self):
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / 'clip.mp4'
            source.touch()
            with patch.object(prep.shutil, 'which', return_value=None), contextlib.redirect_stderr(io.StringIO()) as out:
                self.assertEqual(prep.main([str(source)]), 1)
            self.assertIn('Install FFmpeg', out.getvalue())
            self.assertNotIn('Traceback', out.getvalue())

    def test_tool_failure_is_checked_and_redacted(self):
        with patch.object(prep.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, ['ffmpeg'], stderr='private data')):
            with self.assertRaises(RuntimeError) as exc:
                prep.run_tool(['ffmpeg', '-i', 'private-file.mp4'])
        self.assertNotIn('private', str(exc.exception))


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Missing FFmpeg is a failure, never a skipped release gate.
        prep.require_tools()
        cls.temp = tempfile.TemporaryDirectory(prefix='preflight-tests-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.video = cls.root / 'five-second.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-threads', '1',
            '-filter_complex_threads', '1', '-f', 'lavfi', '-i', 'color=c=red:s=120x214:r=10:d=2.5',
            '-f', 'lavfi', '-i', 'color=c=blue:s=120x214:r=10:d=2.5',
            '-f', 'lavfi', '-i', 'sine=frequency=440:duration=5',
            '-filter_complex', '[0:v][1:v]concat=n=2:v=1:a=0[v]', '-map', '[v]', '-map', '2:a',
            '-c:v', 'mpeg4', '-threads', '1', '-q:v', '5', '-c:a', 'aac', '-t', '5', str(cls.video)],
            check=True, capture_output=True)
        cls.silent = cls.root / 'silent.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(cls.video),
                        '-c:v', 'copy', '-an', str(cls.silent)], check=True, capture_output=True)
        cls.tiny = cls.root / 'tiny.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(cls.silent),
                        '-t', '0.2', '-c:v', 'copy', str(cls.tiny)], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def assert_strip(self, meta, width, height, count):
        probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
            'stream=width,height', '-of', 'json', meta['strip_image']], text=True))
        stream = probe['streams'][0]
        self.assertEqual((stream['width'], stream['height']), (width, height))
        self.assertEqual(len(meta['frame_timestamps']), count)
        self.assertFalse(list(Path(meta['strip_image']).parent.glob('.preflight-*')))

    def test_five_second_audio_and_known_cut(self):
        meta = prep.analyze_video(self.video, 'A synthetic challenge', 'game-promo', self.root / 'five')
        self.assertAlmostEqual(meta['duration_sec'], 5, delta=.1)
        self.assertTrue(meta['has_audio'])
        self.assertIsInstance(meta['first_1.5s_mean_db'], float)
        self.assertGreaterEqual(meta['scene_cuts_total'], 1)
        self.assertGreaterEqual(meta['scene_cuts_first_3s'], 1)
        self.assertAlmostEqual(meta['cuts_per_10s'], meta['scene_cuts_total'] * 2, delta=.1)
        self.assert_strip(meta, 1200, 426, 5)
        stored = json.loads((self.root / 'five' / 'five-second_preflight_meta.json').read_text())
        self.assertEqual(stored, meta)

    def test_eight_frame_forced_explainer(self):
        meta = prep.analyze_video(self.video, genre='culture-explainer', out_dir=self.root / 'eight')
        self.assert_strip(meta, 960, 852, 8)

    def test_video_without_audio(self):
        meta = prep.analyze_video(self.silent, genre='ugc-tool', out_dir=self.root / 'silent-out')
        self.assertFalse(meta['has_audio'])
        self.assertIsNone(meta['first_1.5s_mean_db'])
        self.assert_strip(meta, 1200, 426, 5)

    def test_subsecond_real_video(self):
        meta = prep.analyze_video(self.tiny, genre='general-short', out_dir=self.root / 'tiny-out')
        self.assert_strip(meta, 1200, 426, 5)
        self.assertLess(max(meta['frame_timestamps']), meta['duration_sec'])

    def test_corrupt_input_does_not_succeed(self):
        corrupt = self.root / 'broken.mp4'
        corrupt.write_bytes(b'not a video')
        with self.assertRaisesRegex(RuntimeError, 'ffprobe failed'):
            prep.analyze_video(corrupt, out_dir=self.root / 'bad')

    def test_cli_json_contract(self):
        proc = subprocess.run(['python3', '-B', str(Path(prep.__file__)), str(self.video),
                               'CLI title', '--out-dir', str(self.root / 'cli')],
                              capture_output=True, text=True, check=True)
        meta = json.loads(proc.stdout)
        self.assertEqual(meta['title'], 'CLI title')
        self.assertEqual(meta['genre'], 'game-promo')
        self.assertTrue(Path(meta['strip_image']).is_file())

    def test_failure_cleans_temporary_frames(self):
        original = prep.run_tool
        def fail_stack(command):
            if '-filter_complex' in command:
                raise RuntimeError('Injected stacking failure')
            return original(command)
        output = self.root / 'failed-stack'
        with patch.object(prep, 'run_tool', side_effect=fail_stack):
            with self.assertRaisesRegex(RuntimeError, 'Injected'):
                prep.analyze_video(self.video, out_dir=output)
        self.assertEqual(list(output.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
