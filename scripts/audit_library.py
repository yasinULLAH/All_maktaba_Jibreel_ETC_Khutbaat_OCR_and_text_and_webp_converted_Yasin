import json
import os
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MAKTABA = BASE / "maktaba"
BOOKS_DIR = MAKTABA / "books"
BATCH_CATS = MAKTABA / "catalogs_by_batch"
REPORTS = BASE / "reports"

RE_DEVA = re.compile(r"[\u0900-\u097F]")
RE_WATERMARK = re.compile(
    r"(besturdubooks\.wordpress\.com|islamicbookshub\.wordpress\.com|kitabosunnat\.com|elmedeen\.com|deobandi-books\.aislam\.org|urdupdfbooks\.com)",
    re.IGNORECASE,
)
RE_FENCE = re.compile(r"```")

BATCH_META = {
    "peerzulfiqar_90": {"wave": 0, "account": 0, "scope": "peer-zulfiqar-90-volumes", "assigned": 90, "status": "complete"},
    "wave01_account_1": {"wave": 1, "account": 1, "scope": "thanvi-khutbat-and-tahzeeb", "assigned": 38, "status": "complete"},
    "wave01_account_2": {"wave": 1, "account": 2, "scope": "thanvi-malfoozat-and-dawat", "assigned": 34, "status": "complete"},
    "wave01_account_3": {"wave": 1, "account": 3, "scope": "taqi-usmani-islahi-khutbat-and-majalis", "assigned": 30, "status": "complete"},
    "wave01_account_4": {"wave": 1, "account": 4, "scope": "taqi-islam-thanvi-mawaiz-and-kaleed", "assigned": 30, "status": "partial"},
    "wave02_account_1": {"wave": 2, "account": 1, "scope": "habban-rahimi-talibat-and-ramzan", "assigned": 34, "status": "complete"},
    "wave02_account_2": {"wave": 2, "account": 2, "scope": "khutbat-mahmood-taqreerain-and-mawaiz", "assigned": 25, "status": "complete"},
    "wave02_account_3": {"wave": 2, "account": 3, "scope": "nadwi-rasheed-and-nida-e-mimbar", "assigned": 28, "status": "complete"},
    "wave02_account_4": {"wave": 2, "account": 4, "scope": "dard-e-mohabbat-naseem-and-farooqi", "assigned": 23, "status": "complete"},
    "wave03_account_1": {"wave": 3, "account": 1, "scope": "anmol-moti-safdar-ehtisham-and-shuab", "assigned": 24, "status": "complete"},
    "wave03_account_2": {"wave": 3, "account": 2, "scope": "hakeem-ul-islam-qasmi-marifat-jawahirat-wasia-behlvi", "assigned": 27, "status": "complete"},
    "wave03_account_3": {"wave": 3, "account": 3, "scope": "all-2vol-and-3vol-series-20-sets", "assigned": 47, "status": "partial"},
    "wave03_account_4": {"wave": 3, "account": 4, "scope": "heavy-standalone-classics-18-books", "assigned": 18, "status": "partial_no_webps"},
    "wave04_account_1": {"wave": 4, "account": 1, "scope": "standalone-books-and-booklets-part-1", "assigned": 77, "status": "partial"},
    "wave04_account_2": {"wave": 4, "account": 2, "scope": "standalone-books-and-booklets-part-2", "assigned": 76, "status": "partial"},
    "wave04_account_3": {"wave": 4, "account": 3, "scope": "standalone-books-and-booklets-part-3", "assigned": 76, "status": "partial"},
    "wave04_account_4": {"wave": 4, "account": 4, "scope": "standalone-books-and-booklets-part-4", "assigned": 76, "status": "partial"},
    "remain_acc5c": {"wave": 5, "account": 3, "scope": "23-recovered-missing-pdfs", "assigned": 23, "status": "almost_complete"},
}

def extract_text_pair(obj, ur_keys, en_keys, fallback_obj=None):
    ur = ""
    en = ""
    for k in ur_keys:
        v = obj.get(k)
        if isinstance(v, str) and v.strip():
            ur = v.strip()
            break
    for k in en_keys:
        v = obj.get(k)
        if isinstance(v, str) and v.strip():
            en = v.strip()
            break
    if isinstance(fallback_obj, dict):
        if not ur:
            ur = str(fallback_obj.get("urdu") or fallback_obj.get("ur") or "").strip()
        if not en:
            en = str(fallback_obj.get("english") or fallback_obj.get("en") or "").strip()
    elif isinstance(fallback_obj, str) and not en:
        en = fallback_obj.strip()
    return ur, en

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

def load_batch_exclusions():
    exclusions = []
    seen = set()
    for p in sorted(BATCH_CATS.glob("*catalog*.json")):
        m = re.search(r"(wave\d+_account_\d+)", p.name)
        batch_id = m.group(1) if m else p.stem.replace("_catalog", "")
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for item in d.get("excluded", []) or []:
            key = (batch_id, item.get("slug") or item.get("title_ur") or item.get("title_urdu") or json.dumps(item, ensure_ascii=False))
            if key in seen:
                continue
            seen.add(key)
            rec = dict(item)
            rec["batch_id"] = batch_id
            exclusions.append(rec)
    return exclusions

def main():
    t0 = time.time()
    REPORTS.mkdir(parents=True, exist_ok=True)
    reg_path = MAKTABA / "batch_registry.json"
    registry = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {}

    book_dirs = sorted(d for d in BOOKS_DIR.iterdir() if d.is_dir())
    catalog_books = []
    toc_index = []
    issues = []
    batch_stats = defaultdict(lambda: {"books": 0, "pages": 0, "text_pages": 0, "blank_pages": 0, "webp_files": 0, "chars": 0, "toc": 0, "webp_bytes": 0, "books_missing_webps": 0})
    totals = Counter()

    for bdir in book_dirs:
        slug = bdir.name
        batch_id = registry.get(slug, "unknown")
        bj_path = bdir / "book.json"
        if not bj_path.exists():
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "error", "issue_type": "missing_book_json", "details": "book.json not found"})
            continue
        try:
            data = json.loads(bj_path.read_text(encoding="utf-8"))
        except Exception as e:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "error", "issue_type": "invalid_book_json", "details": str(e)})
            continue

        pages = data.get("pages", []) or []
        toc = data.get("toc", []) or []
        page_count = int(data.get("page_count") or data.get("total_pages") or len(pages))
        pages_dir = bdir / "pages"
        webp_files = list(pages_dir.glob("*.webp")) if pages_dir.exists() else []
        webp_count = len(webp_files)
        webp_bytes = sum(f.stat().st_size for f in webp_files)
        cover_path = bdir / "cover.webp"
        if cover_path.exists():
            webp_bytes += cover_path.stat().st_size
        has_cover = cover_path.exists()
        has_full_text = (bdir / "full_text.txt").exists()
        has_all_webps = webp_count >= page_count and page_count > 0

        if not has_cover:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "warning", "issue_type": "missing_cover", "details": "cover.webp missing"})
        if not has_full_text:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "warning", "issue_type": "missing_full_text", "details": "full_text.txt missing"})
        if webp_count == 0 and page_count > 0:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "error", "issue_type": "missing_all_webps", "details": f"0/{page_count} page WebPs present"})
            batch_stats[batch_id]["books_missing_webps"] += 1
        elif webp_count < page_count:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "error", "issue_type": "missing_some_webps", "details": f"{webp_count}/{page_count} page WebPs present"})
            batch_stats[batch_id]["books_missing_webps"] += 1

        page_nums = set()
        text_pages = 0
        blank_pages = 0
        unmarked_empty = 0
        total_chars = 0
        ufffd_cnt = 0
        deva_cnt = 0
        fence_cnt = 0
        wm_cnt = 0

        for p in pages:
            pn = p.get("page_number")
            if pn is None:
                pn = p.get("page")
            if pn is None:
                pn = p.get("pdf_page")
            if pn is not None:
                page_nums.add(int(pn))
            txt = p.get("text") or ""
            is_blank = bool(p.get("is_blank"))
            if txt.strip():
                text_pages += 1
                total_chars += len(txt)
                ufffd_cnt += txt.count("\ufffd")
                if RE_DEVA.search(txt):
                    deva_cnt += 1
                if RE_FENCE.search(txt):
                    fence_cnt += 1
                if RE_WATERMARK.search(txt):
                    wm_cnt += 1
            elif is_blank:
                blank_pages += 1
            else:
                unmarked_empty += 1

        if page_count > 0 and len(page_nums) < page_count:
            missing_nums = sorted(set(range(1, page_count + 1)) - page_nums)
            preview = ",".join(str(x) for x in missing_nums[:15])
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "error", "issue_type": "missing_page_records", "details": f"{len(missing_nums)} missing: {preview}"})
        if unmarked_empty > 0:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "warning", "issue_type": "empty_unmarked_pages", "details": f"{unmarked_empty} empty pages without is_blank flag"})
        if ufffd_cnt > 0:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "error", "issue_type": "replacement_char", "details": f"{ufffd_cnt} U+FFFD chars"})
        if deva_cnt > 0:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "error", "issue_type": "devanagari_text", "details": f"{deva_cnt} pages contain Devanagari"})
        if fence_cnt > 0:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "warning", "issue_type": "markdown_code_fence", "details": f"{fence_cnt} pages contain ```"})
        if wm_cnt > 0:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "warning", "issue_type": "watermark_remaining", "details": f"{wm_cnt} pages contain scan watermark"})
        if len(toc) == 0:
            issues.append({"slug": slug, "batch_id": batch_id, "severity": "info", "issue_type": "no_toc", "details": "0 TOC entries"})

        title_ur, title_en = extract_text_pair(data, ("title_urdu", "title_ur"), ("title_english", "title_en"), data.get("title"))
        author_ur, author_en = extract_text_pair(data, ("author_urdu", "author_ur"), ("author_english", "author_en"), data.get("author"))
        entry = {
            "slug": slug,
            "batch_id": batch_id,
            "series": as_str(data.get("series")) or None,
            "vol_num": data.get("vol_num"),
            "title_urdu": title_ur,
            "title_english": title_en,
            "title_arabic": as_str(data.get("title_arabic")),
            "title_roman_urdu": as_str(data.get("title_roman_urdu")),
            "author_urdu": author_ur,
            "author_english": author_en,
            "publisher": as_str(data.get("publisher")),
            "category": as_str(data.get("category")),
            "language": as_str(data.get("language")) or "ur",
            "direction": as_str(data.get("direction")) or "rtl",
            "page_count": page_count,
            "text_pages_count": text_pages,
            "blank_pages_count": blank_pages,
            "webp_pages_count": webp_count,
            "text_char_count": total_chars,
            "toc_count": len(toc),
            "page_offset": data.get("page_offset"),
            "total_webp_bytes": webp_bytes,
            "total_webp_mb": round(webp_bytes / 1048576, 2),
            "has_cover": has_cover,
            "has_full_text": has_full_text,
            "has_all_webps": has_all_webps,
            "source_url": as_str(data.get("source_url")),
            "rel_dir": f"books/{slug}",
        }
        catalog_books.append(entry)

        for idx, t in enumerate(toc, 1):
            toc_index.append({
                "slug": slug,
                "batch_id": batch_id,
                "order": t.get("order", idx),
                "level": t.get("level", 1),
                "type": t.get("type", "chapter"),
                "title_urdu": t.get("title_urdu") or "",
                "title_english": t.get("title_english") or "",
                "title_arabic": t.get("title_arabic") or "",
                "title_roman_urdu": t.get("title_roman_urdu") or "",
                "printed_page": t.get("printed_page"),
                "pdf_page": t.get("pdf_page"),
                "image": t.get("image") or "",
            })

        bs = batch_stats[batch_id]
        bs["books"] += 1
        bs["pages"] += page_count
        bs["text_pages"] += text_pages
        bs["blank_pages"] += blank_pages
        bs["webp_files"] += webp_count
        bs["chars"] += total_chars
        bs["toc"] += len(toc)
        bs["webp_bytes"] += webp_bytes

        totals["books"] += 1
        totals["pages"] += page_count
        totals["text_pages"] += text_pages
        totals["blank_pages"] += blank_pages
        totals["webp_files"] += webp_count
        totals["chars"] += total_chars
        totals["toc"] += len(toc)
        totals["webp_bytes"] += webp_bytes
        totals["ufffd"] += ufffd_cnt
        totals["devanagari_pages"] += deva_cnt
        totals["fence_pages"] += fence_cnt
        totals["watermark_pages"] += wm_cnt
        totals["unmarked_empty_pages"] += unmarked_empty

    exclusions = load_batch_exclusions()
    now_iso = datetime.now(timezone.utc).isoformat()

    unified_catalog = {
        "schema_version": "2.0",
        "generated_at": now_iso,
        "total_books": totals["books"],
        "total_pages": totals["pages"],
        "total_text_pages": totals["text_pages"],
        "total_blank_pages": totals["blank_pages"],
        "total_webp_files": totals["webp_files"],
        "total_text_chars": totals["chars"],
        "total_toc_entries": totals["toc"],
        "total_webp_gb": round(totals["webp_bytes"] / (1024 ** 3), 2),
        "total_excluded_logged": len(exclusions),
        "batches": {
            bid: {
                **BATCH_META.get(bid, {}),
                **batch_stats.get(bid, {}),
            }
            for bid in sorted(set(BATCH_META.keys()) | set(batch_stats.keys()))
        },
        "books": catalog_books,
    }
    (MAKTABA / "catalog.json").write_text(json.dumps(unified_catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    (MAKTABA / "toc_index.json").write_text(json.dumps(toc_index, ensure_ascii=False), encoding="utf-8")
    (MAKTABA / "excluded_log.json").write_text(json.dumps(exclusions, ensure_ascii=False, indent=2), encoding="utf-8")

    issue_summary = Counter((i["severity"], i["issue_type"]) for i in issues)
    report = {
        "generated_at": now_iso,
        "elapsed_sec": round(time.time() - t0, 1),
        "totals": dict(totals),
        "total_excluded_logged": len(exclusions),
        "issue_counts": {f"{s}:{t}": c for (s, t), c in sorted(issue_summary.items())},
        "batch_stats": {k: dict(v) for k, v in sorted(batch_stats.items())},
        "issues": issues,
    }
    (REPORTS / "audit_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Audit complete in {report['elapsed_sec']}s")
    print(f"Books: {totals['books']} | Pages: {totals['pages']:,} | Text: {totals['text_pages']:,} | Blank: {totals['blank_pages']:,} | WebPs: {totals['webp_files']:,} ({totals['webp_bytes']/1024**3:.2f} GB) | Chars: {totals['chars']:,} | TOC: {totals['toc']:,}")
    print(f"Excluded logged: {len(exclusions)}")
    print("Issues summary:")
    for k, v in sorted(report["issue_counts"].items()):
        print(f"  {k:35s}: {v}")

if __name__ == "__main__":
    main()
