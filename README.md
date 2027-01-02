# 📚 Maktaba v2.0 — Digital Islamic Library, Reader App & Digitization Pipeline

> **English + اردو — Complete Documentation (مکمل دستاویز)**
> Snapshot date: **1 January 2027** · Status: **Work in progress** (more books and data are being added)
> Owner: **Yasin Ullah** · Bannu Software Solutions

---

## 📑 Table of Contents / فہرست

**English**

1. [What Is This App?](#1-what-is-this-app)
2. [Live Snapshot & Numbers](#2-live-snapshot--numbers)
3. [Key Features of the Reader App](#3-key-features-of-the-reader-app)
4. [Quick Start](#4-quick-start)
5. [Repository Structure](#5-repository-structure)
6. [How the App Works (User Flow)](#6-how-the-app-works-user-flow)
7. [Reader App API Reference](#7-reader-app-api-reference)
8. [Database (SQLite + FTS5)](#8-database-sqlite--fts5)
9. [Data Pipeline & Scripts](#9-data-pipeline--scripts)
10. [Batch Status (18 Batches)](#10-batch-status-18-batches)
11. [Maktaba Jibreel Full-Library Expansion](#11-maktaba-jibreel-full-library-expansion)
12. [Content Quality & Domain Rules](#12-content-quality--domain-rules)
13. [Reports & Audit Outputs](#13-reports--audit-outputs)
14. [Workflow When New ZIPs Arrive](#14-workflow-when-new-zips-arrive)
15. [Known Limitations & Pending Work](#15-known-limitations--pending-work)
16. [FAQ](#16-faq)
17. [Credits](#17-credits)
18. [Copyright, License & Disclaimer](#18-copyright-license--disclaimer)

**اردو**

1. [یہ ایپ کیا ہے؟](#اردو-1--یہ-ایپ-کیا-ہے)
2. [موجودہ اعداد و شمار](#اردو-2--موجودہ-اعداد-و-شمار)
3. [ریڈر ایپ کی خصوصیات](#اردو-3--ریڈر-ایپ-کی-خصوصیات)
4. [شروع کرنے کا طریقہ](#اردو-4--شروع-کرنے-کا-طریقہ)
5. [فولڈر کی ساخت](#اردو-5--فولڈر-کی-ساخت)
6. [ایپ کا مکمل نظام (یوزر فلو)](#اردو-6--ایپ-کا-مکمل-نظام-یوزر-فلو)
7. [ایپ کے API کی تفصیل](#اردو-7--ایپ-کے-api-کی-تفصیل)
8. [ڈیٹابیس (SQLite + FTS5)](#اردو-8--ڈیٹابیس-sqlite--fts5)
9. [ڈیٹا پائپ لائن اور اسکرپٹس](#اردو-9--ڈیٹا-پائپ-لائن-اور-اسکرپٹس)
10. [بیچ کی صورتحال (18 بیچ)](#اردو-10--بیچ-کی-صورتحال-18-بیچ)
11. [مکتبہ جبرئیل مکمل لائبریری توسیع](#اردو-11--مکتبہ-جبرئیل-مکمل-لائبریری-توسیع)
12. [معیار اور شرعی اصول](#اردو-12--معیار-اور-شرعی-اصول)
13. [رپورٹس اور آڈٹ](#اردو-13--رپورٹس-اور-آڈٹ)
14. [نئی ZIP فائلیں آنے پر کام کا طریقہ](#اردو-14--نئی-zip-فائلیں-آنے-پر-کام-کا-طریقہ)
15. [حدود اور باقی کام](#اردو-15--حدود-اور-باقی-کام)
16. [عام سوالات](#اردو-16--عام-سوالات)
17. [تخلیق کار](#اردو-17--تخلیق-کار)
18. [کاپی رائٹ، لائسنس اور ڈس کلیمر](#اردو-18--کاپی-رائٹ-لائسنس-اور-ڈس-کلیمر)

---

# ENGLISH

## 1. What Is This App?

**Maktaba v2.0** is a complete local (offline) Islamic digital library for Urdu and Arabic books. It has three parts:

1. **The Library Data (`maktaba/`)** — extracted books, each with:
   - Full Urdu/Arabic Unicode text for every page (no images-only text)
   - High-quality WebP page scan images and a cover image
   - A 4-language Table of Contents (Urdu, English, Arabic, Roman Urdu), with printed page and PDF page numbers
   - Metadata (title, author, honorific, language, direction, counts)
2. **The Reader App (`app.py`)** — a zero-dependency Python web app that starts a local server on `127.0.0.1:8765` and opens a fast browser reader with browsing, filtering, 3-scope search, TOC navigation, page text + scan viewer, and adjustable font size.
3. **The Digitization Pipeline (`scripts/` + `maktaba_jibreel_categories/`)** — scripts that extract incoming ZIP archives, audit quality, rebuild the SQLite full-text database, apply repairs, and expand the library from the Maktaba Jibreel source collection (5,181 books).

**Purpose in one line:** Turn thousands of scanned Urdu/Arabic Islamic books into one fast, searchable, self-contained digital library that works fully offline in any browser, with honest quality reporting and no data loss.

> The project is a **work in progress**. More volumes and batch results are arriving continuously. Numbers in this README are a snapshot of **1 January 2027**.

---

## 2. Live Snapshot & Numbers

### Library Database (`db/maktaba.sqlite` → `v_library_stats`)

| Metric | Value |
|---|---:|
| Books | **704** |
| Total pages | **176,305** |
| Pages with transcribed text | **174,007** |
| Pages marked blank | **713** |
| Page scan images (WebP) | **167,867** |
| Total WebP size | **21.98 GB** |
| Total Unicode characters | **267,364,845** |
| Core TOC entries (4-language) | **75,182** |
| Extra TOC entries (supplemental) | **5,544** |
| Authors (deduplicated records) | **104** |
| Series | **56** |
| Publishers | **17** |
| Categories | **28** |
| Languages | Urdu: 703 · Arabic: 1 (all RTL) |
| Books with complete page scans | **680** |
| Books missing page scans | **24** (15 `missing_all_webps`, 9 `missing_some_webps`) |
| Logged exclusions | **78** |
| Audit errors | **24** (`missing_all_webps` 15, `missing_some_webps` 9) |
| Audit warnings | **48** (`empty_unmarked_pages` 48) |
| Audit info | **3** (`no_toc` 3) |
| Search synonym groups / terms | **280 / 732** |
| Schema version | **2.0** |
| DB build time | 2026-12-31T05:01:22 UTC (`2,052.39 MiB`) |

### Library Quality (from `reports/audit_report.json`)

- `U+FFFD` replacement characters: **0**
- Devanagari pages: **0**
- Markdown code-fence pages: **0**
- Scan-watermark pages: **0**

### Maktaba Jibreel Expansion (`maktaba_jibreel_categories/`)

| Metric | Value |
|---|---:|
| Source library books (`.mjbz` SQLite) | **5,181** |
| Skipped as already covered by `0Khutbat` | **751** |
| Non-Khutbat books to digitize | **4,430** |
| Track 1 — Local Unicode (no Gemini OCR), books | **2,164** |
| Track 1 — pages | **921,242** |
| Track 3 — Gemini Vision OCR, books | **2,266** |
| Track 3 — pages | **794,823** |
| Ready-to-paste OCR prompt files | **119** |
| Category folders | **16** |
| Track 3 prompts completed | **40 / 119 clean** (**42 / 119 extracted**) |
| Categories completed / near-complete | `03_fiqh_usul` (11/11, 196 books), `04_fatawa` (10/10, 113 books), `12_islahi_remaining` (3/3, 72 books), `15_aqeedah_kalam` (1/1, 7 books), `16_lughat_dictionaries` (Track 1 + 3, 7 books), `02_quran_tafsir` (8/9 clean, 103 books), `05_seerah` (6/7 clean, 89 books) |

### `results/` Cleared & Gap Tracker (2027-01-01)

All **14** verified-clean ZIPs (`6.66 GB`) and all **5** partially corrupt ZIPs (`5.22 GB`, after extracting every CRC-clean entry) were deleted so **`results/` is 100% empty** (`539.06 GB` free on `C:\`). Every remaining missing WebP and corrupt chunk is tracked in **`reports/missing_and_corrupt_gaps.json`** for the final gap-fill pass.

---

## 3. Key Features of the Reader App

`app.py` is a single-file, zero-dependency app (Python standard library only).

### 3.1 Header & Live Stats Bar
- Brand link **Maktaba v2.0** — clicking it returns to the full book browse view and clears search.
- Live stat chips loaded from the database: **Books**, **Pages**, **TOC**, **GB WebP**.

### 3.2 Browse View (Book Catalog)
- Responsive card grid (auto-fill, 230px minimum card width).
- Each card shows: cover image (lazy-loaded) or "No Cover", Urdu title in Nastaliq (RTL), English title, author (Urdu/English), page count, TOC count, batch ID badge, and a yellow **No WebP** warning badge when page scans are missing.
- Clicking any card opens the reader at page 1.
- Shows "Showing X of Y books" and pagination (24 books per page, **Prev / Next**).
- Sort order: batch ID, then slug.

### 3.3 Filters (Browse)
- **All Authors** dropdown — every author with book count, sorted by count.
- **All Batches** dropdown — every batch with extracted count.
- **Missing WebPs only** checkbox — shows only books whose page scans are incomplete.
- All filters reset pagination to page 1.

### 3.4 Search (3 Scopes)
- Search box placeholder: *"Search Urdu, Arabic, English, or Roman Urdu..."*.
- **Inside Pages** (`pages`) — full-text search inside every book page. The query is normalized (harakaat/diacritics stripped; Alef/Yeh/Kaf/Heh variants unified) so spelling differences do not break search. Results show the book title, **PDF page number**, **Printed page number** (if known), and a highlighted snippet with `<mark>` around the matched words.
- **TOC Headings** (`toc`) — searches all 4-language TOC titles plus normalized titles. Results show the heading, book, and TOC page; clicking jumps to that page in the reader.
- **Book Titles** (`books`) — searches book titles (Urdu, English, Arabic, Roman Urdu) and author names. Clicking opens the book.
- Pagination (24 results per page), result count line, **Clear** button when a query is active.
- Clicking any result opens the reader at the exact matching page.

### 3.5 Reader View
- **TOC sidebar** — full hierarchical contents (3 levels: chapter / sub-section / detail), click any entry to jump to its page. Shows entry count and page number per entry.
- **Page text pane** — Nastaliq Urdu typography, right-to-left, selectable text, 2.1 line-height for readability.
- **Page scan pane** — side-by-side WebP image of the original printed page. **Show Scan / Hide Scan** toggle button (only shown when page images exist).
- **Font size controls** — **A-** and **A+** buttons (0.9rem to 2.4rem in 0.15rem steps).
- **Page navigation** — **Prev Page**, page number input + **Go**, **Next Page**, and "of N" counter with the printed page number displayed when available.
- **Keyboard navigation** — `←` / `→` arrow keys flip pages (ignored while typing in inputs).
- **Back** button returns to search results (if search was active) or browse.
- Blank/missing page messages: "Marked blank page" or "No transcribed text for this page".
- Book header shows title, author, page count, batch ID.

### 3.6 UI / UX
- Automatic **light / dark theme** from the system color scheme.
- Fully **responsive** layout — mobile stacks the TOC, reader panes, and grid controls.
- **Urdu RTL support** with `unicode-bidi: plaintext` and Nastaliq font stack ("Jameel Noori Nastaleeq", "Noto Nastaliq Urdu", fallbacks).
- Media served with `Cache-Control: public, max-age=86400` for fast repeat loads.
- All user-supplied text is HTML-escaped; search snippets are escaped before safe `<mark>` wrapping.
- Server binds only to `127.0.0.1` (localhost) and uses a **read-only** SQLite connection.

---

## 4. Quick Start

**Requirements:** Windows (or any OS) with **Python 3** (tested on 3.13.7) — no pip packages needed.

1. Make sure `db/maktaba.sqlite` exists. If not, rebuild it (see Section 9).
2. Run the app:

```bash
python app.py
```

3. The server starts at `http://127.0.0.1:8765` and opens your default browser automatically.
4. Press `Ctrl+C` in the terminal to stop the server.

**Note:** `.gitignore` excludes `*.sqlite`, `**/pages/*.webp`, `results/`, and `*.zip`. A fresh clone must either receive the data files or run the pipeline to regenerate them.

**Changing the port/host:** edit `HOST` and `PORT` at the top of `app.py`.

---

## 5. Repository Structure

```text
All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin/
├── app.py                                  # Local reader web app (Python stdlib only)
├── LICENSE                                 # Proprietary license, copyright notice & Durood condition
├── COPYRIGHT.md                            # Layered rights, attribution & takedown policy
├── DISCLAIMER.md                           # Legal, scholarly & OCR accuracy disclaimer
├── GEMINI.md                               # Project guide & operations handbook
├── 00_MASTER_EXECUTION_SCHEDULE.md         # 4-wave × 4-account schedule (663 volumes)
├── 00_VERIFIED_SOURCES_AND_CATALOG.json    # Master catalog of assigned volumes
├── 00_EXCLUDED_AND_DUPLICATES.txt          # 49 already-done + 6 duplicate entries
├── books_list.txt                          # Raw 718-line source list
├── MISSING_AND_ISSUES_GEMINI_PROMPT.txt    # Prompt for gaps/exclusions/issues
├── REUSABLE_MASTER_TEMPLATE_..._FOR_GEMINI_TASKS.txt
├── prompts/                                # 16 wave/account Gemini mega-prompts
├── remaining_5_prompts/                    # 7 follow-up prompts (wave03_acc3 parts, missing WebPs, acc5B/5C)
├── results/                                # Incoming ZIP drop folder (gitignored; delete after verified extraction)
├── db/
│   └── maktaba.sqlite                      # Normalized SQLite + FTS5 database (~2.05 GB)
├── maktaba/                                # Canonical extracted library
│   ├── catalog.json                        # Unified master catalog of all 704 books
│   ├── toc_index.json                      # Unified 4-language TOC index (75,182 entries)
│   ├── excluded_log.json                   # Consolidated exclusion log (78 items)
│   ├── batch_registry.json                 # Maps every book slug → source batch_id
│   ├── catalogs_by_batch/                  # Original per-batch catalog/toc/manifest JSONs
│   ├── extra_sources/                      # extra_toc_index.json, search_synonyms.json
│   ├── remediation_archive/                # Recovered patches, edition-mismatch WebPs, manifests
│   └── books/<slug>/                       # One folder per book (704 folders)
│       ├── book.json                       # Schema v2.0 metadata, TOC, per-page OCR text
│       ├── full_text.txt                   # Plain UTF-8 page-marked text
│       ├── cover.webp                      # Cover image (max 700px)
│       ├── pages_meta.json                 # Per-page dimensions/sizes (when supplied)
│       └── pages/page-0001.webp ...        # Auto-cropped page scans (max 1280px)
├── reports/
│   ├── audit_report.json                   # Full integrity/quality audit output
│   ├── github_releases_progress.json       # Live tracker of uploaded/held GitHub Release WebP assets & SHA-256
│   ├── empty_pages_ranges.json             # PDF page ranges of unmarked empty pages
│   ├── new_batches_issues_2026-12-30.txt   # Supplemental issue tracker
│   ├── remain_acc5a_sources.json           # Source verification data
│   └── REMAIN_ACC5A_Summary_Report.md      # Bibliographic lookup report (47 titles)
├── scripts/
│   ├── extract_and_organize.py             # Extracts standard & nested ZIPs from results/
│   ├── apply_remediation.py                # Applies repair patches (text/WebPs)
│   ├── audit_library.py                    # Validates JSON/WebPs/OCR/watermarks; rebuilds unified JSONs
│   ├── build_sqlite.py                     # Rebuilds db/maktaba.sqlite with FTS5 indexes & views
│   ├── upload_webp_releases.py             # Packs ZIP_STORED WebPs & uploads Releases via curl.exe
│   ├── sync_gdrive_ci.py                   # Incremental Google Drive backup/mirror script (manual GH Action)
│   └── sync_kaggle_ci.py                   # Incremental Kaggle dataset sync script (manual GH Action)
└── maktaba_jibreel_categories/             # Full-library expansion (16 categories, 4,430 books)
    ├── 00_FULL_MASTER_PLAN.md              # Master plan & handover guide
    ├── 00_MASTER_EXECUTION_SCHEDULE.md     # Category schedule table
    ├── 00_MASTER_INDEX.json                # Machine-readable index (16 categories, 119 prompts)
    ├── 00_KHUTBAT_OVERLAP_SKIPPED.json     # 751 skipped overlap books
    ├── 00_PARTIAL_TRIAGE_REPORT.json       # Audit log of 134 triaged partial books
    ├── 00_SHARED_SCRIPTS/                  # 6 shared pipeline scripts
    ├── 01_dars_nizami/ ... 16_lughat_dictionaries/
    │   ├── category_info.json              # Category totals + prompt manifest
    │   ├── unicode_local_list.json         # Track 1 books
    │   ├── partial_triage_list.json        # Routed partial books
    │   ├── ocr_needed_list.json            # Track 3 books
    │   ├── pdf_manifest.tsv                # Full list for Excel/Sheets/scripts
    │   ├── prompts/                        # Ready-to-paste Gemini prompt .txt files
    │   ├── results/                        # Incoming ZIPs for this category
    │   ├── maktaba/                        # catalog.json, toc_index.json, books/<slug>/
    │   ├── db/                             # Optional per-category SQLite
    │   └── reports/                        # audit_report.json, webp_render_report.json
    └── ...
```

---

## 6. How the App Works (User Flow)

1. Browser loads `/` → page shell loads → app calls `/api/stats` and `/api/filters` → header chips and filters populate.
2. Default view is **Browse** → `/api/books?offset=…&limit=24&author_id=…&batch_id=…&missing_webps=1` → book cards render.
3. User types a query → chooses scope → submits → `/api/search?q=…&scope=pages|toc|books` → results with snippets render.
4. User clicks a book or a result → `/api/book/<slug>?page=N` → book metadata, page text, page image path, and full TOC load → **Reader** renders.
5. TOC click, page input, Prev/Next, or arrow keys change `state.page` → the same `/api/book/<slug>?page=N` endpoint is called again.
6. **Back** returns to Search (if `q` exists) or Browse, keeping previous filters and offsets.
7. Media requests go to `/media/<slug>/<file>` (e.g., `cover.webp`, `pages/page-0001.webp`); the server resolves inside `maktaba/books/` and rejects path traversal or missing files with 404.

---

## 7. Reader App API Reference

All responses are JSON (`application/json; charset=utf-8`) except `/`, `/index.html`, and `/media/*`.

| Method | Endpoint | Parameters | Response | Notes |
|---|---|---|---|---|
| GET | `/` or `/index.html` | — | Full HTML page (inline CSS + JS) | Single-page app shell |
| GET | `/media/<slug>/<path>` | path under book folder | Binary file with MIME type | `Cache-Control: public, max-age=86400`; path-traversal guarded; 404 if outside `maktaba/books/` or missing |
| GET | `/api/stats` | — | Row of `v_library_stats` | Books, pages, WebPs, chars, TOC, audit counts |
| GET | `/api/filters` | — | `{authors: [{id,label,cnt}], batches: [{batch_id,extracted_count}]}` | Authors sorted by book count; batches with data only |
| GET | `/api/books` | `offset`, `limit` (1–100, default 24), `author_id`, `batch_id`, `missing_webps=1` | `{total, items:[...]}` | Filtered browse list; ordered by batch, slug |
| GET | `/api/search` | `q`, `scope` (`pages`\|`toc`\|`books`, default `pages`), `offset`, `limit` | `{total, items:[...]}` | Empty `q` → `{total:0, items:[]}`; pages snippet uses safe `<mark>` highlights |
| GET | `/api/book/<slug>` | `page` (default 1) | `{book, page, toc}` | 404 `{error:"Book not found"}` if slug missing; `page` may be `null` |

Search details:
- **pages**: matches `text_normalized` (diacritic-stripped, letter-normalized) via FTS5; ranked by relevance; returns `slug, page_number, printed_page, title_urdu, snippet`.
- **toc**: matches original 4-language fields OR normalized title; returns heading titles, `pdf_page`, and book titles.
- **books**: matches `books_fts` (4-language title + author); returns `slug, title_urdu, title_english, author_urdu, author_english, page_count`.
- FTS5 errors and other server exceptions are returned as `{"error": "..."}` with HTTP 500.

---

## 8. Database (SQLite + FTS5)

Path: `db/maktaba.sqlite` (single portable file, `journal_mode = DELETE`, `ANALYZE`, `VACUUM`). FTS tokenizer: `unicode61 remove_diacritics 0`.

### Core Tables

| Table | Purpose |
|---|---|
| `db_meta` | Build metadata: schema_version 2.0, built_at, totals, tokenizer |
| `batches` | Wave/account tracking: scope, status, assigned/extracted/excluded counts, rollups |
| `authors` | Deduplicated scholars with `honorific_status` (`living`/`deceased`/`unknown`), Urdu & English honorifics |
| `categories` | 28 normalized categories (e.g., Tasawwuf & Islah, Fiqh & Ethics, Dawah & Tableegh) |
| `publishers` | 17 normalized publishers |
| `series` | 56 series (multi-volume sets) with slug, titles, author |
| `books` | 704 rows: slug, FKs, 4-language titles, subtitles, descriptions, language, direction, counts, flags (`has_cover`, `has_full_text`, `has_all_webps`), `rel_dir`, raw metadata JSON |
| `book_pages` | One row per page: page_number, printed_page, image_path, dimensions, size, text_source, is_blank, blank_reason, char_count, full text |
| `toc_entries` | Hierarchical 4-language TOC: parent_id, level, entry_type, sort_order, printed_page, pdf_page, image_path, source |
| `extra_toc_entries` | Supplemental headings from other sources (5,544 rows) |
| `synonym_groups` / `synonym_terms` | 280 Urdu synonym groups / 732 terms (normalized forms) stored for query expansion |
| `excluded_items` | 78 excluded books with `category_code`, reason, page counts, source URL, raw JSON |
| `audit_issues` | Persisted audit findings (`error` / `warning` / `info`) keyed by book & batch |

### FTS5 Tables
- `pages_fts` — `text` + `text_normalized` (Alef/Yeh/Kaf/Heh unified, harakaat stripped) + slug, page_number, printed_page.
- `toc_fts` — all 4 TOC languages + `title_normalized`.
- `books_fts` — titles (4 languages), author names, slug, book_id.

### Views
- `v_books_full` — full joined book catalog (author, series, category, publisher, batch, counts, flags, webp MB).
- `v_batch_summary` — per-batch progress with `webp_gb`.
- `v_library_stats` — single-row KPI summary (used by the app header).
- `v_books_needing_attention` — books missing WebPs/covers/full text or carrying error/warning issues (70 rows).

### Quick Query Examples

```sql
SELECT * FROM v_library_stats;
SELECT * FROM v_batch_summary;
SELECT slug, page_number, snippet(pages_fts, 4, '[', ']', '...', 12)
FROM pages_fts WHERE pages_fts MATCH 'توبہ' LIMIT 20;
SELECT slug, title_urdu, title_english FROM toc_fts WHERE toc_fts MATCH 'sabr' LIMIT 20;
SELECT slug, title_urdu FROM v_books_needing_attention;
```

---

## 9. Data Pipeline & Scripts

All commands run from the repository root with `python`.

### Main Library (`scripts/`)

| Script | What it does |
|---|---|
| `extract_and_organize.py` | Reads `results/` ZIPs (standard `books_waveXX_account_Y_*.zip` and known nested bundle names), safely extracts each `books/<slug>/` folder into `maktaba/books/`, copies per-batch catalogs into `maktaba/catalogs_by_batch/`, copies the 90 pre-completed PeerZulfiqar volumes from the read-only external source when present, and updates `maktaba/batch_registry.json`. Skips path traversal and already-extracted identical files. |
| `apply_remediation.py` | Applies repair ZIPs: recovered section-A text patches, section-D WebP patches, slug aliases, and rebuilds `full_text.txt`; archives mismatched-edition WebPs and manifests in `maktaba/remediation_archive/`. |
| `audit_library.py` | Scans every book folder; checks `book.json` validity, pages, page numbering gaps, WebPs count vs page count, cover, `full_text.txt`, U+FFFD, Devanagari, markdown fences, scan watermarks, unmarked empty pages, TOC presence; writes `reports/audit_report.json`, rebuilds `maktaba/catalog.json`, `maktaba/toc_index.json`, `maktaba/excluded_log.json`, and `reports/empty_pages_ranges.json`. |
| `build_sqlite.py` | Rebuilds `db/maktaba.sqlite` from the catalog and per-book JSONs: creates schema, honors, categories, publishers, series, books, pages, TOC, synonyms, exclusions, audit issues, FTS5 tables, and views; writes `db_meta`. Uses a temp DB file and swaps it in at the end. |

**Standard pipeline order:**

```bash
python -u scripts/extract_and_organize.py
python -u scripts/apply_remediation.py
python -u scripts/audit_library.py
python -u scripts/build_sqlite.py
python app.py
```

### Maktaba Jibreel Expansion (`maktaba_jibreel_categories/00_SHARED_SCRIPTS/`)

| Script | What it does |
|---|---|
| `triage_partials.py` | Analyzes the 134 partial/ambiguous `.mjbz` books and routes each to Track 1 (local Unicode) or Track 3 (OCR). Already run. |
| `build_category_scaffolds.py` | Rebuilds all 16 category folders, manifests, TSVs, category_info.json, and 119 page-budgeted v2.1 Gemini prompt `.txt` files (~7,200 pages target, max 8,800 pages / 50 books per prompt). |
| `extract_local_unicode.py` | Track 1: reads `.mjbz` SQLite books **read-only**, cleans HTML/markup/watermarks/U+FFFD, builds schema v2.0 `book.json`, `full_text.txt`, `catalog.json`, `toc_index.json` per category. Flags: `--all`, `--category <slug>`, `--keep-raw`, `--limit N`. |
| `download_and_render_webps.py` | Track 1 images: indexes local PDFs recursively by filename, renders safe-margin auto-cropped page WebPs, covers, thumbnails, and writes `reports/webp_render_report.json`. Flags: `--category <slug>`, `--pdf-dir <path>`, `--workers N`, `--all`. |
| `extract_and_organize_cat.py` | Track 3: unpacks Gemini result ZIPs from `<category>/results/` into `<category>/maktaba/books/` (plus `partial_recovered/` for filter-blocked items), routes by relative path. |
| `audit_category.py` | Audits a category: schema v2.0, page records, text/encoding rules, WebPs, TOC; writes `<category>/reports/audit_report.json` and refreshes `catalog.json`. Flags: `--all`, `--category <slug>`. |

---

## 10. Batch Status (18 Batches)

| Batch ID | Wave | Assigned | Extracted | Pages | TOC | WebP GB | Missing WebPs | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `peerzulfiqar_90` | 0 | 90 | 90 | 20,546 | 17,184 | 1.481 | 0 | Complete |
| `wave01_account_1` | 1 | 38 | 38 | 14,657 | 404 | 2.233 | 0 | Complete |
| `wave01_account_2` | 1 | 34 | 34 | 11,816 | 14,967 | 1.826 | 1 | Almost Complete |
| `wave01_account_3` | 1 | 30 | 30 | 9,184 | 460 | 0.975 | 0 | Complete |
| `wave01_account_4` | 1 | 30 | 20 | 10,106 | 239 | 1.475 | 4 | Partial (10 excluded) |
| `wave02_account_1` | 2 | 34 | 34 | 4,366 | 4,657 | 0.686 | 0 | Complete |
| `wave02_account_2` | 2 | 25 | 25 | 6,910 | 332 | 0.745 | 0 | Complete |
| `wave02_account_3` | 2 | 28 | 28 | 11,643 | 2,187 | 1.400 | 0 | Complete |
| `wave02_account_4` | 2 | 23 | 23 | 6,429 | 354 | 0.838 | 0 | Complete (3 excluded) |
| `wave03_account_1` | 3 | 24 | 24 | 10,514 | 704 | 1.326 | 0 | Complete |
| `wave03_account_2` | 3 | 27 | 27 | 11,678 | 7,284 | 1.557 | 0 | Complete (3 excluded) |
| `wave03_account_3` | 3 | 47 | 45 | 19,520 | 5,292 | 2.545 | 9 | Partial (2 excluded; corrupt download chunks) |
| `wave03_account_4` | 3 | 18 | 15 | 7,410 | 3,274 | 0.514 | 10 | Partial (4 excluded; 5/15 got full WebPs) |
| `wave04_account_1` | 4 | 77 | 48 | 4,426 | 1,282 | 0.627 | 0 | Partial (29 excluded) |
| `wave04_account_2` | 4 | 76 | 72 | 9,902 | 6,029 | 1.547 | 0 | Partial (4 excluded) |
| `wave04_account_3` | 4 | 76 | 59 | 6,647 | 3,508 | 0.934 | 0 | Partial (17 excluded) |
| `wave04_account_4` | 4 | 76 | 70 | 7,267 | 4,400 | 0.985 | 0 | Partial (6 excluded) |
| `remain_acc5c` | 5 | 23 | 22 | 3,284 | 2,625 | 0.280 | 0 | Almost Complete (3 missing TOC) |

**Exclusions (78):** `pdf_not_found` 32, `copyright_filter_blocked` 22, `unicode_only_no_pdf` 11, `other` 8, `not_applicable_or_absent` 3, `source_server_error` 1, `deferred_size_limit` 1.

**24 books missing some/all page scans:** 10 in `wave03_account_4` (corrupt `REMAIN_ACC4` parts `03/04/06/08`), 9 in `wave03_account_3` (corrupt chunks in `REMAIN_ACC1` and `Part 2`), 4 `kaleed-e-masnavi` volumes in `wave01_account_4`, and `malfoozat-e-hakeem-ul-ummat-vol-30` in `wave01_account_2`.

---

## 11. Maktaba Jibreel Full-Library Expansion

Source (read-only): `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info` — 5,181 `.mjbz` SQLite books; PDFs hosted externally on Google Drive direct PDFs folder `https://drive.google.com/drive/folders/1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh` (fallback parent archive: `https://drive.google.com/drive/folders/1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR`) and public mirrors.

**Strategy:**
- **751** books already covered by `0Khutbat` are skipped (logged in `00_KHUTBAT_OVERLAP_SKIPPED.json`).
- **Track 1 (Local Fast Track, zero Gemini OCR):** 2,164 books (921,242 pages) with real Unicode text → extracted locally in Python; WebPs rendered locally from downloaded PDFs.
- **Track 3 (Gemini Vision OCR):** 2,266 books (794,823 pages) → 119 page-budgeted v2.1 prompt files across 16 categories.

### 16 Categories (priority, totals, tracks, prompts)

| Priority | Folder | Urdu Title | Total | Track 1 | Track 3 | OCR Pages | Prompts |
|---|---|---|---:|---:|---:|---:|---:|
| P3 | `01_dars_nizami` | درس نظامی | 1,075 | 156 | 919 | 361,737 | 49 |
| P1 | `02_quran_tafsir` | قرآن کریم | 208 | 81 | 127 | 67,577 | 9 |
| P1 | `03_fiqh_usul` | فقہ اور اصول فقہ | 404 | 189 | 215 | 76,417 | 11 |
| P1 | `04_fatawa` | فتاوی | 409 | 283 | 126 | 70,783 | 10 |
| P1 | `05_seerah` | سیرت | 231 | 129 | 102 | 49,844 | 7 |
| P3 | `06_periodicals` | رسائل جرائد مجلات اخبارات | 1,234 | 758 | 476 | 32,880 | 10 |
| P1 | `07_hadith` | حدیث شریف | 96 | 28 | 68 | 29,028 | 4 |
| P2 | `08_adab_language` | زبان و ادب | 53 | 20 | 33 | 24,271 | 4 |
| P2 | `09_khatm_nubuwwat` | ختم نبوت | 134 | 90 | 44 | 22,659 | 3 |
| P2 | `10_arabic_books` | الكتب العربية | 329 | 311 | 18 | 10,202 | 2 |
| P2 | `11_history_travel` | تاریخ جغرافیہ و ممالک | 57 | 22 | 35 | 20,310 | 3 |
| P2 | `12_islahi_remaining` | اصلاحی کتب | 127 | 50 | 77 | 15,748 | 3 |
| P2 | `13_duas_wazaif` | دعائیں وظائف و عملیات | 21 | 13 | 8 | 4,139 | 1 |
| P2 | `14_contemporary` | فنون عصریہ | 11 | 4 | 7 | 3,485 | 1 |
| P2 | `15_aqeedah_kalam` | عقائد و علم الکلام | 34 | 25 | 9 | 3,102 | 1 |
| P2 | `16_lughat_dictionaries` | لغات | 7 | 5 | 2 | 2,641 | 1 |
| **ALL** | **16 categories** | **Non-Khutbat total** | **4,430** | **2,164** | **2,266** | **794,823** | **119** |

**Execution:** P1 (41 prompts) → P2 (19 prompts) → P3 (59 prompts). Track 1 local extraction can be run for all categories anytime.

**Completed / Extracted so far (2027-01-02 — 74/119 prompts clean, 76/119 extracted):**
- **`01_dars_nizami` (16/49 — B01..B16):** 188 books + 50 `partial_recovered`, 87,373p, 180.93M chars, 34,388 TOC, 3,399 blocked (`117,414` WebPs in `books/` / `14.74 GiB` + `3,658` partial).
- **`02_quran_tafsir` (8/9 clean; B05 2 bad chunks):** 103 books, 54,069p, 120.06M chars, 12,673 TOC, 0 text errors.
- **`03_fiqh_usul` (11/11 COMPLETE):** 196 books, 67,178p, 120.12M chars, 34,055 TOC, 0 text errors, 0 missing WebPs/TOC, 0 blocked (`mj-03-fiqh-usul-webps` released).
- **`04_fatawa` (10/10 COMPLETE):** 113 books, 62,875p, 113.92M chars, 18,135 TOC, 0 text errors, 0 missing WebPs/TOC (`mj-04-fatawa-webps` released).
- **`05_seerah` (6/7 clean; B04 1 bad chunk):** 89 books, 42,856p, 74.78M chars, 20,608 TOC, 0 text errors (`missing_some_webps: 1`).
- **`07_hadith` (4/4 COMPLETE):** 68 books, 29,028p, 63.24M chars, 17,723 TOC, `issues={}` (`mj-07-hadith-webps` released; `749` blocked).
- **`08_adab_language` (4/4 COMPLETE):** 31 books + 2 `partial_recovered`, 23,125p, 60.76M chars, 1,968 TOC (`mj-08-adab-language-webps` released).
- **`09_khatm_nubuwwat` (3/3 COMPLETE):** 30 books + 14 `partial_recovered`, 15,004p, 24.60M chars, 1,551 TOC (`mj-09-khatm-nubuwwat-webps` released).
- **`10_arabic_books` (2/2 COMPLETE):** 15 books + 3 `partial_recovered`, 9,068p, 12.58M chars, 805 TOC (`mj-10-arabic-books-webps` released).
- **`11_history_travel` (3/3 COMPLETE — ALL 19/19 P2 DONE!):** 35 books, 20,308p, 55.68M chars, 8,348 TOC, 20,308 WebPs (`2.08 GiB`).
- **`12_islahi_remaining` (3/3 COMPLETE):** 72 books, 14,158p, 22.02M chars, 4,871 TOC, 0 text errors (`missing_some_webps: 2`).
- **`13_duas_wazaif` (1/1 COMPLETE):** 6 books + 2 `partial_recovered`, 1,376p complete, 2.13M chars, 475 TOC, `issues={}` (`mj-13-duas-wazaif-webps` released).
- **`14_contemporary` (1/1 COMPLETE):** 7 books, 3,485p, 6.04M chars, 325 TOC, `issues={}` (`mj-14-contemporary-webps` released).
- **`15_aqeedah_kalam` (1/1 COMPLETE):** 7 books, 2,414p, 3.59M chars, 923 TOC (`issues={}`).
- **`16_lughat_dictionaries` (Track 1 + Track 3 COMPLETE):** 7 books, 7,811p, 22.65M chars, 21,337 TOC, 0 text errors (5 Track 1 await WebPs; both Track 3 OCR complete).

**Disk estimate:** ~85–105 GB total for all WebPs across both tracks (C: had 564.87 GB free at planning).

**Future integration:** build per-category SQLite+FTS5 DBs with the same schema, then extend `app.py` with a category switcher to browse `0Khutbat` + all 16 categories in one UI.

---

## 12. Content Quality & Domain Rules

### Honorific Rule (strict)
- **Deceased scholars** (Thanvi, Hakeem Akhtar, Zakariyya Kandhlawi, Peer Zulfiqar, Abrar-ul-Haq, Nadwi, Ludhianvi, Shafi, Rafi Usmani, Palanpuri, Qasmi, Habban Rahimi, Rasheed, Sheikhupuri, Farooqi, etc.): `رحمۃ اللہ علیہ` / `Rahmatullahi Alayh`.
- **Living scholars** (Mufti Taqi Usmani, Mufti Shuaibullah Khan Miftahi, Maulana Khalid Saifullah Rahmani, etc.): `حفظہ اللہ` / `Hafizahullah`.
- The DB also stores `honorific_status` (`living`/`deceased`/`unknown`) per author record and auto-detects via marker lists.

### Zero-Shortcut Digitization Rule
- No Tesseract, no `pypdf`/`pdftotext` text extraction for scan-only books.
- No Devanagari (`U+0900–U+097F`), no `U+FFFD`, no markdown code fences, no scan-site watermarks.
- No fabricated, summarized, or silently dropped pages; filter blocks are logged honestly as `blocked_copyright_filter`.

### WebP Auto-Crop & Optimization
- `pages/*.webp`: safe-margin auto-crop (grayscale → 5×5 median despeckle → ink bounds `gray < 185`, keep 1.5–2% / 14–20px padding, skip crops that remove >68% area or blank pages); max edge ≤1280px, `quality=70, method=6, smart_subsampling=True, use_sharp_yuv=True`, metadata stripped.
- `cover.webp`: max edge ≤700px, `quality=78, method=6` (never aggressively cropped).
- Thumbnails: 180px, `quality=60, method=6`; replace only when strictly smaller; record final width/height/size in `pages_meta.json`.

### Canonical Schema v2.0 (`book.json`)
Top-level: `schema_version: "2.0"`, `slug`, `mjbz_id` (expansion), `series`, `vol_num`, 4-language titles, `author_urdu`/`author_english`, `honorific_status`, publisher, category, `language`, `direction` (`rtl`/`ltr`), `page_count`, text/blank counts, `text_char_count`, `toc_count`, `page_offset`, `source_url`, `pdf_filename`, `has_pdf_source`, `text_source` (`maktaba_jibreel_unicode` | `vision_unicode`), `cover_image`, `full_text_file`, `total_webp_bytes`, `generated_at`, `toc: []`, `pages: []`.
Each page: `page_number`, `printed_page`, `image`, `width`, `height`, `size_bytes`, `text_source`, `is_blank`, `blank_reason`, `status` (`ok`/`blank`/`blocked_copyright_filter`), `text`. Some legacy books use `page`/`total_pages` keys — the scripts accept both.

### Safety Rule
Never modify or delete these read-only external sources: `C:\phpserver\www\PeerZulfiqarSB`, `C:\phpserver\www\0Khutbat`, `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info`.

---

## 13. Reports & Audit Outputs

| File | Contents |
|---|---|
| `reports/audit_report.json` | Totals (books, pages, text/blank, WebPs, chars, TOC, bytes), encoding counts (`ufffd`, `devanagari_pages`, `fence_pages`, `watermark_pages`, `unmarked_empty_pages`), issue counts & per-batch stats |
| `reports/empty_pages_ranges.json` | Exact PDF page ranges of unmarked empty pages per book |
| `reports/new_batches_issues_2026-12-30.txt` | Supplemental issues (wave03_account_2, wave04_account_3, wave04_account_4) |
| `reports/REMAIN_ACC5A_Summary_Report.md` | Verification of 47 titles: 23 `pdf_found`, 17 `unicode_only`, 4 `not_found`, 3 `server_error` |
| `reports/remain_acc5a_sources.json` | Source links/status details for that verification |
| `reports/github_releases_progress.json` | Live tracker of uploaded/held GitHub Release WebP assets, sizes, SHA-256 & URLs |
| `maktaba/catalog.json` | Unified catalog: totals + `batches` + 704 `books` entries |
| `maktaba/toc_index.json` | All 75,182 TOC entries with slug, order, level, 4-language titles, printed/pdf pages |
| `maktaba/excluded_log.json` | 78 exclusions with reasons and categories |
| `maktaba/remediation_archive/` | Recovered text (`section_a_recovered/`), edition-mismatch WebPs (`webps_edition_mismatch/`), manifests, section fixes |
| `<category>/reports/audit_report.json` | Per-category audit for Maktaba Jibreel expansion |

---

## 14. Workflow When New ZIPs Arrive

1. Drop new ZIP files into `results/` (or `<category>/results/` for Maktaba Jibreel).
2. If a new bundle uses a new nested filename pattern, add a matcher in `scripts/extract_and_organize.py`.
3. Run the pipeline in order (Section 9): extract → apply remediation (if any) → audit → build SQLite.
4. Check `reports/audit_report.json` and confirm row counts in `db/maktaba.sqlite` (`SELECT * FROM v_library_stats;`).
5. Delete extracted ZIPs from `results/` only after confirming clean extraction and audit.
6. Update the batch status table and snapshot numbers in this README and `GEMINI.md`.
7. Refresh `MISSING_AND_ISSUES_GEMINI_PROMPT.txt` if gaps remain.

---

## 15. Known Limitations & Pending Work

- **Work in progress:** more books arrive in batches; numbers will grow.
- **Pending:** 24 books missing some/all page scans (all caused by the 4 corrupt main-Maktaba download chunks in `results/`); `remain_acc5c` has 3 books missing TOC.
- **Maktaba Jibreel:** 74/119 prompts clean (76/119 extracted) across 15/16 categories; **P2 is 19/19 COMPLETE**, P1 is 39/41 clean (only 2 corrupt-chunk fixes), P3 is 16/59 (`01_dars_nizami` 16/49, `06_periodicals` 0/10); 15 categories' Track 1 Unicode extraction and all Track 1 PDF WebP rendering still pending.
- **Single-user local app:** no login, no user roles, no write operations from the UI, no cloud sync, no mobile app.
- **Search synonyms** (`synonym_groups`/`synonym_terms`) are stored in DB but not yet applied at query time.
- **No unified category switcher** in `app.py` yet (planned).
- **`app.py` serves only `db/maktaba.sqlite`** — the 16-category expansion is not visible in the reader until integrated.
- Additional book metadata gaps: some authors appear as multiple records; some series have empty titles; TOC absent on a few books (info-level).

---

## 16. FAQ

**Q: Does the app need internet?**
No. Everything runs locally from `db/maktaba.sqlite` and `maktaba/books/`.

**Q: How do I search Arabic/Urdu with different spelling or harakaat?**
Type normally. Page search strips diacritics and unifies Alef/Yeh/Kaf/Heh variants automatically.

**Q: Why does a result show two page numbers?**
"PDF p.N" is the scan/page index in the book; "Printed N" is the number printed on the actual page.

**Q: Why do some books show "No WebP"?**
Their page scan images were not available in that batch (deferred or missing PDF).

**Q: Can I edit or delete books from the app?**
No. The reader is read-only. Data changes happen only via the scripts.

**Q: Why are some books in the excluded log?**
PDF not found, copyright filter block, Unicode-only listing with no PDF, source errors, or deferred size limits — all logged with reasons.

**Q: How do I change the port?**
Edit `PORT` in `app.py` (default `8765`).

---

## 17. Credits

**Yasin Ullah** — Bannu Software Solutions
📱 WhatsApp: 0336-1593533
*Building digital Islamic library technology for Pakistan and beyond.*

---

## 18. Copyright, License & Disclaimer

> **© 2026 Yasin Ullah — Bannu Software Solutions, Pakistan. All Rights Reserved.**
> Full legal terms: [`LICENSE`](LICENSE) · [`COPYRIGHT.md`](COPYRIGHT.md) · [`DISCLAIMER.md`](DISCLAIMER.md)

### 🤲 Durood / Salawat Condition of Use

As a condition of using this project and as a humble request, every user is requested to recite **Durood (Salawat) upon the Prophet Muhammad ﷺ** at least once, sincerely and with love, and to remember the author, the Muslim Ummah and the needy in their Du'ā.

> **اللَّهُمَّ صَلِّ عَلَى مُحَمَّدٍ وَعَلَى آلِ مُحَمَّدٍ كَمَا صَلَّيْتَ عَلَى إِبْرَاهِيمَ وَعَلَى آلِ إِبْرَاهِيمَ إِنَّكَ حَمِيدٌ مَجِيدٌ**
>
> *Allahumma salli 'ala Muhammadin wa 'ala ali Muhammadin kama sallaita 'ala Ibrahima wa 'ala ali Ibrahima innaka Hamidun Majeed.*
>
> "O Allah, send blessings upon Muhammad and upon the family of Muhammad, as You sent blessings upon Ibrahim and the family of Ibrahim. Indeed, You are Praiseworthy and Glorious."

### License Summary

- **Software, app code, scripts, database schema, search indexes and original compilation:** © 2026 Yasin Ullah — Bannu Software Solutions. All Rights Reserved under [`LICENSE`](LICENSE).
- **Permitted:** personal, family, educational, scholarly and non-commercial use; use in mosques, madrasas, schools, libraries and charitable organisations provided no fee is charged for the project itself.
- **Not permitted without prior written permission:** selling, renting, commercial exploitation, redistribution as a competing product, removal of copyright or attribution notices, or presenting the project as your own.
- **Attribution:** "Yasin Ullah — Bannu Software Solutions, Pakistan".

### Third-Party Books & Takedown Policy

Books, page scans, OCR text, translations, tables of contents and scholarly content remain the property of their respective authors, translators, editors, publishers and source collections (including **Maktaba Jibreel** and **Khutbaat** sources). They are included solely for non-commercial educational, archival, research and personal study purposes. This project is independent and is **not affiliated with or endorsed by** any source collection, publisher, scholar or institution. Rights holders may request removal, correction or re-attribution through GitHub Issues or WhatsApp; verified requests will be handled promptly in good faith. See [`COPYRIGHT.md`](COPYRIGHT.md).

### Disclaimer

This app, its data and OCR text are provided **"AS IS"** without warranty of any kind. OCR text may contain errors, omissions or missing diacritics. Nothing in this project is a religious ruling (*fatwa*), legal opinion or professional advice — always verify important references against printed editions and qualified scholars. See [`DISCLAIMER.md`](DISCLAIMER.md) for the complete legal, scholarly and limitation-of-liability notice.

### Contact

**Yasin Ullah** — Bannu Software Solutions, Pakistan  
📱 WhatsApp: **0336-1593533**  
🌐 GitHub: <https://github.com/yasinULLAH/All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin>

---
---

# اردو

## اردو 1 — یہ ایپ کیا ہے؟

**مکتبہ v2.0** اردو اور عربی اسلامی کتب کا ایک مکمل **آف لائن ڈیجیٹل کتب خانہ** ہے۔ اس کے تین حصے ہیں:

1. **کتب خانے کا ڈیٹا (`maktaba/`)** — ہر کتاب کے ساتھ:
   - ہر صفحے کا مکمل اردو/عربی یونیکوڈ متن (صرف تصویر نہیں)
   - اعلیٰ معیار کی WebP صفحہ تصاویر اور کتاب کا سرورق
   - چار زبانوں کی فہرستِ مضامین (اردو، انگریزی، عربی، رومن اردو) بمعہ چھپی ہوئی صفحہ نمبر اور PDF صفحہ نمبر
   - کتاب کی معلومات (عنوان، مصنف، القاب، زبان، سمت، شمار)
2. **ریڈر ایپ (`app.py`)** — بغیر کسی اضافی لائبریری کے پائتھن ایپ جو `127.0.0.1:8765` پر لوکل سرور چلاتی ہے اور براؤزر میں تیز ریڈر کھولتی ہے: کتابیں دیکھنا، چھانٹنا، تین طریقوں سے تلاش، فہرست سے صفحہ پر جانا، متن اور اصل صفحے کا اسکین ساتھ ساتھ دیکھنا، اور فونٹ کا سائز بدلنا۔
3. **ڈیجیٹائزیشن پائپ لائن (`scripts/` + `maktaba_jibreel_categories/`)** — وہ اسکرپٹس جو نئی ZIP فائلیں کھولتے ہیں، معیار کا آڈٹ کرتے ہیں، SQLite مکمل متن تلاش ڈیٹابیس دوبارہ بناتے ہیں، مرمت لگاتے ہیں، اور مکتبہ جبرئیل کے اصل ذخیرے (5,181 کتابیں) سے کتب خانہ بڑھاتے ہیں۔

**ایک جملے میں مقصد:** ہزاروں اسکین شدہ اردو/عربی اسلامی کتابوں کو ایک تیز، تلاش کے قابل، خود کفیل ڈیجیٹل کتب خانے میں بدلنا جو کسی بھی براؤزر میں مکمل آف لائن چلے، ایماندارانہ معیار رپورٹ دے، اور کسی داده کا نقصان نہ ہو۔

> یہ منصوبہ **زیرِ تعمیر** ہے۔ مزید جلدیں اور بیچ مسلسل آ رہے ہیں۔ اس README کے اعداد **1 جنوری 2027** کے ہیں۔

---

## اردو 2 — موجودہ اعداد و شمار

### کتب خانہ ڈیٹابیس (`db/maktaba.sqlite` → `v_library_stats`)

| پیمانہ | مقدار |
|---|---:|
| کتابیں | **704** |
| کل صفحات | **176,305** |
| متن والے صفحات | **174,007** |
| خالی نشان زدہ صفحات | **713** |
| صفحہ اسکین تصاویر (WebP) | **167,867** |
| کل WebP حجم | **21.98 GB** |
| کل یونیکوڈ حروف | **267,364,845** |
| اصل فہرستِ مضامین اندراجات | **75,182** |
| اضافی فہرست اندراجات | **5,544** |
| مصنفین (الگ ریکارڈ) | **104** |
| سلسلے | **56** |
| ناشرین | **17** |
| موضوعات | **28** |
| زبانیں | اردو: 703 · عربی: 1 (سب دائیں سے بائیں) |
| مکمل اسکین والی کتابیں | **680** |
| اسکین سے محروم کتابیں | **24** (`missing_all_webps` 15، `missing_some_webps` 9) |
| ریکارڈ شدہ خارج کتابیں | **78** |
| آڈٹ خرابیاں | **24** (`missing_all_webps` 15، `missing_some_webps` 9) |
| آڈٹ انتباہات | **48** (`empty_unmarked_pages` 48) |
| آڈٹ معلومات | **3** (`no_toc` 3) |
| تلاش کے مترادف گروہ / الفاظ | **280 / 732** |
| اسکیما ورژن | **2.0** |
| ڈیٹابیس بننے کا وقت | 2026-12-31 05:01 UTC (`2,052.39 MiB`) |

### معیار (`reports/audit_report.json` سے)

- `U+FFFD` خراب حروف: **0**
- دیوناگری صفحات: **0**
- مارک ڈاؤن کوڈ باکس صفحات: **0**
- اسکین سائٹ واٹر مارک صفحات: **0**

### مکتبہ جبرئیل توسیع (`maktaba_jibreel_categories/`)

| پیمانہ | مقدار |
|---|---:|
| اصل ذخیرے کی کتابیں (`.mjbz`) | **5,181** |
| پہلے سے موجود `0Khutbat` کی وجہ سے چھوڑی گئیں | **751** |
| باقی (غیر خطبات) کتابیں | **4,430** |
| ٹریک 1 — لوکل یونیکوڈ (بغیر Gemini OCR) کتابیں | **2,164** |
| ٹریک 1 — صفحات | **921,242** |
| ٹریک 3 — Gemini ویژن OCR کتابیں | **2,266** |
| ٹریک 3 — صفحات | **794,823** |
| تیار OCR پرامپٹ فائلیں | **119** |
| موضوعاتی فولڈرز | **16** |
| ٹریک 3 پرامپٹس مکمل | **40 / 119 صاف** (**42 / 119 نکلے ہوئے**) |
| مکمل / تقریباً مکمل موضوعات | `03_fiqh_usul` (11/11، 196 کتابیں)، `04_fatawa` (10/10، 113 کتابیں)، `12_islahi_remaining` (3/3، 72 کتابیں)، `15_aqeedah_kalam` (1/1، 7 کتابیں)، `16_lughat_dictionaries` (ٹریک 1 + 3، 7 کتابیں)، `02_quran_tafsir` (8/9 صاف، 103 کتابیں)، `05_seerah` (6/7 صاف، 89 کتابیں) |

### `results/` خالی اور کمی کا ٹریکر (1 جنوری 2027)

تمام **14** صاف ZIP فائلیں (`6.66 GB`) اور تمام **5** جزوی خراب ZIP فائلیں (`5.22 GB`، تمام صاف حصے نکالنے کے بعد) حذف کر دی گئیں — **`results/` اب مکمل خالی ہے** (`C:\` پر `539.06 GB` خالی)۔ ہر باقی رہ جانے والی کمی اور خراب حصہ **`reports/missing_and_corrupt_gaps.json`** میں محفوظ ہے۔

---

## اردو 3 — ریڈر ایپ کی خصوصیات

`app.py` ایک ہی فائل کی، بغیر اضافی لائبریری والی ایپ ہے (صرف پائتھن کا بنیادی حصہ)۔

### 3.1 ہیڈر اور اعداد کی پٹی
- **Maktaba v2.0** برانڈ پر کلک کرنے سے مکمل کتابوں کی فہرست پر واپس آ جاتے ہیں اور تلاش صاف ہو جاتی ہے۔
- ڈیٹابیس سے زندہ اعداد: **Books** (کتابیں)، **Pages** (صفحات)، **TOC** (فہرست)، **GB WebP** (تصاویر کا حجم)۔

### 3.2 کتابیں دیکھنے کا منظر
- جواب دینے والا کارڈ گرڈ (کم از کم 230px کارڈ چوڑائی)۔
- ہر کارڈ پر: سرورق یا "No Cover"، اردو عنوان نستعلیق (دائیں سے بائیں)، انگریزی عنوان، مصنف، صفحات کی تعداد، فہرست کے اندراجات، بیچ کا نشان، اور صفحہ تصاویر نہ ہونے پر پیلے رنگ کا **No WebP** انتباہ۔
- کسی بھی کارڈ پر کلک کرنے سے کتاب صفحہ 1 سے کھل جاتی ہے۔
- "Showing X of Y books" اور صفحہ بندی (ہر صفحے پر 24 کتابیں، **Prev / Next**)۔
- ترتیب: بیچ، پھر slug۔

### 3.3 چھانٹ (کتابیں دیکھنے میں)
- **All Authors** فہرست — ہر مصنف اور اس کی کتابوں کی تعداد۔
- **All Batches** فہرست — ہر بیچ اور اس کی مکمل کتابوں کی تعداد۔
- **Missing WebPs only** — صرف وہ کتابیں دکھائیں جن کے صفحہ تصاویر ادھورے ہیں۔
- کوئی بھی چھانٹ بدلنے پر صفحہ بندی پہلے صفحے پر آ جاتی ہے۔

### 3.4 تلاش (تین حصے)
- تلاش خانے کا متن: *"Search Urdu, Arabic, English, or Roman Urdu..."*۔
- **Inside Pages** (`pages`) — ہر کتاب کے ہر صفحے کے متن میں تلاش۔ استفسار کو نارمل کیا جاتا ہے (حرکات ہٹ جاتی ہیں؛ الف/ی/ک/ہ کی شکلیں یکساں ہو جاتی ہیں) تاکہ املا کا فرق تلاش کو نہ روکے۔ نتیجے میں کتاب کا عنوان، **PDF صفحہ نمبر**، **چھپا ہوا صفحہ نمبر** (اگر ہو)، اور ملے ہوئے الفاظ کے گرد نمایاں (`<mark>`) اقتباس دکھائی دیتا ہے۔
- **TOC Headings** (`toc`) — چار زبانوں کی فہرستِ مضامین اور نارمل عنوانات میں تلاش۔ نتیجہ کلک کرنے سے ریڈر میں اسی صفحے پر پہنچتے ہیں۔
- **Book Titles** (`books`) — کتاب کے عنوانات (اردو، انگریزی، عربی، رومن اردو) اور مصنف کے ناموں میں تلاش۔ کلک کرنے سے کتاب کھل جاتی ہے۔
- صفحہ بندی (ہر صفحے پر 24 نتائج)، نتائج کی تعداد، اور تلاش فعال ہو تو **Clear** بٹن۔
- کسی بھی نتیجے پر کلک کرنے سے ریڈر عین اسی صفحے پر کھلتا ہے۔

### 3.5 ریڈر کا منظر
- **فہرستِ مضامین کی پٹی** — مکمل درجہ بندی (تین سطحیں)، کسی بھی اندراج پر کلک کر کے اسی صفحے پر جائیں؛ اندراجات کی تعداد اور ہر اندراج کا صفحہ نمبر۔
- **صفحے کا متن** — نستعلیق اردو، دائیں سے بائیں، منتخب ہونے والا متن، پڑھنے کے لیے کشادہ سطری فاصلہ۔
- **صفحے کا اسکین** — اصل چھپے صفحے کی WebP تصویر ساتھ ساتھ۔ **Show Scan / Hide Scan** بٹن (صرف تصاویر موجود ہوں تو)۔
- **فونٹ کا سائز** — **A-** اور **A+** بٹن (0.9rem سے 2.4rem تک 0.15rem کے قدم)۔
- **صفحہ بدلنا** — **Prev Page**، نمبر لکھ کر **Go**، **Next Page**، اور "of N" کے ساتھ چھپا ہوا صفحہ نمبر۔
- **کی بورڈ** — `←` / `→` سے صفحے بدلتے ہیں (لکھتے وقت کام نہیں کرتا)۔
- **Back** بٹن تلاش کے نتائج (اگر تلاش فعال ہو) یا کتابوں کی فہرست پر واپس لے جاتا ہے۔
- خالی/بغیر متن صفحے پر پیغام: "Marked blank page" یا "No transcribed text for this page"۔
- کتاب کے اوپر عنوان، مصنف، صفحات کی تعداد، بیچ۔

### 3.6 ظاہری شکل
- سسٹم کے مطابق خودکار **روشن / تاریک تھیم**۔
- **موبائل دوست** جواب دینے والا ڈیزائن۔
- **اردو RTL** مکمل سپورٹ، نستعلیق فونٹ۔
- تصاویر تیز بار بار لوڈ ہوں اس لیے 24 گھنٹے کا کیشے۔
- تمام متن HTML سے محفوظ کیا جاتا ہے؛ تلاش کے اقتباسات بھی محفوظ طریقے سے نمایاں ہوتے ہیں۔
- سرور صرف `127.0.0.1` پر سنتا ہے اور ڈیٹابیس سے **صرف پڑھتا** ہے (کچھ لکھتا نہیں)۔

---

## اردو 4 — شروع کرنے کا طریقہ

**ضرورت:** ونڈوز (یا کوئی بھی نظام) جس پر **Python 3** ہو (تجربہ 3.13.7) — کوئی اضافی پیکج نہیں چاہیے۔

1. یقینی بنائیں کہ `db/maktaba.sqlite` موجود ہے۔ نہ ہو تو دوبارہ بنائیں (حصہ 9 دیکھیں)۔
2. ایپ چلائیں:

```bash
python app.py
```

3. سرور `http://127.0.0.1:8765` پر چلے گا اور براؤزر خود کھل جائے گا۔
4. بند کرنے کے لیے ٹرمینل میں `Ctrl+C` دبائیں۔

**نوٹ:** `.gitignore` میں `*.sqlite`، `**/pages/*.webp`، `results/` اور `*.zip` شامل نہیں ہوتے۔ نیا کلون کرنے والے کو یا تو ڈیٹا فائلیں ملنی چاہئیں یا پائپ لائن چلا کر دوبارہ بنانا ہوگا۔

**پورٹ/ہوسٹ بدلنا:** `app.py` کے شروع میں `HOST` اور `PORT` بدل دیں۔

---

## اردو 5 — فولڈر کی ساخت

```text
All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin/
├── app.py                          # لوکل ریڈر ویب ایپ (صرف پائتھن بنیادی حصہ)
├── LICENSE                         # ملکیتی لائسنس، کاپی رائٹ نوٹس اور درود کی شرط
├── COPYRIGHT.md                    # طبقاتی حقوق، حوالہ اور ٹیک ڈاؤن پالیسی
├── DISCLAIMER.md                   # قانونی، علمی اور OCR درستگی کا ڈس کلیمر
├── GEMINI.md                       # منصوبے کی رہنما کتاب
├── 00_MASTER_EXECUTION_SCHEDULE.md # 4 ویو × 4 اکاؤنٹ شیڈول (663 جلدیں)
├── 00_VERIFIED_SOURCES_AND_CATALOG.json  # تفویض شدہ جلدوں کی فہرست
├── 00_EXCLUDED_AND_DUPLICATES.txt  # 49 مکمل + 6 مکرر اندراجات
├── books_list.txt                  # اصل 718 سطری فہرست
├── prompts/                        # 16 ویو/اکاؤنٹ Gemini پرامپٹس
├── remaining_5_prompts/            # 7 اضافی پرامپٹس
├── results/                        # آنے والی ZIP فائلیں (چیک کے بعد حذف کریں)
├── db/maktaba.sqlite               # مکمل تلاش والا ڈیٹابیس (~2.05 GB)
├── maktaba/                        # اصل کتب خانہ
│   ├── catalog.json                # 704 کتابوں کی مکمل فہرست
│   ├── toc_index.json              # 75,182 فہرست اندراجات
│   ├── excluded_log.json           # 78 خارج کتابیں
│   ├── batch_registry.json         # ہر کتاب → بیچ
│   ├── catalogs_by_batch/          # ہر بیچ کی اصل فائلیں
│   ├── extra_sources/              # اضافی فہرست اور مترادفات
│   ├── remediation_archive/        # بحالی اور مرمت کا ذخیرہ
│   └── books/<slug>/               # ہر کتاب کا فولڈر (704)
│       ├── book.json               # مکمل معلومات، فہرست، صفحہ متن
│       ├── full_text.txt           # سادہ متن
│       ├── cover.webp              # سرورق
│       ├── pages_meta.json         # صفحات کی پیمائش
│       └── pages/page-0001.webp …  # صفحہ اسکین
├── reports/                        # آڈٹ اور مسائل کی رپورٹس
├── scripts/                        # extract، apply_remediation، audit، build_sqlite
└── maktaba_jibreel_categories/     # مکتبہ جبرئیل توسیع (16 موضوعات، 4,430 کتابیں)
    ├── 00_FULL_MASTER_PLAN.md
    ├── 00_SHARED_SCRIPTS/          # 6 مشترکہ اسکرپٹس
    └── 01_dars_nizami/ … 16_lughat_dictionaries/
```

---

## اردو 6 — ایپ کا مکمل نظام (یوزر فلو)

1. براؤزر `/` کھولتا ہے → صفحہ لوڈ ہوتا ہے → ایپ `/api/stats` اور `/api/filters` مانگتی ہے → ہیڈر کے اعداد اور چھانٹ کی فہرستیں بھر جاتی ہیں۔
2. پہلا منظر **کتابیں دیکھنا** → `/api/books?...` → کتابوں کے کارڈ بنتے ہیں۔
3. صارف تلاش لکھ کر حصہ چنتا ہے → `/api/search?...` → اقتباسات کے ساتھ نتائج آتے ہیں۔
4. کتاب یا نتیجے پر کلک → `/api/book/<slug>?page=N` → کتاب کی معلومات، صفحے کا متن، تصویر کا راستہ اور مکمل فہرست آتی ہے → **ریڈر** بنتا ہے۔
5. فہرست، صفحہ نمبر، Prev/Next یا تیر کے بٹن سے صفحہ بدلتا ہے → وہی `/api/book/...` دوبارہ چلتا ہے۔
6. **Back** تلاش (اگر ہو) یا کتابوں کی فہرست پر واپس لے جاتا ہے؛ پچھلی چھانٹ اور صفحہ بندی برقرار رہتی ہے۔
7. تصاویر `/media/<slug>/<file>` سے آتی ہیں؛ سرور `maktaba/books/` کے اندر ہی دیکھتا ہے اور غلط راستہ یا غائب فائل پر 404 دیتا ہے۔

---

## اردو 7 — ایپ کے API کی تفصیل

خاص `/`، `/index.html` اور `/media/*` کے سوا سب جوابات JSON ہیں۔

| طریقہ | راستہ | پیرامیٹرز | جواب | نوٹ |
|---|---|---|---|---|
| GET | `/` یا `/index.html` | — | مکمل HTML صفحہ | ایک صفحے کی ایپ |
| GET | `/media/<slug>/<path>` | کتاب فولڈر کا راستہ | فائل بمعہ قسم | 24 گھنٹے کیشے؛ راستہ محفوظ؛ 404 اگر باہر یا غائب ہو |
| GET | `/api/stats` | — | `v_library_stats` کی سطر | کتابیں، صفحات، تصاویر، حروف، فہرست، آڈٹ |
| GET | `/api/filters` | — | مصنفین اور بیچ | صرف ڈیٹا والے بیچ |
| GET | `/api/books` | `offset`, `limit` (1–100، 24)، `author_id`, `batch_id`, `missing_webps=1` | `{total, items}` | چھانٹی ہوئی فہرست |
| GET | `/api/search` | `q`, `scope` (`pages`\|`toc`\|`books`)، `offset`, `limit` | `{total, items}` | خالی `q` پر خالی نتیجہ؛ صفحہ اقتباس محفوظ `<mark>` کے ساتھ |
| GET | `/api/book/<slug>` | `page` (1) | `{book, page, toc}` | کتاب نہ ہو تو 404 |

تلاش کی تفصیل:
- **pages**: نارمل شدہ متن (`text_normalized`) میں FTS5 تلاش؛ مرتبہ کے مطابق؛ `slug, page_number, printed_page, title_urdu, snippet`۔
- **toc**: اصل چار زبانی عنوانات یا نارمل عنوان؛ عنوان، `pdf_page` اور کتاب کا نام۔
- **books**: `books_fts` (چار زبانوں کے عنوان + مصنف)؛ کتاب کا slug، عنوانات، مصنف، صفحات کی تعداد۔
- FTS5 یا سرور کی خرابی پر HTTP 500 کے ساتھ `{"error": "..."}`۔

---

## اردو 8 — ڈیٹابیس (SQLite + FTS5)

راستہ: `db/maktaba.sqlite` (ایک ہی منتقلی کے قابل فائل)۔ FTS ٹوکنائزر: `unicode61 remove_diacritics 0`۔

### بنیادی جدولیں

| جدول | مقصد |
|---|---|
| `db_meta` | اسکیما ورژن 2.0، بننے کا وقت، کل اعداد، ٹوکنائزر |
| `batches` | ویو/اکاؤنٹ، دائرہ، حالت، تفویض/مکمل/خارج، کل اعداد |
| `authors` | یکساں مصنفین، `honorific_status` (زندہ/مرحوم/نامعلوم)، اردو و انگریزی القاب |
| `categories` | 28 موضوعات (تصوف و اصلاح، فقہ و اخلاق، دعوت و تبلیغ وغیرہ) |
| `publishers` | 17 ناشرین |
| `series` | 56 سلسلے |
| `books` | 704 کتابیں: slug، عنوانات، زبان، سمت، شمار، `has_cover`، `has_full_text`، `has_all_webps` وغیرہ |
| `book_pages` | ہر صفحہ: نمبر، چھپا نمبر، تصویر کا راستہ، پیمائش، حجم، `is_blank`، متن |
| `toc_entries` | درجہ بند چار زبانی فہرست: والد، سطح، ترتیب، چھپا/PDF صفحہ، تصویر |
| `extra_toc_entries` | اضافی عنوانات (5,544) |
| `synonym_groups` / `synonym_terms` | 280 گروہ / 732 مترادف الفاظ (تلاش بڑھانے کے لیے محفوظ) |
| `excluded_items` | 78 خارج کتابیں بشمول وجہ، `category_code`، صفحہ شمار، اصل لنک |
| `audit_issues` | آڈٹ کے مسائل (`error`/`warning`/`info`) |

### FTS5 جدولیں
- `pages_fts` — `text` اور `text_normalized` (الف/ی/ک/ہ یکساں، حرکات ہٹی ہوئی) بمعہ slug، صفحہ نمبر، چھپا نمبر۔
- `toc_fts` — چاروں زبانیں + `title_normalized`۔
- `books_fts` — چاروں زبانیں، مصنف، slug، book_id۔

### ویو
- `v_books_full` — مکمل جوڑا ہوا کیٹلاگ۔
- `v_batch_summary` — ہر بیچ کی پیش رفت اور `webp_gb`۔
- `v_library_stats` — ایک سطر کا خلاصہ (ایپ کا ہیڈر اسی سے بھرتا ہے)۔
- `v_books_needing_attention` — توجہ چاہنے والی کتابیں (70)۔

### نمونہ استفسار

```sql
SELECT * FROM v_library_stats;
SELECT * FROM v_batch_summary;
SELECT slug, page_number, snippet(pages_fts, 4, '[', ']', '...', 12)
FROM pages_fts WHERE pages_fts MATCH 'توبہ' LIMIT 20;
SELECT slug, title_urdu, title_english FROM toc_fts WHERE toc_fts MATCH 'sabr' LIMIT 20;
SELECT slug, title_urdu FROM v_books_needing_attention;
```

---

## اردو 9 — ڈیٹا پائپ لائن اور اسکرپٹس

تمام احکام اصل فولڈر سے `python` کے ساتھ چلتے ہیں۔

### اصل کتب خانہ (`scripts/`)

| اسکرپٹ | کام |
|---|---|
| `extract_and_organize.py` | `results/` کی ZIP فائلیں (معیاری اور اندرونی ناموں سمیت) محفوظ طریقے سے کھول کر ہر `books/<slug>/` فولڈر `maktaba/books/` میں رکھتا ہے، ہر بیچ کی فہرست `maktaba/catalogs_by_batch/` میں کاپی کرتا ہے، 90 پہلے سے مکمل PeerZulfiqar جلدوں کو بیرونی (صرف پڑھنے والے) ذخیرے سے کاپی کرتا ہے، اور `batch_registry.json` اپ ڈیٹ کرتا ہے۔ خطرناک راستوں اور پہلے سے موجود یکساں فائلوں کو چھوڑ دیتا ہے۔ |
| `apply_remediation.py` | مرمت والی ZIP فائلیں لگاتا ہے: بحال شدہ متن، تصاویر، نام کے فرق، اور `full_text.txt` دوبارہ بناتا ہے؛ غلط ایڈیشن کی تصاویر `maktaba/remediation_archive/` میں رکھ دیتا ہے۔ |
| `audit_library.py` | ہر کتاب کا معائنہ: `book.json`، صفحات، نمبروں میں خلا، تصاویر کی تعداد، سرورق، متن، U+FFFD، دیوناگری، کوڈ باکس، واٹر مارک، بغیر نشان خالی صفحات، فہرست؛ پھر `reports/audit_report.json`، `maktaba/catalog.json`، `toc_index.json`، `excluded_log.json` اور `reports/empty_pages_ranges.json` بناتا ہے۔ |
| `build_sqlite.py` | فہرست اور کتابوں سے `db/maktaba.sqlite` نئے سرے سے بناتا ہے: اسکیما، القاب، موضوعات، ناشر، سلسلے، کتابیں، صفحات، فہرست، مترادفات، خارج، آڈٹ، FTS5 جدولیں اور ویو؛ آخر میں مستقل فائل بدل دیتا ہے۔ |

**معیاری ترتیب:**

```bash
python -u scripts/extract_and_organize.py
python -u scripts/apply_remediation.py
python -u scripts/audit_library.py
python -u scripts/build_sqlite.py
python app.py
```

### مکتبہ جبرئیل توسیع (`00_SHARED_SCRIPTS/`)

| اسکرپٹ | کام |
|---|---|
| `triage_partials.py` | 134 ادھوری/مبہم کتابوں کا تجزیہ کر کے ٹریک 1 یا ٹریک 3 میں بھیجتا ہے (مکمل)۔ |
| `build_category_scaffolds.py` | 16 موضوعاتی فولڈرز، فہرستیں، TSV، اور 119 صفحہ بجٹ والی v2.1 پرامپٹ فائلیں بناتا ہے (~7,200 صفحے ہدف، زیادہ سے زیادہ 8,800 صفحات / 50 کتابیں فی پرامپٹ)۔ |
| `extract_local_unicode.py` | ٹریک 1: `.mjbz` کو **صرف پڑھتے ہوئے** HTML/واٹر مارک/U+FFFD صاف کرتا ہے اور ہر موضوع میں اسکیما v2.0 `book.json`، `full_text.txt`، `catalog.json`، `toc_index.json` بناتا ہے۔ اختیارات: `--all`، `--category`، `--keep-raw`، `--limit`۔ |
| `download_and_render_webps.py` | ٹریک 1 تصاویر: لوکل PDF تلاش کر کے کناروں سے محفوظ خودکار تراش کے ساتھ صفحہ WebP، سرورق، ثمر نیل بناتا ہے اور `webp_render_report.json` لکھتا ہے۔ اختیارات: `--category`، `--pdf-dir`، `--workers`، `--all`۔ |
| `extract_and_organize_cat.py` | ٹریک 3: `<category>/results/` کی Gemini ZIP فائلیں کھول کر `<category>/maktaba/books/` میں رکھتا ہے؛ فلٹر سے رکی کتابیں `partial_recovered/` میں رکھتا ہے۔ |
| `audit_category.py` | موضوع کا آڈٹ: اسکیما v2.0، صفحات، متن/انکوڈنگ، تصاویر، فہرست؛ `<category>/reports/audit_report.json` اور `catalog.json` اپ ڈیٹ۔ اختیارات: `--all`، `--category`۔ |

---

## اردو 10 — بیچ کی صورتحال (18 بیچ)

| بیچ | ویو | تفویض | مکمل | صفحات | فہرست | WebP GB | تصاویر کم | حالت |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `peerzulfiqar_90` | 0 | 90 | 90 | 20,546 | 17,184 | 1.481 | 0 | مکمل |
| `wave01_account_1` | 1 | 38 | 38 | 14,657 | 404 | 2.233 | 0 | مکمل |
| `wave01_account_2` | 1 | 34 | 34 | 11,816 | 14,967 | 1.826 | 1 | تقریباً مکمل |
| `wave01_account_3` | 1 | 30 | 30 | 9,184 | 460 | 0.975 | 0 | مکمل |
| `wave01_account_4` | 1 | 30 | 20 | 10,106 | 239 | 1.475 | 4 | جزوی (10 خارج) |
| `wave02_account_1` | 2 | 34 | 34 | 4,366 | 4,657 | 0.686 | 0 | مکمل |
| `wave02_account_2` | 2 | 25 | 25 | 6,910 | 332 | 0.745 | 0 | مکمل |
| `wave02_account_3` | 2 | 28 | 28 | 11,643 | 2,187 | 1.400 | 0 | مکمل |
| `wave02_account_4` | 2 | 23 | 23 | 6,429 | 354 | 0.838 | 0 | مکمل (3 خارج) |
| `wave03_account_1` | 3 | 24 | 24 | 10,514 | 704 | 1.326 | 0 | مکمل |
| `wave03_account_2` | 3 | 27 | 27 | 11,678 | 7,284 | 1.557 | 0 | مکمل (3 خارج) |
| `wave03_account_3` | 3 | 47 | 45 | 19,520 | 5,292 | 2.545 | 9 | جزوی (2 خارج؛ خراب ڈاؤن لوڈ حصے) |
| `wave03_account_4` | 3 | 18 | 15 | 7,410 | 3,274 | 0.514 | 10 | جزوی (4 خارج؛ 5/15 مکمل اسکین) |
| `wave04_account_1` | 4 | 77 | 48 | 4,426 | 1,282 | 0.627 | 0 | جزوی (29 خارج) |
| `wave04_account_2` | 4 | 76 | 72 | 9,902 | 6,029 | 1.547 | 0 | جزوی (4 خارج) |
| `wave04_account_3` | 4 | 76 | 59 | 6,647 | 3,508 | 0.934 | 0 | جزوی (17 خارج) |
| `wave04_account_4` | 4 | 76 | 70 | 7,267 | 4,400 | 0.985 | 0 | جزوی (6 خارج) |
| `remain_acc5c` | 5 | 23 | 22 | 3,284 | 2,625 | 0.280 | 0 | تقریباً مکمل (3 میں فہرست نہیں) |

**خارج کتابیں (78):** PDF نہ ملا 32، کاپی رائٹ فلٹر 22، یونیکوڈ بغیر PDF 11، دیگر 8، لاگو نہیں/غائب 3، سرور خرابی 1، حجم کی وجہ سے ملتوی 1۔

**تصاویر سے محروم 24 کتابیں:** `wave03_account_4` میں 10، `wave03_account_3` میں 9، `wave01_account_4` میں 4 `kaleed-e-masnavi` جلدیں، اور `wave01_account_2` میں `malfoozat-e-hakeem-ul-ummat-vol-30`۔

---

## اردو 11 — مکتبہ جبرئیل مکمل لائبریری توسیع

اصل ذخیرہ (صرف پڑھنے کے لیے): `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info` — 5,181 `.mjbz` کتابیں؛ PDF بیرونی طور پر Google Drive اور عوامی آئینوں پر ہیں۔

**حکمتِ عملی:**
- **751** کتابیں `0Khutbat` میں پہلے سے موجود ہیں، چھوڑ دی گئیں (`00_KHUTBAT_OVERLAP_SKIPPED.json`)۔
- **ٹریک 1 (لوکل تیز راستہ، بغیر Gemini OCR):** 2,164 کتابیں (921,242 صفحات) جن میں اصل یونیکوڈ متن ہے → پائتھن سے لوکل نکالا جاتا ہے؛ تصاویر ڈاؤن لوڈ شدہ PDF سے لوکل بنتی ہیں۔
- **ٹریک 3 (Gemini ویژن OCR):** 2,266 کتابیں (794,823 صفحات) → 16 موضوعات میں 119 صفحہ بجٹ والی v2.1 پرامپٹ فائلیں۔

### 16 موضوعات

| ترجیح | فولڈر | عنوان | کل | ٹریک 1 | ٹریک 3 | OCR صفحات | پرامپٹ |
|---|---|---|---:|---:|---:|---:|---:|
| P3 | `01_dars_nizami` | درس نظامی | 1,075 | 156 | 919 | 361,737 | 49 |
| P1 | `02_quran_tafsir` | قرآن کریم | 208 | 81 | 127 | 67,577 | 9 |
| P1 | `03_fiqh_usul` | فقہ اور اصول فقہ | 404 | 189 | 215 | 76,417 | 11 |
| P1 | `04_fatawa` | فتاوی | 409 | 283 | 126 | 70,783 | 10 |
| P1 | `05_seerah` | سیرت | 231 | 129 | 102 | 49,844 | 7 |
| P3 | `06_periodicals` | رسائل جرائد مجلات اخبارات | 1,234 | 758 | 476 | 32,880 | 10 |
| P1 | `07_hadith` | حدیث شریف | 96 | 28 | 68 | 29,028 | 4 |
| P2 | `08_adab_language` | زبان و ادب | 53 | 20 | 33 | 24,271 | 4 |
| P2 | `09_khatm_nubuwwat` | ختم نبوت | 134 | 90 | 44 | 22,659 | 3 |
| P2 | `10_arabic_books` | الكتب العربية | 329 | 311 | 18 | 10,202 | 2 |
| P2 | `11_history_travel` | تاریخ جغرافیہ و ممالک | 57 | 22 | 35 | 20,310 | 3 |
| P2 | `12_islahi_remaining` | اصلاحی کتب | 127 | 50 | 77 | 15,748 | 3 |
| P2 | `13_duas_wazaif` | دعائیں وظائف و عملیات | 21 | 13 | 8 | 4,139 | 1 |
| P2 | `14_contemporary` | فنون عصریہ | 11 | 4 | 7 | 3,485 | 1 |
| P2 | `15_aqeedah_kalam` | عقائد و علم الکلام | 34 | 25 | 9 | 3,102 | 1 |
| P2 | `16_lughat_dictionaries` | لغات | 7 | 5 | 2 | 2,641 | 1 |
| **کل** | **16 موضوعات** | **غیر خطبات کل** | **4,430** | **2,164** | **2,266** | **794,823** | **119** |

**ترتیبِ عمل:** P1 (41 پرامپٹ) → P2 (19) → P3 (59)۔ ٹریک 1 لوکل نکاسی کسی بھی وقت تمام موضوعات کے لیے چلائی جا سکتی ہے۔

**اب تک مکمل / نکلے ہوئے (2 جنوری 2027 — 74/119 صاف، 76/119 نکلے ہوئے):**
- **`01_dars_nizami` (16/49 — B01..B16):** 188 کتابیں + 50 جزوی، 87,373 صفحات، 180.93M حروف، 34,388 فہرست اندراجات (`117,414` تصاویر / `14.74 GiB`)۔
- **`02_quran_tafsir` (8/9 صاف؛ B05 2 خراب حصے):** 103 کتابیں، 54,069 صفحات، 120.06M حروف، 12,673 فہرست اندراجات، 0 متن خامیاں۔
- **`03_fiqh_usul` (11/11 مکمل):** 196 کتابیں، 67,178 صفحات، 120.12M حروف، 34,055 فہرست اندراجات، 0 خامیاں۔
- **`04_fatawa` (10/10 مکمل):** 113 کتابیں، 62,875 صفحات، 113.92M حروف، 18,135 فہرست اندراجات، 0 خامیاں۔
- **`05_seerah` (6/7 صاف؛ B04 1 خراب حصہ):** 89 کتابیں، 42,856 صفحات، 74.78M حروف، 20,608 فہرست اندراجات، 0 متن خامیاں۔
- **`07_hadith` (4/4 مکمل):** 68 کتابیں، 29,028 صفحات، 63.24M حروف، 17,723 فہرست اندراجات (`issues={}`، `mj-07-hadith-webps` ریلیز)۔
- **`08_adab_language` (4/4 مکمل):** 31 کتابیں + 2 جزوی، 23,125 صفحات، 60.76M حروف، 1,968 فہرست اندراجات (`24,271` تصاویر / `3.25 GiB`)۔
- **`09_khatm_nubuwwat` (3/3 مکمل):** 30 کتابیں + 14 جزوی، 15,004 صفحات، 24.60M حروف، 1,551 فہرست اندراجات (`22,617` تصاویر / `1.89 GiB`)۔
- **`10_arabic_books` (2/2 مکمل):** 15 کتابیں + 3 جزوی، 9,068 صفحات، 12.58M حروف، 805 فہرست اندراجات (`10,202` تصاویر / `0.72 GiB`)۔
- **`11_history_travel` (3/3 مکمل — تمام 19/19 P2 مکمل!):** 35 کتابیں، 20,308 صفحات، 55.68M حروف، 8,348 فہرست اندراجات (`20,308` تصاویر / `2.08 GiB`)۔
- **`12_islahi_remaining` (3/3 مکمل):** 72 کتابیں، 14,158 صفحات، 22.02M حروف، 4,871 فہرست اندراجات، 0 متن خامیاں۔
- **`13_duas_wazaif` (1/1 مکمل):** 6 کتابیں + 2 جزوی، 1,376 صفحات، 2.13M حروف، 475 فہرست اندراجات (`issues={}`)۔
- **`14_contemporary` (1/1 مکمل):** 7 کتابیں، 3,485 صفحات، 6.04M حروف، 325 فہرست اندراجات (`issues={}`)۔
- **`15_aqeedah_kalam` (1/1 مکمل):** 7 کتابیں، 2,414 صفحات، 3.59M حروف، 923 فہرست اندراجات (`issues={}`)۔
- **`16_lughat_dictionaries` (ٹریک 1 + 3 مکمل):** 7 کتابیں، 7,811 صفحات، 22.65M حروف، 21,337 فہرست اندراجات (5 ٹریک 1 کتابیں تصاویر کے انتظار میں)۔

**جگہ کا تخمینہ:** دونوں ٹریکس کی تمام تصاویر کے لیے ~85–105 GB۔

**مستقبل میں:** ہر موضوع کا اپنا SQLite+FTS5 ڈیٹابیس اسی اسکیما پر بنے گا، پھر `app.py` میں موضوع تبدیل کرنے کا بٹن لگا کر `0Khutbat` اور تمام 16 موضوعات ایک ہی جگہ دیکھے جا سکیں گے۔

---

## اردو 12 — معیار اور شرعی اصول

### القاب کا اصول (سخت)
- **مرحوم علماء** (تھانوی، حکیم اختر، زکریا کاندھلوی، پیر ذوالفقار، ابرار الحق، ندوی، لدھیانوی، شفیع، رفیع عثمانی، پالنپوری، قاسمی، حبان رحیمی، رشید، شیخوپوری، فاروقی وغیرہ): `رحمۃ اللہ علیہ` / `Rahmatullahi Alayh`۔
- **زندہ علماء** (مفتی تقی عثمانی، مفتی شعیب اللہ خان مفتاحی، مولانا خالد سیف اللہ رحمانی وغیرہ): `حفظہ اللہ` / `Hafizahullah`۔
- ڈیٹابیس ہر مصنف کا `honorific_status` (زندہ/مرحوم/نامعلوم) بھی محفوظ کرتا ہے اور اصولی فہرست سے خود پہچانتا ہے۔

### بغیر شارٹ کٹ ڈیجیٹائزیشن
- صرف اسکین کتابوں کے لیے Tesseract یا PDF متن نکالنے والے اوزار منع ہیں۔
- دیوناگری (`U+0900–U+097F`)، `U+FFFD`، مارک ڈاؤن کوڈ باکس، واٹر مارک منع ہیں۔
- صفحات گھڑے، خلاصہ کیے یا خاموشی سے حذف نہیں کیے جاتے؛ فلٹر کی رکاوٹ ایمانداری سے `blocked_copyright_filter` لکھی جاتی ہے۔

### WebP خودکار تراش اور بہترین فائل
- `pages/*.webp`: کناروں سے محفوظ تراش (گرے اسکیل → 5×5 میڈین صفائی → سیاہی کی حد `gray < 185`، 1.5–2% / 14–20px حاشیہ، 68% سے زیادہ تراش یا خالی صفحہ چھوڑ دیں)؛ زیادہ سے زیادہ کنارہ 1280px، `quality=70, method=6`۔
- `cover.webp`: زیادہ سے زیادہ کنارہ 700px، `quality=78, method=6` (سرورق پر سخت تراش نہیں)۔
- ثمر نیل 180px، `quality=60`؛ نئی فائل صرف چھوٹی ہو تو رکھی جائے؛ حتمی پیمائش `pages_meta.json` میں۔

### اسکیما v2.0 (`book.json`)
اوپر: `schema_version: "2.0"`، `slug`، `mjbz_id`، `series`، `vol_num`، چاروں عنوانات، `author_urdu`/`author_english`، `honorific_status`، ناشر، موضوع، `language`، `direction`، `page_count`، متن/خالی شمار، `text_char_count`، `toc_count`، `page_offset`، `source_url`، `pdf_filename`، `has_pdf_source`، `text_source`، `cover_image`، `full_text_file`، `total_webp_bytes`، `generated_at`، `toc`، `pages`۔
ہر صفحہ: `page_number`، `printed_page`، `image`، `width`، `height`، `size_bytes`، `text_source`، `is_blank`، `blank_reason`، `status`، `text`۔ کچھ پرانی کتابیں `page`/`total_pages` استعمال کرتی ہیں — اسکرپٹ دونوں قبول کرتے ہیں۔

### حفاظتی اصول
ان بیرونی ذخیروں کو کبھی نہ بدلیں نہ حذف کریں: `C:\phpserver\www\PeerZulfiqarSB`، `C:\phpserver\www\0Khutbat`، `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info`۔

---

## اردو 13 — رپورٹس اور آڈٹ

| فائل | مواد |
|---|---|
| `reports/audit_report.json` | کل اعداد، انکوڈنگ شمار، مسائل کی گنتی، ہر بیچ کے اعداد |
| `reports/empty_pages_ranges.json` | بغیر نشان خالی صفحات کے PDF رینج |
| `reports/new_batches_issues_2026-12-30.txt` | اضافی مسائل (wave03_account_2، wave04_account_3، wave04_account_4) |
| `reports/REMAIN_ACC5A_Summary_Report.md` | 47 عنوانات کی تصدیق: 23 `pdf_found`، 17 `unicode_only`، 4 `not_found`، 3 `server_error` |
| `reports/remain_acc5a_sources.json` | ان تصدیقوں کی تفصیل |
| `reports/github_releases_progress.json` | GitHub Releases پر اپلوڈ شدہ/روکے گئے WebP اثاثوں، حجم اور SHA-256 کا ٹریکر |
| `maktaba/catalog.json` | کل اعداد + بیچ + 704 کتابیں |
| `maktaba/toc_index.json` | تمام 75,182 فہرست اندراجات |
| `maktaba/excluded_log.json` | 78 خارج کتابیں بمعہ وجوہ |
| `maktaba/remediation_archive/` | بحال شدہ متن، غلط ایڈیشن تصاویر، فہرستیں، مرمتیں |
| `<category>/reports/audit_report.json` | ہر موضوع کا آڈٹ |

---

## اردو 14 — نئی ZIP فائلیں آنے پر کام کا طریقہ

1. نئی ZIP فائلیں `results/` میں ڈالیں (مکتبہ جبرئیل کے لیے `<category>/results/` میں)۔
2. نئے بنڈل کا نام نیا ہو تو `scripts/extract_and_organize.py` میں میچر شامل کریں۔
3. ترتیب سے چلائیں: extract → apply_remediation (اگر ہو) → audit → build SQLite۔
4. `reports/audit_report.json` دیکھیں اور `SELECT * FROM v_library_stats;` سے گنتی کی تصدیق کریں۔
5. صاف نکاسی اور آڈٹ کی تصدیق کے بعد ہی `results/` سے ZIP حذف کریں۔
6. اس README اور `GEMINI.md` میں بیچ کی صورتحال اور اعداد اپ ڈیٹ کریں۔
7. خلا باقی ہوں تو `MISSING_AND_ISSUES_GEMINI_PROMPT.txt` تازہ کریں۔

---

## اردو 15 — حدود اور باقی کام

- **زیرِ تعمیر:** مزید کتابیں بیچ در بیچ آ رہی ہیں؛ اعداد بڑھیں گے۔
- **باقی:** 24 کتابوں کے اسکین ادھورے یا کم ہیں (سب `results/` میں موجود 4 خراب ڈاؤن لوڈ حصوں کی وجہ سے)؛ `remain_acc5c` میں 3 کتابوں کی فہرست نہیں۔
- **مکتبہ جبرئیل:** 15/16 موضوعات میں 74/119 پرامپٹ صاف (76/119 نکلے ہوئے)؛ **P2 تمام 19/19 مکمل**، P1 39/41 صاف، P3 16/59 (`01_dars_nizami` 16/49، `06_periodicals` 0/10)، 15 موضوعات کا ٹریک 1 متن، اور تمام PDF تصاویر باقی ہیں۔
- **واحد صارف کی لوکل ایپ:** لاگ اِن نہیں، کردار نہیں، ایپ سے کوئی تبدیلی نہیں، کلاؤڈ سنک نہیں، موبائل ایپ نہیں۔
- **مترادف الفاظ** ڈیٹابیس میں محفوظ ہیں مگر تلاش میں ابھی استعمال نہیں ہوتے۔
- **`app.py` میں موضوع تبدیل کرنے کا بٹن** ابھی نہیں (منصوبہ)۔
- **`app.py` صرف `db/maktaba.sqlite` دکھاتا ہے** — 16 موضوعات کی توسیع جوڑنے تک ریڈر میں نظر نہیں آتی۔
- کچھ معلوماتی خلا: کچھ مصنفین کے الگ الگ ریکارڈ، کچھ سلسلوں کے عنوان خالی، چند کتابوں میں فہرست نہیں (صرف اطلاعی سطح)۔

---

## اردو 16 — عام سوالات

**س: کیا ایپ کو انٹرنیٹ چاہیے؟**
نہیں۔ سب کچھ `db/maktaba.sqlite` اور `maktaba/books/` سے لوکل چلتا ہے۔

**س: مختلف املا یا حرکات کے ساتھ اردو/عربی تلاش کیسے کروں؟**
عام طور پر لکھیں۔ صفحہ تلاش حرکات ہٹا دیتی ہے اور الف/ی/ک/ہ کی شکلیں یکساں کر دیتی ہے۔

**س: نتیجے میں دو صفحہ نمبر کیوں؟**
"PDF p.N" کتاب میں اسکین/صفحہ کی ترتیب کا نمبر ہے؛ "Printed N" اصل صفحے پر چھپا نمبر ہے۔

**س: کچھ کتابوں پر "No WebP" کیوں؟**
اس بیچ میں ان کے صفحہ اسکین دستیاب نہیں تھے (ملتوی یا PDF غائب)۔

**س: کیا ایپ سے کتاب میں تبدیلی یا حذف کر سکتے ہیں؟**
نہیں۔ ریڈر صرف پڑھنے کے لیے ہے۔ تبدیلی صرف اسکرپٹس سے ہوتی ہے۔

**س: کچھ کتابیں خارج فہرست میں کیوں؟**
PDF نہ ملا، کاپی رائٹ فلٹر، بغیر PDF یونیکوڈ، سرور خرابی، یا حجم کی وجہ سے ملتوی — سب وجوہ کے ساتھ درج ہیں۔

**س: پورٹ کیسے بدلوں؟**
`app.py` میں `PORT` بدلیں (طے شدہ `8765`)۔

---

## اردو 17 — تخلیق کار

**یاسین اللہ** — بنوں سافٹ ویئر سلوشنز
📱 واٹس ایپ: 0336-1593533
*پاکستان اور اس سے آگے کے لیے ڈیجیٹل اسلامی کتب خانہ ٹیکنالوجی۔*

---

## اردو 18 — کاپی رائٹ، لائسنس اور ڈس کلیمر

> **© 2026 یاسین اللہ — بنوں سافٹ ویئر سلوشنز، پاکستان۔ جملہ حقوق محفوظ ہیں۔**
> مکمل قانونی شرائط: [`LICENSE`](LICENSE) · [`COPYRIGHT.md`](COPYRIGHT.md) · [`DISCLAIMER.md`](DISCLAIMER.md)

### 🤲 درود شریف کی شرطِ استعمال

اس منصوبے کو استعمال کرنے کی شرط اور عاجزانہ گزارش یہ ہے کہ ہر صارف **حضور نبی کریم ﷺ پر کم از کم ایک مرتبہ درود شریف** نہایت محبت اور اخلاص سے پڑھے، اور اپنی دعاؤں میں مصنف، امتِ مسلمہ اور ضرورت مندوں کو یاد رکھے۔

> **اللَّهُمَّ صَلِّ عَلَى مُحَمَّدٍ وَعَلَى آلِ مُحَمَّدٍ كَمَا صَلَّيْتَ عَلَى إِبْرَاهِيمَ وَعَلَى آلِ إِبْرَاهِيمَ إِنَّكَ حَمِيدٌ مَجِيدٌ**
>
> *اے اللہ! محمد ﷺ اور آلِ محمد پر رحمت نازل فرما، جیسے تو نے ابراہیم اور آلِ ابراہیم پر رحمت نازل فرمائی۔ بے شک تو تعریف والا اور بزرگی والا ہے۔*

### لائسنس کا خلاصہ

- **سافٹ ویئر، ایپ کوڈ، اسکرپٹس، ڈیٹابیس اسکیما، سرچ انڈیکس اور اصل ترتیب و تدوین:** © 2026 یاسین اللہ — بنوں سافٹ ویئر سلوشنز۔ تمام حقوق [`LICENSE`](LICENSE) کے تحت محفوظ ہیں۔
- **جائز استعمال:** ذاتی، خاندانی، تعلیمی، علمی اور غیر تجارتی استعمال؛ مساجد، مدارس، اسکولوں، لائبریریوں اور خیراتی اداروں میں استعمال، بشرطیکہ خود اس منصوبے کی کوئی فیس نہ لی جائے۔
- **پیشگی تحریری اجازت کے بغیر ممنوع:** فروخت، کرایہ، تجارتی استعمال، حریفوں کی طرح دوبارہ تقسیم، کاپی رائٹ یا حوالہ جاتی نوٹس ہٹانا، یا اس منصوبے کو اپنا نام دینا۔
- **حوالہ:** "یاسین اللہ — بنوں سافٹ ویئر سلوشنز، پاکستان"۔

### فریقِ ثالث کی کتابیں اور ٹیک ڈاؤن پالیسی

کتابیں، صفحوں کے اسکین، OCR متن، تراجم، فہرستِ مضامین اور علمی مواد ان کے متعلقہ مصنفین، مترجمین، مرتبین، ناشران اور ماخذ مجموعوں (بشمول **مکتبہ جبرئیل** اور **خطبات** کے ذرائع) کی ملکیت ہیں۔ یہ مواد صرف غیر تجارتی تعلیمی، علمی، تحقیقی اور ذاتی مطالعے کے لیے شامل کیا گیا ہے۔ یہ منصوبہ آزادانہ ہے اور کسی ماخذ مجموعے، ناشر، عالم یا ادارے سے **وابستہ یا منظور شدہ نہیں**۔ حقوق کے حامل افراد GitHub Issues یا واٹس ایپ کے ذریعے مواد ہٹانے، درستگی یا حوالہ جات کی اصلاح کی درخواست کر سکتے ہیں؛ تصدیق شدہ درخواستوں پر خیر سگالی کے ساتھ فوری کارروائی کی جائے گی۔ تفصیل کے لیے [`COPYRIGHT.md`](COPYRIGHT.md) دیکھیں۔

### ڈس کلیمر

یہ ایپ، اس کا ڈیٹا اور OCR متن **"جیسا ہے"** کی بنیاد پر بغیر کسی ضمانت کے فراہم کیے گئے ہیں۔ OCR متن میں غلطیاں، کمی بیشی یا اعراب کی غلطیاں ہو سکتی ہیں۔ اس منصوبے میں کوئی چیز شرعی فتویٰ، قانونی رائے یا پیشہ ورانہ مشورہ نہیں ہے — اہم حوالہ جات کی تصدیق مستند مطبوعہ کتب اور اہلِ علم سے ضرور کرائیں۔ مکمل قانونی، علمی اور ذمہ داری سے متعلق ڈس کلیمر کے لیے [`DISCLAIMER.md`](DISCLAIMER.md) دیکھیں۔

### رابطہ

**یاسین اللہ** — بنوں سافٹ ویئر سلوشنز، پاکستان  
📱 واٹس ایپ: **0336-1593533**  
🌐 گٹ ہب: <https://github.com/yasinULLAH/All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin>
