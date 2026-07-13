---
name: local-text-to-speech
description: >
  Generate local WAV speech, sentence-timed SRT, and segment manifests with
  VoxCPM2 on the NVIDIA GPU. Use when the user asks for text-to-speech,
  narration, subtitle-ready voice tracks, voice design, or voice cloning
  without cloud APIs or ComfyUI.
---

# Local Text To Speech

Use the official VoxCPM2 CLI with the local ModelScope weights:

```powershell
& .agents\skills\local-text-to-speech\.venv\Scripts\python.exe -m voxcpm.cli design `
  --text "<text>" `
  --output "<absolute-output.wav>" `
  --model-path .agents\skills\local-text-to-speech\models\VoxCPM2 `
  --device cuda:0 `
  --local-files-only `
  --no-denoiser `
  --no-optimize
```

For shot-based video work, use the project entry instead of preparing files by hand:

```powershell
& .agents\skills\local-text-to-speech\.venv\Scripts\python.exe `
  .agents\skills\local-text-to-speech\scripts\synthesize_segments.py `
  --project "<absolute-video-project-directory>" `
  --gap-ms 200
```

Each `NN-分镜\分镜.md` must contain `## 旁白` and `## 字幕`. Leave `## 字幕` empty to reuse the narration automatically; add one untimed bullet per narration sentence only when custom display text is needed. The script reads every shot in numeric order, loads VoxCPM2 once, uses `assets\voices\default\reference.wav` for every sentence, writes one `旁白.wav` per shot, and replaces the subtitle section with exact local WAV times. It creates no per-shot SRT, timing JSON, or sentence-audio directory. The video finalizer later creates one temporary global SRT from these MD timings. Never invoke independent voice design per shot.

Keep reusable voice profiles and voice-selection samples under this Skill's `assets\voices\`; never copy them into a video project. For standalone TTS, require an explicit output directory. Add `--control "<voice description>"` for a designed voice.

For narration with known source text, generate one sentence at a time through the official VoxCPM2 `batch` command, which loads the model once. The wrapper uses `assets/voices/default/reference.wav` for every sentence unless `--reference-audio` overrides it, preventing independent voice-design drift. It measures each WAV, inserts the requested fixed gap, joins the audio, and writes matching SRT and timing JSON:

```powershell
& .agents\skills\local-text-to-speech\.venv\Scripts\python.exe `
  .agents\skills\local-text-to-speech\scripts\synthesize_segments.py `
  --text-file "<absolute-script.txt>" `
  --output "<absolute-narration.wav>" `
  --gap-ms 200
```

The generic standalone wrapper produces `<name>.wav`, `<name>.srt`, `<name>.segments.json`, and sentence WAVs under `<name>_segments/`. Do not use those standalone sidecars for a shot project. Do not run ASR or Forced Aligner when the narration was synthesized from the same known text; use them only for existing recordings or word-level timing.

Check the model, runtime, reference voice, CUDA device, and free VRAM through the same stable entry before production:

```powershell
& .agents\skills\local-text-to-speech\.venv\Scripts\python.exe `
  .agents\skills\local-text-to-speech\scripts\synthesize_segments.py --doctor
```

The doctor requires at least `8192 MiB` of free VRAM. The production entry repeats this check and refuses to load VoxCPM2 below that threshold. If ComfyUI is the identified GPU owner, stop the local ComfyUI process before production and do not restore it automatically afterward.

Never alter `--gap-ms`, playback speed, text, or generated samples to force a target duration. Report a duration mismatch and wait for a revised brief. Use one fixed reference clip for every sentence in a narration.

For voice cloning, replace `design` with `clone` and add `--reference-audio "<absolute-reference.wav>"`. For highest similarity, also pass `--prompt-audio`, `--prompt-text`, and `--reference-audio` using the same clean reference clip.

Do not restore ComfyUI automatically. Check free VRAM first and report the blocking process to the calling workflow. Never use an online model id or Hugging Face fallback.

Validate the deterministic wrapper with:

```powershell
& .agents\skills\local-text-to-speech\.venv\Scripts\python.exe .agents\skills\local-text-to-speech\scripts\synthesize_segments.py --self-test
```

