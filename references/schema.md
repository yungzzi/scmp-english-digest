# `article.json` Schema Reference

Pass a single UTF-8 JSON file following this schema to `scripts/render_digest.py`.

## Top-Level Fields

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `output_filename` | string | Yes | Output PDF filename, e.g., `"2026-12-18_SCMP_Short_Title_英语文摘版.pdf"` |
| `doc_title` | string | No | HTML `<title>` metadata |
| `source_name` | string | Yes | e.g., `"South China Morning Post"` |
| `source_section` | string | No | e.g., `"China / Science"` |
| `pub_date_iso` | string | Yes | ISO date `"YYYY-MM-DD"` (used for footer year/month & page label) |
| `pub_date_display` | string | No | Display string for page 3 header, e.g., `"Dec. 18, 2026"` |
| `footer_month_en` | string | No | e.g., `"Dec. 2026"` (auto-derived from `pub_date_iso` if omitted) |
| `header_zh` | string | Yes | Column label, e.g., `"科技前沿 · 扫描"` |
| `short_title` | string | No | Short English running header on even pages |
| `page_label_prefix` | string | No | Prefix before `—1`, `—2`, e.g., `"12"` (defaults to month number) |
| `brand_zh` | string | No | Odd-page crimson footer label (default `"南华文摘"`) |
| `brand_sub` | string | No | Small sub-tag next to `brand_zh` (default `"SCMP精读"`) |
| `brand_en` | string | No | Even-page crimson footer label (default `"SCMP Digest"`) |
| `hero_image` | string \| null | No | Absolute path or path relative to the JSON file; `null` renders a typographic cover |
| `hero_image_position` | string | No | CSS `object-position`, e.g., `"center 35%"` |
| `hero_credit` | string | No | Tiny top-right label on hero photo, e.g., `"示意配图 / AI Editorial Visual"` |
| `hero_title_markup` | string | Yes | English headline; use `<br>` for clean line break and `{{Word|1}}` for gold superscripts |
| `zh_headline` | string | Yes | Bold centered Chinese main headline |
| `deck` | string | No | Brief italic English subheadline/summary |
| `byline` | string | No | e.g., `"By Ling Xin in Ohio"` |
| `source_line` | string | No | Right-aligned attribution below final Chinese paragraph (HTML `<i>` allowed) |
| `pages` | array | Yes | Ordered array of page objects (typically 2 or 3 pages) |

## Page Object (`pages[i]`)

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `header_sub` | string | No | Overrides the small italic running-header subtitle |
| `layout` | object | No | Optional per-page tuning: `hero_height_mm`, `inset_height_mm`, `para_gap_mm`, `en_font_pt`, `en_line_height`, `zh_font_pt`, `zh_line_height`, `fn_font_pt`, `compact_study_box` (bool) |
| `blocks` | array | Yes | Ordered list of body blocks rendered top-to-bottom on this page |
| `footnotes` | array | Yes | Footnotes for this page: `[{ "num": 1, "term": "...", "ipa": "...", "pos": "n.", "def": "..." }]` |

## Supported Block Types (`pages[i].blocks`)

1. **Paragraph pair (`"type": "para"`):**
   ```json
   { "type": "para", "en": "Text with {{word|1}} and {{*phrasal verb|2}}.", "zh": "对应中文译文。", "end_mark": false }
   ```
   Set `"end_mark": true` on the very last paragraph of the article to append `■` and `source_line`.

2. **Section dot divider (`"type": "divider"`):**
   ```json
   { "type": "divider", "symbol": "• • •" }
   ```

3. **Inset figure (`"type": "inset_figure"`):**
   ```json
   {
     "type": "inset_figure",
     "image": "relative/or/absolute/path.jpg",
     "image_position": "center 48%",
     "caption_en": "Caption with {{word|22}}.",
     "caption_zh": "中文图注。",
     "credit": "（示意配图：AI 科普可视化重绘）",
     "variant": "stacked"
   }
   ```
   `variant`: `"stacked"` (full-width wide image above 2-col caption — best for diagrams/space visuals) or `"side"` (image left, caption right — great for compact photos).

4. **Optional key metrics strip (`"type": "specs"`):**
   ```json
   {
     "type": "specs",
     "items": [
       { "value": "~6 m", "label": "天线展开直径（约 20 英尺）" },
       { "value": "≤ 0.8 mm", "label": "形面精度（约信用卡厚度）" }
     ]
   }
   ```

5. **Study notes box (`"type": "study_box"`):**
   ```json
   {
     "type": "study_box",
     "title_zh": "精读笔记 · 句型与科普点睛",
     "title_en": "Reading & Science Notes",
     "compact": false,
     "columns": [
       { "heading": "高频句型与语法精析", "bullets": ["<strong>...</strong>：..."] },
       { "heading": "背景知识与延伸术语", "paragraphs": ["..."] }
     ]
   }
   ```
   Each column supports either `"paragraphs"` (array of HTML strings) or `"bullets"` (array of HTML strings).
