#!/usr/bin/env python3
"""Generate or edit an image from a JSON prompt specification.

Usage (generate):
    echo '{"directive": "...", "description": "...", "labels": [...], "accuracy": "..."}' | python3 generate.py --ratio 16:9 --output path/to/image.png
    echo '{"directive": "...", "description": "..."}' | python3 generate.py --ratio 3:4 --output path/to/image.png --search --thinking high

Usage (edit existing image):
    echo '{"directive": "...", ...}' | python3 generate.py --ratio 16:9 --output path/to/image.png --edit path/to/source.png

Usage (with reference images):
    echo '{"directive": "...", ...}' | python3 generate.py --ratio 16:9 --output path/to/image.png --ref style1.png --ref style2.png

Reads a JSON prompt object from stdin, calls Nano Banana 2
(gemini-3.1-flash-image-preview) or Nano Banana Pro (gemini-3-pro-image-preview),
saves the image, and prints the file path on success.
"""

import argparse
import json
import os
import sys

VALID_RATIOS = [
    "1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4",
    "9:16", "16:9", "21:9",
    # AIDEV-NOTE: Extended ratios below are Flash-only (not supported by Pro model)
    "1:4", "4:1", "1:8", "8:1",
]

VALID_RESOLUTIONS = ["512px", "1K", "2K", "4K"]

MODEL_FLASH = "gemini-3.1-flash-image-preview"
MODEL_PRO = "gemini-3-pro-image-preview"


def load_image_bytes(path):
    """Load an image file and return (bytes, mime_type)."""
    ext = os.path.splitext(path)[1].lower()
    mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
    mime_type = mime_map.get(ext, "image/png")
    with open(path, "rb") as f:
        return f.read(), mime_type


def main():
    parser = argparse.ArgumentParser(description="Generate an image from a JSON prompt on stdin.")
    parser.add_argument("--ratio", required=True, choices=VALID_RATIOS, help="Aspect ratio for the image")
    parser.add_argument("--output", required=True, help="Output file path (e.g. images/photo.png)")
    parser.add_argument("--search", action="store_true", help="Enable Google Search + Image Search grounding")
    # AIDEV-NOTE: All four thinking levels are valid for Flash. Pro ignores this flag entirely.
    parser.add_argument("--thinking", choices=["minimal", "low", "medium", "high"], default="minimal", help="Thinking level (default: minimal, Flash only)")
    parser.add_argument("--resolution", choices=VALID_RESOLUTIONS, default="1K", help="Output resolution (default: 1K)")
    parser.add_argument("--edit", metavar="IMAGE_PATH", help="Path to an existing image to edit (multi-turn edit mode)")
    parser.add_argument("--ref", metavar="IMAGE_PATH", action="append", help="Reference image(s) for style/object consistency (can repeat, up to 14)")
    parser.add_argument("--pro", action="store_true", help="Use Gemini 3 Pro Image Preview (better for text-heavy images)")
    args = parser.parse_args()

    # AIDEV-NOTE: 512px resolution and extended ratios (1:4, 4:1, 1:8, 8:1) are Flash-only.
    # Using them with --pro will cause an API error.
    if args.pro and args.resolution == "512px":
        print("ERROR: 512px resolution is only available on the Flash model (remove --pro).", file=sys.stderr)
        sys.exit(1)
    if args.pro and args.ratio in ("1:4", "4:1", "1:8", "8:1"):
        print(f"ERROR: {args.ratio} aspect ratio is only available on the Flash model (remove --pro).", file=sys.stderr)
        sys.exit(1)

    # Read JSON prompt from stdin
    raw = sys.stdin.read().strip()
    if not raw:
        print("ERROR: No JSON prompt provided on stdin.", file=sys.stderr)
        sys.exit(1)

    try:
        prompt_obj = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON on stdin: {e}", file=sys.stderr)
        sys.exit(1)

    # Validate required fields
    required_fields = ["directive", "description"]
    missing = [f for f in required_fields if f not in prompt_obj]
    if missing:
        print(f"ERROR: Missing required fields in prompt: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)

    # AIDEV-NOTE: Both Flash and Pro support up to 14 total reference images,
    # but with different splits: Flash = 10 object + 4 character, Pro = 6 object + 5 character.
    # We validate the total here; the API enforces the per-type limits.
    if args.ref and len(args.ref) > 14:
        print("ERROR: Maximum 14 reference images allowed.", file=sys.stderr)
        sys.exit(1)

    # Check API key
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    # Ensure output directory exists
    output_dir = os.path.dirname(args.output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Generate
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    model = MODEL_PRO if args.pro else MODEL_FLASH

    # AIDEV-NOTE: Assemble narrative prose from JSON fields instead of dumping raw JSON.
    # Gemini produces better images from natural language than from structured specifications.
    prompt_parts = [prompt_obj["directive"] + "."]
    prompt_parts.append("")
    prompt_parts.append(prompt_obj["description"])

    labels = prompt_obj.get("labels", [])
    if labels:
        quoted = ", ".join(f'"{l}"' for l in labels)
        prompt_parts.append("")
        prompt_parts.append(f"Include these text labels in clean sans-serif type: {quoted}")

    accuracy = prompt_obj.get("accuracy", "")
    if accuracy:
        prompt_parts.append("")
        prompt_parts.append(f"Important constraint: {accuracy}")

    prompt_text = "\n".join(prompt_parts)

    # Build contents — text prompt, optional edit image, optional reference images
    contents = []

    if args.ref:
        for ref_path in args.ref:
            if not os.path.exists(ref_path):
                print(f"ERROR: Reference image not found: {ref_path}", file=sys.stderr)
                sys.exit(1)
            img_bytes, mime = load_image_bytes(ref_path)
            contents.append(types.Part.from_bytes(data=img_bytes, mime_type=mime))
        contents.append(f"Use the above reference image(s) for visual consistency.\n\n{prompt_text}")
    elif args.edit:
        if not os.path.exists(args.edit):
            print(f"ERROR: Edit source image not found: {args.edit}", file=sys.stderr)
            sys.exit(1)
        img_bytes, mime = load_image_bytes(args.edit)
        contents.append(types.Part.from_bytes(data=img_bytes, mime_type=mime))
        contents.append(f"Edit the above image:\n\n{prompt_text}")
    else:
        contents.append(prompt_text)

    # Build config
    # AIDEV-NOTE: Thinking config is only supported on Flash, not Pro.
    config_kwargs = {
        "response_modalities": ["TEXT", "IMAGE"],
        "image_config": types.ImageConfig(
            aspect_ratio=args.ratio,
            image_size=args.resolution,
        ),
    }
    if not args.pro:
        config_kwargs["thinking_config"] = types.ThinkingConfig(
            thinking_level=args.thinking.capitalize(),
        )

    # Add Google Search + Image Search grounding if requested
    # AIDEV-NOTE: Image search grounding is only available on gemini-3.1-flash-image-preview.
    # Pro model supports basic web search only.
    if args.search:
        if args.pro:
            config_kwargs["tools"] = [types.Tool(google_search=types.GoogleSearch())]
        else:
            config_kwargs["tools"] = [
                types.Tool(google_search=types.GoogleSearch(
                    search_types=types.SearchTypes(
                        web_search=types.WebSearch(),
                        image_search=types.ImageSearch(),
                    )
                ))
            ]

    config = types.GenerateContentConfig(**config_kwargs)

    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=config,
    )

    # AIDEV-NOTE: Guard against empty responses — safety filters or API errors can
    # return candidates with no content/parts. Check before iterating.
    candidate = response.candidates[0] if response.candidates else None
    parts = []
    if candidate and candidate.content and candidate.content.parts:
        parts = candidate.content.parts
    elif candidate:
        reason = getattr(candidate, "finish_reason", "unknown")
        print(f"ERROR: Gemini returned no content (finish_reason: {reason}).", file=sys.stderr)
        sys.exit(1)
    else:
        print("ERROR: Gemini returned no candidates.", file=sys.stderr)
        sys.exit(1)

    # Extract and save image (skip thought images)
    # AIDEV-NOTE: Gemini returns JPEG by default regardless of output extension.
    # If the output path is .png, convert the image to actual PNG format to avoid
    # a JPEG file masquerading with a .png extension.
    image_saved = False
    for part in parts:
        if hasattr(part, "thought") and part.thought:
            continue
        if part.inline_data is not None:
            mime = getattr(part.inline_data, "mime_type", "") or ""
            if args.output.lower().endswith(".png") and "jpeg" in mime.lower():
                from PIL import Image
                import io
                img = Image.open(io.BytesIO(part.inline_data.data))
                img.save(args.output, format="PNG")
            else:
                with open(args.output, "wb") as f:
                    f.write(part.inline_data.data)
            image_saved = True
            break

    if not image_saved:
        print("ERROR: Gemini response contained no image data.", file=sys.stderr)
        for part in parts:
            if hasattr(part, "thought") and part.thought:
                continue
            if part.text:
                print(f"Model response: {part.text}", file=sys.stderr)
        sys.exit(1)

    print(args.output)


if __name__ == "__main__":
    main()
