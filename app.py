import html
import json
import mimetypes
import re
import sqlite3
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "db" / "maktaba.sqlite"
BOOKS_DIR = (BASE / "maktaba" / "books").resolve()
HOST = "127.0.0.1"
PORT = 8765

RE_HARAKAT = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
RE_WS = re.compile(r"\s+")

def normalize_query(text):
    s = RE_HARAKAT.sub("", text or "")
    s = (
        s.replace("\u0622", "\u0627")
        .replace("\u0623", "\u0627")
        .replace("\u0625", "\u0627")
        .replace("\u0671", "\u0627")
        .replace("\u0649", "\u06cc")
        .replace("\u064a", "\u06cc")
        .replace("\u0626", "\u06cc")
        .replace("\u0643", "\u06a9")
        .replace("\u0629", "\u06c1")
        .replace("\u06be", "\u06c1")
    )
    return RE_WS.sub(" ", s).strip()

def fts_phrase(q):
    tokens = [t.replace('"', '""') for t in q.split() if t.strip()]
    return " ".join(f'"{t}"' for t in tokens)

def get_conn():
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

PAGE_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Maktaba v2.0 Reader</title>
<style>
:root{color-scheme:light dark;--bg:#f6f7f9;--card:#fff;--text:#182026;--muted:#5c6b7a;--border:#d8dee6;--accent:#0f6d5c;--accent-soft:#e6f4f1;--warn:#b45309;--warn-bg:#fef3c7;--hit:#fde68a}
@media (prefers-color-scheme:dark){:root{--bg:#11161c;--card:#1a222b;--text:#e6edf3;--muted:#9aa7b4;--border:#2d3946;--accent:#3fb69f;--accent-soft:#17322d;--warn:#fbbf24;--warn-bg:#3b2d12;--hit:#6b5208}}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--text);line-height:1.5}
.ur{font-family:"Jameel Noori Nastaleeq","Noto Nastaliq Urdu","Segoe UI",Tahoma,serif;direction:rtl;unicode-bidi:plaintext}
header{position:sticky;top:0;z-index:10;background:var(--card);border-block-end:1px solid var(--border);padding-block:.75rem;padding-inline:1rem}
.bar{max-inline-size:1380px;margin-inline:auto;display:flex;flex-wrap:wrap;gap:.75rem;align-items:center}
.brand{font-weight:700;font-size:1.05rem;color:var(--accent);text-decoration:none;white-space:nowrap;cursor:pointer}
.stats{display:flex;flex-wrap:wrap;gap:.5rem;margin-inline-start:auto;font-size:.82rem;color:var(--muted)}
.chip{background:var(--accent-soft);color:var(--accent);padding:.2rem .55rem;border-radius:999px;font-weight:600}
main{max-inline-size:1380px;margin-inline:auto;padding:1rem}
.controls{display:flex;flex-wrap:wrap;gap:.6rem;margin-block-end:1rem;align-items:center}
input,select,button{font:inherit;color:var(--text);background:var(--card);border:1px solid var(--border);border-radius:8px;padding:.5rem .7rem}
input[type=search]{flex:1 1 260px;min-inline-size:0}
button{cursor:pointer;font-weight:600}
button.primary{background:var(--accent);color:#fff;border-color:var(--accent)}
button:disabled{opacity:.45;cursor:not-allowed}
.tabs{display:flex;flex-wrap:wrap;gap:.4rem;margin-block-end:1rem}
.tab{padding:.4rem .8rem;border-radius:8px;border:1px solid var(--border);background:var(--card);font-size:.9rem}
.tab.active{background:var(--accent);color:#fff;border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:1rem}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px;overflow:hidden;display:flex;flex-direction:column;cursor:pointer;transition:transform .12s ease,border-color .12s ease}
.card:hover{transform:translateY(-2px);border-color:var(--accent)}
.cover{display:block;inline-size:100%;aspect-ratio:3/4;object-fit:cover;background:var(--accent-soft)}
.cover-empty{display:grid;place-items:center;inline-size:100%;aspect-ratio:3/4;background:var(--accent-soft);color:var(--accent);font-size:.85rem;font-weight:600}
.card-body{padding:.75rem;display:flex;flex-direction:column;gap:.3rem;flex:1}
.title-ur{font-size:1.15rem;line-height:1.7;font-weight:700}
.title-en{font-size:.85rem;color:var(--muted)}
.meta{margin-block-start:auto;padding-block-start:.4rem;display:flex;flex-wrap:wrap;gap:.35rem;font-size:.75rem;color:var(--muted)}
.badge{padding:.1rem .45rem;border-radius:6px;background:var(--bg);border:1px solid var(--border)}
.badge.warn{background:var(--warn-bg);color:var(--warn);border-color:transparent}
.results{display:flex;flex-direction:column;gap:.65rem}
.hit{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:.8rem 1rem;cursor:pointer}
.hit:hover{border-color:var(--accent)}
.hit-head{display:flex;flex-wrap:wrap;gap:.5rem;align-items:baseline;margin-block-end:.3rem}
.hit-snip{font-size:1.05rem;line-height:1.9;color:var(--text)}
.hit-snip mark{background:var(--hit);color:inherit;border-radius:3px;padding-inline:2px}
.pager{display:flex;gap:.5rem;align-items:center;justify-content:center;margin-block:1rem;font-size:.9rem}
.reader{display:grid;grid-template-columns:280px 1fr;gap:1rem;align-items:start}
@media (max-width:960px){.reader{grid-template-columns:1fr}}
.side{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:.75rem;max-block-size:calc(100dvb - 110px);overflow:auto;position:sticky;top:74px}
@media (max-width:960px){.side{position:static;max-block-size:320px}}
.toc-item{display:block;inline-size:100%;text-align:start;border:0;background:transparent;padding:.35rem .45rem;border-radius:6px;font-size:.9rem}
.toc-item:hover{background:var(--accent-soft)}
.toc-l2{padding-inline-start:1.25rem;font-size:.84rem;color:var(--muted)}
.toc-l3{padding-inline-start:2rem;font-size:.8rem;color:var(--muted)}
.pane-wrap{display:grid;grid-template-columns:1fr 1fr;gap:1rem;align-items:start}
.pane-wrap.single{grid-template-columns:1fr}
@media (max-width:1100px){.pane-wrap{grid-template-columns:1fr}}
.pane{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:1rem;min-inline-size:0}
.page-text{white-space:pre-wrap;font-size:var(--fs,1.35rem);line-height:2.1;word-break:break-word}
.scan{display:block;inline-size:100%;block-size:auto;border-radius:8px;border:1px solid var(--border)}
.reader-top{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin-block-end:1rem}
.muted{color:var(--muted);font-size:.88rem}
.empty{background:var(--card);border:1px dashed var(--border);border-radius:12px;padding:2rem;text-align:center;color:var(--muted)}
.site-footer{margin-block-start:2rem;border-block-start:1px solid var(--border);background:var(--card);padding:1rem}
.foot-in{max-inline-size:1380px;margin-inline:auto;display:flex;flex-wrap:wrap;gap:.75rem;align-items:center;justify-content:space-between;font-size:.85rem;color:var(--muted)}
.foot-note{display:flex;flex-direction:column;gap:.2rem}
.site-footer button{font-size:.82rem;padding:.4rem .7rem}
.about-dlg{inline-size:min(760px,calc(100% - 1.5rem));max-block-size:calc(100dvb - 2rem);border:1px solid var(--border);border-radius:14px;background:var(--card);color:var(--text);padding:0;box-shadow:0 24px 70px rgba(0,0,0,.35)}
.about-dlg::backdrop{background:rgba(0,0,0,.55)}
.about-head{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:.9rem 1rem;border-block-end:1px solid var(--border);position:sticky;top:0;background:var(--card);border-radius:14px 14px 0 0}
.about-head strong{font-size:1rem}
.about-body{padding:1rem;overflow:auto;max-block-size:calc(100dvb - 8rem);line-height:1.65;font-size:.92rem}
.about-body h3{margin:1rem 0 .4rem;font-size:.98rem}
.about-body p{margin:.5rem 0}
.about-body .durood{background:var(--accent-soft);border:1px solid var(--border);border-radius:10px;padding:.75rem .9rem;font-size:1.15rem;line-height:2;text-align:center}
.about-body a{color:var(--accent)}
</style>
</head>
<body>
<header>
  <div class="bar">
    <a class="brand" id="homeBtn">Maktaba v2.0</a>
    <div class="stats" id="statsBar"></div>
  </div>
</header>
<main id="app"></main>
<footer class="site-footer">
  <div class="foot-in">
    <div class="foot-note">
      <span>© 2026 Yasin Ullah — Bannu Software Solutions. All Rights Reserved.</span>
      <span>Using this library? Please recite Durood Shareef once for the Prophet ﷺ.</span>
    </div>
    <button type="button" id="aboutBtn">About, License &amp; Disclaimer</button>
  </div>
</footer>
<dialog id="aboutDlg" class="about-dlg">
  <div class="about-head">
    <strong>About Maktaba v2.0 — Copyright, License &amp; Disclaimer</strong>
    <button type="button" id="aboutClose" aria-label="Close">Close</button>
  </div>
  <div class="about-body">
    <p><strong>Copyright © 2026 Yasin Ullah — Bannu Software Solutions, Pakistan. All Rights Reserved.</strong></p>
    <p>Maktaba v2.0 is a local offline Islamic digital library, reader app and digitization pipeline for Urdu and Arabic books. It is owned and maintained by Yasin Ullah — Bannu Software Solutions.</p>
    <h3>🤲 Durood / Salawat Condition of Use</h3>
    <p>As a condition of using this app and a humble request, every user is requested to recite <strong>Durood (Salawat) upon the Prophet Muhammad ﷺ</strong> at least once, sincerely and with love, and to remember the author, the Muslim Ummah and the needy in their Du'ā.</p>
    <p class="durood ur">اللَّهُمَّ صَلِّ عَلَى مُحَمَّدٍ وَعَلَى آلِ مُحَمَّدٍ كَمَا صَلَّيْتَ عَلَى إِبْرَاهِيمَ وَعَلَى آلِ إِبْرَاهِيمَ إِنَّكَ حَمِيدٌ مَجِيدٌ</p>
    <h3>License &amp; Permitted Use</h3>
    <p>The reader app, scripts, database structure, search indexes and original compilation are the property of Yasin Ullah. They are permitted for personal, educational, research and non-commercial use, including mosques, madrasas, schools, libraries and charitable organisations provided no fee is charged for the project itself. Selling, renting, commercial exploitation, redistribution as a competing product, removing attribution or presenting the project as your own requires prior written permission. See <code>LICENSE</code> in the project root.</p>
    <h3>Third-Party Books &amp; Copyright</h3>
    <p>Books, scanned pages, OCR text, translations and scholarly content remain the property of their respective authors, translators, publishers and source collections (including Maktaba Jibreel and Khutbaat sources). They are included solely for non-commercial educational, archival, research and personal study purposes. This project is independent and is not affiliated with or endorsed by any source collection, publisher, scholar or institution. Verified takedown or correction requests are handled in good faith. See <code>COPYRIGHT.md</code>.</p>
    <h3>Disclaimer</h3>
    <p>This app, its data and OCR text are provided "AS IS" without warranty of any kind. OCR text may contain errors, omissions or missing diacritics. Nothing here is a religious ruling (fatwa), legal opinion or professional advice; always verify important references against printed editions and qualified scholars. See <code>DISCLAIMER.md</code>.</p>
    <p>Contact: Yasin Ullah — Bannu Software Solutions, Pakistan · WhatsApp: <strong>0336-1593533</strong> · <a href="https://github.com/yasinULLAH/All_maktaba_Jibreel_ETC_Khutbaat_OCR_and_text_and_webp_converted_Yasin" target="_blank" rel="noopener">GitHub Repository</a></p>
  </div>
</dialog>
<script>
const app = document.getElementById("app");
const statsBar = document.getElementById("statsBar");
const state = {
  view: "browse",
  q: "",
  scope: "pages",
  author: "",
  batch: "",
  onlyMissingWebp: false,
  offset: 0,
  limit: 24,
  slug: null,
  page: 1,
  showScan: true,
  fontSize: 1.35,
  filters: null
};

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

async function api(path){
  const r = await fetch(path);
  if(!r.ok) throw new Error("Request failed: " + r.status);
  return r.json();
}

async function loadMeta(){
  const [st, fl] = await Promise.all([api("/api/stats"), api("/api/filters")]);
  state.filters = fl;
  statsBar.innerHTML = [
    `<span class="chip">${st.total_books.toLocaleString()} Books</span>`,
    `<span class="chip">${st.total_pages.toLocaleString()} Pages</span>`,
    `<span class="chip">${st.total_toc_entries.toLocaleString()} TOC</span>`,
    `<span class="chip">${st.total_webp_gb} GB WebP</span>`
  ].join("");
}

function renderTopControls(){
  const aOpts = state.filters.authors.map(a => `<option value="${a.id}" ${String(a.id)===state.author?"selected":""}>${esc(a.label)} (${a.cnt})</option>`).join("");
  const bOpts = state.filters.batches.map(b => `<option value="${esc(b.batch_id)}" ${b.batch_id===state.batch?"selected":""}>${esc(b.batch_id)} (${b.extracted_count})</option>`).join("");
  return `
  <form class="controls" id="searchForm">
    <input type="search" id="qInput" value="${esc(state.q)}" placeholder="Search Urdu, Arabic, English, or Roman Urdu...">
    <select id="scopeSel">
      <option value="pages" ${state.scope==="pages"?"selected":""}>Inside Pages</option>
      <option value="toc" ${state.scope==="toc"?"selected":""}>TOC Headings</option>
      <option value="books" ${state.scope==="books"?"selected":""}>Book Titles</option>
    </select>
    <button class="primary" type="submit">Search</button>
    ${state.q ? `<button type="button" id="clearSearch">Clear</button>` : ""}
  </form>
  ${state.view === "browse" ? `
  <div class="controls">
    <select id="authorSel"><option value="">All Authors</option>${aOpts}</select>
    <select id="batchSel"><option value="">All Batches</option>${bOpts}</select>
    <label class="muted"><input type="checkbox" id="missChk" ${state.onlyMissingWebp?"checked":""}> Missing WebPs only</label>
  </div>` : ""}`;
}

function bindTopControls(){
  document.getElementById("searchForm").onsubmit = e => {
    e.preventDefault();
    state.q = document.getElementById("qInput").value.trim();
    state.scope = document.getElementById("scopeSel").value;
    state.offset = 0;
    state.view = state.q ? "search" : "browse";
    render();
  };
  const clr = document.getElementById("clearSearch");
  if(clr) clr.onclick = () => { state.q = ""; state.offset = 0; state.view = "browse"; render(); };
  const aSel = document.getElementById("authorSel");
  if(aSel) aSel.onchange = () => { state.author = aSel.value; state.offset = 0; render(); };
  const bSel = document.getElementById("batchSel");
  if(bSel) bSel.onchange = () => { state.batch = bSel.value; state.offset = 0; render(); };
  const mChk = document.getElementById("missChk");
  if(mChk) mChk.onchange = () => { state.onlyMissingWebp = mChk.checked; state.offset = 0; render(); };
}

async function renderBrowse(){
  const qs = new URLSearchParams({offset: state.offset, limit: state.limit});
  if(state.author) qs.set("author_id", state.author);
  if(state.batch) qs.set("batch_id", state.batch);
  if(state.onlyMissingWebp) qs.set("missing_webps", "1");
  const data = await api("/api/books?" + qs.toString());
  const cards = data.items.map(b => `
    <article class="card" data-slug="${esc(b.slug)}">
      ${b.has_cover ? `<img class="cover" loading="lazy" src="/media/${encodeURIComponent(b.slug)}/cover.webp" alt="">` : `<div class="cover-empty">No Cover</div>`}
      <div class="card-body">
        <div class="title-ur ur">${esc(b.title_urdu || b.title_english || b.slug)}</div>
        ${b.title_english ? `<div class="title-en">${esc(b.title_english)}</div>` : ""}
        <div class="muted ur">${esc(b.author_urdu || b.author_english || "")}</div>
        <div class="meta">
          <span class="badge">${b.page_count} p</span>
          <span class="badge">${b.toc_count} TOC</span>
          <span class="badge">${esc(b.batch_id)}</span>
          ${b.has_all_webps ? "" : `<span class="badge warn">No WebP</span>`}
        </div>
      </div>
    </article>`).join("");
  const cur = Math.floor(state.offset / state.limit) + 1;
  const pages = Math.max(1, Math.ceil(data.total / state.limit));
  app.innerHTML = renderTopControls() +
    `<div class="muted" style="margin-block-end:.75rem">Showing ${data.items.length} of ${data.total.toLocaleString()} books</div>` +
    (cards ? `<section class="grid">${cards}</section>` : `<div class="empty">No matching books.</div>`) +
    `<div class="pager">
      <button id="prevB" ${state.offset===0?"disabled":""}>Prev</button>
      <span>Page ${cur} / ${pages}</span>
      <button id="nextB" ${state.offset+state.limit>=data.total?"disabled":""}>Next</button>
    </div>`;
  bindTopControls();
  document.querySelectorAll(".card").forEach(el => el.onclick = () => openBook(el.dataset.slug, 1));
  document.getElementById("prevB").onclick = () => { state.offset = Math.max(0, state.offset - state.limit); render(); window.scrollTo(0,0); };
  document.getElementById("nextB").onclick = () => { state.offset += state.limit; render(); window.scrollTo(0,0); };
}

async function renderSearch(){
  const qs = new URLSearchParams({q: state.q, scope: state.scope, offset: state.offset, limit: state.limit});
  const data = await api("/api/search?" + qs.toString());
  const rows = data.items.map(h => {
    if(state.scope === "books"){
      return `<div class="hit" data-slug="${esc(h.slug)}" data-page="1">
        <div class="hit-head"><strong class="ur" style="font-size:1.15rem">${esc(h.title_urdu || h.slug)}</strong><span class="muted">${esc(h.title_english)}</span><span class="badge">${h.page_count} p</span></div>
        <div class="muted ur">${esc(h.author_urdu || h.author_english || "")}</div>
      </div>`;
    }
    if(state.scope === "toc"){
      return `<div class="hit" data-slug="${esc(h.slug)}" data-page="${h.pdf_page || 1}">
        <div class="hit-head"><strong class="ur" style="font-size:1.1rem">${esc(h.title_urdu)}</strong><span class="muted">${esc(h.title_english)}</span><span class="badge">p.${h.pdf_page || "?"}</span></div>
        <div class="muted">${esc(h.book_title_english || h.slug)} · ${esc(h.book_title_urdu || "")}</div>
      </div>`;
    }
    return `<div class="hit" data-slug="${esc(h.slug)}" data-page="${h.page_number}">
      <div class="hit-head"><strong class="ur" style="font-size:1.1rem">${esc(h.title_urdu || h.slug)}</strong><span class="badge">PDF p.${h.page_number}</span>${h.printed_page!=null?`<span class="badge">Printed ${h.printed_page}</span>`:""}</div>
      <div class="hit-snip ur">${h.snippet}</div>
    </div>`;
  }).join("");
  app.innerHTML = renderTopControls() +
    `<div class="muted" style="margin-block-end:.75rem">${data.total.toLocaleString()} results in ${esc(state.scope)} for "${esc(state.q)}"</div>` +
    (rows ? `<section class="results">${rows}</section>` : `<div class="empty">No results found.</div>`) +
    `<div class="pager">
      <button id="prevS" ${state.offset===0?"disabled":""}>Prev</button>
      <span>${state.offset+1}–${Math.min(data.total, state.offset+data.items.length)} / ${data.total.toLocaleString()}</span>
      <button id="nextS" ${state.offset+state.limit>=data.total?"disabled":""}>Next</button>
    </div>`;
  bindTopControls();
  document.querySelectorAll(".hit").forEach(el => el.onclick = () => openBook(el.dataset.slug, Number(el.dataset.page) || 1));
  document.getElementById("prevS").onclick = () => { state.offset = Math.max(0, state.offset - state.limit); render(); window.scrollTo(0,0); };
  document.getElementById("nextS").onclick = () => { state.offset += state.limit; render(); window.scrollTo(0,0); };
}

async function openBook(slug, page){
  state.view = "reader";
  state.slug = slug;
  state.page = page;
  render();
}

async function renderReader(){
  const data = await api(`/api/book/${encodeURIComponent(state.slug)}?page=${state.page}`);
  const b = data.book;
  const p = data.page || {};
  const tocHtml = data.toc.length
    ? data.toc.map(t => `<button class="toc-item ur toc-l${Math.min(3,Math.max(1,t.level||1))}" data-p="${t.pdf_page || 1}">${esc(t.title_urdu || t.title_english)} <span class="muted">(${t.pdf_page || "?"})</span></button>`).join("")
    : `<div class="muted">No TOC entries</div>`;
  const hasImg = b.webp_pages_count > 0 && p.image_path;
  app.innerHTML = `
  <div class="reader-top">
    <button id="backBtn">Back</button>
    <div style="min-inline-size:0;flex:1">
      <div class="title-ur ur">${esc(b.title_urdu || b.title_english || b.slug)}</div>
      <div class="muted">${esc(b.author_english || b.author_urdu || "")} · ${b.page_count} pages · ${esc(b.batch_id)}</div>
    </div>
    <button id="fsDown">A-</button>
    <button id="fsUp">A+</button>
    ${hasImg ? `<button id="scanToggle">${state.showScan ? "Hide Scan" : "Show Scan"}</button>` : ""}
  </div>
  <div class="pager" style="justify-content:flex-start;margin-block:0 1rem">
    <button id="prevP" ${state.page<=1?"disabled":""}>Prev Page</button>
    <input type="number" id="jumpP" min="1" max="${b.page_count}" value="${state.page}" style="inline-size:90px">
    <button id="goP">Go</button>
    <span class="muted">of ${b.page_count}${p.printed_page!=null?` · Printed: ${p.printed_page}`:""}</span>
    <button id="nextP" ${state.page>=b.page_count?"disabled":""}>Next Page</button>
  </div>
  <section class="reader">
    <aside class="side">
      <strong style="display:block;margin-block-end:.4rem">Contents (${data.toc.length})</strong>
      ${tocHtml}
    </aside>
    <div class="pane-wrap ${hasImg && state.showScan ? "" : "single"}">
      <article class="pane">
        <div class="page-text ur" style="--fs:${state.fontSize}rem">${p.text ? esc(p.text) : `<span class="muted">${p.is_blank ? "Marked blank page" : "No transcribed text for this page"}</span>`}</div>
      </article>
      ${hasImg && state.showScan ? `<div class="pane"><img class="scan" src="/media/${encodeURIComponent(b.slug)}/${esc(p.image_path)}" alt="Page ${state.page}"></div>` : ""}
    </div>
  </section>`;
  document.getElementById("backBtn").onclick = () => { state.view = state.q ? "search" : "browse"; render(); };
  document.getElementById("prevP").onclick = () => { if(state.page>1){ state.page--; render(); } };
  document.getElementById("nextP").onclick = () => { if(state.page<b.page_count){ state.page++; render(); } };
  document.getElementById("goP").onclick = () => {
    const v = Math.min(b.page_count, Math.max(1, parseInt(document.getElementById("jumpP").value, 10) || 1));
    state.page = v; render();
  };
  document.getElementById("fsDown").onclick = () => { state.fontSize = Math.max(0.9, +(state.fontSize - 0.15).toFixed(2)); render(); };
  document.getElementById("fsUp").onclick = () => { state.fontSize = Math.min(2.4, +(state.fontSize + 0.15).toFixed(2)); render(); };
  const stBtn = document.getElementById("scanToggle");
  if(stBtn) stBtn.onclick = () => { state.showScan = !state.showScan; render(); };
  document.querySelectorAll(".toc-item").forEach(el => el.onclick = () => { state.page = Number(el.dataset.p) || 1; render(); });
  window.onkeydown = e => {
    if(aboutDlg.open || state.view !== "reader" || ["INPUT","SELECT","TEXTAREA"].includes(document.activeElement.tagName)) return;
    if(e.key === "ArrowRight" && state.page < b.page_count){ state.page++; render(); }
    if(e.key === "ArrowLeft" && state.page > 1){ state.page--; render(); }
  };
}

async function render(){
  try{
    if(state.view === "reader") await renderReader();
    else if(state.view === "search") await renderSearch();
    else await renderBrowse();
  }catch(err){
    app.innerHTML = `<div class="empty">${esc(err.message)}</div>`;
  }
}

document.getElementById("homeBtn").onclick = () => { state.view = "browse"; state.q = ""; state.offset = 0; render(); };
const aboutDlg = document.getElementById("aboutDlg");
document.getElementById("aboutBtn").onclick = () => { if(!aboutDlg.open) aboutDlg.showModal(); };
document.getElementById("aboutClose").onclick = () => aboutDlg.close();
aboutDlg.addEventListener("click", e => { if(e.target === aboutDlg) aboutDlg.close(); });
loadMeta().then(render);
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, body_str):
        body = body_str.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        qs = parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            return self.send_html(PAGE_HTML)

        if path.startswith("/media/"):
            rel = path[len("/media/"):].lstrip("/")
            target = (BOOKS_DIR / rel).resolve()
            if not str(target).startswith(str(BOOKS_DIR)) or not target.is_file():
                self.send_error(404)
                return
            mime = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        conn = get_conn()
        try:
            if path == "/api/stats":
                row = conn.execute("SELECT * FROM v_library_stats").fetchone()
                return self.send_json(dict(row))

            if path == "/api/filters":
                authors = [
                    dict(r)
                    for r in conn.execute(
                        """SELECT a.id,
                                  COALESCE(NULLIF(a.name_english,''), NULLIF(a.name_urdu,''), 'Unknown') AS label,
                                  COUNT(b.id) AS cnt
                           FROM authors a
                           JOIN books b ON b.author_id = a.id
                           GROUP BY a.id
                           ORDER BY cnt DESC, label"""
                    ).fetchall()
                ]
                batches = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT batch_id, extracted_count FROM batches WHERE extracted_count > 0 ORDER BY wave, account"
                    ).fetchall()
                ]
                return self.send_json({"authors": authors, "batches": batches})

            if path == "/api/books":
                offset = max(0, int(qs.get("offset", ["0"])[0]))
                limit = min(100, max(1, int(qs.get("limit", ["24"])[0])))
                where, params = [], []
                if qs.get("author_id"):
                    where.append("b.author_id = ?")
                    params.append(int(qs["author_id"][0]))
                if qs.get("batch_id"):
                    where.append("b.batch_id = ?")
                    params.append(qs["batch_id"][0])
                if qs.get("missing_webps") == ["1"]:
                    where.append("b.has_all_webps = 0")
                clause = ("WHERE " + " AND ".join(where)) if where else ""
                total = conn.execute(f"SELECT COUNT(*) FROM books b {clause}", params).fetchone()[0]
                rows = conn.execute(
                    f"""SELECT b.slug, b.title_urdu, b.title_english,
                               COALESCE(a.name_urdu,'') AS author_urdu,
                               COALESCE(a.name_english,'') AS author_english,
                               b.batch_id, b.page_count, b.toc_count, b.has_cover, b.has_all_webps
                        FROM books b
                        LEFT JOIN authors a ON a.id = b.author_id
                        {clause}
                        ORDER BY b.batch_id, b.slug LIMIT ? OFFSET ?""",
                    params + [limit, offset],
                ).fetchall()
                return self.send_json({"total": total, "items": [dict(r) for r in rows]})

            if path == "/api/search":
                q = (qs.get("q", [""])[0]).strip()
                scope = qs.get("scope", ["pages"])[0]
                offset = max(0, int(qs.get("offset", ["0"])[0]))
                limit = min(100, max(1, int(qs.get("limit", ["24"])[0])))
                if not q:
                    return self.send_json({"total": 0, "items": []})
                match_expr = fts_phrase(q)
                norm_expr = fts_phrase(normalize_query(q))
                if scope == "books":
                    total = conn.execute("SELECT COUNT(*) FROM books_fts WHERE books_fts MATCH ?", (match_expr,)).fetchone()[0]
                    rows = conn.execute(
                        """SELECT b.slug, b.title_urdu, b.title_english, b.author_urdu, b.author_english, b.page_count
                           FROM books_fts f JOIN v_books_full b ON b.id = f.book_id
                           WHERE books_fts MATCH ? ORDER BY rank LIMIT ? OFFSET ?""",
                        (match_expr, limit, offset),
                    ).fetchall()
                    return self.send_json({"total": total, "items": [dict(r) for r in rows]})
                if scope == "toc":
                    expr = f"({match_expr}) OR (title_normalized:({norm_expr}))" if norm_expr else match_expr
                    total = conn.execute("SELECT COUNT(*) FROM toc_fts WHERE toc_fts MATCH ?", (expr,)).fetchone()[0]
                    rows = conn.execute(
                        """SELECT b.slug, t.title_urdu, t.title_english, t.pdf_page, b.title_urdu AS book_title_urdu, b.title_english AS book_title_english
                           FROM toc_fts f
                           JOIN toc_entries t ON t.id = f.toc_id
                           JOIN books b ON b.id = t.book_id
                           WHERE toc_fts MATCH ? ORDER BY rank LIMIT ? OFFSET ?""",
                        (expr, limit, offset),
                    ).fetchall()
                    return self.send_json({"total": total, "items": [dict(r) for r in rows]})
                expr = f"text_normalized:({norm_expr})" if norm_expr else match_expr
                total = conn.execute("SELECT COUNT(*) FROM pages_fts WHERE pages_fts MATCH ?", (expr,)).fetchone()[0]
                rows = conn.execute(
                    """SELECT f.slug, f.page_number, f.printed_page, b.title_urdu,
                              snippet(pages_fts, 4, '__M__', '__E__', ' ... ', 20) AS raw_snip
                       FROM pages_fts f
                       JOIN books b ON b.id = f.book_id
                       WHERE pages_fts MATCH ?
                       ORDER BY rank LIMIT ? OFFSET ?""",
                    (expr, limit, offset),
                ).fetchall()
                items = []
                for r in rows:
                    d = dict(r)
                    safe = html.escape(d.pop("raw_snip") or "")
                    d["snippet"] = safe.replace("__M__", "<mark>").replace("__E__", "</mark>")
                    items.append(d)
                return self.send_json({"total": total, "items": items})

            if path.startswith("/api/book/"):
                slug = path[len("/api/book/"):]
                page_num = max(1, int(qs.get("page", ["1"])[0]))
                book = conn.execute("SELECT * FROM v_books_full WHERE slug = ?", (slug,)).fetchone()
                if not book:
                    return self.send_json({"error": "Book not found"}, 404)
                page = conn.execute(
                    "SELECT page_number, printed_page, image_path, is_blank, blank_reason, text FROM book_pages WHERE book_id = ? AND page_number = ?",
                    (book["id"], page_num),
                ).fetchone()
                toc = conn.execute(
                    "SELECT level, title_urdu, title_english, pdf_page, printed_page FROM toc_entries WHERE book_id = ? ORDER BY sort_order, id",
                    (book["id"],),
                ).fetchall()
                return self.send_json({
                    "book": dict(book),
                    "page": dict(page) if page else None,
                    "toc": [dict(t) for t in toc],
                })

            return self.send_json({"error": "Not found"}, 404)
        except Exception as exc:
            return self.send_json({"error": str(exc)}, 500)
        finally:
            conn.close()

if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}"
    print(f"Maktaba v2.0 Reader running at {url} (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
