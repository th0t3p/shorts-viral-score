# Shorts Viral Score

[English](README.md) · [简体中文](README.zh-CN.md)

**发前预测短视频播放量与爆款打分。** 这套 Agent Skill 面向 YouTube Shorts、TikTok 和 Reels，用本地 FFmpeg 分析和八位无创作记忆的模拟观众，检查开头、后程峰值和互动理由，给出 GO / TWEAK / REWORK 建议。

这里的“播放量预测”指相对播放潜力与发布风险判断。当前版本不输出精确播放量；爆款分来自明确的评分规则，还会检查后半段是否有峰值、观众有没有互动理由。

```text
视频
  -> 零 Token 本地抽取 5/8 帧 + 物理参数
  -> 8 位无记忆独立画像 Agent
  -> 留存评分 + 后程峰值 + 互动模拟
  -> GO / TWEAK / REWORK
```

“零 Token”只指本地 FFmpeg 预处理。后面的 Agent 评审会使用模型 Token；CLI 本身不会启动评委或打分。

## 输出演示

![Shorts Viral Score Example Output](assets/demo-output.svg)

以下是虚构演示，不是真实评审或播放量提升实验。五帧为示意图，未实际运行视频分析或独立评委。

CLI JSON（保留全部字段，本地路径已替换为相对路径）：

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

[查看完整报告的格式与推理](examples/sample-report.md)。该报告使用另一段虚构的 12 秒视频，互动数字与此处不同。

## 为什么要查后半段

有些视频开头能留人，后面却没有笑点、反转或新发现。看完也找不到点赞、关注或试用的理由。v3 评分看内容是否适合信息流；v4 再查后程峰值和互动。游戏、工具视频还要确认观众知道它能玩、能用，并看得见入口。

| 历史校准样本 | 维护者工作记录中的结果 |
|---|---|
| 12 个竞品账号、60 条 Shorts | GO 播放中位数 3,500，REWORK 为 796，相差约 **4.4 倍**。 |
| 22 支内部视频、YouTube + TikTok 双平台 | YouTube 均播 308.0 vs 58.1，约 **5.3 倍**；一次同游戏同日 A/B 的平台播放差为 14.3 倍和 30.5 倍。 |
| 9 个游戏频道、36 条高方差 Shorts | v3 与点赞率几乎无相关（rho −0.008），因此补上峰值与互动检查。 |
| 同一批游戏样本 | Peak ≥5 的点赞数中位数 194，Peak ≤2 为 60，约 **3.2 倍点赞数**。高分组记录的点赞率为 3.09%；没有数据支持“点赞率提升 3.2 倍”。 |

这些是维护者私有工作记录中的观察结果。仓库不含原始数据，外部无法据此独立复算，也不能把相关性当作因果或流量承诺。[完整数据口径与限制](SKILL.md#calibration-and-limits)。

## 安装

安装 Node.js 22.20+ 后，使用 [Skills CLI](https://skills.sh/docs)，按提示选择 Claude Code、OpenAI Codex、Antigravity 或 Cursor：

```sh
npx skills add th0t3p/shorts-viral-score
```

手动安装时，把整个仓库放入对应宿主支持的技能目录，保留 scripts、references 和 examples：Claude Code 常用 `.claude/skills/shorts-viral-score/`，Codex 用 `.agents/skills/shorts-viral-score/`，Antigravity 用 `.agents/skills/shorts-viral-score/`，Cursor 用 `.agents/skills/shorts-viral-score/`。路径参考[安装器当前文档](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)，版本间可能变化，优先用安装器。

然后说“预检一下这条视频”或“盲测一下这个开头”。安装成功不代表宿主支持独立子 Agent；不支持时，要改用全新的独立会话，不能让刚剪完片的 Agent 在原对话中自评。

## 本地脚本

需要 Python 3.9+、`ffmpeg` 和 `ffprobe`；不需 Python 第三方包或付费 API。macOS 可运行 `brew install ffmpeg`，Ubuntu/Debian 可运行 `sudo apt install ffmpeg`，Windows 安装 FFmpeg 后把 bin 目录加入 PATH。

在仓库或已安装技能目录中运行：

```sh
python3 scripts/shorts_preflight_prep.py clip.mp4 "你能找到吗？" --genre game-promo
python3 scripts/shorts_preflight_prep.py lesson.mp4 "为什么越努力越焦虑" --genre culture-explainer --out-dir review
python3 scripts/shorts_preflight_prep.py --help
```

默认在视频旁的 `_preflight/` 输出一张 JPEG 分镜图和一个 JSON，记录时长、首段音量、切镜与抽帧时间；同名结果会覆盖。JSON 包含本地路径，公开分享前要脱敏。

支持 `game-promo`、`ugc-tool`、`culture-explainer`、`general-short` 四类。快剪通常抽 5 帧，科普或超过 35 秒的视频抽 8 帧。`auto` 仅按时长猜测：≤35 秒归游戏，>35 秒归科普；工具、口播等请显式指定类型。脚本按顺序处理、限制 FFmpeg 线程，不上传视频。

## 报告怎么读

每位评委独立判断停留或划走，给去广告感、情绪反差、原生角标与循环、节奏推进各打 0–10 分。权重为 40% / 30% / 20% / 10%，即 `4*d2 + 3*d3 + 2*d6 + d4`。

总分 ≥70 为 GO 候选，45–<70 为 TWEAK，<45 为 REWORK。即使高分，只要模拟点赞 ≤1/8、后半段无真实峰值，或产品无人想点、入口不可达/被平台 UI 挡住，都降为 TWEAK。每份报告还要列出评论、收藏/转发、关注和试用意愿，每项写成 x/8，不当作真实转化率。

分镜图看不出全部运动、配音或抽帧间发生的峰值。证据不足时应标明不确定，必要时让新评委看对应原片。无法隔离创作记忆或无法查看图像时，只能出物理诊断，盲测状态为 INCOMPLETE，不能冒充 GO。GO 是编辑建议，不会自动发布。

## 从实际产品短视频中打磨

我们在为 [Meow.exe](https://meowexe.com/) 游戏和 [Qilin Quest](https://qilinquest.com/) 文化讲解做短视频时，逐步整理了这套流程。除了开头能不能留人，也想提前发现“看完没反应”的后半段。

两个首页在 2026-12-22 发布检查中均返回 HTTP 200。产品链接用于交代使用背景，不代表历史数据经过第三方验证。

## 测试

```sh
python3 -B -m unittest discover -s tests -v
```

标准入口含永久回归测试和真实 FFmpeg 测试：生成 5 秒带声音与已知切镜的视频，检查 5/8 帧、无声、极短片、坏文件与缺失工具等情况。临时媒体测试后清理，不进仓库。CI 安装 FFmpeg 后运行相同入口。

[技能正文](SKILL.md) · [公开结构参考](references/viral-patterns.md) · [更新记录](CHANGELOG.md) · [MIT 协议](LICENSE)
