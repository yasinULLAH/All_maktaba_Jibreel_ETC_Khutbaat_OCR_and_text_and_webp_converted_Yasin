import argparse
import json
import re
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def safe_extract_member(zf, member, target_root):
    rel = member.filename.replace("\\", "/")
    if rel.startswith("/") or ".." in Path(rel).parts:
        return None
    parts = Path(rel).parts
    if not parts:
        return None
    dest = (target_root / Path(*parts)).resolve()
    if not str(dest).startswith(str(target_root.resolve())):
        return None
    if member.is_dir():
        dest.mkdir(parents=True, exist_ok=True)
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zf.open(member) as src, dest.open("wb") as out:
        out.write(src.read())
    return dest

def route_book_rel(rel_path):
    p = rel_path.replace("\\", "/").lstrip("./")
    if p.startswith("partial_recovered/"):
        return "partial", p
    m = re.search(r"(?:^|/)books/([^/]+/.+)$", p)
    if m:
        return "book", m.group(1)
    if p.endswith("_catalog.json") or p.endswith("_toc.json") or p.endswith("account_manifest.json"):
        return "meta", Path(p).name
    return "skip", p

def extract_category_results(cat_slug):
    cat_dir = BASE_DIR / cat_slug
    results_dir = cat_dir / "results"
    maktaba_dir = cat_dir / "maktaba"
    books_root = maktaba_dir / "books"
    meta_root = maktaba_dir / "catalogs_by_batch"
    partial_root = maktaba_dir / "partial_recovered"
    for d in (books_root, meta_root, partial_root):
        d.mkdir(parents=True, exist_ok=True)

    zips = sorted(results_dir.glob("*.zip"))
    if not zips:
        print(f"[{cat_slug}] No ZIP files in {results_dir}")
        return

    extracted_files = 0
    touched_books = set()
    meta_saved = 0
    for zp in zips:
        print(f"[{cat_slug}] Processing {zp.name}")
        with zipfile.ZipFile(zp, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                print(f"  ERROR: corrupt member {bad} in {zp.name}, skipping")
                continue
            for member in zf.infolist():
                if member.is_dir():
                    continue
                kind, sub = route_book_rel(member.filename)
                if kind == "book":
                    rel_parts = Path(sub).parts
                    if rel_parts:
                        touched_books.add(rel_parts[0])
                    dest = (books_root / sub).resolve()
                    if not str(dest).startswith(str(books_root.resolve())):
                        continue
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(member) as src, dest.open("wb") as out:
                        out.write(src.read())
                    extracted_files += 1
                elif kind == "meta":
                    dest = (meta_root / f"{zp.stem}__{sub}").resolve()
                    if not str(dest).startswith(str(meta_root.resolve())):
                        continue
                    with zf.open(member) as src, dest.open("wb") as out:
                        out.write(src.read())
                    meta_saved += 1
                elif kind == "partial":
                    dest = (partial_root / sub.replace("partial_recovered/", "", 1)).resolve()
                    if not str(dest).startswith(str(partial_root.resolve())):
                        continue
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(member) as src, dest.open("wb") as out:
                        out.write(src.read())
                    extracted_files += 1

    print(f"[{cat_slug}] DONE: {len(zips)} ZIP(s) | {extracted_files:,} files extracted | {len(touched_books)} books touched | {meta_saved} batch meta files")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--category", required=True)
    args = parser.parse_args()
    extract_category_results(args.category)

if __name__ == "__main__":
    main()
