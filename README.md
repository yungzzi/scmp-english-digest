# `scmp-english-digest` Skill

Turn any **South China Morning Post (SCMP)** (or similar English news) article screenshot or pasted text into a print-ready A4 bilingual PDF modeled after *《英语文摘》* (*English Digest*).

## What's Inside

- `SKILL.md` — Step-by-step instructions for AI agents.
- `resources/template.html` — Reusable A4 magazine HTML/CSS template (alternating odd/even headers & footers, parallel English/Chinese columns, dashed gray IPA footnote panel, study boxes, optional specs strip, and typographic fallback cover).
- `scripts/slice_screenshot.py` — Splits one or more screenshots into zoomed overlapping PNG strips, with a built-in readability gate to catch chat-compressed ultra-tall images (requires `Pillow`).
- `scripts/render_digest.py` — Converts a validated `article.json` into PDF using headless Chrome/Chromium/Edge, with built-in **reading-order footnote validation** and an **automated Chrome DOM overflow check** (standard library only; `Pillow` optional for automatic image compression, `pypdf` optional for page-count verification).
- `references/` — Style guide, vocabulary/IPA rubric, and `article.json` schema.
- `examples/sample_article.json` — Public-safe fictional demo article that renders out of the box.

## Tip for Very Long Articles

Most chat apps cap uploaded image dimensions at **2000 px** on the longest edge — a single ultra-long screenshot can get crushed down to `< 100 px` wide and become unreadable. To avoid compression:
1. **Best:** Save the original screenshot locally (e.g. via WeChat File Transfer as *Original / File*) and pass its **local file path** in chat instead of pasting the image.
2. **Alternative:** Split long articles into **shorter overlapping screenshots** (~2–3 phone screens each) or paste the text directly.

## Requirements

- **Python 3.10+**
- **Google Chrome** or **Microsoft Edge** (used in headless mode for PDF export)
- Optional: `pip install pillow pypdf` (for `slice_screenshot.py` and automatic page-count verification)

## Quick Smoke Test

```bash
python scripts/render_digest.py examples/sample_article.json --out-dir ./tmp_out
```

## Using in Other AI Agents

Because the workflow follows the standard `SKILL.md` + helper scripts pattern:

1. **Antigravity**: Automatically discovered from `.agents/skills/scmp-english-digest/`.
2. **Claude Code / Codex / Cursor / other agentic CLIs**: Copy the `scmp-english-digest/` folder into that agent's skills directory (or project root), e.g. `.claude/skills/`, `.agents/skills/`, or attach `SKILL.md` + `references/` in the prompt. Tell the agent: *"Use the `scmp-english-digest` skill to turn this article into a PDF in `./SCMP/`."*
3. **Web chat LLMs without local shell access**: Share `references/schema.md` + `references/vocab_rubric.md` + your article text, ask the LLM to output `article.json`, and run `python scripts/render_digest.py article.json --out-dir ./SCMP` locally on your machine!

## Publishing to GitHub

Yes, this skill folder is safe and clean to publish as a **public or private** GitHub repository:
- All personal paths are relative / configurable.
- `examples/sample_article.json` uses original fictional demo text (no copyrighted SCMP articles).
- Keep your personal downloaded screenshots, generated PDFs, and `./SCMP/` output folder **out** of the repository (see `.gitignore`).
