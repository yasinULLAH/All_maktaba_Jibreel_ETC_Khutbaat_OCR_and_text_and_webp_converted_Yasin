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
            return {"schema_version": "1.0", "bundles": {}, "release_assets": {}}, True
    status = subprocess.run(
        ["kaggle", "datasets", "status", dataset_id],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return {"schema_version": "1.0", "bundles": {}, "release_assets": {}}, status.returncode == 0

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

def build_data_bundles():
    specs = []
    meta_items = collect_files([
        "maktaba/catalog.json",
        "maktaba/toc_index.json",
        "maktaba/excluded_log.json",
        "maktaba/batch_registry.json",
        "maktaba/extra_sources",
        "maktaba/catalogs_by_batch",
    ])
    if meta_items:
        specs.append(("maktaba_core_meta.zip", meta_items))

    rep_items = collect_files([
        "reports/audit_report.json",
        "reports/github_releases_progress.json",
        "reports/empty_pages_ranges.json",
        "reports/remain_acc5a_sources.json",
    ])
    if rep_items:
        specs.append(("reports_metadata.zip", rep_items))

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
                specs.append((f"maktaba_books_{bid}.zip", items))

    mj_root = BASE / "maktaba_jibreel_categories"
    if mj_root.exists():
        for cat_dir in sorted(mj_root.iterdir()):
            if cat_dir.is_dir() and re.match(r"^\d{2}_", cat_dir.name):
                mk = cat_dir / "maktaba"
                if mk.exists():
                    items = collect_files([f"maktaba_jibreel_categories/{cat_dir.name}/maktaba", f"maktaba_jibreel_categories/{cat_dir.name}/reports"])
                    if items:
                        specs.append((f"mj_{cat_dir.name}_data.zip", items))
    return specs

def build_summary_stats():
    stats = {"generated_at": now_iso(), "libraries": {}}
    mc = BASE / "maktaba" / "catalog.json"
    if mc.exists():
        d = json.loads(mc.read_text(encoding="utf-8"))
        stats["libraries"]["main_maktaba"] = {
            "total_books": d.get("total_books", len(d.get("books", []))),
            "totals": d.get("totals", {}),
        }
    mj_root = BASE / "maktaba_jibreel_categories"
    if mj_root.exists():
        mj_stats = {}
        for cat_dir in sorted(mj_root.iterdir()):
            cat_json = cat_dir / "maktaba" / "catalog.json"
            if cat_json.exists():
                d = json.loads(cat_json.read_text(encoding="utf-8"))
                mj_stats[cat_dir.name] = {"total_books": d.get("total_books", len(d.get("books", [])))}
        if mj_stats:
            stats["libraries"]["maktaba_jibreel"] = mj_stats
    return stats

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
    print(f"=== Kaggle Sync | dataset={args.dataset_slug} | mode={args.mode} | include_releases={args.include_releases} | dry_run={args.dry_run} ===", flush=True)

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        state, exists = ({"schema_version": "1.0", "bundles": {}, "release_assets": {}}, False)
        if not args.dry_run:
            prev_state, exists = fetch_existing_state(args.dataset_slug, tmpdir)
            if args.mode == "incremental":
                state = prev_state
        state.setdefault("bundles", {})
        state.setdefault("release_assets", {})

        specs = build_data_bundles()
        new_bundles = {}
        changed_count = 0
        for name, items in specs:
            fp, raw_bytes = fingerprint_items(items)
            prev = state["bundles"].get(name, {})
            is_changed = args.mode == "full" or prev.get("fingerprint") != fp
            if is_changed:
                changed_count += 1
                print(f"  CHANGED {name} ({len(items):,} files, {raw_bytes/1024/1024:.1f} MiB raw)", flush=True)
            else:
                print(f"  UNCHANGED {name} ({len(items):,} files)", flush=True)
            new_bundles[name] = {"fingerprint": fp, "files": len(items), "raw_bytes": raw_bytes}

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
                        print(f"  DISK/CAP SKIP {tag}/{a['name']} ({a['size']/1024/1024:.1f} MiB exceeds budget — keep large WebPs on GitHub Releases/Drive)", flush=True)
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
            print(f"Dry-run summary: {changed_count}/{len(specs)} data bundles changed, {rel_changed}/{len(rel_assets)} release assets changed, dataset_exists={exists}", flush=True)
            return

        ds_dir = tmpdir / "dataset"
        ds_dir.mkdir(parents=True, exist_ok=True)

        owner_part = args.dataset_slug.split("/", 1)[0]
        title = "Maktaba Urdu & Arabic Islamic Digital Library"
        meta = {
            "title": title,
            "id": args.dataset_slug,
            "licenses": [{"name": "CC-BY-NC-4.0"}],
            "keywords": ["urdu", "arabic", "islamic", "ocr", "nlp", "books", "tafseer"],
            "description": "Normalized Urdu/Arabic Islamic digital library OCR corpus (schema v2.0 metadata, catalogs, 4-language TOCs, full Unicode text, covers, and optional WebP scan archives).",
        }
        (ds_dir / "dataset-metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        (ds_dir / "README_STATS.json").write_text(json.dumps(build_summary_stats(), indent=2, ensure_ascii=False), encoding="utf-8")

        for name, items in specs:
            build_bundle_zip(items, ds_dir / name)

        new_rel_state = {}
        for idx, (tag, a, key) in enumerate(rel_assets, 1):
            out_dir = ds_dir / "releases" / tag
            out_dir.mkdir(parents=True, exist_ok=True)
            print(f"\n[Download Release {idx}/{len(rel_assets)}] {key} ({a['size']/1024/1024:.1f} MiB)", flush=True)
            download_url_with_progress(a["browser_download_url"], out_dir / a["name"], token)
            new_rel_state[key] = {"id": a.get("id"), "size": a["size"], "updated_at": a.get("updated_at"), "synced_at": now_iso()}

        new_state = {
            "schema_version": "1.0",
            "updated_at": now_iso(),
            "dataset_id": args.dataset_slug,
            "owner": owner_part,
            "bundles": new_bundles,
            "release_assets": new_rel_state,
        }
        (ds_dir / "kaggle_sync_state.json").write_text(json.dumps(new_state, indent=2, ensure_ascii=False), encoding="utf-8")

        notes = args.version_notes.strip() or f"Automated sync ({args.mode}): {changed_count} changed bundles, {rel_changed} changed release assets"
        if exists:
            print(f"\nUploading new version of {args.dataset_slug}...", flush=True)
            run_kaggle_with_progress(["kaggle", "datasets", "version", "-p", str(ds_dir), "-m", notes, "-r", "zip"])
        else:
            print(f"\nCreating new dataset {args.dataset_slug}...", flush=True)
            run_kaggle_with_progress(["kaggle", "datasets", "create", "-p", str(ds_dir), "-r", "zip"])

    print("\n=== Kaggle Sync Complete ===", flush=True)

if __name__ == "__main__":
    main()
