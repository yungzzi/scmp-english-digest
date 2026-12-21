#!/usr/bin/env python3
"""Render a structured article.json into an English Digest-style A4 PDF via headless Chrome/Edge.

Usage:
    python render_digest.py <article.json> [--out-dir ./SCMP] [--html-out <path>] [--keep-html]
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = SKILL_ROOT / "resources" / "template.html"
MAX_IMAGE_WIDTH = 1800
JPEG_QUALITY = 88

try:
    from PIL import Image as PILImage
except ImportError:
    PILImage = None

MONTH_ABBR = {
    1: "Jan.", 2: "Feb.", 3: "Mar.", 4: "Apr.",
    5: "May", 6: "Jun.", 7: "Jul.", 8: "Aug.",
    9: "Sep.", 10: "Oct.", 11: "Nov.", 12: "Dec.",
}

INLINE_MARK_RE = re.compile(r"\{\{(\*?)([^{}|]+?)\|(\d+)\}\}")


def find_browser() -> str | None:
    """Locate Chrome, Chromium, or Edge on Windows, macOS, or Linux."""
    candidates = [
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def optimize_image_for_pdf(src: Path, work_dir: Path) -> Path:
    """Downscale oversized local images and convert opaque PNGs to JPEG to keep PDFs compact."""
    if PILImage is None:
        return src
    try:
        with PILImage.open(src) as im:
            has_alpha = (
                im.mode in ("RGBA", "LA")
                and im.getchannel("A").getextrema()[0] < 255
            ) or (im.mode == "P" and "transparency" in im.info)

            needs_resize = im.width > MAX_IMAGE_WIDTH
            is_jpeg = src.suffix.lower() in (".jpg", ".jpeg")

            # Skip re-encoding if already a compact JPEG within target width.
            if is_jpeg and not needs_resize and src.stat().st_size <= 900 * 1024:
                return src

            if needs_resize:
                new_h = max(1, round(im.height * (MAX_IMAGE_WIDTH / im.width)))
                im = im.resize((MAX_IMAGE_WIDTH, new_h), PILImage.Resampling.LANCZOS)

            stem = re.sub(r"[^A-Za-z0-9_-]+", "_", src.stem) or "img"
            if has_alpha:
                out_path = work_dir / f"{stem}_{abs(hash(str(src))) % 100000}.png"
                im.save(out_path, format="PNG", optimize=True)
            else:
                out_path = work_dir / f"{stem}_{abs(hash(str(src))) % 100000}.jpg"
                if im.mode != "RGB":
                    im = im.convert("RGB")
                im.save(out_path, format="JPEG", quality=JPEG_QUALITY, optimize=True)

            orig_kb = src.stat().st_size / 1024
            new_kb = out_path.stat().st_size / 1024
            if new_kb < orig_kb or needs_resize:
                print(f"Optimized image: {src.name} ({orig_kb:.0f} KB) -> {out_path.name} ({new_kb:.0f} KB)")
                return out_path
            return src
    except Exception as exc:
        print(f"WARNING: Could not optimize {src.name} ({exc}); using original.", file=sys.stderr)
        return src


def resolve_asset_uri(raw_path: str | None, json_dir: Path, work_dir: Path | None = None) -> str | None:
    if not raw_path:
        return None
    if raw_path.startswith(("http://", "https://", "file://", "data:")):
        return raw_path
    p = Path(raw_path)
    if not p.is_absolute():
        p = (json_dir / p).resolve()
    if not p.exists():
        print(f"WARNING: Image file not found (falling back cleanly): {p}", file=sys.stderr)
        return None
    if work_dir is not None:
        p = optimize_image_for_pdf(p, work_dir)
    return p.as_uri()


def expand_inline_marks(text: str, refs_seen: list[int]) -> str:
    """Convert {{word|1}} / {{*phrase|2}} tokens into styled HTML superscripts."""
    def repl(match: re.Match[str]) -> str:
        star, word, num_str = match.group(1), match.group(2), match.group(3)
        refs_seen.append(int(num_str))
        prefix = '<span class="fn-star">*</span>' if star else ""
        return f'{prefix}{word}<sup class="fn-ref">{num_str}</sup>'

    return INLINE_MARK_RE.sub(repl, text)


def parse_pub_date(iso: str) -> tuple[str, str, str]:
    """Return (YYYY.MM, 'Mon. YYYY', month_str) from YYYY-MM-DD."""
    m = re.match(r"^(\d{4})-(\d{2})(?:-\d{2})?$", iso.strip())
    if not m:
        return ("", "", "1")
    year, month = int(m.group(1)), int(m.group(2))
    ym = f"{year}.{month:02d}"
    en_month = f"{MONTH_ABBR.get(month, '')} {year}".strip()
    return (ym, en_month, str(month))


def render_footnotes(items: list[dict]) -> str:
    if not items:
        return ""
    mid = (len(items) + 1) // 2
    left_items, right_items = items[:mid], items[mid:]

    def fmt(item: dict) -> str:
        num = item["num"]
        term = html.escape(str(item.get("term", "")))
        ipa = str(item.get("ipa", "")).strip().strip("/")
        pos = str(item.get("pos", "")).strip()
        defn = str(item.get("def", ""))
        ipa_html = f' <span class="ipa">/{html.escape(ipa)}/</span>' if ipa else ""
        pos_html = f' <span class="pos">{html.escape(pos)}</span>' if pos else ""
        return (
            f'<div class="fn-item">'
            f'<span class="fn-num">{num}.</span> '
            f'<span class="fn-term">{term}</span>'
            f'{ipa_html}{pos_html} '
            f'<span class="fn-def">{defn}</span>'
            f'</div>'
        )

    return (
        f'<div class="fn-col">{"".join(fmt(x) for x in left_items)}</div>'
        f'<div class="fn-col">{"".join(fmt(x) for x in right_items)}</div>'
    )


def render_study_box(block: dict) -> str:
    compact_cls = " compact" if block.get("compact") else ""
    title_zh = html.escape(block.get("title_zh", "精读笔记"))
    title_en = html.escape(block.get("title_en", "Reading Notes"))
    cols_html = []
    for col in block.get("columns", []):
        parts = []
        if col.get("heading"):
            parts.append(f'<h4>{html.escape(col["heading"])}</h4>')
        for p in col.get("paragraphs", []):
            parts.append(f"<p>{p}</p>")
        if col.get("bullets"):
            lis = "".join(f"<li>{b}</li>" for b in col["bullets"])
            parts.append(f"<ul>{lis}</ul>")
        cols_html.append(f'<div class="study-col">{"".join(parts)}</div>')
    return (
        f'<div class="study-box{compact_cls}">'
        f'<div class="study-box-title"><span>{title_zh}</span>'
        f'<span class="en-tag">{title_en}</span></div>'
        f'<div class="study-grid">{"".join(cols_html)}</div>'
        f'</div>'
    )


def render_inset_figure(
    block: dict, json_dir: Path, refs_seen: list[int], work_dir: Path | None = None
) -> str:
    img_uri = resolve_asset_uri(block.get("image"), json_dir, work_dir)
    if not img_uri:
        return ""
    variant = block.get("variant", "stacked")
    pos = html.escape(block.get("image_position", "center 45%"))
    cap_en = expand_inline_marks(str(block.get("caption_en", "")), refs_seen)
    cap_zh = str(block.get("caption_zh", ""))
    credit = html.escape(str(block.get("credit", "")))
    credit_html = f'<div class="cap-credit">{credit}</div>' if credit else ""

    if variant == "side":
        return (
            f'<div class="inset-figure side">'
            f'<div class="inset-grid">'
            f'<div class="inset-photo"><img src="{img_uri}" style="object-position:{pos};" alt=""></div>'
            f'<div class="inset-caption">'
            f'<div class="cap-en">{cap_en}</div>'
            f'<div class="cap-zh">{cap_zh}</div>'
            f'{credit_html}'
            f'</div></div></div>'
        )
    return (
        f'<div class="inset-figure stacked">'
        f'<div class="inset-photo"><img src="{img_uri}" style="object-position:{pos};" alt=""></div>'
        f'<div class="inset-caption-row">'
        f'<div class="cap-en">{cap_en}</div>'
        f'<div class="cap-zh">{cap_zh}{credit_html}</div>'
        f'</div></div>'
    )


def render_specs(block: dict) -> str:
    items = block.get("items", [])
    if not items:
        return ""
    cells = "".join(
        f'<div class="spec-item">'
        f'<div class="spec-val">{html.escape(str(it["value"]))}</div>'
        f'<div class="spec-label">{html.escape(str(it["label"]))}</div>'
        f'</div>'
        for it in items
    )
    return f'<div class="specs-strip" style="grid-template-columns: repeat({len(items)}, 1fr);">{cells}</div>'


def build_layout_style(layout: dict | None) -> str:
    if not layout:
        return ""
    mapping = {
        "para_gap_mm": ("--para-gap", "mm"),
        "en_font_pt": ("--en-font", "pt"),
        "en_line_height": ("--en-lh", ""),
        "zh_font_pt": ("--zh-font", "pt"),
        "zh_line_height": ("--zh-lh", ""),
        "fn_font_pt": ("--fn-font", "pt"),
        "hero_height_mm": ("--hero-height", "mm"),
        "inset_height_mm": ("--inset-height", "mm"),
    }
    decls = []
    for key, (var, unit) in mapping.items():
        if key in layout and layout[key] is not None:
            decls.append(f"{var}: {layout[key]}{unit};")
    return f' style="{" ".join(decls)}"' if decls else ""


def build_html(data: dict, json_dir: Path, work_dir: Path | None = None) -> tuple[str, list[str]]:
    warnings: list[str] = []
    all_fn_nums: list[int] = []

    pub_iso = str(data.get("pub_date_iso", ""))
    ym_str, auto_month_en, auto_prefix = parse_pub_date(pub_iso)
    footer_month_en = data.get("footer_month_en") or auto_month_en
    prefix = str(data.get("page_label_prefix") or auto_prefix)

    source_name = html.escape(str(data.get("source_name", "South China Morning Post")))
    source_section = html.escape(str(data.get("source_section", "")))
    pub_display = html.escape(str(data.get("pub_date_display", "")))
    header_zh = html.escape(str(data.get("header_zh", "华夏潮流 · 扫描")))
    short_title = html.escape(str(data.get("short_title", "")))
    brand_zh = html.escape(str(data.get("brand_zh", "南华文摘")))
    brand_sub = html.escape(str(data.get("brand_sub", "SCMP精读")))
    brand_en = html.escape(str(data.get("brand_en", "SCMP Digest")))
    source_line = str(data.get("source_line", ""))

    pages_html: list[str] = []
    pages = data.get("pages", [])
    if not pages:
        raise ValueError("article.json must contain at least one entry in 'pages'.")

    for idx, page in enumerate(pages, start=1):
        parity = "odd" if idx % 2 == 1 else "even"
        page_refs: list[int] = []

        if page.get("header_sub"):
            hdr_sub = html.escape(str(page["header_sub"]))
        elif idx == 1:
            hdr_sub = f"{source_name} · {source_section}" if source_section else source_name
        elif parity == "even":
            hdr_sub = short_title or source_name
        else:
            hdr_sub = f"{source_name} · {pub_display}" if pub_display else source_name

        # Opening cover on Page 1
        cover_html = ""
        if idx == 1:
            hero_uri = resolve_asset_uri(data.get("hero_image"), json_dir, work_dir)
            hero_pos = html.escape(str(data.get("hero_image_position", "center 35%")))
            hero_credit = html.escape(str(data.get("hero_credit", "")))
            hero_title_html = expand_inline_marks(str(data.get("hero_title_markup", "")), page_refs)
            if hero_uri:
                credit_div = f'<div class="hero-credit">{hero_credit}</div>' if hero_credit else ""
                cover_html += (
                    f'<div class="hero-wrap">'
                    f'<img src="{hero_uri}" style="object-position:{hero_pos};" alt="">'
                    f'{credit_div}'
                    f'<div class="hero-scrim"></div>'
                    f'<div class="hero-title">{hero_title_html}</div>'
                    f'</div>'
                )
            else:
                kicker = f"{source_name} · {source_section}" if source_section else source_name
                cover_html += (
                    f'<div class="hero-typo">'
                    f'<div class="hero-typo-kicker">{kicker}</div>'
                    f'<div class="hero-title">{hero_title_html}</div>'
                    f'</div>'
                )

            zh_hl = html.escape(str(data.get("zh_headline", "")))
            cover_html += f'<h1 class="zh-headline">{zh_hl}</h1>'

            deck = html.escape(str(data.get("deck", "")))
            byline = html.escape(str(data.get("byline", "")))
            if deck or byline:
                cover_html += (
                    f'<div class="meta-bar">'
                    f'<div class="deck">{deck}</div>'
                    f'<div class="byline">{byline}</div>'
                    f'</div>'
                )

        # Body blocks
        body_parts: list[str] = []
        for block in page.get("blocks", []):
            btype = block.get("type", "para")
            if btype == "para":
                en = expand_inline_marks(str(block.get("en", "")), page_refs)
                zh = str(block.get("zh", ""))
                if block.get("end_mark"):
                    en += '<span class="end-mark">■</span>'
                body_parts.append(
                    f'<div class="para-row">'
                    f'<div class="col-en"><p>{en}</p></div>'
                    f'<div class="col-zh"><p>{zh}</p></div>'
                    f'</div>'
                )
                if block.get("end_mark") and source_line:
                    body_parts.append(f'<div class="source-line">{source_line}</div>')
            elif btype == "divider":
                sym = html.escape(str(block.get("symbol", "• • •")))
                body_parts.append(f'<div class="section-dot-divider">{sym}</div>')
            elif btype == "inset_figure":
                fig_html = render_inset_figure(block, json_dir, page_refs, work_dir)
                if fig_html:
                    body_parts.append(fig_html)
            elif btype == "specs":
                body_parts.append(render_specs(block))
            elif btype == "study_box":
                body_parts.append(render_study_box(block))
            else:
                warnings.append(f"Page {idx}: unknown block type '{btype}' skipped.")

        # Footnotes validation on this page
        fn_items = page.get("footnotes", [])
        fn_nums = [int(x["num"]) for x in fn_items]
        all_fn_nums.extend(fn_nums)
        missing_defs = sorted(set(page_refs) - set(fn_nums))
        unused_defs = sorted(set(fn_nums) - set(page_refs))
        if missing_defs:
            warnings.append(f"Page {idx}: inline refs missing footnote defs: {missing_defs}")
        if unused_defs:
            warnings.append(f"Page {idx}: footnotes not referenced inline on this page: {unused_defs}")

        # Footer
        label = f"{prefix}—{idx}"
        if parity == "odd":
            footer_html = (
                f'<div class="running-footer odd">'
                f'<span>{html.escape(ym_str)}</span>'
                f'<span class="footer-brand">{brand_zh}</span>'
                f'<span class="footer-sub">{brand_sub}</span>'
                f'<span class="footer-page">{html.escape(label)}</span>'
                f'</div>'
            )
        else:
            footer_html = (
                f'<div class="running-footer even">'
                f'<span class="footer-page">{html.escape(label)}</span>'
                f'<span class="footer-brand-en">{brand_en}</span>'
                f'<span>{html.escape(footer_month_en)}</span>'
                f'</div>'
            )

        style_attr = build_layout_style(page.get("layout"))
        fn_zone_html = (
            f'<div class="footnotes-zone"><div class="fn-grid">{render_footnotes(fn_items)}</div></div>'
            if fn_items else ""
        )

        pages_html.append(
            f'<section class="page page-{idx}"{style_attr}>'
            f'<div class="running-header {parity}">'
            f'<span class="header-sub">{hdr_sub}</span>'
            f'<span>{header_zh}</span>'
            f'</div>'
            f'{cover_html}'
            f'<div class="body-area">{"".join(body_parts)}</div>'
            f'{fn_zone_html}'
            f'{footer_html}'
            f'</section>'
        )

    # Check global footnote continuity 1..N
    if all_fn_nums:
        expected = list(range(1, len(all_fn_nums) + 1))
        if all_fn_nums != expected:
            warnings.append(
                f"Footnote numbering is not strictly 1..{len(all_fn_nums)}: got {all_fn_nums}"
            )

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    doc_title = html.escape(str(data.get("doc_title") or data.get("output_filename") or "SCMP English Digest"))
    rendered = template.replace("{{DOC_TITLE}}", doc_title).replace("{{PAGES_HTML}}", "\n".join(pages_html))
    return rendered, warnings


def main() -> None:
    parser = argparse.ArgumentParser(description="Render article.json to English Digest-style PDF.")
    parser.add_argument("article_json", type=Path, help="Path to structured article.json.")
    parser.add_argument("--out-dir", type=Path, default=Path("./SCMP"), help="Output directory for the PDF.")
    parser.add_argument("--html-out", type=Path, default=None, help="Optional explicit path for intermediate HTML.")
    parser.add_argument("--keep-html", action="store_true", help="Keep the intermediate HTML file next to the JSON.")
    args = parser.parse_args()

    json_path = args.article_json.resolve()
    if not json_path.exists():
        print(f"ERROR: JSON file not found: {json_path}", file=sys.stderr)
        sys.exit(1)

    data = json.loads(json_path.read_text(encoding="utf-8"))
    out_filename = data.get("output_filename")
    if not out_filename:
        print("ERROR: article.json must specify 'output_filename'.", file=sys.stderr)
        sys.exit(1)

    browser = find_browser()
    if not browser:
        print(
            "ERROR: No headless Chrome/Chromium/Edge browser found.\n"
            "Install Google Chrome or Microsoft Edge, or open the generated HTML and print to A4 PDF.",
            file=sys.stderr,
        )
        sys.exit(2)

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_pdf = out_dir / out_filename

    with tempfile.TemporaryDirectory(prefix="scmp_digest_") as tmp_str:
        work_dir = Path(tmp_str)
        rendered_html, warnings = build_html(data, json_path.parent, work_dir)
        for w in warnings:
            print(f"WARNING: {w}", file=sys.stderr)

        html_path = (args.html_out or json_path.with_suffix(".rendered.html")).resolve()
        html_path.write_text(rendered_html, encoding="utf-8")
        print(f"Wrote HTML: {html_path}")

        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--allow-file-access-from-files",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf}",
            html_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not out_pdf.exists():
            print(f"ERROR: PDF export failed (exit {res.returncode}).", file=sys.stderr)
            if res.stderr:
                print(res.stderr, file=sys.stderr)
            sys.exit(1)

    if not args.keep_html and not args.html_out:
        try:
            html_path.unlink()
        except OSError:
            pass

    size_kb = out_pdf.stat().st_size / 1024
    print(f"PDF generated: {out_pdf} ({size_kb:.1f} KB)")

    expected_pages = len(data.get("pages", []))
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(out_pdf))
        actual_pages = len(reader.pages)
        print(f"Page check (pypdf): {actual_pages} page(s) (expected {expected_pages})")
        for i, p in enumerate(reader.pages, start=1):
            print(f"  Page {i}: mediabox={[round(float(v), 2) for v in p.mediabox]}")
        if actual_pages != expected_pages:
            print(
                f"WARNING: Expected {expected_pages} pages, got {actual_pages}. Check overflow or margins!",
                file=sys.stderr,
            )
    except ImportError:
        print("Note: pypdf not installed; skipping automatic page-count inspection.")


if __name__ == "__main__":
    main()
