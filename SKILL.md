---
name: imagen
description: General-purpose image generation and editing using Gemini Nano Banana 2 (Flash) and Nano Banana Pro. Triggers on "generate an image", "create a visual", "edit this photo", "make a logo", "product mockup", "style transfer", "nano banana", etc. Do NOT use for analyzing/reading existing images, ASCII art, Mermaid/code diagrams, or screenshot capture.
allowed-tools: Read, Bash
user-invocable: true
---

# imagen — General-Purpose Image Generation

Generate and edit images using Google's Nano Banana 2 (Gemini 3.1 Flash Image Preview) and Nano Banana Pro (Gemini 3 Pro Image Preview) models.

## Setup

Requires the `GEMINI_API_KEY` environment variable.

1. Get a free API key from [Google AI Studio](https://aistudio.google.com/)
2. Export in your shell profile (`~/.zshrc`):
   ```bash
   export GEMINI_API_KEY="your_key_here"
   ```
3. Restart your terminal or `source ~/.zshrc`

Python dependencies (install once):
```bash
pip install google-genai pillow
```

## Models

| Flag | Model | Best for |
|------|-------|----------|
| _(default)_ | Nano Banana 2 — `gemini-3.1-flash-image-preview` (Flash) | Fast generation, extended ratios (1:4, 4:1, 1:8, 8:1), 512px resolution, image search grounding |
| `--pro` | Nano Banana Pro — `gemini-3-pro-image-preview` (Pro) | Text-heavy images, complex reasoning, up to 6 object + 5 character reference images |

## Resolution & Aspect Ratio Reference

| Aspect Ratio | 1K | 2K | 4K |
|---|---|---|---|
| 1:1 | 1024x1024 | 2048x2048 | 4096x4096 |
| 16:9 | 1376x768 | 2752x1536 | 5504x3072 |
| 9:16 | 768x1376 | 1536x2752 | 3072x5504 |
| 3:2 | 1264x848 | 2528x1696 | 5056x3392 |
| 2:3 | 848x1264 | 1696x2528 | 3392x5056 |
| 3:4 | 896x1200 | 1792x2400 | 3584x4800 |
| 4:3 | 1200x896 | 2400x1792 | 4800x3584 |

- **512px** resolution is Flash-only (not available with `--pro`)
- **1:4, 4:1, 1:8, 8:1** ratios are Flash-only

## Workflow

### 1. Understand the request

Identify what the image should show. One image, one concept.

### 2. Choose the image type

Pick the category that best fits the request:

- **Photorealistic scene** — use camera language: lens, lighting, angle, depth of field
- **Stylized illustration** — name the style explicitly: kawaii, vector, watercolor, Art Deco, etc.
- **Text-heavy design** — logos, infographics, menus. Use `--pro` for better text rendering
- **Product mockup** — describe the lighting setup, surface material, and camera angle
- **Diagram / data visualization** — chart type, axes, key values. Use `--search` for real-time data
- **Photo edit** — describe what to change AND what to preserve
- **Style transfer** — name the target style, preserve original composition
- **Multi-image composition** — specify which element comes from which reference image

### 3. Build the prompt

Write a structured JSON object:

```json
{
  "directive": "Create/Edit/Generate...",
  "description": "Narrative paragraph describing the image in vivid prose...",
  "labels": ["optional", "text", "labels"],
  "accuracy": "optional constraints or requirements"
}
```

### 4. Prompting best practices

- **Describe narratively** — write flowing sentences, not keyword lists
- **Lead with the medium/style** — "A watercolor painting of..." or "A studio photograph of..."
- **Think like a photographer** for realistic scenes — specify lens (85mm, wide-angle), lighting (golden hour, three-point softbox), and shot type (close-up, aerial)
- **Specify text exactly** — include the exact words plus font style ("clean bold sans-serif", "elegant serif script")
- **Describe positively** — say what IS there, not what isn't. "An empty street at dawn" not "a street with no cars"
- **Layer complex scenes** — describe background first, then midground, then foreground
- **Give context and intent** — "a logo for a minimalist skincare brand" not just "minimalist logo"
- **250 words max** — vivid prose, not a spec sheet

### 5. Generate

Pipe the JSON into the script:

```bash
echo '<PROMPT_JSON>' | python3 ~/.claude/skills/imagen/scripts/generate.py --ratio 16:9 --output /absolute/path/to/image.png
```

### 6. Display and iterate

After generating, display the image using the Read tool and print the absolute file path on its own line (no trailing punctuation) so it is clickable in the terminal.

For edits, use `--edit` with the path to the existing image. Change one axis at a time.

## Flags

| Flag | Required | Description |
|---|---|---|
| `--ratio` | Yes | Aspect ratio (see table above) |
| `--output` | Yes | Save path (absolute, ending in `.png` or `.jpg`) |
| `--resolution` | No | `512px`, `1K` (default), `2K`, `4K` |
| `--pro` | No | Use Pro model for text-heavy or complex images |
| `--search` | No | Google Search + Image Search grounding (Flash gets image search; Pro gets web search only) |
| `--thinking` | No | Thinking level: `minimal` (default), `low`, `medium`, `high`. Flash only — Pro has always-on thinking that can't be configured |
| `--edit path` | No | Edit an existing image instead of generating from scratch |
| `--ref path` | No | Reference image(s) for consistency (repeatable, up to 14 total). Flash: up to 10 object + 4 character. Pro: up to 6 object + 5 character |

## Model-specific notes

**Flash** (default):
- Thinking is configurable (`minimal` through `high`). Higher thinking = better composition but slower.
- Supports Google Image Search grounding (exclusive to Flash) — the model can search for and reference real images.
- Extended aspect ratios (1:4, 4:1, 1:8, 8:1) and 512px resolution are Flash-only.
- Larger context window (128K input). Lower cost per image.

**Pro** (`--pro`):
- Thinking is always on and cannot be disabled or configured. The `--thinking` flag is ignored.
- Best text rendering (~75-80% accuracy across Latin, Chinese, Arabic, Cyrillic scripts).
- Only supports Google Web Search grounding (no image search).
- No free API tier. Higher cost per image (~2x Flash).
- Use for: logos with text, infographics, menus, any image where legible text matters.

**Both models:**
- All generated images include an invisible SynthID watermark (not configurable).
- One image per API call. No batch parameter.
- Resolution values must use uppercase `K` (e.g., `2K` not `2k`).

## Iteration guidance

- **Minor tweaks**: use `--edit` with the same output path
- **Include edit history** in the description when doing multi-round edits so context isn't lost
- **One axis at a time** — change color OR composition OR text, not all at once
- **Major failures**: start fresh with a new prompt rather than trying to fix a fundamentally wrong image
- **Style matching across images**: use `--ref` to pass previous images as reference
