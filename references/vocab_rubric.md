# Vocabulary, Footnote & Notes Rubric

Model the English-learning annotations after *《英语文摘》* (*English Digest*) — aimed at Chinese university / graduate / CET-6 / IELTS readers reading authentic international journalism.

## 1. What to Annotate (Target Density: 38–52 items per 2-min read)
Prioritize **high-value, reusable** items in reading order:
1. **Tier 2 academic / newsroom verbs & adjectives**: e.g., `deploy`, `proliferate`, `lucrative`, `endure`, `monetise`, `flawlessly`, `reportedly`, `qualified`.
2. **Topic-specific key nouns**: e.g., `clientele`, `liability`, `collision`, `synthetic aperture radar`, `predecessor`, `resolution`, `landslide`.
3. **Idioms, phrasal verbs, and newsroom collocations** (always mark with leading `*` inside the text):
   - e.g., `*hit the road`, `*go by`, `*show you the ropes`, `*be prone to`, `*lift off`, `*pick up`, `*bounce back`, `*keep watch on`.
4. **Key headline vocabulary**: annotate 1–3 standout words directly inside `hero_title_markup` so learners engage immediately from the cover.
5. **Skip** elementary words (`happy`, `small`, `company`, `building`) and everyday country/proper names (`Iran`, `Venezuela`, `China`, `US`) unless the term carries specific newsroom metonymy (e.g., `Havana` standing for the Cuban government) or uncommon vocabulary value — explain routine proper nouns in `study_box` instead.

## 2. Exact Footnote Format
Each entry in `footnotes` is a JSON object:
```json
{
  "num": 1,
  "term": "licence",
  "ipa": "ˈlaɪsns",
  "pos": "n.",
  "def": "(BrE; AmE <i>license</i>) 执照；许可证"
}
```
- **`term`**: Always use the **base/dictionary form** (e.g., `boom` for `booming`, `halve` for `halved`, `be prone to` for `prone to`, `show sb. the ropes` for `show you the ropes`). Do **not** leave inflected `-ing`/`-ed` forms as the headword unless it is a standalone adjective in standard dictionaries (e.g., `terrified`, `ongoing`).
- **`ipa`**: British English (RP) IPA **without** surrounding slashes (the template adds `/.../`). Leave `""` for multi-word idioms or long technical phrases (e.g., `gross merchandise value`, `synthetic aperture radar`).
- **`pos`**: Standard compact italic markers: `n.`, `vt.`, `vi.`, `vi./vt.`, `a.`, `ad.`, `phr.`, `idm.`
- **`def`**: Concise Chinese meaning matching the **article's exact context first**, plus optional brief collocation, root, or BrE/AmE spelling cue in parentheses.

## 3. Inline Markup Rules
Inside `hero_title_markup`, `paragraphs[].en`, and `inset_figure.caption_en`:
- Regular word note: `{{booming|2}}` → `booming`²
- Phrase/idiom note (adds crimson `*`): `{{*hitting the road|9}}` → `*hitting the road`⁹
- **Consistency check:** Mark **all** multi-word phrasal verbs, idioms, and fixed collocations (`*offer for sale`, `*take orders`, `*be wary of`, `*on hand`) with leading `*` — do not omit `*` on phrases while keeping it on others.
- Simple emphasis is supported with standard HTML `<i>...</i>` (e.g., publication names like `<i>Workers’ Daily</i>`).
- Every `|N` marker inside a page **must** have a matching footnote object with `"num": N` on that **same page**.
- Numbering must be strictly sequential `1, 2, 3, ...` across the entire article with no gaps or duplicates.

## 4. Translation Style (`paragraphs[].zh`)
- Produce **faithful, natural, idiomatic magazine Chinese** — avoid stiff "translationese".
- Align **paragraph-for-paragraph** with the English original so learners can scan horizontally effortlessly.
- Verify official Chinese renderings for brands, newspapers, companies, and people when web search is available.
- Keep `source_line` concise, e.g.: `（编译自 <i>South China Morning Post</i>，2026年12月18日）`

## 5. Study Boxes (`study_box`)
Keep boxes concise so they never push footnotes off the bottom of an A4 page:
- **Page 2 — Language Watch (`新闻词句微注 · 用词观察` / `科技新闻语言观察`)**:
  - Left column: BrE vs. AmE spelling pairings seen in the article, or newsroom rhetorical craft (analogies, hedging like `reportedly`).
  - Right column: 2–3 standout collocations or stylistic takeaways. Prefer citing words that have already appeared (or explicitly note `（见第 3 页）` if previewing a later page).
- **Page 3 — Reading & Culture/Science Notes (`精读笔记 · 句型与文化点睛` / `精读笔记 · 句型与科普点睛`)**:
  - Left column: 3–4 sentence-structure breakdowns (`with` 复合结构、`the + 比较级`、`While` 对比、非限制性定语从句、妙喻佳句), referencing **page numbers** (`第 1 页`, `第 2 页`, `第 3 页`) rather than unprinted paragraph indices! **Double-check each grammar label against the quoted snippet** (e.g., `现在分词` for `-ing`, `过去分词` for passive `-ed`, never mix them up).
  - Right column: 3–4 compact cultural, technical, or background notes + reusable phrases.
