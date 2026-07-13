# Infinite Video Skills

> 把口播稿变成可复查的分镜、旁白、字幕、HTML 动画和最终 MP4，而不是把整条视频塞进一个不可维护的脚本。
>
> Turn narration into reviewable shots, voice, subtitles, HTML motion, and a verified MP4.

[![Stars](https://img.shields.io/github/stars/ggl111/infinite-video-skills)](https://github.com/ggl111/infinite-video-skills/stargazers)
[![Forks](https://img.shields.io/github/forks/ggl111/infinite-video-skills)](https://github.com/ggl111/infinite-video-skills/forks)
[![Issues](https://img.shields.io/github/issues/ggl111/infinite-video-skills)](https://github.com/ggl111/infinite-video-skills/issues)
[![Last commit](https://img.shields.io/github/last-commit/ggl111/infinite-video-skills)](https://github.com/ggl111/infinite-video-skills/commits/main)
[![License](https://img.shields.io/github/license/ggl111/infinite-video-skills)](LICENSE)

```bash
npx skills add ggl111/infinite-video-skills
```

## 中文

这是一组面向 Windows 本地视频生产的 Agent Skills。主 Skill 负责拆分和调度，7 个专用 Skill 分别处理配音、转写、网页分镜、HyperFrames 渲染、FFmpeg 验证、在线素材获取和 Python 图像处理。

实际成片目录保持简单：

```text
视频项目/
├─ 00-文案与制作.md
├─ 01-分镜/
│  ├─ 分镜.md
│  ├─ 旁白.wav
│  └─ 画面.html
└─ 99-最终合成/
   └─ 最终视频.mp4
```

### 包含的 Skill

| Skill | 用途 |
| --- | --- |
| `local-video-production` | 总调度、分镜契约、时间线和最终交付 |
| `local-text-to-speech` | VoxCPM2 本地旁白与句级时间戳 |
| `local-speech-to-text` | Qwen3-ASR 转写与强制对齐字幕 |
| `open-video-web-stage` | HTML/CSS/JS 分镜制作与校验 |
| `hyperframes-video` | HyperFrames 检查、渲染和合成适配 |
| `open-video-ffmpeg` | 探测、转码、全量解码和成片验证 |
| `open-video-ytdlp` | 在获得授权时读取或下载在线媒体 |
| `open-video-python` | 接触表、帧处理和媒体分析 |

### 安装

1. 安装 Skill：

   ```bash
   npx skills add ggl111/infinite-video-skills
   ```

2. 确认可发现 8 个 Skill：

   ```bash
   npx skills add ggl111/infinite-video-skills --list
   ```

3. 按需准备运行环境。仓库不包含大模型、虚拟环境、私人声音或二进制 runtime：

   - [ ] Node.js 22+：`node --version`
   - [ ] Python 3.11+：`python --version`
   - [ ] FFmpeg / ffprobe：`ffmpeg -version`
   - [ ] Chrome：`chrome --version`，或设置 `HYPERFRAMES_BROWSER_PATH`
   - [ ] yt-dlp（仅在线素材）：`yt-dlp --version`
   - [ ] NVIDIA CUDA GPU（仅本地 TTS / ASR）

4. 使用 HyperFrames 时，在已安装的 `hyperframes-video` Skill 内准备 npm runtime：

   ```powershell
   npm install --prefix runtime hyperframes@0.7.54
   ```

5. 使用 TTS / ASR 时，把对应模型放到 Skill 的 `models/`，建立 `.venv`，并自行提供有权使用的参考声音。模型和声音文件会被 `.gitignore` 排除。

### 你可以这样说

- “把这篇口播稿做成 16:9 动画视频，先给我确认文案和分镜。”
- “转写这个本地视频，输出带时间轴的 SRT。”
- “检查这个 MP4 的音视频流，完整解码后抽一张验证帧。”

### 限制与安全

- 默认面向 Windows PowerShell；macOS/Linux 需要替换 PowerShell 入口。
- TTS 和 ASR 运行时未自动安装，因为模型体积、CUDA 版本和许可条件各不相同。
- 只下载你有权使用的在线媒体；不要把 API Key、私人声音或未授权素材提交到仓库。
- 本仓库 MIT 许可不覆盖第三方模型、FFmpeg、Chrome、HyperFrames 或 GSAP；详见 [NOTICE.md](NOTICE.md)。

### Troubleshooting

| 问题 | 解决方法 |
| --- | --- |
| `No valid skills found` | 拉取最新仓库，确认 `SKILL.md` frontmatter 未被修改 |
| `Missing HyperFrames CLI` | 在 `hyperframes-video` Skill 目录运行上面的 npm 安装命令 |
| `FFmpeg runtime is missing` | 把 `ffmpeg` 与 `ffprobe` 加入 PATH，或放入 `open-video-ffmpeg/runtime/bin` |
| TTS / ASR 报模型不存在 | 按对应 `SKILL.md` 准备 `.venv` 和 `models/`；模型不会随 Git 仓库分发 |
| Chrome 找不到 | 设置 `HYPERFRAMES_BROWSER_PATH` 为 Chrome 可执行文件的绝对路径 |

## English

This Windows-first pack separates local video production into eight installable Agent Skills: orchestration, VoxCPM2 narration, Qwen3-ASR transcription, HTML scene authoring, HyperFrames rendering, FFmpeg verification, permitted yt-dlp intake, and Python frame processing.

Install and inspect:

```bash
npx skills add ggl111/infinite-video-skills
npx skills add ggl111/infinite-video-skills --list
```

Large models, virtual environments, private voice samples, and binary runtimes are intentionally excluded. Read the Chinese setup checklist above and each installed `SKILL.md` before enabling GPU or download workflows.

## License

Original code and documentation are MIT licensed. Third-party components retain their own licenses; see [NOTICE.md](NOTICE.md).
