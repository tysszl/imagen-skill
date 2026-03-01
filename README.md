# imagen

A Claude Code skill for generating and editing images using Google's Nano Banana 2 (Gemini 3.1 Flash Image Preview) and Nano Banana Pro (Gemini 3 Pro Image Preview).

## Install

1. Clone into your Claude Code skills directory:

```bash
git clone https://github.com/tysszl/imagen-skill.git ~/.claude/skills/imagen
```

2. Get a free Gemini API key from [Google AI Studio](https://aistudio.google.com/) and add it to your shell profile:

```bash
echo 'export GEMINI_API_KEY="your_key_here"' >> ~/.zshrc
source ~/.zshrc
```

3. Install Python dependencies:

```bash
pip install google-genai pillow
```

## Usage

In Claude Code, use `/imagen` or just ask it to generate an image:

- "Generate a watercolor painting of a mountain lake at sunset"
- "Create a logo for a coffee shop called Brewhaus"
- "Edit this photo to remove the background"

## Models

| Default | Flag | Best for |
|---------|------|----------|
| Nano Banana 2 (Flash) | _(none)_ | Fast generation, extended ratios, image search grounding |
| Nano Banana Pro | `--pro` | Text-heavy images, complex reasoning |

## Update

```bash
cd ~/.claude/skills/imagen && git pull
```
