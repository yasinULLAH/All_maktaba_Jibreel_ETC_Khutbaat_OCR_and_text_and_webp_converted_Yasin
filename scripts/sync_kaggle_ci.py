import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {".git", ".github", "__pycache__", "results", "node_modules", ".venv", "venv"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".tmp", ".crdownload", ".part", ".log", ".sqlite", ".sqlite-wal", ".sqlite-shm"}
EXCLUDE_NAMES = {"Thumbs.db", ".DS_Store"}
KAGGLE_MAX_BYTES = 90 * 1024 * 1024 * 1024

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def should_skip(path):
    if path.name in EXCLUDE_NAMES or path.suffix.lower() in EXCLUDE_EXTS:
        return True
    for part in path.parts:
        if part in EXCLUDE_DIRS:
            return True
    return False

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def collect_files(paths):
    items = []
    seen = set()
    for p in paths:
        full = BASE / p
        if not full.exists():
            continue
        if full.is_file():
            rel = full.relative_to(BASE)
            if not should_skip(rel) and str(rel) not in seen:
                seen.add(str(rel))
                items.append((rel.as_posix(), full))
        else:
            for f in sorted(full.rglob("*")):
                if not f.is_file():
                    continue
                rel = f.relative_to(BASE)
                if should_skip(rel):
                    continue
                if "pages" in rel.parts and f.suffix.lower() in (".webp", ".jpg", ".jpeg", ".png"):
                    continue
                k = rel.as_posix()
                if k not in seen:
                    seen.add(k)
                    items.append((k, f))
    items.sort(key=lambda x: x[0])
    return items

def fingerprint_items(items):
    h = hashlib.sha256()
    total_bytes = 0
    for rel, full in items:
        st = full.stat()
        total_bytes += st.st_size
        h.update(f"{rel}|{st.st_size}|{sha256_file(full)}\n".encode("utf-8"))
    return h.hexdigest(), total_bytes

def build_bundle_zip(items, zip_path):
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zf:
        for rel, full in items:
            if full.suffix.lower() in (".webp", ".zip", ".7z", ".png", ".jpg", ".jpeg"):
                zf.write(full, arcname=rel, compress_type=zipfile.ZIP_STORED)
            else:
                zf.write(full, arcname=rel, compress_type=zipfile.ZIP_DEFLATED)
    sz = zip_path.stat().st_size
    print(f"  PACKED {zip_path.name}: {len(items):,} files -> {sz/1024/1024:.2f} MiB in {time.time()-t0:.1f}s", flush=True)
    return sz

def fetch_existing_state(dataset_id, tmpdir):
    out_dir = tmpdir / "prev_state"
    out_dir.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(
        ["kaggle", "datasets", "download", "-d", dataset_id, "-f", "kaggle_sync_state.json", "-p", str(out_dir), "--unzip", "-q"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    sf = out_dir / "kaggle_sync_state.json"
    if p.returncode == 0 and sf.exists():
        try:
            return json.loads(sf.read_text(encoding="utf-8")), True
        except Exception:
            return {"schema_version": "2.0", "items": {}, "release_assets": {}}, True
    status = subprocess.run(
        ["kaggle", "datasets", "status", dataset_id],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return {"schema_version": "2.0", "items": {}, "release_assets": {}}, status.returncode == 0

def list_github_releases(repo, token):
    url = f"https://api.github.com/repos/{repo}/releases?per_page=100"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "maktaba-kaggle-sync"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))

def format_curl_progress(line):
    parts = line.split()
    if len(parts) < 12 or not parts[0].isdigit():
        return None
    pct = int(parts[0])
    return pct, f"    [{pct:3d}%] {parts[3]:>7s} / {parts[1]:<7s} | avg {parts[6]:>6s}/s cur {parts[11]:>6s}/s | spent {parts[9]} | ETA {parts[10]}"

def download_url_with_progress(url, dest_path, token):
    cmd = ["curl", "-L", "--fail", "-o", str(dest_path)]
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    cmd.append(url)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
    buf = bytearray()
    last_t = 0.0
    last_pct = -1
    while True:
        ch = proc.stderr.read(1)
        if not ch:
            break
        if ch in (b"\r", b"\n"):
            line = buf.decode("utf-8", errors="replace").strip()
            if line:
                parsed = format_curl_progress(line)
                if parsed:
                    pct, msg = parsed
                    now = time.time()
                    if now - last_t >= 10.0 or pct == 100 or pct - last_pct >= 5:
                        print(msg, flush=True)
                        last_t = now
                        last_pct = pct
            buf.clear()
        else:
            buf.extend(ch)
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"curl download failed (rc={proc.returncode}) for {url}")

def get_live_stats():
    main_stats = {
        "books": 0, "pages": 0, "text_pages": 0, "blank_pages": 0,
        "chars": 0, "toc_entries": 0, "webp_files": 0, "webp_gb": 0.0,
        "excluded_logged": 0, "ufffd": 0, "devanagari_pages": 0,
        "fence_pages": 0, "watermark_pages": 0,
    }
    audit_path = BASE / "reports" / "audit_report.json"
    if audit_path.exists():
        ar = json.loads(audit_path.read_text(encoding="utf-8"))
        t = ar.get("totals", {})
        main_stats.update({
            "books": int(t.get("books", 0)),
            "pages": int(t.get("pages", 0)),
            "text_pages": int(t.get("text_pages", 0)),
            "blank_pages": int(t.get("blank_pages", 0)),
            "chars": int(t.get("chars", 0)),
            "toc_entries": int(t.get("toc_entries", 0)),
            "webp_files": int(t.get("webp_files", 0)),
            "webp_gb": round(float(t.get("webp_bytes", 0)) / (1024 ** 3), 2),
            "excluded_logged": int(ar.get("total_excluded_logged", 0)),
            "ufffd": int(t.get("ufffd", 0)),
            "devanagari_pages": int(t.get("devanagari_pages", 0)),
            "fence_pages": int(t.get("fence_pages", 0)),
            "watermark_pages": int(t.get("watermark_pages", 0)),
        })
    mj_cats = {}
    mj_root = BASE / "maktaba_jibreel_categories"
    if mj_root.exists():
        for d in sorted(mj_root.iterdir()):
            if not d.is_dir() or not re.match(r"^\d{2}_", d.name) or d.name == "00_SHARED_SCRIPTS":
                continue
            ar_p = d / "reports" / "audit_report.json"
            cat_p = d / "maktaba" / "catalog.json"
            if ar_p.exists():
                t = json.loads(ar_p.read_text(encoding="utf-8")).get("totals", {})
                if t.get("books", 0):
                    mj_cats[d.name] = {
                        "books": int(t.get("books", 0)),
                        "pages": int(t.get("pages", 0)),
                        "chars": int(t.get("chars", 0)),
                        "toc_entries": int(t.get("toc_entries", 0)),
                    }
            elif cat_p.exists():
                c = json.loads(cat_p.read_text(encoding="utf-8"))
                nb = int(c.get("total_books", len(c.get("books", []))))
                if nb:
                    mj_cats[d.name] = {"books": nb, "pages": 0, "chars": 0, "toc_entries": 0}
    return main_stats, mj_cats

def build_readme(dataset_slug, main_stats, mj_cats, rel_count, rel_gib, repo_url):
    mj_rows = "\n".join(
        f"| `{k}` | {v['books']:,} | {v['pages']:,} | {v['chars']/1e6:.2f}M | {v['toc_entries']:,} |"
        for k, v in sorted(mj_cats.items())
    ) or "| *(expansion in progress)* | 0 | 0 | 0.00M | 0 |"

    return f"""# Maktaba v2.0 — Urdu & Arabic Islamic Digital Library (OCR Corpus)

A curated, schema-normalized **Urdu & Arabic Islamic digital library** digitized via multimodal vision OCR and verified local Unicode extraction, featuring page-level text, hierarchical **4-language Tables of Contents** (Urdu, English, Arabic, Roman Urdu), cover images, quality audit logs, and optional page-scan WebP archives.

- **Source Repository:** {repo_url}
- **Dataset ID:** `{dataset_slug}`
- **Last Synced:** `{now_iso()}`
- **Schema Version:** `2.0`

---

## Corpus Summary

| Metric | Main Maktaba (`maktaba/`) |
| :--- | ---: |
| **Volumes (Books)** | **{main_stats['books']:,}** |
| **Total Pages** | **{main_stats['pages']:,}** |
| **Text Pages** | **{main_stats['text_pages']:,}** |
| **Marked Blank Pages** | **{main_stats['blank_pages']:,}** |
| **Unicode Characters** | **{main_stats['chars']/1e6:.2f}M** ({main_stats['chars']:,}) |
| **Core 4-Language TOC Entries** | **{main_stats['toc_entries']:,}** |
| **Page WebPs (in GitHub Releases)** | **{main_stats['webp_files']:,}** ({main_stats['webp_gb']:.2f} GiB) |
| **Logged Exclusions** | **{main_stats['excluded_logged']:,}** |
| **Bundled Release Assets in This Version** | **{rel_count}** ({rel_gib:.2f} GiB) |

### Maktaba Jibreel Expansion Categories Included

| Category | Volumes | Pages | Characters | TOC Entries |
| :--- | ---: | ---: | ---: | ---: |
{mj_rows}

---

## Quality Guarantees

Automated auditing enforces strict text cleanliness across every volume:

| Check | Violations |
| :--- | ---: |
| Replacement characters (`U+FFFD`) | **{main_stats['ufffd']}** |
| Devanagari script leakage (`U+0900–U+097F`) | **{main_stats['devanagari_pages']}** |
| Markdown code fences (`` ``` ``) | **{main_stats['fence_pages']}** |
| Scan website watermarks | **{main_stats['watermark_pages']}** |

---

## Directory Structure

```text
├── README.md                              # This dataset card
├── manifest.json                          # Complete file inventory with byte sizes & SHA-256 checksums
├── kaggle_sync_state.json                 # Incremental sync state tracker
├── catalog/                               # Directly loadable (no unzip required)
│   ├── catalog.json                       # Unified master catalog of all extracted volumes
│   ├── toc_index.json                     # Unified 4-language hierarchical TOC index
│   ├── batch_registry.json                # Book slug -> source batch_id mapping
│   ├── excluded_log.json                  # Categorized exclusions & provenance notes
│   ├── audit_report.json                  # Latest integrity/quality audit report
│   ├── github_releases_progress.json      # Live WebP Release asset tracker & SHA-256 sums
│   ├── empty_pages_ranges.json            # Exact PDF page ranges of unmarked empty pages
│   ├── remain_acc5a_sources.json          # Bibliographic lookup metadata
│   └── extra_sources/
│       ├── extra_toc_index.json           # Supplemental headings
│       └── search_synonyms.json           # Urdu query expansion synonyms
├── books_by_batch/                        # Per-batch ZIPs (book.json, full_text.txt, pages_meta.json, cover.webp)
│   └── maktaba_books_<batch_id>.zip
├── maktaba_jibreel/                       # Expansion category ZIPs (catalog, TOC, book.json, full_text.txt, partials)
│   └── <category>_data.zip
└── releases/                              # Optional WebP page-scan ZIP archives synced from GitHub Releases
    └── <release_tag>/
```

---

## Book JSON Schema (`v2.0`)

Each volume inside `books_by_batch/*.zip` lives at `maktaba/books/<slug>/` with:
- `book.json` — metadata (`slug`, 4-language titles & authors, `honorific_status`, `page_count`, `toc`, and `pages[]` with `page_number`, `printed_page`, `is_blank`, and clean Unicode `text`)
- `full_text.txt` — plain UTF-8 page-marked text
- `pages_meta.json` — per-page image dimensions and byte sizes (when supplied)
- `cover.webp` — volume cover image

---

## Quickstart (Python)

```python
import json, zipfile
from pathlib import Path
import pandas as pd

root = Path("/kaggle/input/maktaba-islamic-library-urdu-arabic")

catalog = json.loads((root / "catalog" / "catalog.json").read_text(encoding="utf-8"))
books_df = pd.DataFrame(catalog["books"])
print(books_df[["slug", "title_urdu", "title_english", "page_count", "text_char_count"]].head())

toc = json.loads((root / "catalog" / "toc_index.json").read_text(encoding="utf-8"))
toc_df = pd.DataFrame(toc)
print("Total TOC rows:", len(toc_df))

with zipfile.ZipFile(root / "books_by_batch" / "maktaba_books_remain_acc5c.zip") as zf:
    book_files = [n for n in zf.namelist() if n.endswith("/book.json")]
    sample = json.loads(zf.read(book_files[0]).decode("utf-8"))
    print(sample["title_english"], "->", len(sample["pages"]), "pages")
```

---

## Scholarly & Domain Conventions

- **Honorific accuracy:** Traditional honorifics are preserved faithfully — `رحمۃ اللہ علیہ` / `Rahmatullahi Alayh` for deceased scholars and `حفظہ اللہ` / `Hafizahullah` for living scholars.
- **Unicode integrity:** Arabic/Urdu diacritics (harakaat) and authentic orthography are retained in `book.json` and `full_text.txt`.
- **Source attribution & licensing:** Shared for non-commercial scholarly research, digital humanities, and Urdu/Arabic NLP (`CC-BY-NC-4.0`). Original book copyrights remain with their respective authors and publishers.

---

## Citation

```bibtex
@dataset{{ullah_maktaba_v2,
  author    = {{Yasin Ullah}},
  title     = {{Maktaba v2.0: Urdu and Arabic Islamic Digital Library OCR Corpus}},
  year      = {{2026}},
  publisher = {{Kaggle}},
  url       = {{https://www.kaggle.com/datasets/{dataset_slug}}}
}}
```
"""

def build_raw_catalog_copies():
    copies = [
        ("catalog/catalog.json", BASE / "maktaba" / "catalog.json"),
        ("catalog/toc_index.json", BASE / "maktaba" / "toc_index.json"),
        ("catalog/batch_registry.json", BASE / "maktaba" / "batch_registry.json"),
        ("catalog/excluded_log.json", BASE / "maktaba" / "excluded_log.json"),
        ("catalog/audit_report.json", BASE / "reports" / "audit_report.json"),
        ("catalog/github_releases_progress.json", BASE / "reports" / "github_releases_progress.json"),
        ("catalog/empty_pages_ranges.json", BASE / "reports" / "empty_pages_ranges.json"),
        ("catalog/remain_acc5a_sources.json", BASE / "reports" / "remain_acc5a_sources.json"),
    ]
    extra_dir = BASE / "maktaba" / "extra_sources"
    if extra_dir.exists():
        for f in sorted(extra_dir.iterdir()):
            if f.is_file():
                copies.append((f"catalog/extra_sources/{f.name}", f))
    return [(rel, src) for rel, src in copies if src.exists()]

def build_bundle_specs():
    specs = []
    cb = collect_files(["maktaba/catalogs_by_batch"])
    if cb:
        specs.append(("catalog/catalogs_by_batch.zip", cb))

    reg_path = BASE / "maktaba" / "batch_registry.json"
    books_dir = BASE / "maktaba" / "books"
    if reg_path.exists() and books_dir.exists():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        by_batch = defaultdict(list)
        for d in sorted(books_dir.iterdir()):
            if d.is_dir():
                bid = reg.get(d.name, "unknown")
                by_batch[bid].append(f"maktaba/books/{d.name}")
        for bid in sorted(by_batch):
            items = collect_files(by_batch[bid])
            if items:
                specs.append((f"books_by_batch/maktaba_books_{bid}.zip", items))

    mj_root = BASE / "maktaba_jibreel_categories"
    if mj_root.exists():
        for cat_dir in sorted(mj_root.iterdir()):
            if cat_dir.is_dir() and re.match(r"^\d{2}_", cat_dir.name) and cat_dir.name != "00_SHARED_SCRIPTS":
                mk = cat_dir / "maktaba"
                if mk.exists():
                    items = collect_files([
                        f"maktaba_jibreel_categories/{cat_dir.name}/maktaba",
                        f"maktaba_jibreel_categories/{cat_dir.name}/reports",
                    ])
                    if items:
                        specs.append((f"maktaba_jibreel/{cat_dir.name}_data.zip", items))
    return specs

def run_kaggle_with_progress(cmd):
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
    buf = bytearray()
    last_t = 0.0
    while True:
        ch = proc.stdout.read(1)
        if not ch:
            break
        if ch in (b"\r", b"\n"):
            line = buf.decode("utf-8", errors="replace").strip()
            if line:
                now = time.time()
                if "%" in line:
                    if now - last_t >= 10.0 or "100%" in line:
                        print(f"    {line}", flush=True)
                        last_t = now
                else:
                    print(f"    {line}", flush=True)
            buf.clear()
        else:
            buf.extend(ch)
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"kaggle command failed (rc={proc.returncode}): {' '.join(cmd)}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-slug", default="yasinullah/maktaba-islamic-library-urdu-arabic")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "yasinULLAH/All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin"))
    parser.add_argument("--mode", choices=["incremental", "full"], default="incremental")
    parser.add_argument("--include-releases", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--version-notes", default="")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    repo_url = f"https://github.com/{args.repo}"
    print(f"=== Kaggle Sync | dataset={args.dataset_slug} | mode={args.mode} | include_releases={args.include_releases} | dry_run={args.dry_run} ===", flush=True)

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        state, exists = ({"schema_version": "2.0", "items": {}, "release_assets": {}}, False)
        if not args.dry_run:
            prev_state, exists = fetch_existing_state(args.dataset_slug, tmpdir)
            if args.mode == "incremental":
                state = prev_state
        state.setdefault("items", {})
        state.setdefault("release_assets", {})

        raw_copies = build_raw_catalog_copies()
        specs = build_bundle_specs()
        new_items_state = {}
        changed_count = 0

        for rel, src in raw_copies:
            fp = sha256_file(src)
            sz = src.stat().st_size
            prev = state["items"].get(rel, {})
            if args.mode == "full" or prev.get("fingerprint") != fp:
                changed_count += 1
                print(f"  CHANGED {rel} ({sz/1024/1024:.2f} MiB)", flush=True)
            else:
                print(f"  UNCHANGED {rel}", flush=True)
            new_items_state[rel] = {"fingerprint": fp, "bytes": sz}

        for rel, items in specs:
            fp, raw_bytes = fingerprint_items(items)
            prev = state["items"].get(rel, {})
            if args.mode == "full" or prev.get("fingerprint") != fp:
                changed_count += 1
                print(f"  CHANGED {rel} ({len(items):,} files, {raw_bytes/1024/1024:.1f} MiB raw)", flush=True)
            else:
                print(f"  UNCHANGED {rel} ({len(items):,} files)", flush=True)
            new_items_state[rel] = {"fingerprint": fp, "files": len(items), "raw_bytes": raw_bytes}

        rel_assets = []
        rel_changed = 0
        total_rel_bytes = 0
        free_disk = shutil.disk_usage(tmpdir).free
        runner_cap = max(0, min(KAGGLE_MAX_BYTES, free_disk - 3 * 1024 * 1024 * 1024))
        if args.include_releases:
            print(f"Runner free disk: {free_disk/1024/1024/1024:.2f} GiB | release asset budget: {runner_cap/1024/1024/1024:.2f} GiB", flush=True)
            releases = list_github_releases(args.repo, token)
            for rel in sorted(releases, key=lambda r: r.get("tag_name", "")):
                tag = rel.get("tag_name", "")
                for a in sorted(rel.get("assets", []), key=lambda x: x.get("name", "")):
                    if total_rel_bytes + a["size"] > runner_cap:
                        print(f"  DISK/CAP SKIP {tag}/{a['name']} ({a['size']/1024/1024:.1f} MiB exceeds budget)", flush=True)
                        continue
                    total_rel_bytes += a["size"]
                    key = f"{tag}/{a['name']}"
                    prev = state["release_assets"].get(key, {})
                    if args.mode == "full" or prev.get("size") != a["size"] or prev.get("updated_at") != a.get("updated_at"):
                        rel_changed += 1
                    rel_assets.append((tag, a, key))
            print(f"Release assets selected: {len(rel_assets)} ({total_rel_bytes/1024/1024/1024:.2f} GiB), changed={rel_changed}", flush=True)

        if args.mode == "incremental" and exists and changed_count == 0 and rel_changed == 0:
            print("No new or changed data/releases — skipping Kaggle upload.", flush=True)
            return

        if args.dry_run:
            print(f"Dry-run summary: {changed_count}/{len(raw_copies)+len(specs)} data items changed, {rel_changed}/{len(rel_assets)} release assets changed, dataset_exists={exists}", flush=True)
            return

        ds_dir = tmpdir / "dataset"
        ds_dir.mkdir(parents=True, exist_ok=True)
        main_stats, mj_cats = get_live_stats()
        rel_gib = total_rel_bytes / (1024 ** 3)
        readme_text = build_readme(args.dataset_slug, main_stats, mj_cats, len(rel_assets), rel_gib, repo_url)
        (ds_dir / "README.md").write_text(readme_text, encoding="utf-8")

        subtitle = f"{main_stats['books']} Urdu/Arabic Books, {main_stats['pages']//1000}K Pages, {main_stats['chars']/1e6:.0f}M Chars"[:80]
        meta = {
            "title": "Maktaba Urdu & Arabic Islamic Digital Library",
            "id": args.dataset_slug,
            "subtitle": subtitle,
            "description": readme_text,
            "licenses": [{"name": "CC-BY-NC-4.0"}],
            "keywords": ["urdu", "arabic", "nlp", "ocr", "books", "text", "corpus", "multilingual"],
        }
        (ds_dir / "dataset-metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        manifest_files = []
        for rel, src in raw_copies:
            dst = ds_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            manifest_files.append({"path": rel, "bytes": dst.stat().st_size, "sha256": new_items_state[rel]["fingerprint"]})

        for rel, items in specs:
            dst = ds_dir / rel
            sz = build_bundle_zip(items, dst)
            manifest_files.append({"path": rel, "bytes": sz, "sha256": sha256_file(dst), "source_files": len(items)})

        new_rel_state = {}
        for idx, (tag, a, key) in enumerate(rel_assets, 1):
            out_dir = ds_dir / "releases" / tag
            out_dir.mkdir(parents=True, exist_ok=True)
            dst = out_dir / a["name"]
            print(f"\n[Download Release {idx}/{len(rel_assets)}] {key} ({a['size']/1024/1024:.1f} MiB)", flush=True)
            download_url_with_progress(a["browser_download_url"], dst, token)
            manifest_files.append({"path": f"releases/{key}", "bytes": dst.stat().st_size, "sha256": sha256_file(dst)})
            new_rel_state[key] = {"id": a.get("id"), "size": a["size"], "updated_at": a.get("updated_at"), "synced_at": now_iso()}

        manifest = {
            "schema_version": "2.0",
            "generated_at": now_iso(),
            "dataset_id": args.dataset_slug,
            "source_repository": repo_url,
            "stats": {"main_maktaba": main_stats, "maktaba_jibreel": mj_cats},
            "files": manifest_files,
        }
        (ds_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

        new_state = {
            "schema_version": "2.0",
            "updated_at": now_iso(),
            "dataset_id": args.dataset_slug,
            "items": new_items_state,
            "release_assets": new_rel_state,
        }
        (ds_dir / "kaggle_sync_state.json").write_text(json.dumps(new_state, indent=2, ensure_ascii=False), encoding="utf-8")

        notes = args.version_notes.strip() or f"Maktaba v2.0 update: {main_stats['books']} books, {main_stats['pages']:,} pages, {changed_count} changed data items, {len(rel_assets)} release assets"
        if exists:
            print(f"\nUploading new version of {args.dataset_slug}...", flush=True)
            run_kaggle_with_progress(["kaggle", "datasets", "version", "-p", str(ds_dir), "-m", notes, "-r", "zip"])
        else:
            print(f"\nCreating new dataset {args.dataset_slug}...", flush=True)
            run_kaggle_with_progress(["kaggle", "datasets", "create", "-p", str(ds_dir), "-r", "zip"])

    print("\n=== Kaggle Sync Complete ===", flush=True)

if __name__ == "__main__":
    main()
