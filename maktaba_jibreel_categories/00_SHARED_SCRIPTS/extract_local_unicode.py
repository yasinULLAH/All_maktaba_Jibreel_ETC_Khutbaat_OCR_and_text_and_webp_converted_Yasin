import argparse
import html
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MJ_ROOT = Path(r"C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info")
BASE_DIR = Path(__file__).resolve().parent.parent

TAG_BREAK_RE = re.compile(r"</?(?:br|p|div|li|tr|h[1-6]|urh[1-6]|ar|ur|qr|hd|urverse|arverse|urref|arref)\b[^>]*>", re.IGNORECASE)
ANY_TAG_RE = re.compile(r"<[^>]+>")
MULTI_SPACE_RE = re.compile(r"[ \t]+")
MULTI_NL_RE = re.compile(r"\n{3,}")
WATERMARK_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:besturdubooks\.(?:wordpress\.com|net)|islamicbookshub\.wordpress\.com|kitabosunnat\.com|elmedeen\.com|deobandi-books\.aislam\.org|urdupdfbooks\.com)\S*",
    re.IGNORECASE,
)

def clean_text(raw):
    if not raw:
        return ""
    s = raw.replace("\r\n", "\n").replace("\r", "\n")
    s = TAG_BREAK_RE.sub("\n", s)
    s = ANY_TAG_RE.sub("", s)
    s = html.unescape(s)
    s = WATERMARK_RE.sub("", s)
    s = s.replace("\ufffd", "")
    lines = [MULTI_SPACE_RE.sub(" ", ln).strip() for ln in s.split("\n")]
    out = "\n".join(lines)
    out = MULTI_NL_RE.sub("\n\n", out).strip()
    return out

def detect_honorific_status(author_text):
    a = (author_text or "").lower()
    living_markers = ["حفظہ اللہ", "حفظه الله", "hafizahullah", "دامت برکاتہم", "مدظلہ", "مد ظلہ", "تقی عثمانی", "taqi usmani", "شعیب اللہ خان مفتاحی", "خالد سیف اللہ رحمانی"]
    deceased_markers = ["رحمۃ اللہ", "رحمة الله", "رحمہ اللہ", "علیہ الرحمۃ", "شہید", "rahmatullahi", "تھانوی", "thanvi", "حکیم اختر", "زکریا کاندھلوی", "شفیع عثمانی", "پالن پوری", "قاسمی", "لدھیانوی", "ندوی", "ابرار الحق", "رفیع عثمانی", "حبّان رحیمی", "حبان رحیمی", "ابن کثیر", "طبری", "ابن خلدون", "سرخسی", "کاسانی", "ابن عابدین", "بخاری", "مسلم", "ترمذی", "ابوداؤد", "نسائی", "ابن ماجہ", "شاہ ولی اللہ"]
    for m in living_markers:
        if m in a:
            return "living"
    for m in deceased_markers:
        if m in a:
            return "deceased"
    return "unknown"

def extract_one_book(entry, cat_slug, keep_raw=False):
    bid = str(entry["id"])
    slug = entry["slug"]
    mp = MJ_ROOT / "books" / f"{bid}.mjbz"
    con = sqlite3.connect(f"file:{mp}?mode=ro", uri=True)
    cur = con.cursor()
    info = dict(cur.execute("SELECT Key, Value FROM Information").fetchall())

    toc_rows = []
    try:
        toc_rows = cur.execute("SELECT TitleID, Title, PageNo, ParentID, SortKey FROM Title ORDER BY SortKey, TitleID").fetchall()
    except Exception:
        try:
            toc_rows = cur.execute("SELECT TitleID, Title, PageNo FROM Title").fetchall()
        except Exception:
            toc_rows = []

    content_rows = cur.execute(
        "SELECT ContentID, PageNo, coalesce(ContentP, ContentF, '') FROM Content ORDER BY PageNo, ContentID"
    ).fetchall()
    con.close()

    grouped = {}
    raw_grouped = {}
    for _, pno, text_val in content_rows:
        try:
            pn = int(pno or 0)
        except Exception:
            continue
        if pn <= 0:
            continue
        tv = str(text_val or "")
        cleaned = clean_text(tv)
        if pn not in grouped:
            grouped[pn] = []
            raw_grouped[pn] = []
        if cleaned:
            grouped[pn].append(cleaned)
        if keep_raw and tv.strip():
            raw_grouped[pn].append(tv.strip())

    max_page = max(
        int(info.get("PageCount") or 0),
        max(grouped.keys(), default=0),
        int(entry.get("page_count") or 0),
    )

    pages = []
    blank_pages = []
    text_pages_count = 0
    total_chars = 0
    full_text_parts = []

    for pn in range(1, max_page + 1):
        txt = "\n\n".join(grouped.get(pn, [])).strip()
        is_blank = len(txt) == 0
        if is_blank:
            blank_pages.append(pn)
        else:
            text_pages_count += 1
            total_chars += len(txt)
        p_obj = {
            "page_number": pn,
            "printed_page": pn,
            "image": f"pages/page-{pn:04d}.webp",
            "width": None,
            "height": None,
            "size_bytes": None,
            "text_source": "maktaba_jibreel_unicode",
            "is_blank": is_blank,
            "blank_reason": "Empty Content row in .mjbz" if is_blank else None,
            "status": "blank" if is_blank else "ok",
            "text": txt,
        }
        if keep_raw:
            p_obj["raw_markup_text"] = "\n".join(raw_grouped.get(pn, []))
        pages.append(p_obj)
        full_text_parts.append(f"--- PAGE {pn} ---\n{txt}")

    toc = []
    for idx, row in enumerate(toc_rows, 1):
        heading = clean_text(str(row[1] or "")) if len(row) > 1 else ""
        if not heading:
            continue
        raw_pno = str(row[2] or "").strip() if len(row) > 2 else ""
        try:
            pno_int = int(raw_pno) if raw_pno.isdigit() else None
        except Exception:
            pno_int = None
        parent_id = row[3] if len(row) > 3 else None
        level = 2 if parent_id not in (None, 0, "0", "") else 1
        toc.append({
            "id": str(row[0]) if row else f"t{idx}",
            "order": idx,
            "level": level,
            "type": "heading",
            "title_urdu": heading,
            "title_english": "",
            "title_arabic": "",
            "title_roman_urdu": "",
            "printed_page": pno_int,
            "pdf_page": pno_int,
            "image": f"pages/page-{pno_int:04d}.webp" if pno_int else None,
        })

    author_str = str(info.get("ANAME") or entry.get("author") or "").strip()
    title_str = str(info.get("Name") or entry.get("title") or "").strip()
    publisher_str = str(info.get("PNAME") or entry.get("publisher") or "").strip()
    lang = str(info.get("Language") or entry.get("language") or "ur").strip() or "ur"
    pdf_filename = str(info.get("PDF") or entry.get("pdf_filename") or "").strip()
    honorific = detect_honorific_status(author_str)

    book_dir = BASE_DIR / cat_slug / "maktaba" / "books" / slug
    book_dir.mkdir(parents=True, exist_ok=True)

    book_json = {
        "schema_version": "2.0",
        "slug": slug,
        "mjbz_id": bid,
        "series": "",
        "vol_num": None,
        "title_urdu": title_str,
        "title_english": "",
        "title_arabic": title_str if lang == "ar" else "",
        "title_roman_urdu": "",
        "author_urdu": author_str,
        "author_english": "",
        "honorific_status": honorific,
        "publisher": publisher_str,
        "category": entry.get("category") or entry.get("top_category") or "",
        "language": lang,
        "direction": "ltr" if lang == "en" else "rtl",
        "page_count": max_page,
        "text_pages_count": text_pages_count,
        "blank_pages_count": len(blank_pages),
        "blank_pages": blank_pages,
        "text_char_count": total_chars,
        "toc_count": len(toc),
        "page_offset": 0,
        "source_url": "",
        "pdf_filename": pdf_filename,
        "has_pdf_source": bool(pdf_filename),
        "text_source": "maktaba_jibreel_unicode",
        "cover_image": "cover.webp",
        "full_text_file": "full_text.txt",
        "total_webp_bytes": 0,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "toc": toc,
        "pages": pages,
    }

    (book_dir / "book.json").write_text(json.dumps(book_json, ensure_ascii=False), encoding="utf-8")
    (book_dir / "full_text.txt").write_text("\n\n".join(full_text_parts) + "\n", encoding="utf-8")

    return {
        "slug": slug,
        "mjbz_id": bid,
        "title_urdu": title_str,
        "author_urdu": author_str,
        "honorific_status": honorific,
        "language": lang,
        "page_count": max_page,
        "text_pages_count": text_pages_count,
        "blank_pages_count": len(blank_pages),
        "text_char_count": total_chars,
        "toc_count": len(toc),
        "pdf_filename": pdf_filename,
        "text_source": "maktaba_jibreel_unicode",
    }, toc

def process_category(cat_slug, keep_raw=False, limit=None):
    cat_dir = BASE_DIR / cat_slug
    list_path = cat_dir / "unicode_local_list.json"
    if not list_path.exists():
        print(f"Skipping {cat_slug}: missing unicode_local_list.json")
        return
    entries = json.loads(list_path.read_text(encoding="utf-8"))
    if limit:
        entries = entries[:limit]
    summaries = []
    toc_index = []
    for i, entry in enumerate(entries, 1):
        summary, toc = extract_one_book(entry, cat_slug, keep_raw=keep_raw)
        summaries.append(summary)
        for t in toc:
            toc_entry = dict(t)
            toc_entry["slug"] = summary["slug"]
            toc_index.append(toc_entry)
        if i % 50 == 0 or i == len(entries):
            print(f"  [{cat_slug}] extracted {i}/{len(entries)} books")

    maktaba_dir = cat_dir / "maktaba"
    maktaba_dir.mkdir(parents=True, exist_ok=True)
    catalog = {
        "category_slug": cat_slug,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "text_source": "maktaba_jibreel_unicode",
        "total_books": len(summaries),
        "total_pages": sum(s["page_count"] for s in summaries),
        "total_text_pages": sum(s["text_pages_count"] for s in summaries),
        "total_blank_pages": sum(s["blank_pages_count"] for s in summaries),
        "total_text_chars": sum(s["text_char_count"] for s in summaries),
        "total_toc_entries": len(toc_index),
        "books": summaries,
    }
    (maktaba_dir / "catalog_unicode_local.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    (maktaba_dir / "toc_unicode_local.json").write_text(json.dumps(toc_index, ensure_ascii=False), encoding="utf-8")
    print(f"[{cat_slug}] DONE: {catalog['total_books']} books | {catalog['total_pages']:,}p | {catalog['total_text_chars']:,} chars | {catalog['total_toc_entries']:,} TOC")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--category")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--keep-raw", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    if args.category:
        process_category(args.category, keep_raw=args.keep_raw, limit=args.limit)
    elif args.all:
        for d in sorted(BASE_DIR.iterdir()):
            if d.is_dir() and re.match(r"^\d{2}_", d.name):
                process_category(d.name, keep_raw=args.keep_raw, limit=args.limit)
    else:
        parser.error("Provide --category <slug> or --all")

if __name__ == "__main__":
    main()
