# Maktaba Jibreel Full-Library Expansion — Complete Master Plan & Handover Guide

> **Last Updated:** 2027-01-01  
> **Owner:** Yasin Ullah  
> **Workspace:** `C:\phpserver\www\All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin\maktaba_jibreel_categories\`  
> *(Moved on 2026-12-31 from `C:\phpserver\www\0Khutbat\maktaba_remaining_663_books_112_prompts_4accounts\maktaba_jibreel_categories\`.)*  
> **GitHub Repo (Public):** `https://github.com/yasinULLAH/All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin` (`main`; tracks scaffolds, prompts, scripts, JSON/TXT, covers — ignores `results/`, ZIPs, SQLite DBs, and `pages/*.webp` for Releases)  
> **Source Library (READ-ONLY — NEVER MODIFY):** `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info\`  
> **External PDF Folder (Primary Direct PDFs — Google Drive):** https://drive.google.com/drive/folders/1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh  
> **Fallback Parent Archive (Google Drive):** https://drive.google.com/drive/folders/1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR  
> **Companion Workspace Guide:** `..\GEMINI.md`

---

## 1. Purpose & Core Strategy

Expand the **Maktaba v2.0** canonical library beyond the existing **0Khutbat** project (704 extracted books as of 2027-01-01, with 4 corrupt download chunks awaiting replacement) to cover **every remaining book** in `Maktaba Jibreel` (**5,181 `.mjbz` SQLite books**), using the fastest and cleanest two-track workflow:

1. **Skip duplicates:** **751** books already covered by `0Khutbat` (`750` in `اصلاحی کتب`, `1` in `سیرت`) are excluded from this expansion.
2. **Track 1 — Local Fast Track (`unicode_local`, ZERO Gemini OCR):** Books that **already have real full Unicode text** in `.mjbz` are extracted **locally in Python** in minutes (no Gemini tokens wasted!). Where a PDF exists, download it from Google Drive and render **safe-margin auto-cropped, web-optimized WebPs** locally.
3. **Track 3 — Gemini Multimodal Vision OCR (`ocr`):** Books that are **image-only scans, header/footer-only, or bare Qur'an ayahs without tafsir** are grouped into **16 category folders** and split into **page-budgeted v2.1 Gemini prompt `.txt` files** (~7,200 pages/prompt target).

> **Note:** Track 2 (the 134 ambiguous/partial books) is **already completed** via `00_SHARED_SCRIPTS/triage_partials.py` and routed cleanly into Track 1 or Track 3!

---

## 2. Exact Verified Totals (All 5,181 `.mjbz` Books Accounted For)

| Bucket | Books | Pages | PDF Hints Present | No PDF Link | Status |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Skipped (`0Khutbat` Overlap)** | **751** | — | — | — | Logged in `00_KHUTBAT_OVERLAP_SKIPPED.json` |
| **Track 1 — Local Full Unicode** | **2,164** | **921,242** | **1,292** | **872** | Ready (`16_lughat_dictionaries` smoke-tested!) |
| **Track 3 — Gemini Vision OCR** | **2,266** | **794,823** | **2,265** (99.96%!) | **1** (`#460`) | **119** v2.1 prompt `.txt` files ready |
| **Total Non-Khutbat** | **4,430** | **1,716,065** | **3,557** | **873** | All 16 categories scaffolded |
| **Grand Total Source Library** | **5,181** | — | — | — | 100% reconciled (`751 + 4,430`) |

### Disk Space Estimate
- **Free space on `C:\`:** **564.87 GB** (`388.44 GB` used as of 2026-12-30).
- **Track 1 text (`book.json` + `full_text.txt`):** ~4–5 GB uncompressed across all 2,164 books.
- **Web-optimized WebPs** (~55–75 KB/page avg after safe margin auto-crop + `q=70, method=6, smart_subsampling=True, use_sharp_yuv=True`):
  - Track 1 PDFs (only `1,292` books have PDFs): ~**30–40 GB**.
  - Track 3 OCR scans (`2,266` books, `794,823` pages): ~**50–55 GB**.
  - **Total estimated footprint:** **~85–105 GB** (plenty of room on `C:\`).

---

## 3. Master 16-Category Table & Priority Waves

Execute **P1 → P2 → P3** for Track 3 Gemini prompts (Track 1 local Unicode extraction can be run for all 16 categories in one shot anytime!).

| Wave | Category Folder | Urdu / Arabic Title | Total | Track 1 Unicode (`PDF` / `No PDF`) | Track 1 Pages | Track 3 OCR (`PDF`) | Track 3 Pages | Prompt Files | Track 1 Text Done | Track 1 WebPs Done | Track 3 OCR Done |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |
| **P1** | `02_quran_tafsir` | قرآن کریم | 208 | 81 (38 / 43) | 272,323 | 127 (127) | 67,577 | **9** | [ ] | [ ] | [~] 8/9 (B05 2 bad chunks) |
| **P1** | `07_hadith` | حدیث شریف | 96 | 28 (26 / 2) | 9,604 | 68 (68) | 29,028 | **4** | [ ] | [ ] | [x] 4/4 |
| **P1** | `05_seerah` | سیرت | 231 | 129 (115 / 14) | 31,441 | 102 (102) | 49,844 | **7** | [ ] | [ ] | [~] 6/7 (B04 1 bad chunk) |
| **P1** | `04_fatawa` | فتاوی | 409 | 283 (121 / 162) | 135,446 | 126 (126) | 70,783 | **10** | [ ] | [ ] | [x] 10/10 |
| **P1** | `03_fiqh_usul` | فقہ اور اصول فقہ | 404 | 189 (158 / 31) | 31,810 | 215 (215) | 76,417 | **11** | [ ] | [ ] | [x] 11/11 |
| **P2** | `16_lughat_dictionaries` | لغات | 7 | 5 (5 / 0) | 5,170 | 2 (2) | 2,641 | **1** | [x] | [ ] | [x] 1/1 |
| **P2** | `15_aqeedah_kalam` | عقائد و علم الکلام | 34 | 25 (23 / 2) | 3,993 | 9 (9) | 3,102 | **1** | [ ] | [ ] | [x] 1/1 |
| **P2** | `14_contemporary` | فنون عصریہ | 11 | 4 (3 / 1) | 950 | 7 (7) | 3,485 | **1** | [ ] | [ ] | [x] 1/1 |
| **P2** | `13_duas_wazaif` | دعائیں وظائف و عملیات | 21 | 13 (9 / 4) | 1,609 | 8 (8) | 4,139 | **1** | [ ] | [ ] | [x] 1/1 |
| **P2** | `10_arabic_books` | الكتب العربية | 329 | 311 (216 / 95) | 169,870 | 18 (18) | 10,202 | **2** | [ ] | [ ] | [x] 2/2 |
| **P2** | `12_islahi_remaining` | اصلاحی کتب (non-Khutbat) | 127 | 50 (50 / 0) | 8,657 | 77 (77) | 15,748 | **3** | [ ] | [ ] | [x] 3/3 |
| **P2** | `11_history_travel` | تاریخ جغرافیہ و ممالک | 57 | 22 (19 / 3) | 7,406 | 35 (35) | 20,310 | **3** | [ ] | [ ] | [x] 3/3 |
| **P2** | `09_khatm_nubuwwat` | ختم نبوت | 134 | 90 (58 / 32) | 41,533 | 44 (44) | 22,659 | **3** | [ ] | [ ] | [x] 3/3 |
| **P2** | `08_adab_language` | زبان و ادب | 53 | 20 (15 / 5) | 5,434 | 33 (33) | 24,271 | **4** | [ ] | [ ] | [x] 4/4 |
| **P3** | `06_periodicals` | رسائل جرائد مجلات اخبارات | 1,234 | 758 (293 / 465) | 41,444 | 476 (475) | 32,880 | **10** | [ ] | [ ] | [ ] 0/10 |
| **P3** | `01_dars_nizami` | درس نظامی | 1,075 | 156 (143 / 13) | 154,552 | 919 (919) | 361,737 | **49** | [ ] | [ ] | [~] 16/49 |
| **ALL** | **16 categories** | **Total Non-Khutbat** | **4,430** | **2,164 (1,292 / 872)** | **921,242** | **2,266 (2,265)** | **794,823** | **119** | **1/16** | **0/16** | **74/119 clean (76 extracted)** |

**Wave Totals:**
- **P1 (Core Islamic):** **41 prompts** (`02_quran_tafsir` + `07_hadith` + `05_seerah` + `04_fatawa` + `03_fiqh_usul`)
- **P2 (Compact & Reference):** **19 prompts** (`16_lughat` + `15_aqeedah` + `14_contemporary` + `13_duas` + `10_arabic` + `12_islahi` + `11_history` + `09_khatm` + `08_adab`)
- **P3 (Bulk Archive):** **59 prompts** (`06_periodicals` 10p + `01_dars_nizami` 49p)

---

## 4. Folder Layout

```text
maktaba_jibreel_categories/
├── 00_FULL_MASTER_PLAN.md                 # This permanent master plan & handover guide
├── 00_MASTER_EXECUTION_SCHEDULE.md        # Auto-generated compact schedule table
├── 00_MASTER_INDEX.json                   # Machine-readable index of all 16 categories & 119 prompts
├── 00_KHUTBAT_OVERLAP_SKIPPED.json        # Exact 751 skipped Maktaba Jibreel IDs (covered in 0Khutbat)
├── 00_PARTIAL_TRIAGE_REPORT.json          # Full audit log of 134 triaged partial books
├── 00_SHARED_SCRIPTS/
│   ├── triage_partials.py                 # Track 2 analyzer (already run)
│   ├── build_category_scaffolds.py        # Rebuilds all 16 folders, manifests & 119 prompts
│   ├── extract_local_unicode.py           # Track 1: .mjbz -> book.json + full_text.txt
│   ├── download_and_render_webps.py       # Track 1: local PDFs -> auto-cropped web-optimized WebPs
│   ├── extract_and_organize_cat.py        # Track 3: unpacks Gemini ZIPs from results/
│   └── audit_category.py                  # Enforces schema v2.0 & hard quality thresholds
│
├── 01_dars_nizami/ ... 16_lughat_dictionaries/
│   ├── category_info.json                 # Category totals + exact prompt file manifest
│   ├── unicode_local_list.json            # Track 1 books (with mjbz_id, slug, pdf_filename)
│   ├── partial_triage_list.json           # Original partial books routed in this category
│   ├── ocr_needed_list.json               # Track 3 books (with exact page counts & pdf_filename)
│   ├── pdf_manifest.tsv                   # Tab-separated full list for Excel/Sheets/scripts
│   ├── prompts/                           # Ready-to-paste v2.1 Gemini prompt .txt files
│   ├── results/                           # Drop incoming Gemini ZIPs here (delete after audit)
│   ├── maktaba/
│   │   ├── catalog.json                   # Unified category catalog (Track 1 + Track 3)
│   │   ├── toc_index.json                 # Unified category TOC index
│   │   ├── catalog_unicode_local.json     # Track 1 extraction summary
│   │   ├── toc_unicode_local.json         # Track 1 TOC index
│   │   ├── catalogs_by_batch/             # Preserved per-batch manifests from Gemini ZIPs
│   │   ├── partial_recovered/             # Any filter-blocked partial books (kept separate!)
│   │   └── books/<slug>/                  # Canonical v2.0 per-book folder
│   │       ├── book.json
│   │       ├── full_text.txt
│   │       ├── cover.webp                 # max edge <=700px, q=78, method=6
│   │       ├── pages_meta.json            # final width, height, size_bytes per page
│   │       └── pages/page-0001.webp ...   # auto-cropped, max edge <=1280px, q=70, method=6
│   ├── db/                                # Optional per-category SQLite+FTS5 database
│   └── reports/
│       ├── audit_report.json
│       └── webp_render_report.json
```

---

## 5. Step-by-Step Execution Playbook

### Phase A — Track 1 Local Unicode Text Extraction (Do First, Zero Gemini Cost)
1. Run for **all 16 categories** (fast, reads `.mjbz` strictly read-only, writes ~4–5 GB of JSON/TXT):
   ```powershell
   python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\extract_local_unicode.py --all
   ```
   *(Optional flags: `--category <slug>`, `--keep-raw` to retain original `<ur>/<ar>/<qr>/<hd>` markup in `raw_markup_text`, `--limit N` for smoke tests.)*
2. Verify each category:
   ```powershell
   python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\audit_category.py --all
   ```
   Expected before WebPs arrive: `0` Devanagari, `0` `U+FFFD`, `0` code fences, `0` watermarks; only `missing_all_webps` flags for books that have `has_pdf_source: true`.

### Phase B — Track 1 Local WebP Rendering (When Google Drive PDFs Are Downloaded)
1. Download the PDF folders you want from Google Drive direct PDFs folder:
   `https://drive.google.com/drive/folders/1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh` (fallback parent archive: `https://drive.google.com/drive/folders/1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR`)
   into any local folder (e.g., `D:\MaktabaJibreel_PDFs\`). Subfolders are fine — the script indexes `*.pdf` recursively by case-insensitive filename!
2. Render auto-cropped, web-optimized WebPs + covers + thumbnails:
   ```powershell
   python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\download_and_render_webps.py --category 02_quran_tafsir --pdf-dir "D:\MaktabaJibreel_PDFs" --workers 4
   ```
   *(Omit `--category` to process all 16 categories. Check `reports/webp_render_report.json` for `mismatch_count` and `missing_pdfs`.)*
3. Re-run `audit_category.py --category <slug>` to update `catalog.json` with final WebP counts/sizes.

### Phase C — Track 3 Gemini Vision OCR (P1 → P2 → P3)
1. Open a prompt `.txt` from `<category>/prompts/` (start with P1: `02_quran_tafsir`, `07_hadith`, `05_seerah`, `04_fatawa`, `03_fiqh_usul`).
2. Paste into a fresh Gemini Task session. (Optionally attach matching PDFs if any prompt's PDF isn't on public mirrors or Drive links require manual upload.)
3. When Gemini returns ZIPs (`books_*_text_and_json.zip` + `books_*_webps_partN.zip`), drop them into `<category>/results/`.
4. Run the 2-step ingest & audit pipeline:
   ```powershell
   python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\extract_and_organize_cat.py --category <slug>
   python -u maktaba_jibreel_categories\00_SHARED_SCRIPTS\audit_category.py --category <slug>
   ```
5. Check `<category>/reports/audit_report.json`:
   - Confirm `ufffd == 0`, `devanagari == 0`, `markdown_code_fences == 0`, `watermarks == 0`, `missing_page_records == 0`.
   - Review any `partial_recovered/` items or `blocked_copyright_filter` counts honestly.
6. Only **after** verifying `audit_report.json`, delete the extracted ZIPs from `<category>/results/` to reclaim disk space.
7. Tick off the completed batch in **Section 3** of this file!

### Phase D — Future SQLite+FTS5 Database & Reader Integration
When categories are completed (either individually or all together):
- Build a per-category SQLite+FTS5 DB (`<category>/db/library.sqlite`) using the exact same normalized 3NF schema as `../scripts/build_sqlite.py` (`batches`, `authors`, `categories`, `publishers`, `series`, `books`, `book_pages`, `toc_entries`, `excluded_items`, `audit_issues` + `pages_fts`, `toc_fts`, `books_fts` with `unicode61 remove_diacritics 0` + normalized diacritic-stripped column).
- Optionally extend `../app.py` with a category/library switcher so you can browse `0Khutbat` + all 16 Maktaba Jibreel categories from one local web UI.

---

## 6. Hard Quality, Schema & Image Optimization Rules

### Honorific Rule (Strict)
- **Deceased scholars:** `رحمۃ اللہ علیہ` / `Rahmatullahi Alayh` (replace any `دامت برکاتہم` / `مدظلہ` / `(db)`).
- **Living scholars** (e.g., Mufti Taqi Usmani, Mufti Shuaibullah Khan Miftahi, Maulana Khalid Saifullah Rahmani, etc.): `حفظہ اللہ` / `Hafizahullah` (NEVER `رحمۃ اللہ علیہ`).
- Always verify on the book's cover/preface when uncertain.

### Zero-Shortcut Digitization Rule
- NEVER use Tesseract or PDF text extraction (`pypdf`, `pdftotext`, `pdfminer`, `PyMuPDF` text layer) for Track 3 scans.
- `0` Devanagari (`U+0900–U+097F`), `0` `U+FFFD`, `0` markdown code fences (`` ``` ``), `0` scan website watermarks.
- Never fabricate, summarize, or silently drop pages. Tag honest filter blocks with `"status": "blocked_copyright_filter"`.

### Safe Margin Auto-Crop & Utmost Web-Ready WebP Optimization
- **Safe Margin Auto-Crop (`pages/*.webp` ONLY — never aggressively crop full-bleed `cover.webp`):**
  - Grayscale → `5×5` median filter despeckle → ink bounds `gray < 185`, ignoring thin outer scan bars/edge shadows.
  - Keep safe padding (`~1.5–2%` / `14–20px`) on all 4 sides so zero letters, harakaat, page numbers, headers, footnotes, or borders are clipped.
  - Skip blank pages or any crop removing `>68%` of total area (safety guard for sparse title/chapter pages).
- **Utmost Web-Ready WebP Encoding (visually lossless for web apps & websites):**
  - `pages/*.webp`: max edge `<=1280px`, `quality=70, method=6, smart_subsampling=True, use_sharp_yuv=True`, metadata stripped (grayscale scans encoded as `L` mode to avoid chroma bloat).
  - `cover.webp`: max edge `<=700px`, `quality=78, method=6, smart_subsampling=True, use_sharp_yuv=True`.
  - 180px base64 thumbnail: `quality=60, method=6`.
  - Replace existing files only when strictly smaller; record final `width`, `height`, and `size_bytes` in `pages_meta.json`.

### Locked Canonical Schema v2.0 (`books/<slug>/book.json`)
- Top-level: `schema_version: "2.0"`, `slug`, `mjbz_id`, `series`, `vol_num`, `title_urdu`, `title_english`, `title_arabic`, `title_roman_urdu`, `author_urdu` (flat string), `author_english` (flat string), `honorific_status` (`living`|`deceased`|`unknown`), `publisher`, `category`, `language`, `direction` (`rtl`|`ltr`), `page_count` (int), `text_pages_count`, `blank_pages_count`, `blank_pages`, `text_char_count`, `toc_count`, `page_offset`, `source_url`, `pdf_filename`, `has_pdf_source`, `text_source` (`maktaba_jibreel_unicode`|`vision_unicode`), `cover_image: "cover.webp"`, `full_text_file: "full_text.txt"`, `total_webp_bytes`, `generated_at`, `toc: []`, `pages: []`.
- Each `pages[]` item: `page_number` (int 1..N), `printed_page`, `image` (`"pages/page-0001.webp"`), `width`, `height`, `size_bytes`, `text_source`, `is_blank`, `blank_reason`, `status` (`"ok"`|`"blank"`|`"blocked_copyright_filter"`), `text`.

---

## 7. Key Lessons Learned (Don't Repeat Past Mistakes!)

1. **Don't trust `DATASETS.md` "3,341 text books" blindly:** That threshold (`>=5,000` total chars) included hundreds of image-only scans carrying only TOC headings, repeated headers, or bare Qur'an ayahs (`1185`/`1186` `تفسیر حقانی`, `1004` `آپ کے مسائل`, `1007` `آج کا سبق`, `1288` `انوار الباری`). Direct `.mjbz` density + coverage triage fixed this cleanly.
2. **Watch for low-`avg` genuine Unicode editions:** 7 complete **6,348-ayah** Unicode Qur'an translations (e.g., Ahmad Ali Lahori, Jalandhari, Pickthall, Daryabadi) and 9 **Shamela Arabic Unicode-only** volumes (`ملتقى الأبحر`, `سنن سعيد بن منصور`, etc.) had `avg 152–332 chars/page` — catching them moved **59,055 pages** to Track 1 and eliminated **9 wasted Gemini prompts** (`128 → 119`)!
3. **Chunk Gemini prompts by page budget, not book count:** Periodicals average ~69 pages/issue while Dars-e-Nizami averages ~390 pages/vol. Targeting **~7,200 pages/prompt** (capped at 50 books/prompt) keeps every Gemini run safe under its ~19 GB sandbox disk limit.
4. **Refusal-safe prompt phrasing:** Never write "retry previously copyright-filter-blocked books" or bundle living-author blocked sets together in a mega-prompt. Keep prompts clean and bibliographic, and log any genuine filter blocks cleanly as `blocked_copyright_filter`.
5. **Known edge cases already flagged:**
   - **3 low-Urdu non-Unicode Qur'an books** explicitly demoted to OCR: `1185`, `1242`, `3979`.
   - **1 OCR book without `pdf_filename`:** `#460` (`ماہنامہ البینات کراچی ذوالقعدہ ۱۴۳۰ھ - نومبر ۲۰۰۹`) in `06_periodicals`.
6. **Environment & coding rules:**
   - Windows PowerShell 5.1 (use `;`, never `&&`).
   - **Zero comments in code** unless explicitly requested.
   - **Never** run browser automation / E2E harnesses unless asked; **never** leave background processes running.
   - **Never** modify `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info`, `C:\phpserver\www\PeerZulfiqarSB`, or `C:\phpserver\www\0Khutbat` parent files.

---

## 8. Completed Progress Log

- [x] Direct read-only scan of all **5,181** `.mjbz` SQLite databases (2026-12-30)
- [x] Cross-check & skip **751** `0Khutbat` overlap books (`00_KHUTBAT_OVERLAP_SKIPPED.json`)
- [x] Triage **134** partial/ambiguous books (`23` promoted to Track 1, `111` routed to Track 3)
- [x] Rescue `7` full Unicode Qur'an translations + `9` Shamela Arabic Unicode-only books + `1` single-page note to Track 1; demote `3` low-Urdu non-Unicode Qur'an books (`1185`, `1242`, `3979`) to OCR
- [x] Build all **16 category folders**, manifests, TSVs, and **119** v2.1 Gemini prompt `.txt` files
- [x] Write & `py_compile`-verify all **6** shared pipeline scripts in `00_SHARED_SCRIPTS/`
- [x] Smoke-test `extract_local_unicode.py` + `audit_category.py` on `16_lughat_dictionaries` (`5` books, `5,170p`, `12,405,907` chars, `21,227` TOC, **0** text/encoding errors)
- [x] Update `..\GEMINI.md` Section 7 with final post-triage counts
- [x] Initialize Git + `.gitignore`, create public GitHub repo, and push initial 2,439 `<100 MB` files (`31e504a9`, 2026-12-31)
- [x] Extract & audit `02_quran_tafsir` (Batches 01–09; `103` books, `54,069p`, `120.06M` chars, `12,673` TOC; 2 corrupt chunks in B05 awaiting re-download)
- [x] Extract & audit `03_fiqh_usul` (ALL 11/11 batches; `196` books, `67,178p`, `120.12M` chars, `34,055` TOC, `0` encoding errors, `0` missing WebPs/TOC, `0` blocked + `16` `partial_recovered` WebP dirs; `75,235` WebPs / `5.85 GiB`)
- [x] Extract & audit `04_fatawa` (ALL 10/10 batches; `113` books, `62,875p`, `113.92M` chars, `18,135` TOC; `0` missing WebPs, `0` missing TOC, `0` encoding errors; `mj-04-fatawa-webps` released)
- [x] Extract & audit `05_seerah` (Batches 01–07; `89` books, `42,856p`, `74.78M` chars, `20,608` TOC; 1 corrupt chunk `webps_part053.zip` in B04 awaiting re-download)
- [x] Extract & audit `07_hadith` (ALL 4/4 batches; `68` books, `29,028p`, `63.24M` chars, `17,723` TOC, `issues={}`, `29,028` WebPs / `2.72 GiB`; `749` blocked)
- [x] Extract & audit `08_adab_language` (ALL 4/4 batches; `31` books + `2` `partial_recovered`, `23,125p`, `60.76M` chars, `1,968` TOC, `24,271` WebPs / `3.25 GiB`)
- [x] Extract & audit `09_khatm_nubuwwat` (ALL 3/3 batches; `30` books + `14` `partial_recovered`, `15,004p`, `24.60M` chars, `1,551` TOC, `22,617` WebPs / `1.89 GiB`)
- [x] Extract & audit `10_arabic_books` (ALL 2/2 batches; `15` books + `3` `partial_recovered`, `9,068p`, `12.58M` chars, `805` TOC, `10,202` WebPs / `0.72 GiB`)
- [x] Extract & audit `11_history_travel` (ALL 3/3 batches — **ALL 19/19 P2 DONE!**; `35` books, `20,308p`, `55.68M` chars, `8,348` TOC, `20,308` WebPs / `2.08 GiB`)
- [x] Extract & audit `01_dars_nizami` Batches `01`–`16` of `49` (`188` books + `50` `partial_recovered`, `87,373p`, `180.93M` chars, `34,388` TOC, `3,399` blocked, `117,414` WebPs in `books/` / `14.74 GiB` + `3,658` partial)
- [x] Extract & audit `13_duas_wazaif` (ALL 1/1 batch; `6` books + `2` `partial_recovered`, `1,376p` complete, `2.13M` chars, `475` TOC, `issues={}`, `2,838` total WebPs)
- [x] Extract & audit `14_contemporary` (ALL 1/1 batch; `7` books, `3,485p`, `6.04M` chars, `325` TOC, `issues={}`, `3,485` WebPs / `0.28 GiB`)
- [x] Extract & audit `12_islahi_remaining` (ALL 3/3 batches; `72` books, `14,158p`, `22.02M` chars, `4,871` TOC; `missing_some_webps: 2`)
- [x] Extract & audit `15_aqeedah_kalam` (ALL 1/1 batch; `7` books, `2,414p`, `3.59M` chars, `923` TOC; `issues={}`)
- [x] Extract & audit `16_lughat_dictionaries` (Track 1 + Track 3 complete; `7` books, `7,811p`, `22.65M` chars, `21,337` TOC; 5 Track 1 await WebPs)
- [x] Update 88 pending prompts + `build_category_scaffolds.py` + docs to use direct PDFs folder `1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh` as #1 primary and `1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR` as fallback (2027-01-01)
- [ ] Run `extract_local_unicode.py --all` for the remaining 15 categories (**2,159** books)
- [ ] Download Google Drive PDFs locally & run `download_and_render_webps.py` for Track 1 (**1,292** PDFs)
- [ ] Fix remaining P1 corrupt chunks (`02_quran_tafsir` B05, `05_seerah` B04) → extract → audit → clean `results/`
- [x] Execute ALL **19/19 P2** Gemini OCR prompts (complete 2027-01-02)
- [ ] Execute remaining P3 Gemini OCR prompts (`01_dars_nizami` 33 left, `06_periodicals` 10) → extract → audit → clean `results/`
- [ ] Build unified SQLite+FTS5 DB & hook into `app.py`
- [ ] Publish big artifacts (`db/maktaba.sqlite`, ZIPs, page WebP archives) via GitHub Releases (`curl.exe` for `>150 MB` assets)

---

## 9. Quick Resume Prompt for Future AI Sessions

Paste this in any future chat to resume cleanly with zero wasted exploration:

> Read `GEMINI.md` and `maktaba_jibreel_categories/00_FULL_MASTER_PLAN.md` first. Keep `Maktaba Jibreel Andriod Version With Books and info`, `0Khutbat`, and `PeerZulfiqarSB` strictly read-only. Check root `results/` (leaving any active `*.crdownload` untouched), `maktaba_jibreel_categories/*/results/`, and `git status -sb`, then tell me the next pending step from Section 8. When pushing large updates to GitHub, commit/push in small batches (~15–20 MB packed) with `-c http.version=HTTP/1.1 -c http.postBuffer=1048576` to avoid HTTP 408 timeouts.
