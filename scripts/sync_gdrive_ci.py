import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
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

def rclone_read_state(remote_state_path):
    p = subprocess.run(
        ["rclone", "cat", remote_state_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0 or not p.stdout.strip():
        return {"schema_version": "1.0", "bundles": {}, "release_assets": {}, "updated_at": ""}
    try:
        return json.loads(p.stdout)
    except Exception:
        return {"schema_version": "1.0", "bundles": {}, "release_assets": {}, "updated_at": ""}

def rclone_write_state(state, remote_state_path, stage_dir):
    state["updated_at"] = now_iso()
    local_state = stage_dir / "gdrive_state.json"
    local_state.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    subprocess.check_call(["rclone", "copyto", str(local_state), remote_state_path, "--drive-chunk-size", "16M"])

def rclone_copyto_with_progress(local_path, remote_path):
    cmd = [
        "rclone", "copyto", str(local_path), remote_path,
        "--drive-chunk-size", "64M",
        "--transfers", "4",
        "--retries", "5",
        "--low-level-retries", "10",
        "--stats", "10s",
        "--stats-one-line",
        "--stats-log-level", "NOTICE",
        "--use-json-log=false",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
    buf = bytearray()
    while True:
        chunk = proc.stdout.read(1)
        if not chunk:
            break
        if chunk in (b"\r", b"\n"):
            line = buf.decode("utf-8", errors="replace").strip()
            if line:
                print(f"    {line}", flush=True)
            buf.clear()
        else:
            buf.extend(chunk)
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"rclone copyto failed (rc={proc.returncode}) for {remote_path}")

def rclone_mirror_repo(remote_root):
    cmd = [
        "rclone", "copy", str(BASE), f"{remote_root}/repo",
        "--transfers", "16",
        "--checkers", "32",
        "--fast-list",
        "--checksum",
        "--drive-chunk-size", "64M",
        "--retries", "5",
        "--low-level-retries", "10",
        "--stats", "10s",
        "--stats-one-line",
        "--stats-log-level", "NOTICE",
        "--exclude", ".git/**",
        "--exclude", ".github/**",
        "--exclude", "**/__pycache__/**",
        "--exclude", "**/*.pyc",
        "--exclude", "**/*.pyo",
        "--exclude", "results/**",
        "--exclude", "**/results/**",
        "--exclude", "**/*.tmp",
        "--exclude", "**/*.crdownload",
        "--exclude", "**/*.part",
        "--exclude", "**/*.log",
        "--exclude", "**/*.sqlite",
        "--exclude", "**/*.sqlite-wal",
        "--exclude", "**/*.sqlite-shm",
        "--exclude", "**/Thumbs.db",
        "--exclude", "**/.DS_Store",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
    buf = bytearray()
    while True:
        chunk = proc.stdout.read(1)
        if not chunk:
            break
        if chunk in (b"\r", b"\n"):
            line = buf.decode("utf-8", errors="replace").strip()
            if line:
                print(f"    {line}", flush=True)
            buf.clear()
        else:
            buf.extend(chunk)
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"rclone mirror failed (rc={proc.returncode})")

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

def list_github_releases(repo, token):
    url = f"https://api.github.com/repos/{repo}/releases?per_page=100"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "maktaba-sync"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))

def build_bundle_specs():
    specs = []
    root_files = [
        p.name for p in sorted(BASE.iterdir())
        if p.is_file() and not should_skip(p.relative_to(BASE))
    ]
    core_items = collect_files(root_files + ["scripts", "reports", "prompts", "remaining_5_prompts"])
    if core_items:
        specs.append(("bundles/core_docs_scripts_reports.zip", core_items))

    maktaba_meta = collect_files([
        "maktaba/catalog.json",
        "maktaba/toc_index.json",
        "maktaba/excluded_log.json",
        "maktaba/batch_registry.json",
        "maktaba/catalogs_by_batch",
        "maktaba/extra_sources",
        "maktaba/remediation_archive",
    ])
    if maktaba_meta:
        specs.append(("bundles/maktaba_core_meta.zip", maktaba_meta))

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
                specs.append((f"bundles/maktaba_books_{bid}.zip", items))

    mj_root = BASE / "maktaba_jibreel_categories"
    if mj_root.exists():
        top_mj = [
            f"maktaba_jibreel_categories/{p.name}"
            for p in sorted(mj_root.iterdir())
            if (p.is_file() or p.name == "00_SHARED_SCRIPTS") and not should_skip(p.relative_to(BASE))
        ]
        if top_mj:
            specs.append(("bundles/mj_00_master_and_scripts.zip", collect_files(top_mj)))
        for cat_dir in sorted(mj_root.iterdir()):
            if cat_dir.is_dir() and re.match(r"^\d{2}_", cat_dir.name) and cat_dir.name != "00_SHARED_SCRIPTS":
                items = collect_files([f"maktaba_jibreel_categories/{cat_dir.name}"])
                if items:
                    specs.append((f"bundles/mj_{cat_dir.name}.zip", items))
    return specs

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--remote", default="gdrive")
    parser.add_argument("--remote-dir", default="All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "yasinULLAH/All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin"))
    parser.add_argument("--mode", choices=["incremental", "full"], default="incremental")
    parser.add_argument("--include-releases", action="store_true")
    parser.add_argument("--mirror-repo", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    remote_root = f"{args.remote}:{args.remote_dir.strip('/')}"
    state_path = f"{remote_root}/.sync_state/gdrive_state.json"

    print(f"=== GDrive Sync | root={remote_root} | mode={args.mode} | include_releases={args.include_releases} | dry_run={args.dry_run} ===", flush=True)
    state = {"schema_version": "1.0", "bundles": {}, "release_assets": {}, "updated_at": ""} if args.mode == "full" else rclone_read_state(state_path)
    state.setdefault("bundles", {})
    state.setdefault("release_assets", {})

    specs = build_bundle_specs()
    print(f"Discovered {len(specs)} intelligent bundle(s).", flush=True)

    changed_bundles = []
    with tempfile.TemporaryDirectory() as td:
        stage = Path(td)
        for idx, (rel_dest, items) in enumerate(specs, 1):
            fp, raw_bytes = fingerprint_items(items)
            prev = state["bundles"].get(rel_dest, {})
            if args.mode == "incremental" and prev.get("fingerprint") == fp:
                print(f"  [{idx:02d}/{len(specs):02d}] SKIP unchanged {rel_dest} ({len(items):,} files, {raw_bytes/1024/1024:.1f} MiB raw)", flush=True)
                continue
            changed_bundles.append((rel_dest, items, fp, raw_bytes))
            print(f"  [{idx:02d}/{len(specs):02d}] QUEUE {rel_dest} ({len(items):,} files, {raw_bytes/1024/1024:.1f} MiB raw)", flush=True)

        if not args.dry_run:
            for bi, (rel_dest, items, fp, raw_bytes) in enumerate(changed_bundles, 1):
                print(f"\n[Bundle {bi}/{len(changed_bundles)}] {rel_dest}", flush=True)
                zip_path = stage / Path(rel_dest).name
                zip_sz = build_bundle_zip(items, zip_path)
                rclone_copyto_with_progress(zip_path, f"{remote_root}/{rel_dest}")
                zip_path.unlink()
                state["bundles"][rel_dest] = {
                    "fingerprint": fp,
                    "files": len(items),
                    "raw_bytes": raw_bytes,
                    "zip_bytes": zip_sz,
                    "synced_at": now_iso(),
                }
                rclone_write_state(state, state_path, stage)

        if args.mirror_repo:
            print(f"\n=== Mirroring browsable repo files to {remote_root}/repo ===", flush=True)
            if not args.dry_run:
                rclone_mirror_repo(remote_root)

        if args.include_releases:
            print(f"\n=== Checking GitHub Releases for {args.repo} ===", flush=True)
            releases = list_github_releases(args.repo, token)
            rel_queue = []
            for rel in sorted(releases, key=lambda r: r.get("tag_name", "")):
                tag = rel.get("tag_name", "")
                for a in sorted(rel.get("assets", []), key=lambda x: x.get("name", "")):
                    key = f"{tag}/{a['name']}"
                    prev = state["release_assets"].get(key, {})
                    if args.mode == "incremental" and prev.get("size") == a["size"] and prev.get("updated_at") == a.get("updated_at"):
                        print(f"  SKIP unchanged release asset {key} ({a['size']/1024/1024:.1f} MiB)", flush=True)
                        continue
                    rel_queue.append((tag, a, key))
            print(f"Release assets queued: {len(rel_queue)}", flush=True)
            if not args.dry_run:
                for ri, (tag, a, key) in enumerate(rel_queue, 1):
                    print(f"\n[Release Asset {ri}/{len(rel_queue)}] {key} ({a['size']/1024/1024:.1f} MiB)", flush=True)
                    tmp_file = stage / a["name"]
                    download_url_with_progress(a["browser_download_url"], tmp_file, token)
                    print(f"  Uploading to {remote_root}/releases/{key}...", flush=True)
                    rclone_copyto_with_progress(tmp_file, f"{remote_root}/releases/{key}")
                    tmp_file.unlink()
                    state["release_assets"][key] = {
                        "id": a.get("id"),
                        "size": a["size"],
                        "updated_at": a.get("updated_at"),
                        "synced_at": now_iso(),
                    }
                    rclone_write_state(state, state_path, stage)

    print("\n=== GDrive Sync Complete ===", flush=True)

if __name__ == "__main__":
    main()
