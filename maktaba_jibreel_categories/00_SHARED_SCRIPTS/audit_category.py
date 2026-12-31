import argparse
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEVANAGARI_RE = re.compile(r"[\u0900-\u097f]")
FENCE_RE = re.compile(r"```")
WATERMARK_RE = re.compile(
    r"(?:besturdubooks\.(?:wordpress\.com|net)|islamicbookshub\.wordpress\.com|kitabosunnat\.com|elmedeen\.com|deobandi-books\.aislam\.org|urdupdfbooks\.com)",
    re.IGNORECASE,
)

def as_str(v):
    if v is None:
        return ""
    if isinstance(v, dict):
        for k in ("urdu", "ur", "name", "english", "en", "value"):
            if v.get(k):
                return str(v[k]).strip()
        return ""
    return str(v).strip()

def audit_category(cat_slug):
    cat_dir = BASE_DIR / cat_slug
    maktaba_dir = cat_dir / "maktaba"
    books_dir = maktaba_dir / "books"
    if not books_dir.exists():
        print(f"[{cat_slug}] No maktaba/books directory yet")
        return

    book_dirs = sorted(p for p in books_dir.iterdir() if p.is_dir())
    catalog_books = []
    toc_index = []
    issues = Counter()
    issue_samples = []
    total_pages = 0
    total_text_pages = 0
    total_blank_pages = 0
    total_blocked_pages = 0
    total_chars = 0
    total_webps = 0
    total_webp_bytes = 0

    for bd in book_dirs:
        slug = bd.name
        bj_path = bd / "book.json"
        if not bj_path.exists():
            issues["missing_book_json"] += 1
            issue_samples.append({"slug": slug, "issue": "missing_book_json"})
            continue
        bj = json.loads(bj_path.read_text(encoding="utf-8"))
        pages = bj.get("pages") or []
        pc = int(bj.get("page_count") or bj.get("total_pages") or len(pages))
        if len(pages) < pc:
            issues["missing_page_records"] += 1
            issue_samples.append({"slug": slug, "issue": f"missing_page_records:{len(pages)}/{pc}"})

        b_text = 0
        b_blank = 0
        b_blocked = 0
        b_chars = 0
        b_unmarked_empty = 0
        pages_dir = bd / "pages"
        webp_files = list(pages_dir.glob("*.webp")) if pages_dir.exists() else []
        total_webps += len(webp_files)
        wbytes = sum(wf.stat().st_size for wf in webp_files)
        total_webp_bytes += wbytes
        has_cover = (bd / "cover.webp").exists()
        has_ft = (bd / "full_text.txt").exists()
        if not webp_files and bj.get("has_pdf_source", True):
            issues["missing_all_webps"] += 1
        elif webp_files and len(webp_files) < pc:
            issues["missing_some_webps"] += 1
        if not has_ft:
            issues["missing_full_text"] += 1

        for p in pages:
            txt = str(p.get("text") or "")
            if "\ufffd" in txt:
                issues["ufffd"] += 1
            if DEVANAGARI_RE.search(txt):
                issues["devanagari"] += 1
                if len(issue_samples) < 40:
                    issue_samples.append({"slug": slug, "page": p.get("page_number") or p.get("pdf_page"), "issue": "devanagari"})
            if FENCE_RE.search(txt):
                issues["markdown_code_fences"] += 1
            if WATERMARK_RE.search(txt):
                issues["watermarks"] += 1
                if len(issue_samples) < 40:
                    issue_samples.append({"slug": slug, "page": p.get("page_number") or p.get("pdf_page"), "issue": "watermark"})
            if txt.strip():
                b_text += 1
                b_chars += len(txt)
            elif p.get("is_blank") or p.get("status") == "blank":
                b_blank += 1
            elif p.get("status") == "blocked_copyright_filter":
                b_blocked += 1
            else:
                b_unmarked_empty += 1

        if b_unmarked_empty:
            issues["empty_unmarked_pages_books"] += 1
            if len(issue_samples) < 40:
                issue_samples.append({"slug": slug, "issue": f"empty_unmarked_pages:{b_unmarked_empty}"})

        toc = bj.get("toc") or []
        if not toc:
            issues["books_missing_toc"] += 1
        for t in toc:
            te = dict(t)
            te["slug"] = slug
            toc_index.append(te)

        total_pages += pc
        total_text_pages += b_text
        total_blank_pages += b_blank
        total_blocked_pages += b_blocked
        total_chars += b_chars

        catalog_books.append({
            "slug": slug,
            "mjbz_id": bj.get("mjbz_id"),
            "title_urdu": as_str(bj.get("title_urdu") or bj.get("title")),
            "title_english": as_str(bj.get("title_english")),
            "author_urdu": as_str(bj.get("author_urdu") or bj.get("author")),
            "author_english": as_str(bj.get("author_english")),
            "honorific_status": bj.get("honorific_status") or "unknown",
            "language": bj.get("language") or "ur",
            "text_source": bj.get("text_source") or "vision_unicode",
            "page_count": pc,
            "text_pages_count": b_text,
            "blank_pages_count": b_blank,
            "blocked_pages_count": b_blocked,
            "text_char_count": b_chars,
            "toc_count": len(toc),
            "webp_count": len(webp_files),
            "webp_bytes": wbytes,
            "has_cover": has_cover,
            "has_full_text": has_ft,
        })

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "category_slug": cat_slug,
        "totals": {
            "books": len(catalog_books),
            "pages": total_pages,
            "text_pages": total_text_pages,
            "blank_pages": total_blank_pages,
            "blocked_pages": total_blocked_pages,
            "chars": total_chars,
            "toc_entries": len(toc_index),
            "webp_files": total_webps,
            "webp_bytes": total_webp_bytes,
        },
        "issues": dict(issues),
        "issue_samples": issue_samples,
    }
    rep_dir = cat_dir / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    (rep_dir / "audit_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (maktaba_dir / "catalog.json").write_text(json.dumps({"category_slug": cat_slug, "total_books": len(catalog_books), "books": catalog_books}, ensure_ascii=False, indent=2), encoding="utf-8")
    (maktaba_dir / "toc_index.json").write_text(json.dumps(toc_index, ensure_ascii=False), encoding="utf-8")
    print(f"[{cat_slug}] Audit: {len(catalog_books)} books | {total_pages:,}p ({total_text_pages:,} text, {total_blank_pages:,} blank, {total_blocked_pages:,} blocked) | {total_chars:,} chars | {len(toc_index):,} TOC | issues={dict(issues)}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--category")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    if args.category:
        audit_category(args.category)
    elif args.all:
        for d in sorted(BASE_DIR.iterdir()):
            if d.is_dir() and re.match(r"^\d{2}_", d.name):
                audit_category(d.name)
    else:
        parser.error("Provide --category <slug> or --all")

if __name__ == "__main__":
    main()
