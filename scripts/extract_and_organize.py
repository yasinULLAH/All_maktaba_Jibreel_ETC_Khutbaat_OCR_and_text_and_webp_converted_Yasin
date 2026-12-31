import io
import json
import os
import shutil
import sys
import time
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RESULTS = BASE / "results"
MAKTABA = BASE / "maktaba"
BOOKS_DIR = MAKTABA / "books"
BATCH_CATS = MAKTABA / "catalogs_by_batch"
EXTRA_DIR = MAKTABA / "extra_sources"
PZ_MAKTABA = Path(r"C:\phpserver\www\PeerZulfiqarSB\maktaba")

def ensure_dirs():
    for d in (BOOKS_DIR, BATCH_CATS, EXTRA_DIR):
        d.mkdir(parents=True, exist_ok=True)

def safe_extract_zip_obj(zf, dest_root, skip_prefixes=(), allow_single_file=None, batch_tag=None, extracted_slugs=None):
    extracted = 0
    for info in zf.infolist():
        if info.is_dir():
            continue
        name = info.filename.replace("\\", "/").lstrip("/")
        if ".." in name.split("/"):
            continue
        if any(name.startswith(p) for p in skip_prefixes):
            continue
        if name.startswith("books/"):
            parts = name.split("/", 2)
            if len(parts) < 3:
                continue
            slug = parts[1]
            if extracted_slugs is not None:
                extracted_slugs.add(slug)
            target = dest_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.stat().st_size == info.file_size and info.file_size > 0:
                continue
            with zf.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
            extracted += 1
        elif allow_single_file and allow_single_file(name):
            fn = os.path.basename(name)
            if fn in ("catalog.json", "account_manifest.json", "toc.json") and batch_tag:
                fn = f"{batch_tag}_{fn}"
            target = BATCH_CATS / fn
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, length=256 * 1024)
            extracted += 1
    return extracted

def copy_peerzulfiqar(registry):
    if not PZ_MAKTABA.exists():
        print("PeerZulfiqarSB maktaba not found, skipping.")
        return
    t0 = time.time()
    pz_books = PZ_MAKTABA / "books"
    copied_books = 0
    copied_files = 0
    for book_dir in sorted(pz_books.iterdir()):
        if not book_dir.is_dir():
            continue
        slug = book_dir.name
        dst_dir = BOOKS_DIR / slug
        for root, _, files in os.walk(book_dir):
            rel = os.path.relpath(root, book_dir)
            out_dir = dst_dir if rel == "." else dst_dir / rel
            out_dir.mkdir(parents=True, exist_ok=True)
            for fn in files:
                src = Path(root) / fn
                dst = out_dir / fn
                if dst.exists() and dst.stat().st_size == src.stat().st_size:
                    continue
                shutil.copy2(src, dst)
                copied_files += 1
        registry[slug] = "peerzulfiqar_90"
        copied_books += 1
    for fn in ("catalog.json", "toc_index.json"):
        src = PZ_MAKTABA / fn
        if src.exists():
            shutil.copy2(src, BATCH_CATS / f"peerzulfiqar_90_{fn}")
    for fn in ("extra_toc_index.json", "search_synonyms.json"):
        src = PZ_MAKTABA / fn
        if src.exists():
            shutil.copy2(src, EXTRA_DIR / fn)
    print(f"[peerzulfiqar_90] synced {copied_books} books ({copied_files} new files) in {time.time()-t0:.1f}s")

def is_meta_json(name):
    low = name.lower()
    if "/" in name:
        return False
    return low.endswith(".json") and any(k in low for k in ("catalog", "toc", "manifest"))

def extract_standard_zips(registry):
    std_files = sorted(f for f in RESULTS.iterdir() if f.is_file() and f.suffix.lower() == ".zip" and f.name.startswith("books_wave"))
    for p in std_files:
        parts = p.name.split("_")
        batch_tag = "_".join(parts[1:4])
        t0 = time.time()
        slugs = set()
        with zipfile.ZipFile(p) as zf:
            cnt = safe_extract_zip_obj(zf, MAKTABA, allow_single_file=is_meta_json, batch_tag=batch_tag, extracted_slugs=slugs)
        for s in slugs:
            registry[s] = batch_tag
        print(f"[STD {batch_tag}] {p.name}: {cnt} files written, {len(slugs)} books in {time.time()-t0:.1f}s")

def extract_bundle_nested(bundle_path, batch_matcher, registry, skip_batches=()):
    t0 = time.time()
    total_files = 0
    total_nested = 0
    print(f"\n[BUNDLE] Opening {bundle_path.name}")
    with zipfile.ZipFile(bundle_path) as oz:
        for info in sorted(oz.infolist(), key=lambda x: x.filename):
            if info.is_dir():
                continue
            fn = info.filename.replace("\\", "/")
            if fn.endswith(".json") and ("manifest" in fn.lower() or "catalog" in fn.lower()):
                tag = batch_matcher(fn)
                if tag and tag not in skip_batches:
                    out_fn = f"{tag}_{os.path.basename(fn)}" if not os.path.basename(fn).startswith(tag) else os.path.basename(fn)
                    with oz.open(info) as src, open(BATCH_CATS / out_fn, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    total_files += 1
                continue
            if not fn.lower().endswith(".zip"):
                continue
            tag = batch_matcher(fn)
            if not tag:
                continue
            is_skipped = tag in skip_batches
            if is_skipped and "toc" not in fn.lower() and "catalog" not in fn.lower():
                continue
            data = oz.read(info)
            slugs = set()
            with zipfile.ZipFile(io.BytesIO(data)) as iz:
                if is_skipped:
                    cnt = 0
                    for iinfo in iz.infolist():
                        if iinfo.is_dir():
                            continue
                        iname = iinfo.filename.replace("\\", "/").lstrip("/")
                        if is_meta_json(iname):
                            out_fn = os.path.basename(iname)
                            if out_fn in ("catalog.json", "account_manifest.json", "toc.json"):
                                out_fn = f"{tag}_{out_fn}"
                            dst = BATCH_CATS / out_fn
                            if not dst.exists():
                                with iz.open(iinfo) as src, open(dst, "wb") as out:
                                    shutil.copyfileobj(src, out)
                                cnt += 1
                else:
                    cnt = safe_extract_zip_obj(iz, MAKTABA, allow_single_file=is_meta_json, batch_tag=tag, extracted_slugs=slugs)
            for s in slugs:
                registry[s] = tag
            total_files += cnt
            total_nested += 1
            if total_nested % 50 == 0:
                print(f"  ... {total_nested} nested zips processed ({total_files} files written)")
    print(f"[BUNDLE DONE] {bundle_path.name}: {total_nested} nested zips, {total_files} files written in {time.time()-t0:.1f}s")

def match_w02a4(fn):
    return "wave02_account_4"

def match_w02a3(fn):
    return "wave02_account_3"

def match_w04a2(fn):
    return "wave04_account_2"

def match_w01_w03_archive(fn):
    if "Wave 01" in fn or "wave01_account_4" in fn:
        return "wave01_account_4"
    if "Wave 03" in fn or "wave03_account_4" in fn:
        return "wave03_account_4"
    return None

def match_mega_2_to_4(fn):
    if "Wave 02 (Account 2)" in fn or "wave02_account_2" in fn:
        return "wave02_account_2"
    if "Wave 03 (Account 1)" in fn or "wave03_account_1" in fn:
        return "wave03_account_1"
    if "Wave 04 (Account 1)" in fn or "wave04_account_1" in fn:
        return "wave04_account_1"
    return None

def match_w03a2(fn):
    return "wave03_account_2"

def match_w04a3(fn):
    return "wave04_account_3"

def match_w04a4(fn):
    return "wave04_account_4"

def main():
    ensure_dirs()
    only_results = "--only-results" in sys.argv
    reg_path = MAKTABA / "batch_registry.json"
    registry = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {}

    if not only_results:
        copy_peerzulfiqar(registry)
    extract_standard_zips(registry)

    bundle_specs = [
        ("Copy of Maktaba v2.0 - Wave 02 Account 4", match_w02a4, ()),
        ("Maktaba v2.0 - Wave 02 Account 3", match_w02a3, ()),
        ("Maktaba v2.0 - Wave 04 Account 2", match_w04a2, ()),
        ("Maktaba v2.0 Archive (Waves 01 & 03)", match_w01_w03_archive, ("wave01_account_4",)),
        ("Copy of Maktaba v2.0 \u2014 Urdu Islamic Library", match_mega_2_to_4, ("wave02_account_2", "wave03_account_1")),
        ("Maktaba_v2_WAVE03_ACCOUNT_2", match_w03a2, ()),
        ("Maktaba v2.0 \u2014 Wave 04 Account 3", match_w04a3, ()),
        ("Maktaba v2.0 - Wave 04 Account 4", match_w04a4, ()),
    ]

    for prefix, matcher, skips in bundle_specs:
        matches = [f for f in RESULTS.iterdir() if f.is_file() and f.suffix.lower() == ".zip" and f.name.startswith(prefix)]
        for mp in matches:
            extract_bundle_nested(mp, matcher, registry, skip_batches=skips)

    reg_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    from collections import Counter
    counts = Counter(registry.values())
    print("\n=== EXTRACTION SUMMARY BY BATCH ===")
    for k in sorted(counts):
        print(f"  {k:20s}: {counts[k]:4d} books")
    print(f"  {'TOTAL':20s}: {sum(counts.values()):4d} books")

if __name__ == "__main__":
    main()
