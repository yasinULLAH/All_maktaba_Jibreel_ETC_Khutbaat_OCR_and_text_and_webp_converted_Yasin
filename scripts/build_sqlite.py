import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MAKTABA = BASE / "maktaba"
BOOKS_DIR = MAKTABA / "books"
EXTRA_DIR = MAKTABA / "extra_sources"
REPORTS = BASE / "reports"
DB_DIR = BASE / "db"
DB_PATH = DB_DIR / "maktaba.sqlite"

RE_HARAKAT = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
RE_WS = re.compile(r"\s+")

LIVING_MARKERS = (
    "taqi usmani", "تقی عثمانی", "shuaibullah", "شعیب اللہ",
    "khalid saifullah", "خالد سیف اللہ", "حفظہ اللہ", "hafizahullah",
)
DECEASED_MARKERS = (
    "thanvi", "تھانوی", "akhtar", "اختر", "zakariyya", "زکریا",
    "zulfiqar", "ذوالفقار", "abrar", "ابرار", "nadwi", "ندوی",
    "ludhianvi", "لدھیانوی", "shafi", "شفیع", "rafi usmani", "رفیع عثمانی",
    "palanpuri", "پالن پوری", "qasmi", "قاسمی", "tayyib", "طیب",
    "rahmatullah", "رحمۃ اللہ", "رحمه الله", "رحمہ اللہ", "شہید", "shaheed",
    "gangohi", "گنگوہی", "nanotvi", "نانوتوی", "mahmood", "محمود",
    "farooqi", "فاروقی", "sheikhupuri", "شیخوپوری", "ali miyan", "علی میاں",
    "ehtisham", "احتشام", "safdar", "صفدر", "habban", "حبان",
    "rahimi", "رحیمی", "sirhindi", "سرہندی", "arifi", "عارفی",
    "bulandshahri", "بلندشہری", "ilyas", "الیاس", "nomani", "نعمانی",
)

def normalize_search_text(text):
    if not text:
        return ""
    s = RE_HARAKAT.sub("", text)
    s = (
        s.replace("\u0622", "\u0627")
        .replace("\u0623", "\u0627")
        .replace("\u0625", "\u0627")
        .replace("\u0671", "\u0627")
        .replace("\u0649", "\u06cc")
        .replace("\u064a", "\u06cc")
        .replace("\u0626", "\u06cc")
        .replace("\u0643", "\u06a9")
        .replace("\u0629", "\u06c1")
        .replace("\u06be", "\u06c1")
    )
    return RE_WS.sub(" ", s).strip().lower()

KNOWN_DECEASED = (
    "thanvi", "تھانوی", "akhtar", "اختر", "zakariyya", "زکریا",
    "zulfiqar", "ذوالفقار", "abrar", "ابرار", "nadwi", "ندوی",
    "ludhianvi", "لدھیانوی", "shafi", "شفیع", "rafi usmani", "رفیع عثمانی",
    "palanpuri", "پالن پوری", "qasmi", "قاسمی", "tayyib", "طیب",
    "gangohi", "گنگوہی", "nanotvi", "نانوتوی", "mahmood", "محمود",
    "farooqi", "فاروقی", "sheikhupuri", "شیخوپوری", "ali miyan", "علی میاں",
    "ehtisham", "احتشام", "safdar", "صفدر", "habban", "حبان",
    "rahimi", "رحیمی", "sirhindi", "سرہندی", "arifi", "عارفی",
    "bulandshahri", "بلندشہری", "ilyas", "الیاس", "nomani", "نعمانی",
)

def detect_honorific(author_ur, author_en):
    combo = f"{author_ur} {author_en}".lower()
    if any(m in combo for m in LIVING_MARKERS) and not any(m in combo for m in ("habban", "حبان", "rahimi", "رحیمی", "zulfiqar", "ذوالفقار", "thanvi", "تھانوی", "akhtar", "اختر", "zakariyya", "زکریا", "abrar", "ابرار", "nadwi", "ندوی", "ludhianvi", "لدھیانوی", "shafi", "شفیع", "rafi usmani", "رفیع عثمانی", "palanpuri", "پالن پوری", "qasmi", "قاسمی")):
        return ("living", "حفظہ اللہ", "Hafizahullah")
    if any(m in combo for m in DECEASED_MARKERS):
        return ("deceased", "رحمۃ اللہ علیہ", "Rahmatullahi Alayh")
    if any(m in combo for m in LIVING_MARKERS):
        return ("living", "حفظہ اللہ", "Hafizahullah")
    return ("unknown", "", "")

def classify_exclusion(reason):
    r = (reason or "").lower()
    if "copyright" in r or "recitation filter" in r or "safety filter" in r:
        return "copyright_filter_blocked"
    if "http 500" in r or "server error" in r:
        return "source_server_error"
    if "unicode-only" in r or "text-only" in r:
        return "unicode_only_no_pdf"
    if "deferred" in r or "disk usage" in r or "sandbox" in r:
        return "deferred_size_limit"
    if "not in assigned scope" in r or "absent on both" in r:
        return "not_applicable_or_absent"
    if "no verified downloadable" in r or "no downloadable" in r or "no verified" in r:
        return "pdf_not_found"
    return "other"

def create_schema(conn):
    conn.executescript("""
    PRAGMA foreign_keys = ON;

    CREATE TABLE db_meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );

    CREATE TABLE batches (
        batch_id TEXT PRIMARY KEY,
        wave INTEGER NOT NULL,
        account INTEGER NOT NULL,
        scope TEXT NOT NULL,
        status TEXT NOT NULL,
        assigned_count INTEGER NOT NULL DEFAULT 0,
        extracted_count INTEGER NOT NULL DEFAULT 0,
        excluded_count INTEGER NOT NULL DEFAULT 0,
        total_pages INTEGER NOT NULL DEFAULT 0,
        total_text_pages INTEGER NOT NULL DEFAULT 0,
        total_blank_pages INTEGER NOT NULL DEFAULT 0,
        total_webp_files INTEGER NOT NULL DEFAULT 0,
        total_text_chars INTEGER NOT NULL DEFAULT 0,
        total_toc_entries INTEGER NOT NULL DEFAULT 0,
        total_webp_bytes INTEGER NOT NULL DEFAULT 0,
        books_missing_webps INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE authors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name_urdu TEXT NOT NULL DEFAULT '',
        name_english TEXT NOT NULL DEFAULT '',
        normalized_key TEXT NOT NULL UNIQUE,
        honorific_status TEXT NOT NULL DEFAULT 'unknown' CHECK (honorific_status IN ('deceased', 'living', 'unknown')),
        honorific_urdu TEXT NOT NULL DEFAULT '',
        honorific_english TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE publishers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE series (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT NOT NULL UNIQUE,
        title_urdu TEXT NOT NULL DEFAULT '',
        title_english TEXT NOT NULL DEFAULT '',
        author_id INTEGER REFERENCES authors(id) ON DELETE SET NULL
    );

    CREATE TABLE books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT NOT NULL UNIQUE,
        batch_id TEXT NOT NULL REFERENCES batches(batch_id) ON DELETE RESTRICT,
        series_id INTEGER REFERENCES series(id) ON DELETE SET NULL,
        author_id INTEGER REFERENCES authors(id) ON DELETE SET NULL,
        category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
        publisher_id INTEGER REFERENCES publishers(id) ON DELETE SET NULL,
        vol_num INTEGER,
        title_urdu TEXT NOT NULL DEFAULT '',
        title_english TEXT NOT NULL DEFAULT '',
        title_arabic TEXT NOT NULL DEFAULT '',
        title_roman_urdu TEXT NOT NULL DEFAULT '',
        subtitle_urdu TEXT NOT NULL DEFAULT '',
        subtitle_english TEXT NOT NULL DEFAULT '',
        description_urdu TEXT NOT NULL DEFAULT '',
        description_english TEXT NOT NULL DEFAULT '',
        language TEXT NOT NULL DEFAULT 'ur',
        direction TEXT NOT NULL DEFAULT 'rtl' CHECK (direction IN ('rtl', 'ltr')),
        schema_version TEXT NOT NULL DEFAULT '2.0',
        page_count INTEGER NOT NULL DEFAULT 0,
        text_pages_count INTEGER NOT NULL DEFAULT 0,
        blank_pages_count INTEGER NOT NULL DEFAULT 0,
        webp_pages_count INTEGER NOT NULL DEFAULT 0,
        text_char_count INTEGER NOT NULL DEFAULT 0,
        toc_count INTEGER NOT NULL DEFAULT 0,
        page_offset INTEGER,
        total_webp_bytes INTEGER NOT NULL DEFAULT 0,
        text_source TEXT NOT NULL DEFAULT 'vision_unicode',
        has_cover INTEGER NOT NULL DEFAULT 0 CHECK (has_cover IN (0, 1)),
        has_full_text INTEGER NOT NULL DEFAULT 0 CHECK (has_full_text IN (0, 1)),
        has_all_webps INTEGER NOT NULL DEFAULT 0 CHECK (has_all_webps IN (0, 1)),
        source_url TEXT NOT NULL DEFAULT '',
        pdf_download_url TEXT NOT NULL DEFAULT '',
        generated_at TEXT NOT NULL DEFAULT '',
        rel_dir TEXT NOT NULL,
        raw_metadata_json TEXT NOT NULL DEFAULT '{}'
    );

    CREATE TABLE book_pages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        page_number INTEGER NOT NULL,
        printed_page INTEGER,
        image_path TEXT NOT NULL DEFAULT '',
        width INTEGER,
        height INTEGER,
        size_bytes INTEGER,
        text_source TEXT NOT NULL DEFAULT 'vision_unicode',
        is_blank INTEGER NOT NULL DEFAULT 0 CHECK (is_blank IN (0, 1)),
        blank_reason TEXT NOT NULL DEFAULT '',
        char_count INTEGER NOT NULL DEFAULT 0,
        text TEXT NOT NULL DEFAULT '',
        UNIQUE (book_id, page_number)
    );

    CREATE TABLE toc_entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        toc_key TEXT NOT NULL DEFAULT '',
        parent_id INTEGER REFERENCES toc_entries(id) ON DELETE SET NULL,
        sort_order INTEGER NOT NULL DEFAULT 0,
        level INTEGER NOT NULL DEFAULT 1,
        entry_type TEXT NOT NULL DEFAULT 'chapter',
        title_urdu TEXT NOT NULL DEFAULT '',
        title_english TEXT NOT NULL DEFAULT '',
        title_arabic TEXT NOT NULL DEFAULT '',
        title_roman_urdu TEXT NOT NULL DEFAULT '',
        printed_page INTEGER,
        pdf_page INTEGER,
        image_path TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT 'core'
    );

    CREATE TABLE extra_toc_entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER REFERENCES books(id) ON DELETE SET NULL,
        slug TEXT NOT NULL DEFAULT '',
        source_name TEXT NOT NULL DEFAULT '',
        title_urdu TEXT NOT NULL DEFAULT '',
        printed_page INTEGER,
        pdf_page INTEGER,
        level INTEGER NOT NULL DEFAULT 1,
        raw_json TEXT NOT NULL DEFAULT '{}'
    );

    CREATE TABLE synonym_groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_index INTEGER NOT NULL UNIQUE
    );

    CREATE TABLE synonym_terms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER NOT NULL REFERENCES synonym_groups(id) ON DELETE CASCADE,
        term TEXT NOT NULL,
        normalized_term TEXT NOT NULL,
        UNIQUE (group_id, term)
    );

    CREATE TABLE excluded_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        batch_id TEXT NOT NULL REFERENCES batches(batch_id) ON DELETE RESTRICT,
        slug TEXT NOT NULL DEFAULT '',
        title_urdu TEXT NOT NULL DEFAULT '',
        title_english TEXT NOT NULL DEFAULT '',
        author TEXT NOT NULL DEFAULT '',
        reason TEXT NOT NULL DEFAULT '',
        category_code TEXT NOT NULL DEFAULT 'other',
        total_pages INTEGER,
        ocr_pages_saved INTEGER,
        missing_pages_count INTEGER,
        missing_range TEXT NOT NULL DEFAULT '',
        source_url TEXT NOT NULL DEFAULT '',
        raw_json TEXT NOT NULL DEFAULT '{}'
    );

    CREATE TABLE audit_issues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER REFERENCES books(id) ON DELETE SET NULL,
        batch_id TEXT REFERENCES batches(batch_id) ON DELETE SET NULL,
        slug TEXT NOT NULL DEFAULT '',
        severity TEXT NOT NULL CHECK (severity IN ('error', 'warning', 'info')),
        issue_type TEXT NOT NULL,
        details TEXT NOT NULL DEFAULT '',
        detected_at TEXT NOT NULL
    );

    CREATE VIRTUAL TABLE pages_fts USING fts5(
        book_id UNINDEXED,
        page_number UNINDEXED,
        printed_page UNINDEXED,
        slug UNINDEXED,
        text,
        text_normalized,
        tokenize='unicode61 remove_diacritics 0'
    );

    CREATE VIRTUAL TABLE toc_fts USING fts5(
        book_id UNINDEXED,
        toc_id UNINDEXED,
        slug UNINDEXED,
        title_urdu,
        title_english,
        title_arabic,
        title_roman_urdu,
        title_normalized,
        tokenize='unicode61 remove_diacritics 0'
    );

    CREATE VIRTUAL TABLE books_fts USING fts5(
        book_id UNINDEXED,
        slug UNINDEXED,
        title_urdu,
        title_english,
        title_arabic,
        title_roman_urdu,
        author_urdu,
        author_english,
        tokenize='unicode61 remove_diacritics 0'
    );

    CREATE INDEX idx_books_batch ON books(batch_id);
    CREATE INDEX idx_books_series ON books(series_id);
    CREATE INDEX idx_books_author ON books(author_id);
    CREATE INDEX idx_books_category ON books(category_id);
    CREATE INDEX idx_books_publisher ON books(publisher_id);
    CREATE INDEX idx_books_language ON books(language);
    CREATE INDEX idx_pages_book_printed ON book_pages(book_id, printed_page);
    CREATE INDEX idx_pages_blank ON book_pages(is_blank) WHERE is_blank = 1;
    CREATE INDEX idx_toc_book_order ON toc_entries(book_id, sort_order);
    CREATE INDEX idx_toc_book_pdf ON toc_entries(book_id, pdf_page);
    CREATE INDEX idx_extra_toc_book ON extra_toc_entries(book_id);
    CREATE INDEX idx_extra_toc_slug ON extra_toc_entries(slug);
    CREATE INDEX idx_syn_terms_norm ON synonym_terms(normalized_term);
    CREATE INDEX idx_excluded_batch_cat ON excluded_items(batch_id, category_code);
    CREATE INDEX idx_audit_sev_type ON audit_issues(severity, issue_type);
    CREATE INDEX idx_audit_slug ON audit_issues(slug);

    CREATE VIEW v_books_full AS
    SELECT
        b.id,
        b.slug,
        b.batch_id,
        bt.wave,
        bt.account,
        s.slug AS series_slug,
        s.title_urdu AS series_title_urdu,
        s.title_english AS series_title_english,
        b.vol_num,
        b.title_urdu,
        b.title_english,
        b.title_arabic,
        b.title_roman_urdu,
        a.name_urdu AS author_urdu,
        a.name_english AS author_english,
        a.honorific_status,
        a.honorific_urdu,
        a.honorific_english,
        c.name AS category,
        p.name AS publisher,
        b.language,
        b.direction,
        b.page_count,
        b.text_pages_count,
        b.blank_pages_count,
        b.webp_pages_count,
        b.text_char_count,
        b.toc_count,
        b.page_offset,
        ROUND(b.total_webp_bytes / 1048576.0, 2) AS webp_mb,
        b.has_cover,
        b.has_full_text,
        b.has_all_webps,
        b.rel_dir,
        b.source_url
    FROM books b
    JOIN batches bt ON bt.batch_id = b.batch_id
    LEFT JOIN series s ON s.id = b.series_id
    LEFT JOIN authors a ON a.id = b.author_id
    LEFT JOIN categories c ON c.id = b.category_id
    LEFT JOIN publishers p ON p.id = b.publisher_id;

    CREATE VIEW v_batch_summary AS
    SELECT
        batch_id,
        wave,
        account,
        scope,
        status,
        assigned_count,
        extracted_count,
        excluded_count,
        total_pages,
        total_text_pages,
        total_blank_pages,
        total_webp_files,
        books_missing_webps,
        total_text_chars,
        total_toc_entries,
        ROUND(total_webp_bytes / 1073741824.0, 3) AS webp_gb
    FROM batches
    ORDER BY wave, account;

    CREATE VIEW v_library_stats AS
    SELECT
        COUNT(*) AS total_books,
        COUNT(DISTINCT author_id) AS total_authors,
        COUNT(DISTINCT series_id) AS total_series,
        SUM(page_count) AS total_pages,
        SUM(text_pages_count) AS total_text_pages,
        SUM(blank_pages_count) AS total_blank_pages,
        SUM(webp_pages_count) AS total_webp_files,
        SUM(text_char_count) AS total_text_chars,
        SUM(toc_count) AS total_toc_entries,
        ROUND(SUM(total_webp_bytes) / 1073741824.0, 2) AS total_webp_gb,
        SUM(CASE WHEN has_all_webps = 1 THEN 1 ELSE 0 END) AS books_with_all_webps,
        SUM(CASE WHEN has_all_webps = 0 THEN 1 ELSE 0 END) AS books_missing_webps,
        (SELECT COUNT(*) FROM excluded_items) AS total_excluded_logged,
        (SELECT COUNT(*) FROM audit_issues WHERE severity = 'error') AS total_audit_errors,
        (SELECT COUNT(*) FROM audit_issues WHERE severity = 'warning') AS total_audit_warnings
    FROM books;

    CREATE VIEW v_books_needing_attention AS
    SELECT
        b.slug,
        b.batch_id,
        b.title_urdu,
        b.title_english,
        b.page_count,
        b.webp_pages_count,
        b.text_pages_count,
        b.blank_pages_count,
        b.has_cover,
        b.has_full_text,
        b.has_all_webps,
        GROUP_CONCAT(ai.severity || ':' || ai.issue_type, '; ') AS issues
    FROM books b
    LEFT JOIN audit_issues ai ON ai.book_id = b.id AND ai.severity IN ('error', 'warning')
    WHERE b.has_all_webps = 0 OR b.has_cover = 0 OR b.has_full_text = 0 OR ai.id IS NOT NULL
    GROUP BY b.id
    ORDER BY b.batch_id, b.slug;
    """)

def as_str(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, dict):
        for k in ("english", "en", "name", "urdu", "ur", "title"):
            if isinstance(v.get(k), str) and v[k].strip():
                return v[k].strip()
        return ""
    return str(v).strip()

def get_author_pair(binfo, data):
    ur = as_str(binfo.get("author_urdu"))
    en = as_str(binfo.get("author_english"))
    raw_a = data.get("author")
    if isinstance(raw_a, dict):
        if not ur:
            ur = as_str(raw_a.get("urdu") or raw_a.get("ur"))
        if not en:
            en = as_str(raw_a.get("english") or raw_a.get("en"))
    elif isinstance(raw_a, str) and not en:
        en = raw_a.strip()
    return ur, en

def infer_series_slug(slug, declared_series):
    if declared_series:
        return str(declared_series).strip()
    m = re.match(r"^(.*?)-vol-\d+$", slug)
    if m:
        return m.group(1)
    m2 = re.match(r"^(kaleed-e-masnavi)-\d+", slug)
    if m2:
        return m2.group(1)
    return ""

def as_int(val):
    if val is None or val == "":
        return None
    try:
        return int(val)
    except Exception:
        return None

def main():
    t0 = time.time()
    DB_DIR.mkdir(parents=True, exist_ok=True)
    tmp_db = DB_DIR / "maktaba.sqlite.tmp"
    if tmp_db.exists():
        tmp_db.unlink()

    catalog = json.loads((MAKTABA / "catalog.json").read_text(encoding="utf-8"))
    exclusions = json.loads((MAKTABA / "excluded_log.json").read_text(encoding="utf-8")) if (MAKTABA / "excluded_log.json").exists() else []
    audit = json.loads((REPORTS / "audit_report.json").read_text(encoding="utf-8")) if (REPORTS / "audit_report.json").exists() else {"issues": []}

    conn = sqlite3.connect(str(tmp_db))
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = OFF;")
    conn.execute("PRAGMA temp_store = MEMORY;")
    conn.execute("PRAGMA cache_size = -131072;")
    create_schema(conn)

    cur = conn.cursor()

    excl_counts = {}
    for ex in exclusions:
        bid = ex.get("batch_id") or "unknown"
        excl_counts[bid] = excl_counts.get(bid, 0) + 1

    for bid, bm in sorted(catalog.get("batches", {}).items()):
        cur.execute(
            """INSERT INTO batches (
                batch_id, wave, account, scope, status, assigned_count,
                extracted_count, excluded_count, total_pages, total_text_pages,
                total_blank_pages, total_webp_files, total_text_chars,
                total_toc_entries, total_webp_bytes, books_missing_webps
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                bid,
                int(bm.get("wave", 99)),
                int(bm.get("account", 99)),
                bm.get("scope", bid),
                bm.get("status", "unknown"),
                int(bm.get("assigned", 0)),
                int(bm.get("books", 0)),
                int(excl_counts.get(bid, 0)),
                int(bm.get("pages", 0)),
                int(bm.get("text_pages", 0)),
                int(bm.get("blank_pages", 0)),
                int(bm.get("webp_files", 0)),
                int(bm.get("chars", 0)),
                int(bm.get("toc", 0)),
                int(bm.get("webp_bytes", 0)),
                int(bm.get("books_missing_webps", 0)),
            ),
        )

    author_cache = {}
    cat_cache = {}
    pub_cache = {}
    series_cache = {}
    book_id_by_slug = {}

    def get_author(ur, en):
        ur = (ur or "").strip()
        en = (en or "").strip()
        if not ur and not en:
            return None
        key = normalize_search_text(en or ur)
        if key in author_cache:
            aid = author_cache[key]
            return aid
        status, h_ur, h_en = detect_honorific(ur, en)
        cur.execute(
            """INSERT OR IGNORE INTO authors
               (name_urdu, name_english, normalized_key, honorific_status, honorific_urdu, honorific_english)
               VALUES (?,?,?,?,?,?)""",
            (ur, en, key, status, h_ur, h_en),
        )
        row = cur.execute("SELECT id FROM authors WHERE normalized_key = ?", (key,)).fetchone()
        author_cache[key] = row[0]
        return row[0]

    def get_simple(table, cache, val):
        v = (val or "").strip()
        if not v:
            return None
        if v in cache:
            return cache[v]
        cur.execute(f"INSERT OR IGNORE INTO {table} (name) VALUES (?)", (v,))
        row = cur.execute(f"SELECT id FROM {table} WHERE name = ?", (v,)).fetchone()
        cache[v] = row[0]
        return row[0]

    def get_series(s_slug, title_ur, title_en, author_id):
        if not s_slug:
            return None
        if s_slug in series_cache:
            return series_cache[s_slug]
        cur.execute(
            "INSERT OR IGNORE INTO series (slug, title_urdu, title_english, author_id) VALUES (?,?,?,?)",
            (s_slug, title_ur or "", title_en or "", author_id),
        )
        row = cur.execute("SELECT id FROM series WHERE slug = ?", (s_slug,)).fetchone()
        series_cache[s_slug] = row[0]
        return row[0]

    total_pages_inserted = 0
    total_toc_inserted = 0

    cat_by_slug = {b["slug"]: b for b in catalog.get("books", [])}
    for idx, binfo in enumerate(sorted(cat_by_slug.values(), key=lambda x: x["slug"]), 1):
        slug = binfo["slug"]
        bj_path = BOOKS_DIR / slug / "book.json"
        if not bj_path.exists():
            continue
        data = json.loads(bj_path.read_text(encoding="utf-8"))
        batch_id = binfo.get("batch_id") or "unknown"
        if cur.execute("SELECT 1 FROM batches WHERE batch_id = ?", (batch_id,)).fetchone() is None:
            cur.execute(
                "INSERT INTO batches (batch_id, wave, account, scope, status) VALUES (?,99,99,?,'unknown')",
                (batch_id, batch_id),
            )
        author_ur, author_en = get_author_pair(binfo, data)
        author_id = get_author(author_ur, author_en)
        category_id = get_simple("categories", cat_cache, as_str(binfo.get("category")))
        publisher_id = get_simple("publishers", pub_cache, as_str(binfo.get("publisher")))
        s_slug = infer_series_slug(slug, as_str(data.get("series")))
        series_id = get_series(s_slug, as_str(data.get("series_title_urdu")), as_str(data.get("series_title_english") or data.get("series_title")), author_id)

        meta_extra = {k: v for k, v in data.items() if k not in ("pages", "toc", "headings_by_page")}
        direction = (as_str(binfo.get("direction")) or "rtl").lower()
        if direction not in ("rtl", "ltr"):
            direction = "rtl"
        t_ur_b = as_str(binfo.get("title_urdu"))
        t_en_b = as_str(binfo.get("title_english"))
        t_ar_b = as_str(binfo.get("title_arabic"))
        t_ro_b = as_str(binfo.get("title_roman_urdu"))

        cur.execute(
            """INSERT INTO books (
                slug, batch_id, series_id, author_id, category_id, publisher_id,
                vol_num, title_urdu, title_english, title_arabic, title_roman_urdu,
                subtitle_urdu, subtitle_english, description_urdu, description_english,
                language, direction, schema_version, page_count, text_pages_count,
                blank_pages_count, webp_pages_count, text_char_count, toc_count,
                page_offset, total_webp_bytes, text_source, has_cover, has_full_text,
                has_all_webps, source_url, pdf_download_url, generated_at, rel_dir,
                raw_metadata_json
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                slug,
                batch_id,
                series_id,
                author_id,
                category_id,
                publisher_id,
                as_int(binfo.get("vol_num")),
                t_ur_b,
                t_en_b,
                t_ar_b,
                t_ro_b,
                as_str(data.get("subtitle_urdu")),
                as_str(data.get("subtitle_english")),
                as_str(data.get("description_urdu")),
                as_str(data.get("description_english")),
                as_str(binfo.get("language")) or "ur",
                direction,
                as_str(data.get("schema_version")) or "2.0",
                int(binfo.get("page_count") or 0),
                int(binfo.get("text_pages_count") or 0),
                int(binfo.get("blank_pages_count") or 0),
                int(binfo.get("webp_pages_count") or 0),
                int(binfo.get("text_char_count") or 0),
                int(binfo.get("toc_count") or 0),
                as_int(binfo.get("page_offset")),
                int(binfo.get("total_webp_bytes") or 0),
                as_str(data.get("text_source")) or "vision_unicode",
                1 if binfo.get("has_cover") else 0,
                1 if binfo.get("has_full_text") else 0,
                1 if binfo.get("has_all_webps") else 0,
                as_str(data.get("source_url")),
                as_str(data.get("pdf_download_url")),
                as_str(data.get("generated_at")),
                binfo.get("rel_dir") or f"books/{slug}",
                json.dumps(meta_extra, ensure_ascii=False),
            ),
        )
        book_id = cur.lastrowid
        book_id_by_slug[slug] = book_id

        cur.execute(
            "INSERT INTO books_fts (book_id, slug, title_urdu, title_english, title_arabic, title_roman_urdu, author_urdu, author_english) VALUES (?,?,?,?,?,?,?,?)",
            (book_id, slug, t_ur_b, t_en_b, t_ar_b, t_ro_b, author_ur, author_en),
        )

        page_rows = []
        fts_page_rows = []
        seen_pns = set()
        for p in data.get("pages", []) or []:
            pn = as_int(p.get("page_number"))
            if pn is None:
                pn = as_int(p.get("page"))
            if pn is None:
                pn = as_int(p.get("pdf_page"))
            if pn is None or pn in seen_pns:
                continue
            seen_pns.add(pn)
            txt = p.get("text") or ""
            is_blank = 1 if p.get("is_blank") else 0
            printed_page = as_int(p.get("printed_page"))
            raw_img = str(p.get("image") or f"pages/page-{pn:04d}.webp").replace("\\", "/")
            if raw_img and "/" not in raw_img:
                raw_img = f"pages/{raw_img}"
            page_rows.append((
                book_id,
                pn,
                printed_page,
                raw_img,
                as_int(p.get("width")),
                as_int(p.get("height")),
                as_int(p.get("size_bytes")),
                str(p.get("text_source") or "vision_unicode"),
                is_blank,
                str(p.get("blank_reason") or ""),
                len(txt),
                txt,
            ))
            if txt.strip():
                fts_page_rows.append((book_id, pn, printed_page, slug, txt, normalize_search_text(txt)))
        cur.executemany(
            """INSERT INTO book_pages (
                book_id, page_number, printed_page, image_path, width, height,
                size_bytes, text_source, is_blank, blank_reason, char_count, text
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            page_rows,
        )
        cur.executemany(
            "INSERT INTO pages_fts (book_id, page_number, printed_page, slug, text, text_normalized) VALUES (?,?,?,?,?,?)",
            fts_page_rows,
        )
        total_pages_inserted += len(page_rows)

        parent_by_level = {}
        fts_toc_rows = []
        for t_idx, t in enumerate(data.get("toc", []) or [], 1):
            lvl = as_int(t.get("level")) or 1
            parent_id = parent_by_level.get(lvl - 1) if lvl > 1 else None
            t_ur = str(t.get("title_urdu") or "")
            t_en = str(t.get("title_english") or "")
            t_ar = str(t.get("title_arabic") or "")
            t_ro = str(t.get("title_roman_urdu") or "")
            raw_t_img = str(t.get("image") or "").replace("\\", "/")
            if raw_t_img and "/" not in raw_t_img:
                raw_t_img = f"pages/{raw_t_img}"
            cur.execute(
                """INSERT INTO toc_entries (
                    book_id, toc_key, parent_id, sort_order, level, entry_type,
                    title_urdu, title_english, title_arabic, title_roman_urdu,
                    printed_page, pdf_page, image_path, source
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    book_id,
                    str(t.get("id") or f"{slug}-toc-{t_idx:03d}"),
                    parent_id,
                    as_int(t.get("order")) or t_idx,
                    lvl,
                    str(t.get("type") or "chapter"),
                    t_ur,
                    t_en,
                    t_ar,
                    t_ro,
                    as_int(t.get("printed_page")),
                    as_int(t.get("pdf_page")),
                    raw_t_img,
                    "core",
                ),
            )
            toc_id = cur.lastrowid
            parent_by_level[lvl] = toc_id
            for k in list(parent_by_level.keys()):
                if k > lvl:
                    del parent_by_level[k]
            fts_toc_rows.append((book_id, toc_id, slug, t_ur, t_en, t_ar, t_ro, normalize_search_text(f"{t_ur} {t_ar}")))
            total_toc_inserted += 1
        if fts_toc_rows:
            cur.executemany(
                "INSERT INTO toc_fts (book_id, toc_id, slug, title_urdu, title_english, title_arabic, title_roman_urdu, title_normalized) VALUES (?,?,?,?,?,?,?,?)",
                fts_toc_rows,
            )

        if idx % 50 == 0:
            print(f"  ... indexed {idx}/{len(cat_by_slug)} books ({total_pages_inserted:,} pages, {total_toc_inserted:,} TOC)")

    extra_toc_path = EXTRA_DIR / "extra_toc_index.json"
    extra_toc_count = 0
    if extra_toc_path.exists():
        et = json.loads(extra_toc_path.read_text(encoding="utf-8"))
        entries = et if isinstance(et, list) else et.get("entries", [])
        rows = []
        for item in entries:
            if not isinstance(item, dict):
                continue
            eslug = str(item.get("slug") or item.get("book_slug") or "")
            rows.append((
                book_id_by_slug.get(eslug),
                eslug,
                str(item.get("source") or item.get("src") or "extra"),
                str(item.get("title_urdu") or item.get("title") or ""),
                as_int(item.get("printed_page")),
                as_int(item.get("pdf_page")),
                as_int(item.get("level")) or 1,
                json.dumps(item, ensure_ascii=False),
            ))
        cur.executemany(
            "INSERT INTO extra_toc_entries (book_id, slug, source_name, title_urdu, printed_page, pdf_page, level, raw_json) VALUES (?,?,?,?,?,?,?,?)",
            rows,
        )
        extra_toc_count = len(rows)

    syn_path = EXTRA_DIR / "search_synonyms.json"
    syn_count = 0
    if syn_path.exists():
        syns = json.loads(syn_path.read_text(encoding="utf-8"))
        if isinstance(syns, list):
            for g_idx, grp in enumerate(syns, 1):
                if not isinstance(grp, list) or not grp:
                    continue
                cur.execute("INSERT INTO synonym_groups (group_index) VALUES (?)", (g_idx,))
                gid = cur.lastrowid
                for term in grp:
                    t = str(term).strip()
                    if t:
                        cur.execute(
                            "INSERT OR IGNORE INTO synonym_terms (group_id, term, normalized_term) VALUES (?,?,?)",
                            (gid, t, normalize_search_text(t)),
                        )
                        syn_count += 1

    for ex in exclusions:
        bid = ex.get("batch_id") or "unknown"
        if cur.execute("SELECT 1 FROM batches WHERE batch_id = ?", (bid,)).fetchone() is None:
            cur.execute("INSERT INTO batches (batch_id, wave, account, scope, status) VALUES (?,99,99,?,'unknown')", (bid, bid))
        reason = str(ex.get("reason") or "")
        cur.execute(
            """INSERT INTO excluded_items (
                batch_id, slug, title_urdu, title_english, author, reason,
                category_code, total_pages, ocr_pages_saved, missing_pages_count,
                missing_range, source_url, raw_json
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                bid,
                str(ex.get("slug") or ""),
                str(ex.get("title_ur") or ex.get("title_urdu") or ""),
                str(ex.get("title_en") or ex.get("title_english") or ex.get("series_title") or ""),
                str(ex.get("author") or ""),
                reason,
                classify_exclusion(reason),
                as_int(ex.get("total_pages")),
                as_int(ex.get("ocr_pages_saved")),
                as_int(ex.get("missing_pages_count")),
                str(ex.get("missing_range") or ""),
                str(ex.get("archive_url") or ex.get("source_url") or ""),
                json.dumps(ex, ensure_ascii=False),
            ),
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    issue_rows = []
    for iss in audit.get("issues", []):
        islug = iss.get("slug") or ""
        ibid = iss.get("batch_id")
        if ibid and cur.execute("SELECT 1 FROM batches WHERE batch_id = ?", (ibid,)).fetchone() is None:
            ibid = None
        issue_rows.append((
            book_id_by_slug.get(islug),
            ibid,
            islug,
            iss.get("severity") or "info",
            iss.get("issue_type") or "unknown",
            str(iss.get("details") or ""),
            now_iso,
        ))
    if issue_rows:
        cur.executemany(
            "INSERT INTO audit_issues (book_id, batch_id, slug, severity, issue_type, details, detected_at) VALUES (?,?,?,?,?,?,?)",
            issue_rows,
        )

    meta_pairs = [
        ("schema_version", "2.0"),
        ("built_at", now_iso),
        ("total_books", str(len(book_id_by_slug))),
        ("total_pages", str(total_pages_inserted)),
        ("total_toc_entries", str(total_toc_inserted)),
        ("total_extra_toc_entries", str(extra_toc_count)),
        ("total_synonym_terms", str(syn_count)),
        ("total_excluded_logged", str(len(exclusions))),
        ("fts_tokenizer", "unicode61 remove_diacritics 0"),
    ]
    cur.executemany("INSERT INTO db_meta (key, value) VALUES (?,?)", meta_pairs)

    conn.commit()
    conn.execute("ANALYZE;")
    conn.execute("PRAGMA journal_mode = DELETE;")
    conn.execute("VACUUM;")
    conn.close()

    if DB_PATH.exists():
        DB_PATH.unlink()
    tmp_db.replace(DB_PATH)
    size_mb = DB_PATH.stat().st_size / 1048576
    print(f"SQLite built at {DB_PATH} ({size_mb:.2f} MB) in {time.time()-t0:.1f}s")
    print(f"  Books: {len(book_id_by_slug)} | Pages: {total_pages_inserted:,} | TOC: {total_toc_inserted:,} | Extra TOC: {extra_toc_count:,} | Synonyms: {syn_count:,} | Excluded: {len(exclusions)} | Issues: {len(issue_rows)}")

if __name__ == "__main__":
    main()
