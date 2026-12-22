# Shorts Viral Score

[English](README.md) · [简体中文](README.zh-CN.md)

**Predict your YouTube Shorts, TikTok & Reels views and viral score before publishing.** An Agent Skill for short-video growth diagnostics: local FFmpeg retention analysis, eight fresh viewer personas, and GO / TWEAK / REWORK release gates.

View prediction here means relative view potential and editorial risk. This release does not estimate an absolute view count; the viral score is a rubric-based assessment with a later-peak and engagement check.

```text
Video
  -> Zero-Token 5/8-Frame Strip + Physical Diagnostics
  -> 8 Stateless Persona Agents
  -> Retention + Late Peak + Engagement Checks
  -> GO / TWEAK / REWORK
```

“Zero-token” applies to FFmpeg preprocessing only. The reviewer agents use model tokens. The CLI makes evidence; your agent host runs the panel.

## Example Output

![Shorts Viral Score Example Output](assets/demo-output.svg)

Illustrative worked example: fictional inputs and judgments, not a real review or measured lift. The five frames are schematic; no video or reviewer agents were run to make this demo.

CLI JSON (all fields shown; local paths replaced with relative placeholders):

```json
{
  "mp4_path": "clip.mp4",
  "title": "Find the hidden target",
  "genre": "game-promo",
  "layout": "1x5",
  "strip_image": "_preflight/clip_preflight_1x5.jpg",
  "duration_sec": 14.2,
  "has_audio": true,
  "first_1.5s_mean_db": -14.8,
  "first_1.5s_max_db": -2.1,
  "scene_cuts_total": 9,
  "scene_cuts_first_3s": 3,
  "cuts_per_10s": 6.34,
  "frame_timestamps": [
    0.0,
    0.8,
    1.5,
    7.1,
    13.2
  ]
}
```

```text
# Agent-host output (illustrative format; the CLI does not run reviewers)
# Dimensions: d2/d3/d6/d4. S=Stay L=Like C=Comment V=Save F=Follow K=Click
Persona                   Dimensions  Score Peak S L C V F K
fast_genz                 8/8/7/8        78    7  Y Y Y - - Y
ad_skeptic                7/8/7/8        74    6  - - - - - -
silent_scroller           8/8/8/8        80    7  Y Y - Y - Y
pet_lover                 9/8/9/8        86    8  Y Y Y - Y Y
casual_gamer              9/9/9/9        90    9  Y Y Y Y Y Y
curiosity_seeker          8/9/9/7        84    8  Y Y Y Y - Y
holiday_or_trend_viewer   8/8/8/8        80    6  Y - - - Y -
algo_editor               8/7/8/7        76    7  Y - - - Y -
Before: REWORK 38/100 | d2/d3/d6/d4 = 3.000/4.625/4.125/3.875
        Peak 1.5/10; no later peak | Stay 2/8; Like 1/8; others 0/8
After:  GO 81/100 | d2/d3/d6/d4 = 8.125/8.125/8.125/7.875
        Peak 7.25/10; reveal at 8.4s; entry assumed verified
Stay 7/8 · Like 5/8 · Comment 4/8 · Save 3/8 · Follow 4/8 · Click 5/8
# Save is separate from Share; the full review also records Save/Share union.
# GO assumes motion/entry checks. Simulated intent is not measured conversion.
```

[Full report format and reasoning](examples/sample-report.md). That separate 12-second fictional scenario uses different engagement counts.

## Why two tracks?

A strong opening can still lead to a flat second half, no likes and no product interest. v3 scores feed-native retention; v4 checks the later peak and simulates likes, comments, saves/shares, follows and clicks/play intent. Product clips also need a visible, usable entry outside platform UI overlays.

| Historical calibration | Source-reported observation |
|---|---|
| 60 competitor Shorts, 12 accounts | GO median views 3,500 vs REWORK 796: **4.4×**. |
| 22 internal videos, YouTube + TikTok | YouTube mean views 308.0 vs 58.1: **5.3×**; one same-day game A/B had 14.3× YouTube and 30.5× TikTok view differences. |
| 36 game Shorts, 9 channels | v3 was essentially uncorrelated with like rate (rho −0.008), prompting the peak/engagement checks. |
| Same game corpus | Peak ≥5 median likes 194 vs Peak ≤2 median likes 60: **3.2× like count**. The high group's reported like rate was 3.09%; a 3.2× like-rate ratio is not established. |

These are maintainer-reported observational results from private working records, not independently reproduced benchmarks. Raw datasets are not included. They do not establish causation or promise reach. [Full calibration details and limits](SKILL.md#calibration-and-limits).

## Install

With Node.js 22.20+ installed, use the [Skills CLI](https://skills.sh/docs) and choose your host when prompted:

```sh
npx skills add th0t3p/shorts-viral-score
```

The same command supports Claude Code, OpenAI Codex, Antigravity and Cursor. Skill discovery does not guarantee a host can launch isolated reviewers; [the isolation protocol](SKILL.md#non-negotiable-fresh-reviewers-with-no-creation-memory) explains the fallback to fresh sessions. No specific private agent-tool name is required.

For a project-local manual install, copy the complete repository (including scripts and references) into the host's supported skill directory:

| Host | Typical project location |
|---|---|
| Claude Code | `.claude/skills/shorts-viral-score/` |
| OpenAI Codex | `.agents/skills/shorts-viral-score/` |
| Antigravity | `.agents/skills/shorts-viral-score/` |
| Cursor | `.agents/skills/shorts-viral-score/` |

Paths follow the current [installer agent directory](https://github.com/vercel-labs/skills/blob/main/docs/agents.md); they may vary by host version, so prefer the installer. Ask: “Blind-review this short before publishing” or “预检一下这条视频”.

## Run the local CLI

Install Python 3.9+ and FFmpeg (both `ffmpeg` and `ffprobe` on PATH). No Python dependencies, API keys or paid service required.

```sh
# macOS
brew install ffmpeg
# Ubuntu / Debian
sudo apt install ffmpeg
# Windows: install FFmpeg and add its bin directory to PATH.
```

From a checkout or the installed skill directory:

```sh
python3 scripts/shorts_preflight_prep.py clip.mp4 "Can you find it?" --genre game-promo
python3 scripts/shorts_preflight_prep.py lesson.mp4 "Why trying harder backfires" --genre culture-explainer --out-dir review
python3 scripts/shorts_preflight_prep.py --help
```

Default output is `_preflight/` beside the video: one JPEG contact sheet and a JSON file containing duration, scene cuts, opening volume and sampled timestamps. Same-name outputs are replaced. Runtime JSON includes local paths, so redact it before public sharing.

| Route | Evidence layout |
|---|---|
| `game-promo`, `ugc-tool` | Five frames for a fast opening/result/reveal check. |
| `culture-explainer` | Eight frames to inspect the opening and middle progression. |
| `general-short` | Five frames at ≤35s, eight above 35s. |
| `auto` | Duration heuristic only: game-promo at ≤35s, culture-explainer above. Override when needed. |

All videos above 35s use eight frames. Extraction is sequential with bounded FFmpeg threads. Nothing is uploaded by the script. A contact sheet cannot establish motion, voice quality or a peak between samples: reviewers must name uncertainty and inspect the original segment when needed.

## What the review returns

- Eight separate stay/swipe judgments with timestamp evidence and four 0–10 dimensions.
- v3 score: `4*d2 + 3*d3 + 2*d6 + d4` (low ad feel 40%, emotion/contrast 30%, native branding/loop 20%, progression 10%).
- Peak Check, plus Like / Comment / Save+Share / Follow / Click+Play counts out of eight.
- GO at ≥70, TWEAK at 45–<70, REWORK below 45. GO downgrades to TWEAK for ≤1 like, no later peak, or a broken/hidden product entry or zero click intent.
- Concrete edits and a fresh blind rerun after changes.

The creator's current chat must not score its own work. If fresh reviewers or image access are unavailable, the result is INCOMPLETE with physical diagnostics only. Simulated viewers are editorial aids, not real audience conversion rates. GO does not automatically publish anything.

## Built & Battle-Tested In Production

We developed this workflow while making short videos for our independent products, including [Meow.exe](https://meowexe.com/) games and [Qilin Quest](https://qilinquest.com/) cultural explainers. Iterating on the opening was useful; checking what happened after the opening made the reviews more useful still.

Both linked homepages returned HTTP 200 in the release check on 2026-12-22. These product links provide context, not independent validation of the calibration data.

## Development

```sh
python3 -B -m unittest discover -s tests -v
```

The standard test entry runs unit regressions and real FFmpeg integration tests, generating a five-second synthetic video with audio and a known cut. It also covers silent and sub-second inputs, five/eight-frame modes, corrupt inputs and missing tools. Temporary media are deleted after testing. CI installs FFmpeg and runs the same entry; no generated media are committed.

[Public reference patterns](references/viral-patterns.md) · [Skill instructions](SKILL.md) · [Changelog](CHANGELOG.md) · [MIT License](LICENSE)
