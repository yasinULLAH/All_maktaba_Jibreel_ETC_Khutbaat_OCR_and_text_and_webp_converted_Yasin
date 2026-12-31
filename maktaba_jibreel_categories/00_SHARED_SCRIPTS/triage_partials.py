import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

MJ_ROOT = Path(r"C:\phpserver\www\Maktaba Jibreel Andriod Version With Books and info")
BASE_OUT = Path(__file__).resolve().parent.parent
AUDIT_PATH = Path(r"C:\Users\Yasin\.gemini\antigravity-cli\brain\cfd17cf6-88b7-4c4f-a89b-c56b0a7a6a7c\scratch\mj_audit.json")
TRIAGE_OUT = BASE_OUT / "00_PARTIAL_TRIAGE_REPORT.json"

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
URDU_SPECIFIC_RE = re.compile(r"[ٹڈڑںےہپچژگک]")
ARABIC_DIACRITIC_RE = re.compile(r"[\u064b-\u0652\u0670]")
AYAH_NUM_RE = re.compile(r"\(\s*[0-9٠-٩۰-۹]{1,3}\s*\)")

def strip_tags(text):
    if not text:
        return ""
    return WS_RE.sub(" ", TAG_RE.sub(" ", text)).strip()

def analyze_book(book):
    mp = MJ_ROOT / "books" / f"{book['id']}.mjbz"
    con = sqlite3.connect(f"file:{mp}?mode=ro", uri=True)
    cur = con.cursor()
    rows = cur.execute("SELECT PageNo, coalesce(ContentP, ContentF, '') FROM Content ORDER BY PageNo").fetchall()
    con.close()

    total_rows = len(rows)
    non_empty_clean = []
    first_nonempty = None
    last_nonempty = None
    urdu_pages = 0
    ayah_heavy_pages = 0
    long_prose_pages = 0
    clean_char_sum = 0

    for pno, raw in rows:
        txt = strip_tags(raw)
        if not txt:
            continue
        l = len(txt)
        clean_char_sum += l
        if first_nonempty is None:
            first_nonempty = pno
        last_nonempty = pno
        if l >= 350:
            long_prose_pages += 1
        urdu_hits = len(URDU_SPECIFIC_RE.findall(txt))
        if urdu_hits >= 5:
            urdu_pages += 1
        diac_ratio = len(ARABIC_DIACRITIC_RE.findall(txt)) / max(l, 1)
        ayah_hits = len(AYAH_NUM_RE.findall(txt))
        if ayah_hits >= 2 and urdu_hits < 3 and l < 1200:
            ayah_heavy_pages += 1
        elif diac_ratio > 0.08 and urdu_hits < 3 and book["top_category"] == "قرآن کریم":
            ayah_heavy_pages += 1
        non_empty_clean.append((pno, l, txt[:140]))

    ne = len(non_empty_clean)
    pc = max(book["page_count"], total_rows, 1)
    clean_avg = clean_char_sum / ne if ne else 0
    cov = ne / pc
    urdu_ratio = urdu_pages / ne if ne else 0
    ayah_ratio = ayah_heavy_pages / ne if ne else 0
    prose_ratio = long_prose_pages / ne if ne else 0
    is_unicode_tagged = "یونیکوڈ" in book["title"] or "غیر موافق" in book["category"]
    span_ratio = ((last_nonempty - first_nonempty + 1) / pc) if (first_nonempty is not None and last_nonempty is not None) else 0

    if ne == 0 or clean_char_sum < 5000:
        route = "ocr"
        reason = "insufficient_clean_text"
    elif book["top_category"] == "قرآن کریم" and ayah_ratio >= 0.35 and urdu_ratio < 0.25:
        route = "ocr"
        reason = "quran_ayah_only_no_tafsir"
    elif book["top_category"] == "قرآن کریم" and clean_avg < 450 and cov < 0.85:
        route = "ocr"
        reason = "quran_sparse_or_ayah_only"
    elif is_unicode_tagged and clean_avg >= 500 and ne >= 25:
        route = "unicode_local"
        reason = "unicode_edition_unaligned_pages"
    elif clean_avg >= 1000 and cov >= 0.45 and span_ratio >= 0.65:
        route = "unicode_local"
        reason = "high_density_full_prose"
    elif clean_avg >= 600 and cov >= 0.60 and prose_ratio >= 0.60:
        route = "unicode_local"
        reason = "moderate_coverage_complete_prose"
    elif book["top_category"] == "الكتب العربية" and clean_avg >= 900 and cov >= 0.45:
        route = "unicode_local"
        reason = "arabic_shamela_high_density"
    elif book["top_category"] == "درس نظامی" and clean_avg >= 900 and cov >= 0.50:
        route = "unicode_local"
        reason = "dars_high_density_prose"
    else:
        route = "ocr"
        reason = "incomplete_or_sparse_text"

    return {
        "id": book["id"],
        "title": book["title"],
        "author": book["author"],
        "top_category": book["top_category"],
        "category": book["category"],
        "language": book["language"],
        "page_count": book["page_count"],
        "non_empty_pages": ne,
        "clean_chars": clean_char_sum,
        "clean_avg_per_nonempty": round(clean_avg, 1),
        "coverage_ratio": round(cov, 3),
        "span_ratio": round(span_ratio, 3),
        "first_nonempty_page": first_nonempty,
        "last_nonempty_page": last_nonempty,
        "urdu_ratio": round(urdu_ratio, 3),
        "ayah_only_ratio": round(ayah_ratio, 3),
        "prose_ratio": round(prose_ratio, 3),
        "pdf_filename": book["pdf_filename"],
        "is_unicode_tagged": is_unicode_tagged,
        "route": route,
        "reason": reason,
        "sample_snippet": non_empty_clean[min(len(non_empty_clean)//3, len(non_empty_clean)-1)][2] if non_empty_clean else "",
    }

def main():
    BASE_OUT.mkdir(parents=True, exist_ok=True)
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    partials = [b for b in audit["books"] if not b["khutbat_overlap"] and b["status"] == "partial_unicode"]
    results = [analyze_book(b) for b in partials]
    route_counts = Counter(r["route"] for r in results)
    reason_counts = Counter(r["reason"] for r in results)
    by_cat = Counter((r["top_category"], r["route"]) for r in results)

    report = {
        "total_partials": len(results),
        "route_counts": dict(route_counts),
        "reason_counts": dict(reason_counts),
        "items": results,
    }
    TRIAGE_OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Triaged {len(results)} partial books:")
    print(f"  Routes: {dict(route_counts)}")
    print(f"  Reasons: {dict(reason_counts)}")
    print("  By category:")
    for (cat, rt), cnt in sorted(by_cat.items()):
        print(f"    {cat} -> {rt}: {cnt}")
    print("\nPromoted to unicode_local:")
    for r in results:
        if r["route"] == "unicode_local":
            print(f"  {r['id']} | {r['top_category']} | ne={r['non_empty_pages']}/{r['page_count']} cov={r['coverage_ratio']} avg={r['clean_avg_per_nonempty']} | {r['reason']} | {r['title'][:45]}")
    print("\nRouted to ocr (sample 15):")
    ocr_items = [r for r in results if r["route"] == "ocr"]
    for r in ocr_items[:15]:
        print(f"  {r['id']} | {r['top_category']} | ne={r['non_empty_pages']}/{r['page_count']} cov={r['coverage_ratio']} avg={r['clean_avg_per_nonempty']} ayah={r['ayah_only_ratio']} urdu={r['urdu_ratio']} | {r['reason']} | {r['title'][:40]}")

if __name__ == "__main__":
    main()
