import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

MJ_ROOT = Path(r"C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info")
BASE_OUT = Path(__file__).resolve().parent.parent
AUDIT_PATH = Path(r"C:\Users\Yasin\.gemini\antigravity-cli\brain\cfd17cf6-88b7-4c4f-a89b-c56b0a7a6a7c\scratch\mj_audit.json")
TRIAGE_PATH = BASE_OUT / "00_PARTIAL_TRIAGE_REPORT.json"

CATEGORY_META = {
    "درس نظامی": ("01_dars_nizami", "DARS_NIZAMI", "P3", "Dars-e-Nizami Curriculum (Texts & Commentaries)"),
    "قرآن کریم": ("02_quran_tafsir", "QURAN_TAFSIR", "P1", "Quran, Translations & Tafsir"),
    "فقہ اور اصول فقہ": ("03_fiqh_usul", "FIQH_USUL", "P1", "Fiqh & Usul-ul-Fiqh"),
    "فتاوی": ("04_fatawa", "FATAWA", "P1", "Fatawa Collections"),
    "سیرت": ("05_seerah", "SEERAH", "P1", "Seerah, Sahaba & Biographies"),
    "رسائل جرائد مجلات اخبارات": ("06_periodicals", "PERIODICALS", "P3", "Periodicals, Journals & Magazines"),
    "حدیث شریف": ("07_hadith", "HADITH", "P1", "Hadith Texts, Translations & Commentaries"),
    "زبان و ادب": ("08_adab_language", "ADAB_LANGUAGE", "P2", "Language, Literature & Letters"),
    "ختم نبوت": ("09_khatm_nubuwwat", "KHATM_NUBUWWAT", "P2", "Khatm-e-Nubuwwat Literature"),
    "الكتب العربية": ("10_arabic_books", "ARABIC_BOOKS", "P2", "Classical Arabic Corpus"),
    "تاریخ جغرافیہ و ممالک": ("11_history_travel", "HISTORY_TRAVEL", "P2", "History, Geography & Travelogues"),
    "اصلاحی کتب": ("12_islahi_remaining", "ISLAHI_REMAINING", "P2", "Remaining Islahi Literature (Non-Khutbat)"),
    "دعائیں وظائف و عملیات": ("13_duas_wazaif", "DUAS_WAZAIF", "P2", "Duas, Adhkar & Wazaif"),
    "فنون عصریہ": ("14_contemporary", "CONTEMPORARY", "P2", "Contemporary Sciences"),
    "عقائد و علم الکلام": ("15_aqeedah_kalam", "AQEEDAH_KALAM", "P2", "Aqeedah & Ilm-ul-Kalam"),
    "لغات": ("16_lughat_dictionaries", "LUGHAT_DICT", "P2", "Dictionaries & Lexicons"),
}

TARGET_PAGES_PER_PROMPT = 7200
MAX_PAGES_PER_PROMPT = 8800
MAX_BOOKS_PER_PROMPT = 50

URDU_SPECIFIC_RE = re.compile(r"[ٹڈڑںےہپچژگک]")
TAG_RE = re.compile(r"<[^>]+>")

def make_slug(book):
    pdf = (book.get("pdf_filename") or "").strip()
    if pdf:
        stem = Path(pdf).stem.lower()
        stem = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")
        if stem and len(stem) >= 3:
            return f"mj-{book['id']}-{stem[:64].strip('-')}"
    return f"mj-{book['id']}"

def check_low_avg_quran(book):
    if book["top_category"] != "قرآن کریم" or book["avg_chars_nonempty"] >= 500:
        return False
    if "یونیکوڈ" in book["title"]:
        return False
    mp = MJ_ROOT / "books" / f"{book['id']}.mjbz"
    con = sqlite3.connect(f"file:{mp}?mode=ro", uri=True)
    rows = con.execute("SELECT coalesce(ContentP, ContentF, '') FROM Content WHERE length(trim(coalesce(ContentP, ContentF, ''))) > 50 LIMIT 40").fetchall()
    con.close()
    if not rows:
        return True
    urdu_hits = sum(1 for (t,) in rows if len(URDU_SPECIFIC_RE.findall(TAG_RE.sub(" ", t))) >= 4)
    return (urdu_hits / len(rows)) < 0.2

def subcat_sort_key(book):
    parts = [p.strip() for p in (book.get("category") or "").split("/") if p.strip()]
    sub = "/".join(parts[1:]) if len(parts) > 1 else ""
    return (sub, book.get("title") or "", int(book["id"]) if str(book["id"]).isdigit() else 0)

def chunk_books(books):
    ordered = sorted(books, key=subcat_sort_key)
    batches = []
    cur = []
    cur_pages = 0
    for b in ordered:
        pc = max(int(b.get("page_count") or 0), int(b.get("content_rows") or 0), 1)
        would_exceed_pages = cur and (cur_pages + pc > MAX_PAGES_PER_PROMPT) and cur_pages >= int(TARGET_PAGES_PER_PROMPT * 0.45)
        would_exceed_target = cur and (cur_pages >= TARGET_PAGES_PER_PROMPT)
        would_exceed_books = cur and (len(cur) >= MAX_BOOKS_PER_PROMPT)
        if would_exceed_pages or would_exceed_target or would_exceed_books:
            batches.append((cur, cur_pages))
            cur = []
            cur_pages = 0
        cur.append(b)
        cur_pages += pc
    if cur:
        batches.append((cur, cur_pages))
    return batches

def render_prompt(cat_slug, cat_prefix, priority, eng_label, ur_cat, batch_idx, total_batches, batch_books, batch_pages):
    batch_id = f"{cat_prefix}_BATCH_{batch_idx:02d}_OF_{total_batches:02d}"
    batch_low = batch_id.lower()
    langs = Counter(b.get("language") or "ur" for b in batch_books)
    primary_lang = langs.most_common(1)[0][0]
    subcats = Counter()
    for b in batch_books:
        parts = [p.strip() for p in (b.get("category") or "").split("/") if p.strip()]
        subcats[parts[1] if len(parts) > 1 else "(root)"] += 1
    scope_lines = ", ".join(f"{k} ({v})" for k, v in subcats.most_common(6))
    with_pdf = sum(1 for b in batch_books if (b.get("pdf_filename") or "").strip())

    book_lines = []
    for i, b in enumerate(batch_books, 1):
        pc = max(int(b.get("page_count") or 0), int(b.get("content_rows") or 0), 0)
        pdf = (b.get("pdf_filename") or "").strip() or "(search by title/author)"
        author = (b.get("author") or "").strip() or "(verify on cover)"
        title = (b.get("title") or "").replace("|", "/").strip()
        lang = (b.get("language") or "ur").strip()
        parts = [p.strip() for p in (b.get("category") or "").split("/") if p.strip()]
        sub = "/".join(parts[1:3]) if len(parts) > 1 else "(root)"
        book_lines.append(
            f"  {i}. `{b['slug']}` | MJBZ ID: `{b['id']}` | Title: {title} | Author: {author} | Lang: {lang} | Est. Pages: {pc} | Subcat: {sub} | PDF Hint: `{pdf}`"
        )

    arabic_note = ""
    if primary_lang == "ar" or cat_slug == "10_arabic_books":
        arabic_note = "\n  - Classical Arabic portals (check for clean scans): https://archive.org/ | https://waqfeya.net/ | https://shamela.ws/ (verify printed PDF match)"

    return f"""================================================================================
MAKTABA v2.1 — AUTONOMOUS MULTIMODAL PDF DIGITIZATION MEGA-TASK
Category: {cat_slug} ({ur_cat} — {eng_label})
Batch ID: {batch_id} | Priority: {priority}
Scope: {len(batch_books)} volumes (~{batch_pages:,} pages) | PDF Hints Present: {with_pdf}/{len(batch_books)}
Subcategories: {scope_lines}
Primary Language: {primary_lang} | Direction: rtl (verify English titles individually)
================================================================================

### SECTION 1 — MANDATORY AUTONOMOUS EXECUTION DIRECTIVE
1. START IMMEDIATELY IN TURN 1 AND RUN AUTONOMOUSLY UNTIL 100% COMPLETE.
   Do NOT ask clarifying questions, do NOT stop after downloading or rendering, and do NOT stop early with partial summaries.
2. USE ALL 10 PARALLEL MULTIMODAL VISION SUBAGENTS AT FULL CAPACITY:
   Launch 10 workers via `invoke_subagent`, then continuously reuse completed workers via `send_message` across small rolling sub-waves (2–5 books at a time) until EVERY assigned volume is done.
3. CHECKPOINT EVERY COMPLETED BOOK TO DISK immediately after each sub-wave:
   `work_{batch_low}/pdfs/`, `work_{batch_low}/tocs/`, `clean_ocr_{batch_low}/`, `maktaba_{batch_low}/books/<slug>/book.json`.
4. STRICT HONESTY & ZERO SHORTCUTS:
   - NEVER use Tesseract or PDF text extraction (`pypdf`, `pdftotext`, `pdfminer`, `PyMuPDF` text layer).
   - Transcribe strictly from rendered page images using multimodal vision.
   - NEVER fabricate, paraphrase, summarize, or silently skip any page.
   - If a book genuinely has no downloadable PDF, returns persistent server errors, is Hindi/Devanagari script, or encounters an automated copyright/content filter on a page/range: log it honestly under `excluded` (with `reason_code`, URL tried, `pages_rendered`, `pages_transcribed`, `missing_range`), emit `"status": "blocked_copyright_filter"` for blocked pages, preserve valid partial pages under `partial_recovered/`, and KEEP GOING.
5. DISK-BUDGET SAFETY RULE (CRITICAL — SANDBOX ~19 GB LIMIT):
   - NEVER accumulate all raw PDFs and all rendered WebPs on disk at once.
   - Work in rolling sub-waves (2–4 books at a time): download -> verify -> render + auto-crop + optimize WebPs -> cover triage -> OCR -> audit -> pack WebPs into <=400 MB `ZIP_STORED` archive part -> verify `testzip() is None` -> DELETE raw PDFs (and packed WebP folders if free disk drops below 4 GB) before starting the next sub-wave!
6. DELIVER COMPLETE, VERIFIED ARCHIVES:
   Display ALL generated ZIPs and manifests via `google:show_file`.

### SECTION 2 — VERIFIED SOURCES & HONORIFIC RULES
Primary Source Repositories (check in order):
  1. Maktaba Jibreel Direct PDFs Folder (match exact `PDF Hint` filenames):
     https://drive.google.com/drive/folders/1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh
     (Fallback parent archive with subfolders/apps: https://drive.google.com/drive/folders/1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR)
  2. Deobandi Books Mirror: https://deobandi-books.aislam.org/
  3. Archive.org (polite throttling, max 2 concurrent requests): https://archive.org/
  4. BestUrduBooks / Marfat / Khanqah / Kitabosunnat:
     https://besturdubooks.net/ | http://marfat.com/ | https://khanqah.org/ | https://kitabosunnat.com/{arabic_note}

Honorific Rule (strict — verify each scholar's living/deceased status on cover/preface):
  - Deceased scholars: `رحمۃ اللہ علیہ` / `Rahmatullahi Alayh` (replace any `دامت برکاتہم` / `مدظلہ` / `(db)`).
  - Living scholars (e.g., Mufti Taqi Usmani, Mufti Shuaibullah Khan Miftahi, Maulana Khalid Saifullah Rahmani, etc.): `حفظہ اللہ` / `Hafizahullah` (NEVER `رحمۃ اللہ علیہ`).

Watermarks / Footers to Strip:
  `besturdubooks.wordpress.com`, `islamicbookshub.wordpress.com`, `kitabosunnat.com`,
  `www.kitabosunnat.com`, `elmedeen.com`, `deobandi-books.aislam.org`, `urdupdfbooks.com`

### SECTION 3 — ASSIGNED VOLUMES ({len(batch_books)} BOOKS | ~{batch_pages:,} PAGES)
{chr(10).join(book_lines)}

### SECTION 4 — COMPLETE 7-PHASE PIPELINE (FOLLOW EXACTLY)

#### Phase 1 — Throttled, Reliable PDF Acquisition
- Create isolated directories: `work_{batch_low}/pdfs`, `work_{batch_low}/tocs`, `clean_ocr_{batch_low}`, `maktaba_{batch_low}/books`.
- Download using `curl -fsSL --retry 5 --retry-delay 2 -A 'Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)'`.
- NEVER use Python `urllib` for large PDFs. NEVER burst Archive.org with >2 concurrent requests (space 0.5–1s).
- Match exact title + author + volume + edition + expected page count. Verify every PDF opens via `pypdfium2.PdfDocument(path)` and log in `work_{batch_low}/account_manifest.json`.
- If a PDF's page count differs significantly from `Est. Pages`, look for the matching edition; otherwise set `edition_mismatch: true` explicitly.

#### Phase 2 — Deterministic WebP Rendering, Safe Margin Auto-Crop & Utmost Web Optimization
- Render every page via `pypdfium2` + Pillow (`scale = max(1.0, min(1200.0 / max(w_pt, 1.0), 3.0))`; resize with `Image.LANCZOS` if width `< 1150` or `> 1250`).
- **Safe Margin Auto-Crop (`pages/*.webp` ONLY — never aggressively crop full-bleed `cover.webp`):**
  Convert to grayscale, lightly despeckle (e.g., 5×5 median filter so scanner dust never blocks cropping), detect content bounds (`gray < 185`, ignoring thin outer scan bars/edge shadows), and trim ONLY excess white/empty margins on all 4 sides (left, right, top, bottom) while keeping safe padding (~1.5–2% / 14–20px) on every side so zero letters, harakaat, page numbers, headers, footnotes, or borders are clipped. Skip blank pages or any crop removing >68% of total area.
- **Utmost Web-Ready WebP Optimization (visually lossless for web apps & websites):**
  - `maktaba_{batch_low}/books/<slug>/pages/page-XXXX.webp`: max edge `<=1280px`, `quality=70, method=6, smart_subsampling=True, use_sharp_yuv=True`, strip EXIF/ICC/XMP metadata.
  - `maktaba_{batch_low}/books/<slug>/cover.webp` (from page 1): max edge `<=700px`, `quality=78, method=6, smart_subsampling=True, use_sharp_yuv=True`.
  - 180px base64 thumbnail in `cover_thumbs.json`: `quality=60, method=6`, prefixed `data:image/webp;base64,`.
  - Keep grayscale scans clean without chroma bloat; preserve crisp diacritics and fine edges; replace existing files only when strictly smaller; record final `width`, `height`, and `size_bytes` in `pages_meta.json`.

#### Phase 3 — Pre-Flight Cover, Language, Authorship & Edition Triage
- Visually inspect pages 1–5 (and last 2 pages if TOC is at the back) via `view_file` before OCR:
  - Exclude any unwanted-script PDF (e.g., Hindi/Devanagari `U+0900–U+097F`).
  - Confirm exact title, author, compiler/translator, publisher, living/deceased honorific, and `page_offset = pdf_page - printed_page`.

#### Phase 4 — 10-Worker Parallel Multimodal Vision Pool (Sub-Wave Loop)
- Launch 10 workers once and reuse via `send_message`.
- **TOC Extraction (Worker 01):** Write `work_{batch_low}/tocs/<slug>_toc.json` with 4-language entries (`title_urdu`, `title_english`, `title_arabic`, `title_roman_urdu`, `level`, `type`, `printed_page`, `pdf_page`, `image` prefixed `"pages/page-XXXX.webp"`), plus verified `page_offset`.
- **100% Verbatim Vision OCR (All 10 Workers):** 60–120 page chunks per worker, inspect 6–10 WebPs per turn via `view_file`, write to unique UTF-8 JSONL (`clean_ocr_{batch_low}/wNN_<slug>_<start>_<end>.jsonl`, 1 object/line: `{{"slug": "...", "page": <int>, "text": "..."}}`).
- Preserve exact Unicode script, Arabic harakaat/tashkeel, punctuation, poetry line breaks, tables, and footnotes. Strip scan watermarks. Zero Devanagari substitutions.
- For blank pages emit `{{"slug": "...", "page": <int>, "text": ""}}`. For filter-blocked pages emit `{{"slug": "...", "page": <int>, "text": "", "status": "blocked_copyright_filter"}}`.

#### Phase 5 — Automated Audit, Blank-Page Pixel Verification & Locked Schema v2.0 Build
- Deduplicate JSONL by `(slug, page)` keeping longest clean text; normalize honorifics; strip residual watermarks via regex.
- **LOCKED CANONICAL SCHEMA v2.0 (DO NOT DRIFT):**
  - `books/<slug>/book.json`: `schema_version: "2.0"`, `slug`, `mjbz_id`, `series`, `vol_num`, `title_urdu`, `title_english`, `title_arabic`, `title_roman_urdu`, `author_urdu` (flat string), `author_english` (flat string), `honorific_status` (`living`|`deceased`|`unknown`), `publisher` (string), `category` (string), `language`, `direction`, `page_count` (int), `text_pages_count`, `blank_pages_count`, `blank_pages`, `text_char_count`, `toc_count`, `page_offset`, `source_url`, `cover_image: "cover.webp"`, `full_text_file: "full_text.txt"`, `total_webp_bytes`, `generated_at`, `toc: []`, `pages: []`.
  - Each `pages[]` item: `page_number` (int 1..N), `printed_page`, `image` (`"pages/page-0001.webp"`), `width`, `height`, `size_bytes`, `text_source: "vision_unicode"`, `is_blank` (bool), `blank_reason`, `status` (`"ok"`|`"blank"`|`"blocked_copyright_filter"`), `text`.
- **Blank-page pixel check (Pillow/NumPy, top 94% of image):** `non_white_pixels == 0` -> `is_blank: true, status: "blank"`; `non_white_pixels > 0` -> inspect and re-transcribe.
- Build `full_text.txt`, `{batch_low}_catalog.json` (incl. `excluded`, `deferred_disk_limit`, `partial_recovered`, 5 `samples`/book), and `{batch_low}_toc.json`.
- Assert hard metrics equal `0`: `missing_pages == 0`, `invalid_json_lines == 0`, `ufffd == 0`, `devanagari == 0`, `markdown_code_fences == 0`, `watermarks_remaining == 0`, `duplicate_slugs == 0`.

#### Phase 6 — Dual-ZIP Packaging (Auto-Split WebPs <=400 MB Each)
- Output to `/working_dir/<conversation_id>/artifacts/file_generation/ttl=63d/output/`:
  1. `books_{batch_low}_text_and_json.zip` (`ZIP_DEFLATED`): catalog JSON, TOC JSON, manifest, and per-book `book.json`, `full_text.txt`, `cover.webp`.
  2. `books_{batch_low}_webps_part1.zip`, `part2.zip`, ... (`ZIP_STORED` for WebPs, <=400 MB each, split cleanly by complete books).
  3. Put any incomplete filter-blocked books under `partial_recovered/<slug>/` inside the text ZIP — never mix them silently into `books/`.
  4. Verify every ZIP with `zipfile.ZipFile.testzip() is None`.

#### Phase 7 — Final Delivery Report
- Call `google:show_file` on EVERY generated ZIP archive.
- Print verification table (`Slug | MJBZ ID | Lang | Pages | Text | Blank | Blocked | Chars | TOC | Offset | WebP Part`), audit metrics, and clear list of any `excluded`, `edition_mismatch`, `deferred_disk_limit`, or `partial_recovered` entries.

================================================================================
### MANDATORY 40-MINUTE PROGRESS & ETA + GOOGLE DRIVE DELIVERY RULE
================================================================================
1. **40-MINUTE PROGRESS & ETA UPDATES (DO NOT STOP WORK):**
   - Every **40 minutes** while running, post a **short, clear, easy-to-understand** progress update covering:
     * Books & pages completed / total (`%`), current phase/sub-wave, and any blocked/excluded items so far.
     * Elapsed time, current pace (pages/min or books/hr), and realistic **ETA** to completion.
   - Immediately continue working after posting the update — **never pause or ask permission**.
2. **UNSTOPPABLE FINAL COMPLETION & GOOGLE DRIVE UPLOAD (CHAT FILE-SIZE LIMIT WORKAROUND):**
   - Keep running autonomously until **100%** of assigned volumes are finished, audited, and packaged — **do not ask me again**.
   - When all done, create a **properly named, detailed, professional folder** on **Google Drive** (format: `Maktaba v2.0 - <BATCH_ID> (<N> Books, <P> Pages) - <Scope>`).
   - Push **ALL — each and every single generated file** (ZERO files skipped or left behind!) to that Google Drive folder:
     every `*_text_and_json.zip`, every `*_webps_partN.zip`, every catalog/TOC JSON, `account_manifest.json`,
     `cover_thumbs.json`, audit reports, and any `partial_recovered/` archive/files.
   - Verify that the uploaded file count and filenames on Google Drive match the local output directory **100%**.
   - If pushing any large file fails due to size or timeout limits, **split it into smaller parts (choose a reliable part size that uploads cleanly without timing out, split by complete books/files)** and upload **each and every part one by one** until **100%** of all files are safely uploaded and verified on Google Drive — **keep working without asking again** until every single file is done.
   - Share the Google Drive folder link in the final message AND still call `google:show_file` on every smaller ZIP/manifest that fits inside Gemini's chat display limit.
"""

def main():
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    triage = json.loads(TRIAGE_PATH.read_text(encoding="utf-8"))
    triage_map = {str(item["id"]): item for item in triage["items"]}

    khutbat_skipped = []
    by_cat = defaultdict(lambda: {"unicode_local": [], "ocr": [], "triage": []})
    total_unicode = 0
    total_ocr = 0
    total_unicode_pages = 0
    total_ocr_pages = 0
    total_prompts = 0
    quran_demoted = []

    for b in audit["books"]:
        if b["khutbat_overlap"]:
            khutbat_skipped.append({
                "id": b["id"],
                "title": b["title"],
                "top_category": b["top_category"],
                "pdf_filename": b["pdf_filename"],
                "status": b["status"],
            })
            continue

        b_copy = dict(b)
        b_copy["slug"] = make_slug(b_copy)
        tc = b_copy["top_category"]
        pc = max(int(b_copy.get("page_count") or 0), int(b_copy.get("content_rows") or 0), 0)

        if b_copy["top_category"] == "قرآن کریم" and "یونیکوڈ" in b_copy["title"] and b_copy.get("non_empty_pages", 0) >= 6000 and b_copy.get("sum_chars", 0) >= 500000:
            b_copy["track"] = "unicode_local"
            b_copy["track_reason"] = "quran_unicode_ayah_edition"
        elif b_copy["top_category"] == "الكتب العربية" and not (b_copy.get("pdf_filename") or "").strip() and b_copy.get("sum_chars", 0) >= 50000 and b_copy.get("avg_chars_nonempty", 0) >= 150:
            b_copy["track"] = "unicode_local"
            b_copy["track_reason"] = "arabic_shamela_unicode_only"
        elif not (b_copy.get("pdf_filename") or "").strip() and b_copy.get("page_count", 0) == 1 and b_copy.get("sum_chars", 0) >= 1000:
            b_copy["track"] = "unicode_local"
            b_copy["track_reason"] = "single_page_unicode_note"
        elif b_copy["status"] == "partial_unicode":
            tinfo = triage_map.get(str(b_copy["id"]))
            by_cat[tc]["triage"].append(tinfo or {"id": b_copy["id"], "route": "ocr", "reason": "missing_triage"})
            route = tinfo["route"] if tinfo else "ocr"
            b_copy["track"] = route
            b_copy["track_reason"] = tinfo["reason"] if tinfo else "missing_triage"
        elif b_copy["status"] == "full_unicode":
            if check_low_avg_quran(b_copy):
                b_copy["track"] = "ocr"
                b_copy["track_reason"] = "quran_ayah_only_low_urdu"
                quran_demoted.append(b_copy["id"])
            else:
                b_copy["track"] = "unicode_local"
                b_copy["track_reason"] = "full_unicode_verified"
        else:
            b_copy["track"] = "ocr"
            b_copy["track_reason"] = "no_unicode_or_header_only"

        if b_copy["track"] == "unicode_local":
            by_cat[tc]["unicode_local"].append(b_copy)
            total_unicode += 1
            total_unicode_pages += pc
        else:
            by_cat[tc]["ocr"].append(b_copy)
            total_ocr += 1
            total_ocr_pages += pc

    BASE_OUT.mkdir(parents=True, exist_ok=True)
    (BASE_OUT / "00_KHUTBAT_OVERLAP_SKIPPED.json").write_text(
        json.dumps({"count": len(khutbat_skipped), "items": khutbat_skipped}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    master_categories = []
    schedule_rows = []
    for ur_cat, (cat_slug, cat_prefix, priority, eng_label) in sorted(CATEGORY_META.items(), key=lambda kv: kv[1][0]):
        cat_dir = BASE_OUT / cat_slug
        for sub in ("prompts", "results", "maktaba", "db", "reports"):
            (cat_dir / sub).mkdir(parents=True, exist_ok=True)

        u_books = sorted(by_cat[ur_cat]["unicode_local"], key=subcat_sort_key)
        o_books = sorted(by_cat[ur_cat]["ocr"], key=subcat_sort_key)
        t_items = by_cat[ur_cat]["triage"]

        u_pages = sum(max(int(x.get("page_count") or 0), int(x.get("content_rows") or 0), 0) for x in u_books)
        o_pages = sum(max(int(x.get("page_count") or 0), int(x.get("content_rows") or 0), 0) for x in o_books)
        u_with_pdf = sum(1 for x in u_books if (x.get("pdf_filename") or "").strip())
        o_with_pdf = sum(1 for x in o_books if (x.get("pdf_filename") or "").strip())

        for pf in (cat_dir / "prompts").glob("*.txt"):
            pf.unlink()

        batches = chunk_books(o_books) if o_books else []
        prompt_files = []
        for idx, (b_chunk, b_pages) in enumerate(batches, 1):
            fname = f"{cat_prefix}_BATCH_{idx:02d}_OF_{len(batches):02d}.txt"
            ptext = render_prompt(cat_slug, cat_prefix, priority, eng_label, ur_cat, idx, len(batches), b_chunk, b_pages)
            (cat_dir / "prompts" / fname).write_text(ptext, encoding="utf-8")
            prompt_files.append({"file": fname, "books": len(b_chunk), "est_pages": b_pages})
        total_prompts += len(prompt_files)

        cat_info = {
            "category_slug": cat_slug,
            "category_prefix": cat_prefix,
            "priority": priority,
            "title_english": eng_label,
            "title_urdu": ur_cat,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "totals": {
                "total_books": len(u_books) + len(o_books),
                "unicode_local_books": len(u_books),
                "unicode_local_pages": u_pages,
                "unicode_local_with_pdf": u_with_pdf,
                "unicode_local_no_pdf": len(u_books) - u_with_pdf,
                "ocr_needed_books": len(o_books),
                "ocr_needed_pages": o_pages,
                "ocr_needed_with_pdf": o_with_pdf,
                "ocr_needed_no_pdf": len(o_books) - o_with_pdf,
                "partial_triaged": len(t_items),
                "prompt_files_count": len(prompt_files),
            },
            "prompts": prompt_files,
        }
        (cat_dir / "category_info.json").write_text(json.dumps(cat_info, ensure_ascii=False, indent=2), encoding="utf-8")
        (cat_dir / "unicode_local_list.json").write_text(json.dumps(u_books, ensure_ascii=False, indent=2), encoding="utf-8")
        (cat_dir / "partial_triage_list.json").write_text(json.dumps(t_items, ensure_ascii=False, indent=2), encoding="utf-8")
        (cat_dir / "ocr_needed_list.json").write_text(json.dumps(o_books, ensure_ascii=False, indent=2), encoding="utf-8")

        tsv_lines = ["track\tmjbz_id\tslug\tlanguage\tpage_count\tpdf_filename\tsubcategory\tauthor\ttitle\ttrack_reason"]
        for x in u_books + o_books:
            parts = [p.strip() for p in (x.get("category") or "").split("/") if p.strip()]
            sub = "/".join(parts[1:]) if len(parts) > 1 else ""
            row = [
                x["track"],
                str(x["id"]),
                x["slug"],
                x.get("language") or "ur",
                str(max(int(x.get("page_count") or 0), int(x.get("content_rows") or 0), 0)),
                (x.get("pdf_filename") or "").replace("\t", " ").strip(),
                sub.replace("\t", " "),
                (x.get("author") or "").replace("\t", " ").replace("\n", " ").strip(),
                (x.get("title") or "").replace("\t", " ").replace("\n", " ").strip(),
                x.get("track_reason") or "",
            ]
            tsv_lines.append("\t".join(row))
        (cat_dir / "pdf_manifest.tsv").write_text("\n".join(tsv_lines) + "\n", encoding="utf-8")

        master_categories.append(cat_info)
        schedule_rows.append(
            f"| {priority} | `{cat_slug}` | {ur_cat} | {len(u_books)+len(o_books):,} | {len(u_books):,} ({u_with_pdf:,} PDF) | {len(o_books):,} ({o_with_pdf:,} PDF) | {o_pages:,} | {len(prompt_files)} |"
        )

    master_index = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_project": str(MJ_ROOT),
        "google_drive_pdf_archive": "https://drive.google.com/drive/folders/1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh",
        "google_drive_parent_archive_fallback": "https://drive.google.com/drive/folders/1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR",
        "totals": {
            "source_total_mjbz": len(audit["books"]),
            "khutbat_overlap_skipped": len(khutbat_skipped),
            "non_khutbat_books": total_unicode + total_ocr,
            "unicode_local_books": total_unicode,
            "unicode_local_pages": total_unicode_pages,
            "ocr_needed_books": total_ocr,
            "ocr_needed_pages": total_ocr_pages,
            "total_prompt_files": total_prompts,
            "quran_low_urdu_demoted_to_ocr": quran_demoted,
        },
        "categories": master_categories,
    }
    (BASE_OUT / "00_MASTER_INDEX.json").write_text(json.dumps(master_index, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        "# Maktaba Jibreel Full-Library Expansion — Master Execution Schedule",
        "",
        f"- **Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"- **Source (read-only):** `{MJ_ROOT}`",
        "- **External PDF Archive (Primary Direct PDFs):** https://drive.google.com/drive/folders/1flcauAMdiN9yY2YxU6BcgAA9fqT86zgh (fallback parent archive: https://drive.google.com/drive/folders/1Z6U-jcVx7-t2SLZ9wlXil9_UozFW2oTR)",
        f"- **Skipped (`0Khutbat` overlap):** **{len(khutbat_skipped):,}** books",
        f"- **Track 1 — Local Full Unicode:** **{total_unicode:,}** books (**{total_unicode_pages:,}** pages, zero Gemini OCR)",
        f"- **Track 3 — Gemini Vision OCR:** **{total_ocr:,}** books (**{total_ocr_pages:,}** pages, **{total_prompts}** ready-to-paste v2.1 prompt `.txt` files)",
        "",
        "| Priority | Category Folder | Urdu/Arabic Title | Total | Track 1 Local Unicode | Track 3 Gemini OCR | OCR Pages | Prompt Files |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
        *schedule_rows,
        f"| **ALL** | **16 categories** | **Total Non-Khutbat** | **{total_unicode+total_ocr:,}** | **{total_unicode:,}** | **{total_ocr:,}** | **{total_ocr_pages:,}** | **{total_prompts}** |",
        "",
        "## Quick Commands",
        "```powershell",
        "python -u maktaba_jibreel_categories\\00_SHARED_SCRIPTS\\extract_local_unicode.py --category 15_aqeedah_kalam",
        "python -u maktaba_jibreel_categories\\00_SHARED_SCRIPTS\\extract_local_unicode.py --all",
        "python -u maktaba_jibreel_categories\\00_SHARED_SCRIPTS\\download_and_render_webps.py --category 15_aqeedah_kalam --pdf-dir D:\\path\\to\\gdrive_pdfs",
        "python -u maktaba_jibreel_categories\\00_SHARED_SCRIPTS\\extract_and_organize_cat.py --category 02_quran_tafsir",
        "python -u maktaba_jibreel_categories\\00_SHARED_SCRIPTS\\audit_category.py --category 02_quran_tafsir",
        "```",
        "",
    ]
    (BASE_OUT / "00_MASTER_EXECUTION_SCHEDULE.md").write_text("\n".join(md), encoding="utf-8")

    print(f"Scaffold build complete!")
    print(f"  Khutbat skipped: {len(khutbat_skipped)}")
    print(f"  Quran low-urdu demoted to OCR: {quran_demoted}")
    print(f"  Track 1 (unicode_local): {total_unicode} books ({total_unicode_pages:,} pages)")
    print(f"  Track 3 (ocr): {total_ocr} books ({total_ocr_pages:,} pages)")
    print(f"  Total v2.1 prompt files generated: {total_prompts}")

if __name__ == "__main__":
    main()
