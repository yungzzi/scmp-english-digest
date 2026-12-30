# Visual Style & Naming Guide

This guide preserves the classic *《英语文摘》* (*English Digest*) aesthetic across a cohesive series of SCMP study PDFs.

## 1. Output Directory & Filename Convention
- Output directory: `./SCMP/`
- Filename pattern: `YYYY-MM-DD_SCMP_<Short_Title_Words>_英语文摘版.pdf`
  - Example: `2026-12-15_SCMP_Driving_Companions_英语文摘版.pdf`
  - Example: `2026-12-18_SCMP_Multifold_Umbrella_Antenna_英语文摘版.pdf`
- Leading ISO date ensures alphabetical sorting equals chronological order.
- Use ASCII letters/digits and underscores in `<Short_Title_Words>`; avoid colons, slashes, quotes, or `?`.

## 2. Section Column Header Mapping (`header_zh`)
Map the source publication's section kicker to a classic 4+2 character Chinese magazine column label:

| Source Section | `header_zh` |
| :--- | :--- |
| Trending in China / People & Culture / Society | `华夏潮流 · 扫描` |
| Science / Space / Health / Environment | `科技前沿 · 扫描` |
| Tech / AI / Innovation | `数智前沿 · 扫描` |
| Business / Economy / Finance | `财经纵横 · 扫描` |
| Opinion / Commentary / World | `寰宇视野 · 扫描` |
| Lifestyle / Travel / Arts / Books | `人文生活 · 扫描` |

Headers alternate automatically:
- **Odd pages (1, 3, 5…)**: subtitle left, `header_zh` right.
- **Even pages (2, 4, 6…)**: `header_zh` left, subtitle right.

## 3. Color Palette & Typography
- **Paper / Background**: Crisp white `#ffffff` for body; warm light gray `#ededeb` for bottom footnote & footer band; soft ivory `#faf9f5` for study boxes; cool slate tint `#f4f5f7` for optional specs strip.
- **Brand Accent**: Editorial crimson `#b61d22` / `#a61c20` for footer brand (`南华文摘` / `SCMP Digest`), superscript footnote numbers, `*` idiom markers, and study-box top border.
- **Data/Specs Accent**: Aerospace slate-navy `#1f3a5f` (subtle, used only inside the optional `specs` strip).
- **Fonts** (graceful cross-platform fallback stacks built into `template.html`):
  - English display title: `Roboto Condensed` / `Franklin Gothic Demi Cond` / `Arial Narrow`
  - English body: `Georgia` / `Times New Roman`
  - Chinese headline & body: `Noto Serif SC` / `STZhongsong` / `STSong` / `SimSun`
  - IPA phonetic symbols: `Segoe UI` / `Lucida Sans Unicode` / `Arial`

## 4. Footer Branding & Page Numbering
- Odd pages (right-aligned): `YYYY.MM` · **`南华文摘`** · `SCMP精读` · `MM—N`
- Even pages (left-aligned): `MM—N` · ***`SCMP Digest`*** · `Mon. YYYY`
- Default `page_label_prefix` is the publication month (`MM`, e.g., `12` → `12—1`, `12—2`, `12—3`). Each standalone article starts at `1`.

## 5. Image Fallback Behavior
- **Hero image present (`hero_image`):** Full-width panoramic image (`hero_height_mm`, default `82–84mm`), dark bottom gradient scrim, bold white condensed English title (prefer **Title Case**) with gold superscripts (`#ffe28a`). If cropping an SCMP app screenshot hero, trim off the circular bottom-right `(i)` icon.
- **Hero image absent (`null`):** Clean deep-navy typographic magazine cover block with subtle crimson top accent bar, kicker tag, and crisp white headline — zero broken `<img>` icons.
- **Inset image present (`inset_figure`):** Framed horizontal visual (`inset_height_mm`, default `50mm`) with bilingual two-column caption directly beneath. Prefer **`16:9` or `3:2`** aspect ratios (avoid ultra-wide `4:1` / `5:1` strips that flatten the framing, and trim black letterbox bars when cropping video frames).
- **Automatic image compression:** When `Pillow` is installed, `render_digest.py` automatically resizes local images wider than `1800px` and re-encodes opaque PNG/oversized images as JPEG (`quality=88`) inside a temporary folder so PDFs stay compact (~1.5–4 MB) without visible quality loss.
- **Inset image absent (`null`):** Omitted seamlessly; body spacing adjusts cleanly.

## 6. Balanced A4 Pacing (Guided by Automated Overflow Telemetry)
`render_digest.py` runs an automated Chrome DOM audit reporting exact `clearance_mm` and `spare_mm` for every page and aborts (`exit 4`) if body content collides with the footnotes zone.
- Aim for balanced visual density across pages (avoid leaving Page 1 half-empty while packing the final page with paragraphs + inset figure + specs + study box).
- If a page reports `OVERFLOW`, shift paragraphs to pages with generous `spare_mm`, add another page, or lightly trim `inset_height_mm` / `para_gap_mm` / `en_font_pt` and re-render.
