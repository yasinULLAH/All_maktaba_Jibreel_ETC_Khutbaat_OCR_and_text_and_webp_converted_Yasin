import hashlib
import json
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
BOOKS_DIR = BASE / "maktaba" / "books"
REG_PATH = BASE / "maktaba" / "batch_registry.json"
PROGRESS_PATH = BASE / "reports" / "github_releases_progress.json"

OWNER = "yasinULLAH"
REPO = "All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin"

RELEASES = [
    {
        "tag": "maktaba-webps-remain-acc5c",
        "title": "Maktaba v2.0 WebPs — REMAIN_ACC5C (22 Complete Books)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: books/<slug>/pages/page-XXXX.webp) for all 22 extracted books in remain_acc5c (3,284 pages, 0 missing).",
        "batches": [("remain_acc5c", 1)],
        "held_batches": {},
    },
    {
        "tag": "maktaba-webps-peerzulfiqar",
        "title": "Maktaba v2.0 WebPs — PeerZulfiqarSB (90 Complete Books)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: books/<slug>/pages/page-XXXX.webp) for all 90 peerzulfiqar_90 books (20,546 pages, 0 missing).",
        "batches": [("peerzulfiqar_90", 1)],
        "held_batches": {},
    },
    {
        "tag": "maktaba-webps-wave01",
        "title": "Maktaba v2.0 WebPs — Wave 01 (Complete Accounts 1 & 3)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: books/<slug>/pages/page-XXXX.webp) for wave01_account_1 (38 books, 2 parts) and wave01_account_3 (30 books). Accounts 2 & 4 held until REMAIN_ACC4 re-download completes.",
        "batches": [("wave01_account_1", 2), ("wave01_account_3", 1)],
        "held_batches": {
            "wave01_account_2": "missing malfoozat-e-hakeem-ul-ummat-vol-30 WebPs (corrupt REMAIN_ACC4 part01)",
            "wave01_account_4": "missing 4 kaleed-e-masnavi vols WebPs (corrupt REMAIN_ACC4 parts 01/02)",
        },
    },
    {
        "tag": "maktaba-webps-wave02",
        "title": "Maktaba v2.0 WebPs — Wave 02 (All 4 Complete Accounts)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: books/<slug>/pages/page-XXXX.webp) for wave02_account_1..4 (110 books, 29,348 pages, 0 missing).",
        "batches": [("wave02_account_1", 1), ("wave02_account_2", 1), ("wave02_account_3", 1), ("wave02_account_4", 1)],
        "held_batches": {},
    },
    {
        "tag": "maktaba-webps-wave03",
        "title": "Maktaba v2.0 WebPs — Wave 03 (Complete Accounts 1 & 2)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: books/<slug>/pages/page-XXXX.webp) for wave03_account_1 (24 books) and wave03_account_2 (27 books). Accounts 3 & 4 held until corrupt download chunks are replaced.",
        "batches": [("wave03_account_1", 1), ("wave03_account_2", 1)],
        "held_batches": {
            "wave03_account_3": "9 books missing some WebPs (29 zeroed ZIPs in REMAIN_ACC1 + 2 corrupt chunks in Part 2)",
            "wave03_account_4": "10 books missing WebPs (corrupt REMAIN_ACC4 parts 03/04/06/08)",
        },
    },
    {
        "tag": "maktaba-webps-wave04",
        "title": "Maktaba v2.0 WebPs — Wave 04 (All 4 Complete Accounts)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: books/<slug>/pages/page-XXXX.webp) for wave04_account_1..4 (249 books, 28,242 pages, 0 missing).",
        "batches": [("wave04_account_1", 1), ("wave04_account_2", 2), ("wave04_account_3", 2), ("wave04_account_4", 2)],
        "held_batches": {},
    },
    {
        "tag": "mj-15-aqeedah-kalam-webps",
        "title": "Maktaba Jibreel WebPs — 15_aqeedah_kalam (Complete, 7 Books)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/15_aqeedah_kalam/maktaba/books/<slug>/pages/page-XXXX.webp) for 15_aqeedah_kalam (7 books, 2,414 WebPs, 0 issues).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "15_aqeedah_kalam",
        "batches": [("mj_15_aqeedah_kalam", 1)],
        "held_batches": {},
    },
    {
        "tag": "mj-12-islahi-remaining-webps",
        "title": "Maktaba Jibreel WebPs — 12_islahi_remaining (3/3 Complete, 72 Books)",
        "notes": "Page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/12_islahi_remaining/maktaba/books/<slug>/pages/page-XXXX.webp) for 12_islahi_remaining (72 books, 14,155 WebPs; 3 missing pages tracked in reports/missing_and_corrupt_gaps.json).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "12_islahi_remaining",
        "batches": [("mj_12_islahi_remaining", 2)],
        "held_batches": {},
    },
    {
        "tag": "mj-04-fatawa-webps",
        "title": "Maktaba Jibreel WebPs — 04_fatawa (10/10 Complete, 113 Books + 10 Partial Dirs)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/04_fatawa/maktaba/books/<slug>/pages/page-XXXX.webp) for all 10/10 batches of 04_fatawa (123 dirs, 69,415 WebPs, ~6.19 GiB, ~488 MiB timeout-safe parts).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "04_fatawa",
        "batches": [("mj_04_fatawa", 13)],
        "held_batches": {},
    },
    {
        "tag": "mj-03-fiqh-usul-webps",
        "title": "Maktaba Jibreel WebPs — 03_fiqh_usul (11/11 Complete, 196 Books + 16 Partial Dirs)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/03_fiqh_usul/maktaba/books/<slug>/pages/page-XXXX.webp) for all 11/11 batches of 03_fiqh_usul (212 dirs, 75,235 WebPs, ~5.85 GiB, ~500 MiB timeout-safe parts).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "03_fiqh_usul",
        "batches": [("mj_03_fiqh_usul", 12)],
        "held_batches": {},
    },
    {
        "tag": "mj-07-hadith-webps",
        "title": "Maktaba Jibreel WebPs — 07_hadith (4/4 Complete, 68 Books)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/07_hadith/maktaba/books/<slug>/pages/page-XXXX.webp) for all 4/4 batches of 07_hadith (68 books, 29,028 WebPs, ~2.72 GiB, ~465 MiB timeout-safe parts).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "07_hadith",
        "batches": [("mj_07_hadith", 6)],
        "held_batches": {},
    },
    {
        "tag": "mj-08-adab-language-webps",
        "title": "Maktaba Jibreel WebPs — 08_adab_language (4/4 Complete, 31 Books + 2 Partial Dirs)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/08_adab_language/maktaba/books/<slug>/pages/page-XXXX.webp) for all 4/4 batches of 08_adab_language (33 dirs, 24,271 WebPs, ~3.25 GiB, ~475 MiB timeout-safe parts).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "08_adab_language",
        "batches": [("mj_08_adab_language", 7)],
        "held_batches": {},
    },
    {
        "tag": "mj-09-khatm-nubuwwat-webps",
        "title": "Maktaba Jibreel WebPs — 09_khatm_nubuwwat (3/3 Complete, 30 Books + 14 Partial Dirs)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/09_khatm_nubuwwat/maktaba/books/<slug>/pages/page-XXXX.webp) for all 3/3 batches of 09_khatm_nubuwwat (44 dirs, 22,617 WebPs, ~1.89 GiB, ~485 MiB timeout-safe parts).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "09_khatm_nubuwwat",
        "batches": [("mj_09_khatm_nubuwwat", 4)],
        "held_batches": {},
    },
    {
        "tag": "mj-10-arabic-books-webps",
        "title": "Maktaba Jibreel WebPs — 10_arabic_books (2/2 Complete, 15 Books + 3 Partial Dirs)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/10_arabic_books/maktaba/books/<slug>/pages/page-XXXX.webp) for all 2/2 batches of 10_arabic_books (18 dirs, 10,202 WebPs, ~0.72 GiB, ~370 MiB timeout-safe parts).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "10_arabic_books",
        "batches": [("mj_10_arabic_books", 2)],
        "held_batches": {},
    },
    {
        "tag": "mj-11-history-travel-webps",
        "title": "Maktaba Jibreel WebPs — 11_history_travel (3/3 Complete, 35 Books)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/11_history_travel/maktaba/books/<slug>/pages/page-XXXX.webp) for all 3/3 batches of 11_history_travel (35 books, 20,308 WebPs, ~2.08 GiB, ~426 MiB timeout-safe parts).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "11_history_travel",
        "batches": [("mj_11_history_travel", 5)],
        "held_batches": {},
    },
    {
        "tag": "mj-13-duas-wazaif-webps",
        "title": "Maktaba Jibreel WebPs — 13_duas_wazaif (1/1 Complete, 6 Books + 2 Partial Recovered)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/13_duas_wazaif/maktaba/books|partial_recovered/<slug>/pages/page-XXXX.webp) for 13_duas_wazaif (8 dirs, 2,838 WebPs).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "13_duas_wazaif",
        "include_partial_recovered": True,
        "batches": [("mj_13_duas_wazaif", 1)],
        "held_batches": {},
    },
    {
        "tag": "mj-14-contemporary-webps",
        "title": "Maktaba Jibreel WebPs — 14_contemporary (1/1 Complete, 7 Books)",
        "notes": "Complete page WebP scans (ZIP_STORED, paths: maktaba_jibreel_categories/14_contemporary/maktaba/books/<slug>/pages/page-XXXX.webp) for 14_contemporary (7 books, 3,485 WebPs, ~0.28 GiB).",
        "source_type": "maktaba_jibreel_category",
        "category_slug": "14_contemporary",
        "batches": [("mj_14_contemporary", 1)],
        "held_batches": {},
    },
]

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def run(cmd):
    return subprocess.check_output(cmd, text=True, encoding="utf-8", errors="replace").strip()

def get_token():
    return run(["gh", "auth", "token"])

def load_progress():
    if PROGRESS_PATH.exists():
        return json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    return {
        "schema_version": "1.0",
        "repository": f"{OWNER}/{REPO}",
        "updated_at": now_iso(),
        "policy": {
            "archive_format": "ZIP_STORED",
            "internal_path_template": "books/<slug>/pages/page-XXXX.webp",
            "max_asset_mib": 1950,
            "large_upload_method": "curl.exe with gh auth token and -o NUL (>150 MiB)",
            "sqlite_release_status": "deferred_wip",
            "quran_tafsir_release_status": "deferred_until_batches_06_to_09_and_b05_fix",
        },
        "releases": {},
    }

def save_progress(prog):
    prog["updated_at"] = now_iso()
    PROGRESS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROGRESS_PATH.write_text(json.dumps(prog, indent=2, ensure_ascii=False), encoding="utf-8")

def get_release_info(tag):
    p = subprocess.run(
        ["gh", "api", f"repos/{OWNER}/{REPO}/releases/tags/{tag}"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if p.returncode != 0:
        return None
    return json.loads(p.stdout)

def ensure_release(tag, title, notes):
    d = get_release_info(tag)
    if d:
        return d["id"], d.get("html_url", ""), {a["name"]: a for a in d.get("assets", [])}
    subprocess.check_call([
        "gh", "release", "create", tag,
        "--target", "main",
        "--title", title,
        "--notes", notes,
    ])
    d = get_release_info(tag)
    return d["id"], d.get("html_url", ""), {a["name"]: a for a in d.get("assets", [])}

def split_books_for_spec(reg, spec, batch_id, nparts):
    book_items = []
    if spec.get("source_type") == "maktaba_jibreel_category":
        cat_slug = spec["category_slug"]
        mj_root = BASE / "maktaba_jibreel_categories" / cat_slug / "maktaba"
        roots = [("books", mj_root / "books")]
        if spec.get("include_partial_recovered"):
            roots.append(("partial_recovered", mj_root / "partial_recovered"))
        for sub, root in roots:
            if not root.exists():
                continue
            for d in sorted(p for p in root.iterdir() if p.is_dir()):
                pd = d / "pages"
                files = sorted(pd.glob("*.webp")) if pd.exists() else []
                if not files:
                    continue
                sz = sum(f.stat().st_size for f in files)
                key = f"{sub}/{d.name}" if spec.get("include_partial_recovered") else d.name
                book_items.append((key, files, sz))
    else:
        root = BOOKS_DIR
        slugs = sorted(s for s, b in reg.items() if b == batch_id and (root / s).is_dir())
        for s in slugs:
            pd = root / s / "pages"
            files = sorted(pd.glob("*.webp")) if pd.exists() else []
            if not files:
                continue
            sz = sum(f.stat().st_size for f in files)
            book_items.append((s, files, sz))
    if nparts == 1:
        return [book_items]
    total = sum(x[2] for x in book_items)
    target = total / nparts
    parts = [[] for _ in range(nparts)]
    cur = 0
    acc = 0
    for item in book_items:
        if cur < nparts - 1 and acc > 0 and acc + item[2] / 2 > target:
            cur += 1
            acc = 0
        parts[cur].append(item)
        acc += item[2]
    return parts

def build_zip(items, zip_path, arc_prefix="books"):
    t0 = time.time()
    count = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
        for slug, files, _ in items:
            for wf in files:
                zf.write(wf, arcname=f"{arc_prefix}/{slug}/pages/{wf.name}")
                count += 1
    sz = zip_path.stat().st_size
    h = hashlib.sha256()
    with open(zip_path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    sha = h.hexdigest()
    print(f"  PACKED {zip_path.name}: {len(items)} books, {count:,} webps, {sz/1024/1024:.1f} MiB in {time.time()-t0:.1f}s")
    return sz, sha, count

def format_curl_progress(line):
    parts = line.split()
    if len(parts) < 12 or not parts[0].isdigit():
        return None
    pct = int(parts[0])
    total = parts[1]
    xferd = parts[5]
    avg_spd = parts[7]
    spent = parts[9]
    left = parts[10]
    cur_spd = parts[11]
    return pct, f"  [{pct:3d}%]  {xferd:>7s} / {total:<7s} | avg {avg_spd:>6s}/s  cur {cur_spd:>6s}/s | spent {spent} | ETA {left}"

def upload_asset_curl(rid, asset_path, token):
    name = asset_path.name
    url = f"https://uploads.github.com/repos/{OWNER}/{REPO}/releases/{rid}/assets?name={name}"
    for attempt in range(1, 4):
        t0 = time.time()
        print(f"  UPLOAD {name} (attempt {attempt}/3)...", flush=True)
        proc = subprocess.Popen([
            "curl.exe", "-o", "NUL",
            "--http1.1",
            "--keepalive-time", "30",
            "-w", "%{http_code}",
            "-X", "POST",
            "-H", f"Authorization: Bearer {token}",
            "-H", "Content-Type: application/octet-stream",
            "--data-binary", f"@{asset_path}",
            url,
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        buf = bytearray()
        last_print = 0.0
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
                        if now - last_print >= 10.0 or pct == 100 or (pct - last_pct >= 5):
                            print(msg, flush=True)
                            last_print = now
                            last_pct = pct
                buf.clear()
            else:
                buf.extend(ch)
        stdout_out = proc.stdout.read().decode("utf-8", errors="replace")
        proc.wait()
        code = stdout_out.strip()
        if proc.returncode == 0 and code == "201":
            mb = asset_path.stat().st_size / 1024 / 1024
            el = max(time.time() - t0, 0.1)
            print(f"  HTTP 201 OK: {name} ({mb:.1f} MiB in {el:.1f}s, {mb/el:.2f} MiB/s)", flush=True)
            return True
        print(f"  WARN attempt {attempt} failed: rc={proc.returncode} http={code}", flush=True)
        if attempt < 3:
            time.sleep(15 * (3 ** (attempt - 1)))
    raise RuntimeError(f"Failed to upload {name}")

def verify_asset(tag, name, expected_size):
    d = get_release_info(tag)
    for a in d.get("assets", []):
        if a["name"] == name:
            if a["size"] != expected_size:
                raise RuntimeError(f"Size mismatch for {name}: remote={a['size']} local={expected_size}")
            return a
    raise RuntimeError(f"Asset {name} not found on release {tag}")

def fetch_remote_manifest(tag, tmpdir):
    out = tmpdir / f"{tag}_manifest.json"
    p = subprocess.run(
        ["gh", "release", "download", tag, "--pattern", f"{tag}_manifest.json", "--dir", str(tmpdir), "--clobber"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if p.returncode == 0 and out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    return None

def sync_from_github(prog):
    print("Syncing release progress from GitHub API...")
    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        for spec in RELEASES:
            tag = spec["tag"]
            d = get_release_info(tag)
            if not d:
                entry = prog["releases"].setdefault(tag, {
                    "title": spec["title"],
                    "status": "pending",
                    "url": "",
                    "batches_included": [b for b, _ in spec["batches"]],
                    "held_batches": spec["held_batches"],
                    "assets": {},
                })
                entry["held_batches"] = spec["held_batches"]
                continue
            man = fetch_remote_manifest(tag, tmpdir)
            man_map = {a["name"]: a for a in (man.get("assets", []) if man else [])}
            assets_entry = prog["releases"].get(tag, {}).get("assets", {})
            for a in d.get("assets", []):
                nm = a["name"]
                if not nm.endswith(".zip"):
                    continue
                m = man_map.get(nm, {})
                prev = assets_entry.get(nm, {})
                assets_entry[nm] = {
                    "batch_id": m.get("batch_id") or prev.get("batch_id", ""),
                    "books": m.get("books") or prev.get("books", 0),
                    "webps": m.get("webps") or prev.get("webps", 0),
                    "bytes": a["size"],
                    "sha256": m.get("sha256") or prev.get("sha256", ""),
                    "uploaded_at": a.get("updated_at") or prev.get("uploaded_at", now_iso()),
                    "download_url": a.get("browser_download_url", ""),
                    "status": "uploaded",
                }
            status = "partial_held_batches" if spec["held_batches"] else "complete"
            prog["releases"][tag] = {
                "title": spec["title"],
                "status": status if assets_entry else "pending",
                "url": d.get("html_url", ""),
                "batches_included": [b for b, _ in spec["batches"]],
                "held_batches": spec["held_batches"],
                "assets": assets_entry,
            }
            print(f"  SYNC {tag}: {len(assets_entry)} zip asset(s), status={prog['releases'][tag]['status']}")
    save_progress(prog)

def process_release(spec, reg, prog, token):
    tag = spec["tag"]
    print(f"\n=== RELEASE: {tag} ===")
    rid, html_url, existing = ensure_release(tag, spec["title"], spec["notes"])
    rel_entry = prog["releases"].setdefault(tag, {
        "title": spec["title"],
        "status": "in_progress",
        "url": html_url,
        "batches_included": [b for b, _ in spec["batches"]],
        "held_batches": spec["held_batches"],
        "assets": {},
    })
    rel_entry["url"] = html_url
    rel_entry["held_batches"] = spec["held_batches"]

    arc_prefix = f"maktaba_jibreel_categories/{spec['category_slug']}/maktaba" if spec.get("include_partial_recovered") else (f"maktaba_jibreel_categories/{spec['category_slug']}/maktaba/books" if spec.get("source_type") == "maktaba_jibreel_category" else "books")
    rel_entry["source_type"] = spec.get("source_type", "main_maktaba")
    rel_entry["archive_prefix"] = arc_prefix
    if spec.get("category_slug"):
        rel_entry["category_slug"] = spec["category_slug"]
    manifest_assets = []
    sha_lines = []
    with tempfile.TemporaryDirectory() as td:
        stage = Path(td)
        for batch_id, nparts in spec["batches"]:
            parts = split_books_for_spec(reg, spec, batch_id, nparts)
            for pi, items in enumerate(parts, 1):
                suffix = f"_part{pi:02d}_of_{nparts:02d}" if (nparts > 1 and spec.get("source_type") == "maktaba_jibreel_category") else (f"_part{pi}_of_{nparts}" if nparts > 1 else "")
                asset_name = f"{batch_id}_webps{suffix}.zip"
                slugs = [x[0] for x in items]
                webps_cnt = sum(len(x[1]) for x in items)
                if asset_name in existing:
                    a = existing[asset_name]
                    print(f"  SKIP already uploaded: {asset_name} ({a['size']:,} bytes)")
                    prev = rel_entry["assets"].get(asset_name, {})
                    rec = {
                        "batch_id": batch_id,
                        "books": len(slugs),
                        "webps": webps_cnt,
                        "bytes": a["size"],
                        "sha256": prev.get("sha256", ""),
                        "uploaded_at": a.get("updated_at") or prev.get("uploaded_at", now_iso()),
                        "download_url": a.get("browser_download_url", ""),
                        "status": "uploaded",
                    }
                    rel_entry["assets"][asset_name] = rec
                    manifest_assets.append({"name": asset_name, "slugs": slugs, **rec})
                    if rec["sha256"]:
                        sha_lines.append(f"{rec['sha256']}  {asset_name}")
                    save_progress(prog)
                    continue
                zip_path = stage / asset_name
                sz, sha, count = build_zip(items, zip_path, arc_prefix=arc_prefix)
                if sz > 1950 * 1024 * 1024:
                    raise RuntimeError(f"{asset_name} exceeds safe 1.95 GiB limit ({sz} bytes)")
                if sz > 150 * 1024 * 1024:
                    upload_asset_curl(rid, zip_path, token)
                else:
                    subprocess.check_call(["gh", "release", "upload", tag, str(zip_path), "--clobber"])
                remote = verify_asset(tag, asset_name, sz)
                zip_path.unlink()
                rec = {
                    "batch_id": batch_id,
                    "books": len(slugs),
                    "webps": count,
                    "bytes": sz,
                    "sha256": sha,
                    "uploaded_at": remote.get("updated_at") or now_iso(),
                    "download_url": remote.get("browser_download_url", ""),
                    "status": "uploaded",
                }
                rel_entry["assets"][asset_name] = rec
                manifest_assets.append({"name": asset_name, "slugs": slugs, **rec})
                sha_lines.append(f"{sha}  {asset_name}")
                save_progress(prog)

        man_path = stage / f"{tag}_manifest.json"
        man_path.write_text(json.dumps({"tag": tag, "updated_at": now_iso(), "assets": manifest_assets}, indent=2, ensure_ascii=False), encoding="utf-8")
        subprocess.check_call(["gh", "release", "upload", tag, str(man_path), "--clobber"])
        if sha_lines:
            sha_path = stage / f"{tag}_sha256sums.txt"
            sha_path.write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
            subprocess.check_call(["gh", "release", "upload", tag, str(sha_path), "--clobber"])

    rel_entry["status"] = "partial_held_batches" if spec["held_batches"] else "complete"
    save_progress(prog)
    print(f"=== RELEASE DONE: {tag} (status={rel_entry['status']}) ===")

def main():
    args = sys.argv[1:]
    prog = load_progress()
    if "--sync" in args:
        sync_from_github(prog)
        return
    targets = set(a for a in args if not a.startswith("--"))
    reg = json.loads(REG_PATH.read_text(encoding="utf-8"))
    token = get_token()
    for spec in RELEASES:
        if targets and spec["tag"] not in targets:
            continue
        process_release(spec, reg, prog, token)

if __name__ == "__main__":
    main()
