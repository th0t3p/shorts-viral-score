# shorts-viral-score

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

[See the sample report: 🔴 REWORK 38/100 → 🟢 GO 81/100](examples/sample-report.md). It is an explicitly fictional worked example, with all eight judgments and arithmetic visible.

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
