import argparse
import base64
import io
import json
import re
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageFilter

BASE_DIR = Path(__file__).resolve().parent.parent

def safe_autocrop_page(img):
    gray = img.convert("L")
    w, h = gray.size
    if w < 120 or h < 120:
        return img
    despeckled = gray.filter(ImageFilter.MedianFilter(size=5))
    arr = np.asarray(despeckled)
    ink = arr < 185
    if int(ink.sum()) == 0:
        return img
    row_counts = ink.sum(axis=1)
    col_counts = ink.sum(axis=0)
    min_row_px = max(2, int(w * 0.004))
    min_col_px = max(2, int(h * 0.004))
    edge_band_x = max(8, int(w * 0.03))
    edge_band_y = max(8, int(h * 0.03))
    valid_rows = np.where(row_counts >= min_row_px)[0]
    valid_cols = np.where(col_counts >= min_col_px)[0]
    if valid_rows.size == 0 or valid_cols.size == 0:
        return img
    top, bot = int(valid_rows[0]), int(valid_rows[-1])
    left, right = int(valid_cols[0]), int(valid_cols[-1])
    inner_rows = valid_rows[(valid_rows > edge_band_y) & (valid_rows < h - edge_band_y)]
    inner_cols = valid_cols[(valid_cols > edge_band_x) & (valid_cols < w - edge_band_x)]
    if inner_rows.size > 0 and row_counts[top] > int(w * 0.5):
        top = int(inner_rows[0])
    if inner_rows.size > 0 and row_counts[bot] > int(w * 0.5):
        bot = int(inner_rows[-1])
    if inner_cols.size > 0 and col_counts[left] > int(h * 0.5):
        left = int(inner_cols[0])
    if inner_cols.size > 0 and col_counts[right] > int(h * 0.5):
        right = int(inner_cols[-1])
    pad_x = max(14, min(20, int(w * 0.018)))
    pad_y = max(14, min(20, int(h * 0.018)))
    x0 = max(0, left - pad_x)
    y0 = max(0, top - pad_y)
    x1 = min(w, right + pad_x)
    y1 = min(h, bot + pad_y)
    cw, ch = x1 - x0, y1 - y0
    if cw <= 0 or ch <= 0:
        return img
    removed_ratio = 1.0 - ((cw * ch) / float(w * h))
    if removed_ratio > 0.68 or removed_ratio < 0.02:
        return img
    return img.crop((x0, y0, x1, y1))

def resize_max_edge(img, max_edge):
    w, h = img.size
    m = max(w, h)
    if m <= max_edge:
        return img
    scale = max_edge / float(m)
    return img.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))), Image.LANCZOS)

def is_grayscale_scan(img):
    rgb = img.convert("RGB")
    small = rgb.resize((64, 64), Image.BILINEAR)
    arr = np.asarray(small, dtype=np.int16)
    diff = np.maximum(np.abs(arr[:, :, 0] - arr[:, :, 1]), np.abs(arr[:, :, 1] - arr[:, :, 2]))
    return float(np.percentile(diff, 95)) <= 10.0

def render_pdf_for_book(task):
    pdf_path = Path(task["pdf_path"])
    book_dir = Path(task["book_dir"])
    expected_pages = task.get("expected_pages") or 0
    pages_dir = book_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(str(pdf_path))
    actual_pages = len(doc)
    pages_meta = []
    total_bytes = 0
    cover_thumb_b64 = ""

    for i in range(actual_pages):
        page = doc[i]
        w_pt, _ = page.get_size()
        scale = max(1.0, min(1200.0 / max(w_pt, 1.0), 3.0))
        pil = page.render(scale=scale).to_pil()
        if i == 0:
            cover_img = resize_max_edge(pil.convert("RGB"), 700)
            cover_path = book_dir / "cover.webp"
            cover_img.save(cover_path, "WEBP", quality=78, method=6, smart_subsampling=True, use_sharp_yuv=True)
            thumb = cover_img.copy()
            thumb.thumbnail((180, 260), Image.LANCZOS)
            buf = io.BytesIO()
            thumb.save(buf, "WEBP", quality=60, method=6)
            cover_thumb_b64 = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

        cropped = safe_autocrop_page(pil)
        resized = resize_max_edge(cropped, 1280)
        if is_grayscale_scan(resized):
            out_img = resized.convert("L")
        else:
            out_img = resized.convert("RGB")
        out_path = pages_dir / f"page-{i+1:04d}.webp"
        out_img.save(out_path, "WEBP", quality=70, method=6, smart_subsampling=True, use_sharp_yuv=True)
        sz = out_path.stat().st_size
        total_bytes += sz
        pages_meta.append({
            "page_number": i + 1,
            "width": out_img.width,
            "height": out_img.height,
            "size_bytes": sz,
        })

    doc.close()
    (book_dir / "pages_meta.json").write_text(json.dumps(pages_meta, ensure_ascii=False), encoding="utf-8")

    bj_path = book_dir / "book.json"
    if bj_path.exists():
        bj = json.loads(bj_path.read_text(encoding="utf-8"))
        bj["total_webp_bytes"] = total_bytes
        bj["pdf_page_count"] = actual_pages
        bj["pdf_page_mismatch"] = bool(expected_pages and actual_pages != expected_pages)
        if actual_pages == len(bj.get("pages", [])):
            for pm, p_obj in zip(pages_meta, bj["pages"]):
                p_obj["width"] = pm["width"]
                p_obj["height"] = pm["height"]
                p_obj["size_bytes"] = pm["size_bytes"]
        bj_path.write_text(json.dumps(bj, ensure_ascii=False), encoding="utf-8")

    return {
        "slug": task["slug"],
        "actual_pages": actual_pages,
        "expected_pages": expected_pages,
        "mismatch": bool(expected_pages and actual_pages != expected_pages),
        "total_webp_bytes": total_bytes,
        "cover_thumb": cover_thumb_b64,
    }

def index_pdfs(pdf_dir):
    idx = {}
    for p in Path(pdf_dir).rglob("*.pdf"):
        idx[p.name.lower()] = p
    return idx

def process_category(cat_slug, pdf_dir, workers=4, limit=None):
    cat_dir = BASE_DIR / cat_slug
    list_path = cat_dir / "unicode_local_list.json"
    if not list_path.exists():
        print(f"Missing {list_path}")
        return
    pdf_index = index_pdfs(pdf_dir)
    entries = json.loads(list_path.read_text(encoding="utf-8"))
    if limit:
        entries = entries[:limit]
    tasks = []
    missing_pdf = []
    no_pdf_link = 0
    for e in entries:
        fn = (e.get("pdf_filename") or "").strip()
        if not fn:
            no_pdf_link += 1
            continue
        matched = pdf_index.get(Path(fn).name.lower())
        if not matched:
            missing_pdf.append({"id": e["id"], "slug": e["slug"], "pdf_filename": fn})
            continue
        tasks.append({
            "slug": e["slug"],
            "pdf_path": str(matched),
            "book_dir": str(cat_dir / "maktaba" / "books" / e["slug"]),
            "expected_pages": int(e.get("page_count") or 0),
        })

    print(f"[{cat_slug}] PDF index={len(pdf_index)} | matched={len(tasks)} | missing={len(missing_pdf)} | no_pdf_link={no_pdf_link}")
    results = []
    thumbs = {}
    if tasks:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(render_pdf_for_book, t) for t in tasks]
            for i, f in enumerate(as_completed(futs), 1):
                r = f.result()
                thumbs[r["slug"]] = r.pop("cover_thumb")
                results.append(r)
                if i % 10 == 0 or i == len(tasks):
                    print(f"  [{cat_slug}] rendered {i}/{len(tasks)} PDFs")

    rep_dir = cat_dir / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "category_slug": cat_slug,
        "rendered_count": len(results),
        "mismatch_count": sum(1 for r in results if r["mismatch"]),
        "total_webp_bytes": sum(r["total_webp_bytes"] for r in results),
        "missing_pdfs_count": len(missing_pdf),
        "no_pdf_link_count": no_pdf_link,
        "rendered": results,
        "missing_pdfs": missing_pdf,
    }
    (rep_dir / "webp_render_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if thumbs:
        (cat_dir / "maktaba" / "cover_thumbs.json").write_text(json.dumps(thumbs, ensure_ascii=False), encoding="utf-8")
    print(f"[{cat_slug}] DONE rendering: {len(results)} books | {report['total_webp_bytes']/1024/1024:.1f} MB | mismatches={report['mismatch_count']}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--category")
    parser.add_argument("--pdf-dir", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.category:
        process_category(args.category, args.pdf_dir, workers=args.workers, limit=args.limit)
    else:
        for d in sorted(BASE_DIR.iterdir()):
            if d.is_dir() and re.match(r"^\d{2}_", d.name):
                process_category(d.name, args.pdf_dir, workers=args.workers, limit=args.limit)

if __name__ == "__main__":
    main()
