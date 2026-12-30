---
name: scmp-english-digest
description: >-
  Convert a South China Morning Post (SCMP) or similar English news article (long screenshot,
  pasted text, or PDF) into a publication-grade bilingual English-learning PDF modeled after
  the magazine "English Digest" (《英语文摘》), complete with alternating headers/footers,
  parallel English-Chinese columns, continuous numbered IPA footnotes, optional editorial
  visuals, and reading/language notes. Use this skill whenever the user asks to turn an
  English news screenshot/article into a 《英语文摘》-style or bilingual study PDF.
---

# SCMP English Digest PDF Builder

Convert an English news article (primarily SCMP long screenshots or pasted text) into a crisp, print-ready A4 bilingual magazine PDF modeled after *《英语文摘》* (*English Digest*), saved to `./SCMP/YYYY-MM-DD_SCMP_<Short_Title>_英语文摘版.pdf`.

**Core principle:** Keep content creation (transcription, translation, vocabulary, notes) strictly separate from layout rendering. Always emit a structured `article.json` file and render it with [`scripts/render_digest.py`](./scripts/render_digest.py) rather than hand-coding HTML/CSS from scratch.

## Before You Start

Read these lightweight references as needed:
- Layout, column names, naming, and visual fallback rules: [`references/style_guide.md`](./references/style_guide.md)
- Vocabulary selection, IPA format, `*` idiom marker, and notes rubric: [`references/vocab_rubric.md`](./references/vocab_rubric.md)
- Exact `article.json` field specification: [`references/schema.md`](./references/schema.md)
- Working sample payload: [`examples/sample_article.json`](./examples/sample_article.json)

## Step-by-Step Workflow

### 1. Ingest & Slice the Source
- **If given one or more screenshots:** Run [`scripts/slice_screenshot.py`](./scripts/slice_screenshot.py) to check readability and split them into overlapping, zoomed strips inside a temporary scratch directory (do **not** pollute `./SCMP/`):
  ```bash
  # Single screenshot:
  python scripts/slice_screenshot.py "<input_image>" "<scratch_dir>/slices"

  # Multiple screenshots (in reading order):
  python scripts/slice_screenshot.py "<img_1>" "<img_2>" ... --out-dir "<scratch_dir>/slices"
  ```
  *(On Windows with multiple Python installs, prefer the interpreter that has `Pillow` installed.)*
  - **Hard readability gate:** If `slice_screenshot.py` exits with code `3` / prints `UNREADABLE` (e.g., width `< 110 px` because a chat uploader clamped a very tall screenshot to `2000 px`), **STOP immediately**. Never guess or hallucinate unreadable body text. Ask the user for: (1) local disk file path(s) to the original uncompressed image(s) — bypassing chat upload compression, (2) shorter segmented screenshots (~2–3 phone screens each), or (3) pasted article text.
  - **Multi-screenshot deduplication:** Inspect **every** generated strip in order (`p01_strip_00...`, `p02_strip_00...`). Strip repeated paragraphs/lines where adjacent screenshots overlap, and skip inline ads, newsletter banners, and unrelated embedded video cards.
- **If given pasted text or markdown:** Use the text directly and confirm publication date, author, section, and title.

### 2. Transcribe & Fact-Check
- Transcribe **every body paragraph verbatim** — preserve the publication's original spelling (e.g., SCMP uses British English: `licences`, `practising`, `realised`, `metres`, `millimetres`, `kilometres`, `per cent`, `monetises`, `travellers`).
- **If web search is available:** Cross-check slightly blurry words, numbers, exact publication date (`YYYY-MM-DD`), author byline, and official Chinese renderings of people/brands/organizations (never guess homophones in Chinese names!).
- **If web search is unavailable:** Rely strictly on readable text, avoid inventing missing dates/names, and explicitly flag any uncertain characters for the user in your final reply.

### 3. Prepare Editorial Visuals (with Graceful Fallback)
Aim for 1 hero visual on Page 1 and (for 3+ page articles) 1 inset visual on Page 2. Keep captions transparent about the image source.

1. **Image generation tool available (preferred for low-res screenshots):**
   Generate crisp, landscape `16:9` editorial visuals matching the article's core scene/concept — **no text, no logos, no UI overlays, no watermarks**. Visually inspect every generated image before using it. Label `hero_credit` as `"示意配图 / AI Editorial Visual"` (or note in `inset_figure.caption_zh` that it is an illustrative visual).
2. **No image generation tool, but original screenshot is high-res:**
   Crop the original editorial photos cleanly (excluding ads and UI icons) and pass those file paths. Keep the original photo credit (e.g., `Photo: QQ.com`).
3. **No images available or screenshot photos are too blurry:**
   Omit `hero_image` / `inset_figure` (or set to `null`). `render_digest.py` automatically renders a clean typographic magazine cover header for Page 1 and rebalances the text cleanly with no broken boxes.

### 4. Author `article.json`
Follow [`references/schema.md`](./references/schema.md) and [`references/vocab_rubric.md`](./references/vocab_rubric.md):
- Plan page breaks for **balanced, airy A4 pages**:
  - Typical 400–550 word SCMP `2-MIN READ` → **3 pages** (shorter ~250–380 word briefs → **2 pages**; longer 1,000–1,600 word features → **5–8 pages**, keeping ~12–18 footnotes per page with continuous `1..N` numbering).
  - **Page 1**: Hero visual + English headline (with inline superscript numbers for key headline words) + Chinese headline + deck + byline + ~5–7 opening paragraphs + ~14–18 footnotes.
  - **Middle page(s) (e.g., Page 2)**: Remaining middle paragraphs + optional `inset_figure` + compact `Language Watch` `study_box` + ~13–16 footnotes.
  - **Final page (e.g., Page 3)**: Closing paragraphs (last paragraph gets `■` automatically) + `source_line` + optional `specs` strip (for science/data/business pieces with crisp metrics) + `Reading & Culture/Science Notes` `study_box` + ~12–16 footnotes.
- Use inline markup inside English text:
  - Single word/term note: `{{word|1}}` → `word` with crimson superscript `1`
  - Phrase/idiom note (adds leading `*`): `{{*hit the road|9}}` → `*hit the road` with superscript `9`
  - Headline note (gold superscript on dark scrim): `{{Multifold|1}}`
- Keep footnote numbers **strictly continuous (`1..N`) in exact reading order** across all pages, appearing **on the same page** where each marked word first appears (avoid marking the same word twice across headline and paragraph 1).
- Aim for **balanced density across pages** (avoid leaving Page 1 sparse while crowding the final page); let `render_digest.py`'s automated per-page clearance/spare-space telemetry guide whether to rebalance paragraphs or add a page.
- Set `output_filename` to `YYYY-MM-DD_SCMP_<Short_English_Title>_英语文摘版.pdf` (omit date only if genuinely unknown, using `undated_SCMP_...`).

### 5. Render & Pass Automated Layout/Footnote Gates
Run:
```bash
python scripts/render_digest.py "<scratch_dir>/article.json" --out-dir "./SCMP"
```
`render_digest.py` runs two built-in deterministic checks before exporting the PDF:
- **Footnote order & integrity gate (exit `5`):** Fails if any inline `{{word|N}}` is missing a definition, unused, or out of reading order (e.g., `10` before `9`).
- **Chrome DOM layout overflow gate (exit `4`):** Measures exact per-page clearance (`mm`) between `.body-area` and `.footnotes-zone` plus spare whitespace (`spare_mm`). If any page reports `OVERFLOW`, rebalance paragraphs across pages, add a page, or tune that page's `layout` overrides (`inset_height_mm`, `para_gap_mm`, `en_font_pt`) and re-run until every page reports `OK`.
- Verify the final PDF exists and matches `len(pages)` (all A4 `594.96 × 841.92 pt`).

### 6. Content QA & Visual Inspection (Mandatory)
- **Content & grammar self-check:**
  - Verify every grammar label inside `study_box` matches the exact quoted English snippet (e.g., do not label `allegedly scamming` as `过去分词` when it is a `现在分词`, and keep commentary wording accurate/natural).
  - Verify phrasal verbs and idioms use the leading `*` marker consistently (`{{*offer for sale|20}}`, `{{*be wary of|43}}`, `{{*take orders|35}}`).
  - Verify every `footnotes[].term` uses its dictionary/base form (e.g., `boom`, not `booming`; `separate`, noting adjective vs. verb pronunciation if ambiguous).
- **Visual inspection:** Inspect **every single rendered PDF page** visually (using a PDF/image viewer tool if available):
  - Confirm **no text or running footer is clipped** at the bottom edge of any page (`overflow: hidden` in fixed A4 pages will clip overflowing content!).
  - If a page is clipped or cramped, adjust **only** that page's `layout` overrides in `article.json` (e.g., `inset_height_mm`, `para_gap_mm`, `en_font_pt`, `zh_font_pt`, `hero_height_mm`) and re-run `render_digest.py`.
  - Confirm hero image, inset image, Chinese fonts, IPA symbols, superscripts, `■` end mark, and alternating headers/footers all look crisp and balanced.
  - Note: `render_digest.py` automatically compresses oversized local images (max `1800px` wide, JPEG q88 when opaque) if `Pillow` is installed, keeping PDFs compact (~1.5–4 MB).
  - Confirm no extra temporary files were left inside `./SCMP/`.

### 7. Final Reply
Report the clickable path to the generated PDF, page count, key highlights, which proper nouns/facts were verified, and whether any visuals are AI-generated illustrative images or cropped originals.
