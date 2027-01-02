# Maktaba v2.0 — Project Guide & Operations (`All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin`)

> Scope: This guide covers **only this folder** (`C:\phpserver\www\All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin`, moved on 2026-12-31 from `C:\phpserver\www\0Khutbat\maktaba_remaining_663_books_112_prompts_4accounts`). Keep `0Khutbat`, `PeerZulfiqarSB`, and `Maktaba Jibreel Andriod Version With Books and info` strictly read-only.

## 1. Purpose
Unified local repository, extraction pipeline, quality auditor, remediation tracker, and normalized SQLite+FTS5 database for the Maktaba v2.0 Urdu/Arabic Islamic digital library:
- **663 assigned remaining volumes** across 16 mega-prompts (`4 Waves × 4 Accounts` in `prompts/`).
- **90 pre-completed PeerZulfiqarSB volumes** copied (read-only source: `C:\phpserver\www\PeerZulfiqarSB\maktaba`) into `maktaba/books/` so this folder is self-contained. `PeerZulfiqarSB` itself is **never** modified or deleted by scripts in this folder.

## 2. Folder Layout
```text
All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin/
├── .gitignore                             # Ignores results/, ZIPs, DBs, pages/*.webp, PDFs, .mjbz, caches
├── GEMINI.md                              # This guide
├── 00_EXCLUDED_AND_DUPLICATES.txt         # 49 already-done + 6 internal duplicate entries from books_list.txt
├── 00_MASTER_EXECUTION_SCHEDULE.md        # 4×4 wave/account execution table
├── 00_VERIFIED_SOURCES_AND_CATALOG.json   # Master list of 663 assigned volumes & wave assignments
├── books_list.txt                         # Raw 718-line source list
├── MISSING_AND_ISSUES_GEMINI_PROMPT.txt   # Ready-to-paste Gemini prompt for gaps/exclusions/issues
├── REUSABLE_MASTER_TEMPLATE_MULTIMODAL_PDF_DIGITIZATION_PROMPT_FOR_GEMINI_TASKS.txt
├── prompts/                               # 16 wave/account Gemini mega-prompts
├── remaining_5_prompts/                   # 7 follow-up prompts (W03A3 P1–P3, missing WebPs, Acc5A/5B/5C)
├── results/                               # Incoming ZIP drop folder (ignored by Git; delete after verified extraction)
├── maktaba/                               # Canonical extracted library
│   ├── catalog.json                       # Unified master catalog of all extracted volumes
│   ├── toc_index.json                     # Unified core 4-language TOC index
│   ├── excluded_log.json                  # Consolidated exclusions from all completed batch catalogs
│   ├── batch_registry.json                # Maps every book slug -> source batch_id
│   ├── catalogs_by_batch/                 # Original per-batch catalog/toc/manifest JSONs
│   ├── extra_sources/                     # extra_toc_index.json & search_synonyms.json (from PeerZulfiqarSB)
│   ├── remediation_archive/               # Recovered patches, edition-mismatch WebPs (ignored), manifests
│   └── books/<slug>/
│       ├── book.json                      # Schema v2.0 metadata, TOC, and per-page Unicode OCR text
│       ├── full_text.txt                  # Plain UTF-8 page-marked text
│       ├── cover.webp                     # Cover image (tracked in Git)
│       ├── pages_meta.json                # Per-page dimensions/sizes (when supplied)
│       └── pages/page-0001.webp ...       # Rendered page scans (ignored by Git; distributed via Releases)
├── maktaba_jibreel_categories/            # 16-category Maktaba Jibreel expansion (see 00_FULL_MASTER_PLAN.md)
├── db/
│   └── maktaba.sqlite                     # Normalized 3NF SQLite+FTS5 DB (1.77 GB; ignored by Git, via Releases)
├── reports/
│   ├── audit_report.json                  # Full integrity/quality audit output
│   ├── github_releases_progress.json      # Live tracker of uploaded/held/pending GitHub Release WebP assets & SHA-256
│   ├── empty_pages_ranges.json            # Exact PDF page ranges of unmarked empty pages
│   ├── new_batches_issues_2026-12-30.txt  # Supplemental issues from wave03_acc2 / wave04_acc3 / wave04_acc4
│   ├── REMAIN_ACC5A_Summary_Report.md     # Bibliographic lookup summary (Acc5A)
│   └── remain_acc5a_sources.json          # Structured bibliographic lookup sources (Acc5A)
├── scripts/
│   ├── extract_and_organize.py            # Extracts standard & nested ZIPs from results/ into maktaba/
│   ├── apply_remediation.py               # Applies targeted remediation patches & WebP merges
│   ├── audit_library.py                   # Validates JSON/WebPs/OCR/watermarks & rebuilds unified JSONs
│   ├── build_sqlite.py                    # Rebuilds db/maktaba.sqlite with FTS5 indexes & views
│   └── upload_webp_releases.py            # Packs ZIP_STORED WebPs, uploads Releases via curl.exe & tracks JSON progress
└── app.py                                 # Zero-dependency local reader & FTS5 search app (python app.py)
```

## 3. Current Batch Status (Snapshot: 2026-12-31, post-extraction)

| Batch ID | Assigned | Extracted | Status | Notes |
| :--- | ---: | ---: | :--- | :--- |
| `peerzulfiqar_90` | 90 | 90 | Complete | Copied from `C:\phpserver\www\PeerZulfiqarSB\maktaba`; Devanagari typo fixed locally; remaining empties verified blank/patched |
| `wave01_account_1` | 38 | 38 | Complete | Full text + WebPs (`part1..6`) |
| `wave01_account_2` | 34 | 34 | Almost Complete | 33/34 have full WebPs (+27 merged from remediation); only `malfoozat-e-hakeem-ul-ummat-vol-30` lacks WebPs |
| `wave01_account_3` | 30 | 30 | Partial (OCR) | All WebPs present; Section B restored available pages (remaining empty pages are filter-blocked) |
| `wave01_account_4` | 30 | 20 | Partial | 10 `islam-aur-hamari-zindagi` vols excluded (filter-blocked); 4 `kaleed-e-masnavi` lack matching WebPs (`vol-01` 330p & `vol-04` 254p mismatch parked in `remediation_archive/`) |
| `wave02_account_1` | 34 | 34 | Complete | Full text + WebPs |
| `wave02_account_2` | 25 | 25 | Complete | Full text + WebPs |
| `wave02_account_3` | 28 | 28 | Mostly Complete | All WebPs + **all 8 `khutbat-e-ali-miyan` TOCs added (1,875 entries; 0 books missing TOC)**; some `mufakkir`/`nida-e-mimbar`/`rasheed` pages unresolved |
| `wave02_account_4` | 23 | 23 | Partial (OCR) | 3 excluded (vol 6 absent, ifadat 1/3 out-of-scope); Section B patched available pages |
| `wave03_account_1` | 24 | 24 | Mostly Complete | All WebPs present; Section B restored `aik-hazar-anmol-moti` & remaining empty pages |
| `wave03_account_2` | 27 | 27 | Complete | All WebPs + text + 7,284 TOC; 3 logged exclusions omitted per target list (qasmi 3/4, wasia 2) |
| `wave03_account_3` | 47 | 45 | Partial (WebPs) | 2 unhosted excluded (`majalis-e-habib-ul-ummat-vol-01/02`); 45 extracted (`P1` 18, `P2` 15, `P3` 12); 9 books missing some WebPs due to corrupt download chunks in `P1` (29 nested ZIPs) and `P2` (2 chunks) |
| `wave03_account_4` | 18 | 15 | Partial (WebPs) | 4 excluded; 5/15 got full WebPs (`kashkol`, `khazain`, `maarifat`, `majalis-e-abrar`, `tohfa-e-khawateen`, `3,047` WebPs); 10/15 await re-download of corrupt `REMAIN_ACC4` parts `03/04/06/08` |
| `wave04_account_1` | 77 | 48 | Partial | 29 excluded (PDF not found); `aasar-e-muhabbat-e-ilahiyya` patched |
| `wave04_account_2` | 76 | 72 | Partial | 4 excluded; Section B patched |
| `wave04_account_3` | 76 | 59 | Partial | All WebPs present (`pdf_page`/`total_pages` schema); 17 excluded; 6 unmarked empty pages; Devanagari typo fixed locally |
| `wave04_account_4` | 76 | 70 | Partial | All WebPs + text + 4,400 TOC (0 audit errors/warnings); 6 excluded |
| `remain_acc5c` | 23 | 22 | Almost Complete | 22/22 have full WebPs (`3,284/3,284`), `4.68M` chars, `2,625` TOC; 3 books missing TOC |

**Totals currently extracted:** **704 books**, **176,305 pages** (`174,007` text + `713` marked blank + `1,585` unmarked empty), **167,867 WebP files (21.98 GB)**, **267.36M Unicode chars**, **75,182 core 4-language TOC entries**, **78 logged exclusions**.

**Remediation archive:** Recovered partial patches (`section_a_recovered/`), mismatched-edition WebPs (`webps_edition_mismatch/`), and manifests are stored in `maktaba/remediation_archive/`. Supplemental issues from `wave03_account_2`/`wave04_account_3`/`wave04_account_4` are tracked in `reports/new_batches_issues_2026-12-30.txt`.

**Maktaba Jibreel progress (2027-01-02 — 74/119 prompts clean, 76/119 extracted):**
- **`01_dars_nizami` (`16/49` — B01..B16 complete):** **188 books** + `50` `partial_recovered` dirs (`87,373`p, `180.93M` chars, `34,388` TOC, `3,399` blocked, `117,414` WebPs in `books/` / `14.74 GiB` + `3,658` in `partial_recovered/`, `0` text/encoding errors).
- **`02_quran_tafsir` (`8/9` clean, B05 2 bad chunks):** **103 books** (`54,069`p, `120.06M` chars, `12,673` TOC, `0` text/encoding errors) + `10` `partial_recovered` WebP dirs. 2 corrupt chunks in B05 (`mj-1210`, `mj-1211`); 11 B01 vols lack WebPs on disk.
- **`03_fiqh_usul` (`11/11` COMPLETE):** **196 books** (`67,178`p, `120.12M` chars, `34,055` TOC, `0` text/encoding errors, `0` missing WebPs, `0` missing TOC, `0` blocked) + `16` `partial_recovered` WebP dirs (`75,235` WebPs / `5.85 GiB`; `mj-03-fiqh-usul-webps` released).
- **`04_fatawa` (`10/10` COMPLETE):** **113 books** (`62,875`p, `113.92M` chars, `18,135` TOC, `0` text/encoding errors, `0` missing WebPs, `0` missing TOC) + `10` `partial_recovered` WebP dirs (`mj-04-fatawa-webps` released).
- **`05_seerah` (`6/7` clean, B04 1 bad chunk):** **89 books** (`42,856`p, `74.78M` chars, `20,608` TOC, `0` text/encoding errors, `missing_some_webps: 1` from corrupt `webps_part053.zip` in B04) + `1` `partial_recovered` WebP dir.
- **`07_hadith` (`4/4` COMPLETE):** **68 books** (`29,028`p, `63.24M` chars, `17,723` TOC, `issues={}`, `29,028` WebPs / `2.72 GiB`; `749` blocked pages honestly logged; `mj-07-hadith-webps` released).
- **`08_adab_language` (`4/4` COMPLETE):** **31 books** + `2` `partial_recovered` (`23,125`p, `60.76M` chars, `1,968` TOC, `24,271` WebPs / `3.25 GiB`, `0` text/encoding errors; `mj-08-adab-language-webps` released).
- **`09_khatm_nubuwwat` (`3/3` COMPLETE):** **30 books** + `14` `partial_recovered` (`15,004`p, `24.60M` chars, `1,551` TOC, `22,617` WebPs / `1.90 GiB`, `0` text/encoding errors; `mj-09-khatm-nubuwwat-webps` released).
- **`10_arabic_books` (`2/2` COMPLETE):** **15 books** + `3` `partial_recovered` (`9,068`p, `12.58M` chars, `805` TOC, `10,202` WebPs / `0.73 GiB`, `0` text/encoding errors; `mj-10-arabic-books-webps` released).
- **`11_history_travel` (`3/3` COMPLETE — ALL 19/19 P2 DONE!):** **35 books** (`20,308`p, `55.68M` chars, `8,348` TOC, `20,308` WebPs / `2.08 GiB`, `15` blocked, `0` text/encoding errors).
- **`12_islahi_remaining` (`3/3` COMPLETE):** **72 books** (`14,158`p, `22.02M` chars, `4,871` TOC, `0` text/encoding errors, `missing_some_webps: 2`, `empty_unmarked_pages_books: 2`; `mj-12-islahi-remaining-webps` released).
- **`13_duas_wazaif` (`1/1` COMPLETE):** **6 books** + `2` `partial_recovered` (`1,376`p complete, `2.13M` chars, `475` TOC, `issues={}`, `2,838` total WebPs / `0.27 GiB`; `mj-13-duas-wazaif-webps` released).
- **`14_contemporary` (`1/1` COMPLETE):** **7 books** (`3,485`p, `6.04M` chars, `325` TOC, `issues={}`, `3,485` WebPs / `0.28 GiB`; `mj-14-contemporary-webps` released).
- **`15_aqeedah_kalam` (`1/1` COMPLETE):** **7 books** (`2,414`p, `3.59M` chars, `923` TOC, `issues={}`; `mj-15-aqeedah-kalam-webps` released).
- **`16_lughat_dictionaries` (Track 1 + Track 3 COMPLETE):** **7 books** (`7,811`p, `22.65M` chars, `21,337` TOC, `0` text/encoding errors; 5 Track 1 await WebPs, both Track 3 OCR complete).

**`results/` status & gap tracker (2027-01-02):**
- All verified-clean ZIPs deleted after audit (`14` earlier + `11` `03_fiqh_usul` + `5` `07_hadith`/`08_adab` B04 + `13` P2 + `18` `01_dars_nizami`/`11_history_travel` on `2027-01-02`, plus `5` partially corrupt ZIPs after extracting every CRC-clean entry). Only 1 leftover `.fdmdownload` (`ADAB_LANGUAGE_BATCH_03_OF_04` duplicate) remains untouched.
- Exact missing WebPs & corrupt chunks (`REMAIN_ACC1_W03A3_P1`, `Wave 03 Account 3 Part 2`, `REMAIN_ACC4_Missing_WebPs_20_Books`, `02_quran_tafsir` B05, `05_seerah` B04) are permanently tracked in **`reports/missing_and_corrupt_gaps.json`** for the final gap-fill pass.

## 4. Workflow When New Waves or Remediation ZIPs Arrive
1. Drop the new ZIP files into `results/`.
2. Update `scripts/extract_and_organize.py` if a new bundle uses a non-standard nested filename pattern (standard `books_waveXX_account_Y_*.zip` files are picked up automatically).
3. Run the 3-step pipeline:
   ```powershell
   python -u scripts\extract_and_organize.py
   python -u scripts\audit_library.py
   python -u scripts\build_sqlite.py
   ```
4. Verify `reports\audit_report.json` and `db\maktaba.sqlite` row counts.
5. **Automatically delete** every verified-clean, fully extracted ZIP from `results/` once `audit_library.py` / `audit_category.py` confirms clean extraction (never touch active `*.crdownload` / `*.part` / `*.tmp`, newly arrived unprocessed ZIPs, or partially corrupt ZIPs awaiting re-download without confirming).
6. Update the status table in this `GEMINI.md` and regenerate `MISSING_AND_ISSUES_GEMINI_PROMPT.txt` if gaps remain.

## 5. SQLite Database (`db/maktaba.sqlite`)
Normalized 3NF schema with `PRAGMA foreign_keys = ON`, exported in portable single-file mode (`journal_mode = DELETE`, `ANALYZE`, `VACUUM`).

### Core Tables
- `db_meta`: Key/value build metadata (`schema_version`, `built_at`, totals, tokenizer).
- `batches`: Wave/account tracking, status, assigned vs. extracted vs. excluded counts, rollup totals.
- `authors`: Deduplicated scholars with `honorific_status` (`deceased` / `living` / `unknown`), `honorific_urdu`, `honorific_english`.
- `categories`, `publishers`, `series`: Normalized dimension tables.
- `books`: One row per volume (slug, FKs to batch/series/author/category/publisher, 4-language titles, counts, flags `has_cover`/`has_full_text`/`has_all_webps`, `rel_dir`, `raw_metadata_json`).
- `book_pages`: One row per page (`book_id`, `page_number`, `printed_page`, `image_path`, dimensions, `size_bytes`, `is_blank`, `blank_reason`, `char_count`, `text`).
- `toc_entries`: Hierarchical 4-language TOC (`parent_id` self-FK, `level`, `entry_type`, `sort_order`, `printed_page`, `pdf_page`, `image_path`).
- `extra_toc_entries`: Supplemental headings from `0Khutbat` / `Maktaba Jibreel`.
- `synonym_groups`, `synonym_terms`: Urdu query expansion groups with normalized forms.
- `excluded_items`: Categorized exclusions (`category_code`: `copyright_filter_blocked`, `pdf_not_found`, `unicode_only_no_pdf`, `source_server_error`, `deferred_size_limit`, `not_applicable_or_absent`, `other`).
- `audit_issues`: Persisted audit findings (`error` / `warning` / `info`).

### Full-Text Search (FTS5, `unicode61 remove_diacritics 0`)
- `pages_fts`: Exact `text` + diacritic/orthography-normalized `text_normalized` (unifies Alef/Yeh/Kaf/He variants and strips harakaat for flexible Urdu/Arabic search).
- `toc_fts`: All 4 languages + `title_normalized`.
- `books_fts`: Book titles (4 languages) + author names.

### Views
- `v_books_full`: Joined catalog view with author, series, category, publisher, batch.
- `v_batch_summary`: Per-wave/account progress rollup.
- `v_library_stats`: Single-row KPI summary.
- `v_books_needing_attention`: Books missing WebPs/covers/full_text or carrying error/warning audit flags.

### Quick Query Examples
```sql
SELECT * FROM v_library_stats;
SELECT * FROM v_batch_summary;
SELECT slug, page_number, snippet(pages_fts, 4, '[', ']', '...', 12)
FROM pages_fts WHERE pages_fts MATCH 'توبہ' LIMIT 20;
SELECT slug, title_urdu, title_english FROM toc_fts WHERE toc_fts MATCH 'sabr' LIMIT 20;
```

## 6. Hard Quality & Domain Conventions
- **Honorific Rule (strict):**
  - Deceased scholars (Thanvi, Hakeem Akhtar, Zakariyya Kandhlawi, Peer Zulfiqar, Abrar-ul-Haq, Nadwi, Ludhianvi, Shafi, Rafi Usmani, Palanpuri, Qasmi, Habban Rahimi, Rasheed, Sheikhupuri, Farooqi, Safdar, Ehtisham, Mahmood, etc.): `رحمۃ اللہ علیہ` / `Rahmatullahi Alayh`.
  - Living scholars (Mufti Taqi Usmani, Mufti Shuaibullah Khan Miftahi, Maulana Khalid Saifullah Rahmani): `حفظہ اللہ` / `Hafizahullah`.
- **Zero-Shortcut Digitization Rule:** No Tesseract, no `pypdf`/`pdftotext`, no Devanagari text (`0x0900–0x097F`), no `U+FFFD` replacement characters, no markdown code fences, no scan website watermarks.
- **WebP Safe Margin Auto-Crop & Web Optimization Rule (all future renders & templates):** On `pages/*.webp` (never aggressively crop full-bleed `cover.webp`), trim excess white/empty margins from all 4 sides (left, right, top, bottom) down to actual content using grayscale + light despeckle (e.g., `5×5` median filter) + `gray < 185` ink bounds while ignoring thin outer scan bars/edge shadows. Keep safe padding (`~1.5–2%` / `14–20px`) on every side so zero letters, diacritics (harakaat), page numbers, headers, footnotes, or borders are clipped. Skip blank pages or any crop removing `>68%` of total area. Encode for utmost web/app speed without losing visual quality: `pages/*.webp` max edge `<=1280px` (`quality=70, method=6, smart_subsampling=True, use_sharp_yuv=True`, metadata stripped), `cover.webp` max edge `<=700px` (`quality=78, method=6, smart_subsampling=True, use_sharp_yuv=True`), thumbnails `180px` (`quality=60, method=6`), replacing only when strictly smaller, and recording final `width`, `height`, and `size_bytes` in `pages_meta.json`.
- **40-Minute Progress/ETA & Google Drive Delivery Rule (all prompts & templates):** Every Gemini prompt outputs a short, clear progress + realistic ETA update every **40 minutes** without pausing. When 100% done, it creates a clearly named professional folder on Google Drive, uploads **ALL — each and every single generated file** (every ZIP, every split WebP part, every catalog/TOC JSON, manifest, `cover_thumbs.json`, audit report, and any `partial_recovered/` archive — zero files skipped; splitting oversized files into smaller parts chosen automatically for reliable upload, uploaded one by one if needed, retrying without asking again), verifies the Drive file count matches 100%, shares the Drive folder link, and still displays any smaller files that fit Gemini's chat display limit.
- **Safety Rule:** Never modify or delete `C:\phpserver\www\PeerZulfiqarSB` (especially its `maktaba/downloads/*.zip`, which its live web app serves), `C:\phpserver\www\0Khutbat`, or `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info` (read-only sources).
- **Code Style:** No comments in scripts/code unless explicitly requested.

## 7. Maktaba Jibreel Full-Library Expansion (`maktaba_jibreel_categories/`, Read-Only Source)
- **Full Master Plan & Handover Guide:** `maktaba_jibreel_categories/00_FULL_MASTER_PLAN.md` (read this first before resuming Maktaba Jibreel expansion work).
- **Source project:** `C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info` (5,181 `.mjbz` SQLite books; PDFs are hosted externally on Google Drive direct PDFs folder `https://drive.google.com/drive/folders/1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh`, fallback parent archive `https://drive.google.com/drive/folders/1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR`, and public mirrors; `0` PDFs stored locally inside that folder).
- **Status (2026-12-30):** **Scaffolded & triaged.** All 16 category folders, `00_MASTER_INDEX.json`, `00_MASTER_EXECUTION_SCHEDULE.md`, `00_KHUTBAT_OVERLAP_SKIPPED.json`, `00_PARTIAL_TRIAGE_REPORT.json`, **119** v2.1 Gemini prompt `.txt` files, and **6** shared pipeline scripts in `00_SHARED_SCRIPTS/` are built and `py_compile`-verified. `16_lughat_dictionaries` Track 1 smoke test passed (`5` books, `5,170p`, `12.4M` chars, `21,227` TOC, `0` text/encoding errors).
- **Final Post-Triage Breakdown (4,430 non-Khutbat books / 1,716,065 pages; 751 Khutbat overlaps skipped):**
  - **Track 1 — Local Fast Track (`unicode_local`):** **2,164 books (921,242 pages)** — zero Gemini OCR! Includes `2,126` full Unicode + `23` promoted partials + `7` full 6,348-ayah Unicode Qur'an translations + `9` Shamela Arabic Unicode-only + `1` single-page intro note (`3` low-Urdu non-Unicode Qur'an books demoted to OCR: `1185`, `1242`, `3979`).
  - **Track 3 — Gemini Vision OCR (`ocr`):** **2,266 books (794,823 pages)** across **119** page-budgeted (~7,200p target) v2.1 prompt `.txt` files (with Safe Margin Auto-Crop, Utmost Web-Ready WebP Optimization, Honorific Rules, rolling disk-budget safety rule, and locked canonical schema v2.0).
- **16 Categories (`total: unicode_local / ocr / prompts`):**
  `01_dars_nizami` (`1,075: 156 / 919 / 49p`), `02_quran_tafsir` (`208: 81 / 127 / 9p`), `03_fiqh_usul` (`404: 189 / 215 / 11p`), `04_fatawa` (`409: 283 / 126 / 10p`), `05_seerah` (`231: 129 / 102 / 7p`), `06_periodicals` (`1,234: 758 / 476 / 10p`), `07_hadith` (`96: 28 / 68 / 4p`), `08_adab_language` (`53: 20 / 33 / 4p`), `09_khatm_nubuwwat` (`134: 90 / 44 / 3p`), `10_arabic_books` (`329: 311 / 18 / 2p`), `11_history_travel` (`57: 22 / 35 / 3p`), `12_islahi_remaining` (`127: 50 / 77 / 3p`), `13_duas_wazaif` (`21: 13 / 8 / 1p`), `14_contemporary` (`11: 4 / 7 / 1p`), `15_aqeedah_kalam` (`34: 25 / 9 / 1p`), `16_lughat_dictionaries` (`7: 5 / 2 / 1p`).
- **Disk estimate:** `C:\` has **564.87 GB free**. Web-optimized WebPs (~55–75 KB/page avg) ≈ **~107 GB** total across both tracks.
- **Shared Scripts (`maktaba_jibreel_categories/00_SHARED_SCRIPTS/`):** `triage_partials.py`, `build_category_scaffolds.py`, `extract_local_unicode.py`, `download_and_render_webps.py`, `extract_and_organize_cat.py`, `audit_category.py`.

## 8. GitHub Repository, `.gitignore` & Release Policy
- **Public Repo:** `https://github.com/yasinULLAH/All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin`
- **Branch:** `main` (initialized & pushed on 2026-12-31 at `31e504a9` — **2,439 tracked files**, `1,063.37 MB` raw; largest file `maktaba/toc_index.json` at `27.33 MB`).
- **Tracked in Git:** Code, scripts, prompts, `remaining_5_prompts/`, reports, catalogs, TOC indexes, `maktaba/books/*/book.json`, `full_text.txt`, `pages_meta.json`, `cover.webp` (704 books), and `maktaba_jibreel_categories/` scaffolds/plans/prompts/scripts.
- **Ignored in `.gitignore` (local or GitHub Releases only):** `results/`, `*.zip`, `*.7z`, `*.rar`, `*.tar`, `*.tar.gz`, `*.crdownload`, `*.part`, `*.tmp`, `*.pdf`, `*.mjbz`, `*.sqlite*`, `*.db*` (`db/maktaba.sqlite` = `1.77 GB`), `**/pages/*.webp`, `**/pages/*.jpg`, `**/pages/*.jpeg`, `**/pages/*.png` (`144,197` page WebPs = `19.18 GB`), `__pycache__/`, `*.pyc`, `*.pyo`, `.DS_Store`, `Thumbs.db`.
- **Small-Batch Push Lesson (HTTP 408 avoidance):** Large single pushes (`>70 MB` packed) can hit HTTP 408 timeouts on this connection (especially when setting a huge `http.postBuffer`). Commit & push large updates in smaller batches (`~18 MB` raw images or `~65 MB` raw text ≈ `15–20 MB` packed) using:
  ```powershell
  git -c http.version=HTTP/1.1 -c http.postBuffer=1048576 push origin main
  ```
- **GitHub Releases (`>150 MB` assets) & Progress Tracker:**
  - Every uploaded WebP release asset is tracked in **`reports/github_releases_progress.json`** (tag, batch_id, books, WebP count, exact bytes, SHA-256, `uploaded_at`, `download_url`, `held_batches`, and `status`).
  - Use `scripts/upload_webp_releases.py` to pack `ZIP_STORED` WebP archives (`<=1.95 GiB`/asset, path template `books/<slug>/pages/page-XXXX.webp`), upload assets `>150 MB` with `curl.exe` + `gh auth token` + `-o NUL`, verify HTTP 201 + exact remote size, delete temp zips immediately, attach `<tag>_manifest.json` + `<tag>_sha256sums.txt`, and update `reports/github_releases_progress.json`. Run `python -u scripts\upload_webp_releases.py --sync` anytime to reconcile local JSON with GitHub Releases.
  - **Tag scheme:** `maktaba-webps-peerzulfiqar`, `maktaba-webps-remain-acc5c`, `maktaba-webps-wave01`..`wave04` (and future `mj-<cat>-webps`).
  - **Deferred until complete:** `db/maktaba.sqlite` (currently `2,052.39 MiB`, slightly over GitHub's 2 GiB single-asset limit — compress when library stabilizes), the **4 held main batches** (`wave01_account_2`, `wave01_account_4`, `wave03_account_3`, `wave03_account_4` awaiting re-download of corrupt ZIPs), and `02_quran_tafsir` (awaiting Batches 06–09 + Batch 05's 2 corrupt chunks).
- **GitHub Actions:** Keep any future sync/release workflows `workflow_dispatch:` (manual approval only); never auto-run on `push`.

## 9. Quick Resume Prompt for Future AI Sessions
> Read `GEMINI.md` and `maktaba_jibreel_categories/00_FULL_MASTER_PLAN.md` first. Keep `PeerZulfiqarSB`, `0Khutbat`, and `Maktaba Jibreel Andriod Version With Books and info` strictly read-only. Check `results/` (including any active `*.crdownload`) and `maktaba_jibreel_categories/*/results/` plus `git status -sb`, and tell me the next pending extraction/audit/commit step.
