#!/usr/bin/env python3
"""Extract 5/8 contact-sheet frames, hook volume, and scene-cut statistics locally.

Requires Python 3.9+, ffmpeg and ffprobe on PATH; no Python packages or API calls.
The 1x5 label denotes one row of five images. The 4x2 label is four columns,
two rows. A contact sheet is evidence for a reviewer, not a video-quality score.
"""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

GENRES = ('auto', 'game-promo', 'ugc-tool', 'culture-explainer', 'general-short')


def require_tools():
    missing = [name for name in ('ffmpeg', 'ffprobe') if not shutil.which(name)]
    if missing:
        raise RuntimeError('Missing required tool(s): ' + ', '.join(missing) +
                           '. Install FFmpeg (includes ffprobe), then put both on PATH. '
                           'macOS: brew install ffmpeg; Ubuntu/Debian: sudo apt install ffmpeg; '
                           'Windows: install FFmpeg and add its bin directory to PATH.')


def run_tool(command):
    # Bound local CPU use. Operations are sequential; no network or model calls.
    if command[0] == 'ffmpeg':
        command = [command[0], '-nostdin', '-threads', '1', '-filter_threads', '1',
                   '-filter_complex_threads', '1'] + command[1:]
    try:
        return subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        # Avoid echoing input paths or the full command into downstream reports.
        raise RuntimeError(command[0] + ' failed; check that the input is a readable, '
                           'decodable video and the output directory is writable.') from exc


def sample_plan(duration, genre):
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Video duration must be finite and greater than zero.')
    if genre not in GENRES:
        raise ValueError('Unknown genre: ' + genre)
    resolved = ('culture-explainer' if duration > 35 else 'game-promo') if genre == 'auto' else genre
    grid = resolved == 'culture-explainer' or duration > 35
    if grid:
        times = [0.0, min(1.5, duration * .05), min(3.0, duration * .10),
                 duration * .18, duration * .36, duration * .56, duration * .78,
                 max(1.0, duration - 2.0)]
    else:
        times = [0.0, .8, 1.5, duration * .5, max(.5, duration - 1.0)]
    # Sub-second videos must not seek past their last decodable frame. Very short
    # clips may legitimately repeat a frame; timestamps expose that limitation.
    last = max(0.0, duration - .1)
    times = [round(min(t, last), 4) for t in times]
    window = '3.0' if resolved in ('culture-explainer', 'general-short') and duration > 35 else '1.5'
    return resolved, '4x2' if grid else '1x5', times, window


def parse_volume(stderr, field):
    match = re.search(field + r':\s*(-?inf|[-\d.]+)\s*dB', stderr)
    if not match:
        return None
    value = float(match.group(1))
    # JSON must remain standards-compliant for a silent audio stream (-inf).
    return value if math.isfinite(value) else None


def analyze_video(mp4_path, title='', genre='auto', out_dir=None):
    source = Path(mp4_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError('Input video does not exist or is not a regular file.')
    require_tools()
    try:
        probe = json.loads(run_tool(['ffprobe', '-v', 'error', '-show_entries',
            'format=duration:stream=width,height,codec_type', '-of', 'json', str(source)]).stdout)
        duration = float(probe['format']['duration'])
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError('Could not read a valid video duration from ffprobe.') from exc
    if not any(s.get('codec_type') == 'video' for s in probe.get('streams', [])):
        raise ValueError('Input has no video stream.')
    resolved, layout, times, window = sample_plan(duration, genre)
    audio = any(s.get('codec_type') == 'audio' for s in probe.get('streams', []))
    output = Path(out_dir).expanduser().resolve() if out_dir else source.parent / '_preflight'
    output.mkdir(parents=True, exist_ok=True)
    mean_db = max_db = None
    if audio:
        volume = run_tool(['ffmpeg', '-v', 'info', '-t', window, '-i', str(source),
                          '-vn', '-af', 'volumedetect', '-f', 'null', '-']).stderr
        mean_db = parse_volume(volume, 'mean_volume')
        max_db = parse_volume(volume, 'max_volume')
    scene = run_tool(['ffmpeg', '-v', 'info', '-i', str(source), '-an', '-vf',
                      "select='gt(scene,0.22)',showinfo", '-f', 'null', '-']).stderr
    cuts = [float(t) for t in re.findall(r'pts_time:([\d.]+)', scene)]
    strip = output / f'{source.stem}_preflight_{layout}.jpg'
    with tempfile.TemporaryDirectory(prefix='.preflight-', dir=output) as scratch:
        frames = []
        for index, timestamp in enumerate(times):
            frame = Path(scratch) / f'{index}.jpg'
            run_tool(['ffmpeg', '-y', '-v', 'error', '-ss', str(timestamp), '-i', str(source),
                      '-frames:v', '1', '-vf',
                      'scale=240:426:force_original_aspect_ratio=decrease,pad=240:426:(ow-iw)/2:(oh-ih)/2,format=yuvj420p',
                      '-threads', '1', '-q:v', '4', str(frame)])
            if not frame.is_file():
                raise RuntimeError('No frame decoded at a requested timestamp.')
            frames.append(frame)
        command = ['ffmpeg', '-y', '-v', 'error']
        for frame in frames:
            command += ['-i', str(frame)]
        graph = ('[0:v][1:v][2:v][3:v]hstack=inputs=4[top];'
                 '[4:v][5:v][6:v][7:v]hstack=inputs=4[bot];'
                 '[top][bot]vstack=inputs=2,format=yuvj420p') if layout == '4x2' else 'hstack=inputs=5,format=yuvj420p'
        staged = Path(scratch) / 'strip.jpg'
        run_tool(command + ['-filter_complex', graph, '-frames:v', '1',
                            '-threads', '1', '-q:v', '4', str(staged)])
        os.replace(staged, strip)
    meta = {
        'mp4_path': str(source), 'title': title, 'genre': resolved, 'layout': layout,
        'strip_image': str(strip), 'duration_sec': round(duration, 4), 'has_audio': audio,
        f'first_{window}s_mean_db': mean_db, f'first_{window}s_max_db': max_db,
        'scene_cuts_total': len(cuts), 'scene_cuts_first_3s': sum(t <= 3 for t in cuts),
        'cuts_per_10s': round(len(cuts) / max(.1, duration / 10), 2),
        'frame_timestamps': times,
    }
    # Runtime JSON contains local input/output paths. Share a redacted copy when needed.
    destination = output / f'{source.stem}_preflight_meta.json'
    destination.write_text(json.dumps(meta, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
    return meta


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='Example: python3 scripts/shorts_preflight_prep.py clip.mp4 "Find it in 3 seconds" --genre game-promo --out-dir review')
    parser.add_argument('mp4_path', help='Input video file (relative or absolute path).')
    parser.add_argument('title', nargs='?', default='', help='Proposed publishing title; forwarded unchanged to the panel.')
    parser.add_argument('--genre', default='auto', choices=GENRES,
                        help='auto uses duration only: >35s explainer, otherwise game-promo; override for other content.')
    parser.add_argument('--out-dir', default=None, help='Output directory (default: _preflight next to input). Existing same-name outputs are replaced.')
    args = parser.parse_args(argv)
    try:
        meta = analyze_video(args.mp4_path, args.title, args.genre, args.out_dir)
    except (OSError, RuntimeError, ValueError) as exc:
        print('Error: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(meta, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
