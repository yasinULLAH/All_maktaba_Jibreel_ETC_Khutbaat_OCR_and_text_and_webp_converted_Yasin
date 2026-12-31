import io
import json
import os
import shutil
import time
import zipfile
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RESULTS = BASE / "results"
MAKTABA = BASE / "maktaba"
BOOKS_DIR = MAKTABA / "books"
REM_ARCHIVE = MAKTABA / "remediation_archive"

SLUG_ALIASES = {
    "malfoozat-e-hakeem-ul-ummat-vol-27-28": "malfoozat-e-hakeem-ul-ummat-27-28",
}

def page_num_of(p):
    for k in ("page_number", "page", "pdf_page"):
        v = p.get(k)
        if v is not None:
            return int(v)
    return None

def rebuild_full_text(book_dir, data):
    lines = []
    title = data.get("title_urdu") or data.get("title_english") or book_dir.name
    lines.append(f"=== {title} ===\n")
    for p in sorted(data.get("pages", []), key=lambda x: page_num_of(x) or 0):
        pn = page_num_of(p)
        pp = p.get("printed_page")
        hdr = f"\n--- PAGE {pn}" + (f" (printed {pp})" if pp is not None else "") + " ---\n"
        lines.append(hdr)
        lines.append((p.get("text") or "").rstrip() + "\n")
    (book_dir / "full_text.txt").write_text("".join(lines), encoding="utf-8")

def apply_patches(patch_zf):
    REM_ARCHIVE.mkdir(parents=True, exist_ok=True)
    for n in patch_zf.namelist():
        if n.endswith("/") or n.startswith("section_b_ocr_patches/") or n.startswith("section_c_tocs/"):
            continue
        dst = REM_ARCHIVE / n
        dst.parent.mkdir(parents=True, exist_ok=True)
        with patch_zf.open(n) as src, open(dst, "wb") as out:
            shutil.copyfileobj(src, out)

    by_slug = defaultdict(list)
    raw = patch_zf.read("section_b_ocr_patches/all_section_b_patches.jsonl").decode("utf-8")
    for line in raw.splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        slug = SLUG_ALIASES.get(rec.get("slug", ""), rec.get("slug", ""))
        if slug:
            by_slug[slug].append(rec)

    books_modified = 0
    text_filled = 0
    blanks_marked = 0
    skipped_existing = 0
    skipped_blocked = 0

    for slug, recs in sorted(by_slug.items()):
        bdir = BOOKS_DIR / slug
        bj = bdir / "book.json"
        if not bj.exists():
            continue
        data = json.loads(bj.read_text(encoding="utf-8"))
        pages = data.get("pages", [])
        idx_by_pn = {}
        for i, p in enumerate(pages):
            pn = page_num_of(p)
            if pn is not None:
                idx_by_pn[pn] = i

        changed = False
        for rec in recs:
            status = rec.get("status") or ""
            pn = int(rec.get("page"))
            if pn not in idx_by_pn:
                continue
            p = pages[idx_by_pn[pn]]
            cur_txt = (p.get("text") or "").strip()
            if status == "ok":
                new_txt = (rec.get("text") or "").strip()
                if not new_txt:
                    continue
                if cur_txt:
                    skipped_existing += 1
                    continue
                p["text"] = rec["text"]
                p["is_blank"] = False
                p["text_source"] = "vision_unicode"
                p.pop("blank_reason", None)
                text_filled += 1
                changed = True
            elif status == "blank" and rec.get("is_blank"):
                if cur_txt:
                    skipped_existing += 1
                    continue
                if not p.get("is_blank"):
                    p["is_blank"] = True
                    p["blank_reason"] = rec.get("blank_reason") or "Publisher blank page (0 body pixels)"
                    blanks_marked += 1
                    changed = True
            elif status == "blocked_copyright_filter":
                skipped_blocked += 1

        if changed:
            text_pages = sum(1 for p in pages if (p.get("text") or "").strip())
            total_chars = sum(len(p.get("text") or "") for p in pages if (p.get("text") or "").strip())
            data["text_pages_count"] = text_pages
            data["text_char_count"] = total_chars
            bj.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            rebuild_full_text(bdir, data)
            books_modified += 1

    print(f"[SECTION B] books_modified={books_modified}, text_filled={text_filled}, blanks_marked={blanks_marked}, skipped_existing={skipped_existing}, blocked={skipped_blocked}")

    toc_books = 0
    toc_entries_added = 0
    for n in sorted(patch_zf.namelist()):
        if not (n.startswith("section_c_tocs/") and n.endswith("/toc.json")):
            continue
        slug = n.split("/")[1]
        bdir = BOOKS_DIR / slug
        bj = bdir / "book.json"
        if not bj.exists():
            continue
        tdata = json.loads(patch_zf.read(n).decode("utf-8"))
        entries = tdata.get("toc", tdata) if isinstance(tdata, dict) else tdata
        if not entries:
            continue
        data = json.loads(bj.read_text(encoding="utf-8"))
        if data.get("toc"):
            continue
        norm_toc = []
        for idx, t in enumerate(entries, 1):
            row = dict(t)
            row.setdefault("id", f"{slug}-toc-{idx:03d}")
            row.setdefault("order", idx)
            norm_toc.append(row)
        data["toc"] = norm_toc
        data["toc_count"] = len(norm_toc)
        if isinstance(tdata, dict) and tdata.get("page_offset") is not None and data.get("page_offset") is None:
            data["page_offset"] = tdata["page_offset"]
        bj.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        toc_books += 1
        toc_entries_added += len(norm_toc)
    print(f"[SECTION C] toc_books={toc_books}, toc_entries_added={toc_entries_added}")

def apply_section_d_webps(outer_zf, patch_zf):
    dm = json.loads(patch_zf.read("section_d_webps_manifest.json").decode("utf-8"))
    allowed_map = {}
    mismatch_slugs = set()
    for arch in dm.get("archives", []):
        for b in arch.get("books", []):
            src_slug = b["slug"]
            rem_pages = int(b["pages"])
            target_slug = SLUG_ALIASES.get(src_slug, src_slug)
            bj = BOOKS_DIR / target_slug / "book.json"
            if not bj.exists():
                mismatch_slugs.add(src_slug)
                continue
            d = json.loads(bj.read_text(encoding="utf-8"))
            ex_pages = int(d.get("page_count") or d.get("total_pages") or len(d.get("pages", [])))
            pd = BOOKS_DIR / target_slug / "pages"
            has_w = len(list(pd.glob("*.webp"))) if pd.exists() else 0
            if ex_pages != rem_pages:
                mismatch_slugs.add(src_slug)
                continue
            if has_w >= ex_pages:
                continue
            allowed_map[src_slug] = target_slug

    print(f"[SECTION D] matched_to_merge={len(allowed_map)} books, archived_mismatch={sorted(mismatch_slugs)}")

    written_main = 0
    written_archive = 0
    chunk_entries = sorted(n for n in outer_zf.namelist() if n.endswith(".zip") and "remediation_webps_chunk_" in n)
    for idx, cname in enumerate(chunk_entries, 1):
        with zipfile.ZipFile(io.BytesIO(outer_zf.read(cname))) as cz:
            for info in cz.infolist():
                if info.is_dir():
                    continue
                parts = info.filename.replace("\\", "/").lstrip("/").split("/", 2)
                if len(parts) < 3:
                    continue
                src_slug = parts[1]
                rel = parts[2]
                if src_slug in allowed_map:
                    dst = BOOKS_DIR / allowed_map[src_slug] / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    if dst.exists() and dst.stat().st_size == info.file_size and info.file_size > 0:
                        continue
                    with cz.open(info) as src, open(dst, "wb") as out:
                        shutil.copyfileobj(src, out, length=512 * 1024)
                    written_main += 1
                elif src_slug in mismatch_slugs:
                    dst = REM_ARCHIVE / "webps_edition_mismatch" / src_slug / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    if dst.exists() and dst.stat().st_size == info.file_size and info.file_size > 0:
                        continue
                    with cz.open(info) as src, open(dst, "wb") as out:
                        shutil.copyfileobj(src, out, length=512 * 1024)
                    written_archive += 1
        if idx % 60 == 0:
            print(f"  ... {idx}/{len(chunk_entries)} chunks processed (main={written_main}, archived={written_archive})")

    print(f"[SECTION D DONE] written_main={written_main} files, written_archive={written_archive} files")

def main():
    t0 = time.time()
    matches = sorted(RESULTS.glob("*Remediation*.zip"))
    if not matches:
        raise FileNotFoundError("No remediation ZIP found in results/")
    zp = matches[0]
    print(f"Opening {zp.name}")
    with zipfile.ZipFile(zp) as oz:
        pe = [n for n in oz.namelist() if n.endswith("remediation_patch_text_and_json.zip")][0]
        patch_bytes = oz.read(pe)
        with zipfile.ZipFile(io.BytesIO(patch_bytes)) as pz:
            apply_patches(pz)
            apply_section_d_webps(oz, pz)
    print(f"Remediation applied cleanly in {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
