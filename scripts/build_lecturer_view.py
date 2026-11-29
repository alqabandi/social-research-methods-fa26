#!/usr/bin/env python3
"""Build a lecturer view: Arabic slide (top-left), English slide (bottom-left),
speaker notes (right). Usage:
  python3 build_lecturer_view.py AR_SLIDES.html EN_SLIDES.html NOTES.html OUT.html [EN_NOTES.html]
With EN_NOTES, the notes panel gets an عربي/EN toggle (button or the L key).
Paths can be relative to any working directory; the slide iframes are linked
relative to OUT.html, so keep the decks next to it (or move them together)."""
import sys, os, re, json, html as H
from urllib.parse import quote

ar, en, notes, out = sys.argv[1:5]
notes_en = sys.argv[5] if len(sys.argv) > 5 else None

def src_from_out(path):
    rel = os.path.relpath(path, os.path.dirname(os.path.abspath(out)))
    return quote(rel.replace(os.sep, '/'))

def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()

def text_of(fragment):
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', fragment))).strip()

def section_body(doc, open_match):
    """Return the inner HTML of the <section> whose opening tag is open_match."""
    depth, pos = 1, open_match.end()
    tok = re.compile(r'<section\b|</section\s*>')
    while depth:
        m = tok.search(doc, pos)
        if not m:
            return doc[open_match.end():]
        depth += -1 if m.group().startswith('</') else 1
        pos = m.end()
    return doc[open_match.end():m.start()]

def slide_titles(path):
    doc = read(path)
    i = doc.find('<div class="slides"')
    doc = doc[i:] if i >= 0 else doc
    titles, pos = [], 0
    sec = re.compile(r'<section\b[^>]*>')
    while True:
        m = sec.search(doc, pos)
        if not m:
            break
        body = section_body(doc, m)
        h = re.search(r'<h[12]\b[^>]*>(.*?)</h[12]>', body, re.S)
        titles.append(text_of(h.group(1)) if h else '')
        pos = m.end() + len(body)          # skip past this whole slide
    return titles

ar_t, en_t = slide_titles(ar), slide_titles(en)
n = len(ar_t)
if len(en_t) != n:
    print(f'WARNING: Arabic deck has {n} slides, English has {len(en_t)}')

def parse_notes(path):
    doc = read(path)
    out = {}
    for m in re.finditer(r'<section\b[^>]*\bid="(?:الشريحة|slide)-(\d+)[^"]*"[^>]*>', doc):
        body = section_body(doc, m)
        h = re.search(r'<h[1-6]\b[^>]*>(.*?)</h[1-6]>', body, re.S)
        title = ''
        if h:
            title = re.sub(r'^(?:الشريحة|Slide)\s*\d+\s*[—-]\s*', '', text_of(h.group(1)))
            body = body[:h.start()] + body[h.end():]
        out[int(m.group(1))] = {'t': title, 'h': body.strip()}
    return out

note_html = parse_notes(notes)
note_en = parse_notes(notes_en) if notes_en else {}

slides = []
for i in range(n):
    k = i + 1
    nh, ne = note_html.get(k), note_en.get(k)
    slides.append({'ar': ar_t[i], 'en': en_t[i] if i < len(en_t) else '',
                   'nt': nh['t'] if nh else '', 'notes': nh['h'] if nh else '',
                   'nte': ne['t'] if ne else '', 'notesEn': ne['h'] if ne else ''})

missing = [i + 1 for i, s in enumerate(slides) if not s['notes']]
missing_en = [i + 1 for i, s in enumerate(slides) if not s['notesEn']] if notes_en else []
data = json.dumps(slides, ensure_ascii=False).replace('</', '<\\/')

page = r'''<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lecturer View</title>
<style>
:root{--bg:#eef0f3;--panel:#fff;--ink:#1d2433;--muted:#6b7385;--line:#d7dbe2;--accent:#147D79;--navy:#1B2A4A;--instr-bg:#fff4d6;--instr-ink:#7a4f00;--notes-size:24px;--left:44%}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);font-family:-apple-system,"SF Arabic","Geeza Pro","Noto Naskh Arabic",Tahoma,sans-serif;overflow:hidden}
#app{display:grid;grid-template-columns:var(--left) 6px 1fr;height:100vh;direction:ltr}
#slides{display:grid;grid-template-rows:1fr 1fr;gap:6px;padding:6px;min-height:0}
.pane{display:flex;flex-direction:column;background:var(--navy);border-radius:8px;overflow:hidden;min-height:0}
.pane .box{position:relative;flex:1;min-height:0}
.pane iframe{position:absolute;inset:0;width:100%;height:100%;border:0;background:#fff}
.pane .shield{position:absolute;inset:0;z-index:2}
.pane .tag{color:#fff;font:600 11px/1 -apple-system,sans-serif;padding:5px 10px;letter-spacing:.06em;opacity:.85}
#drag{cursor:col-resize;background:var(--line)}
#drag:hover{background:var(--accent)}
#right{display:flex;flex-direction:column;min-height:0;background:var(--panel);direction:rtl}
#bar{display:flex;align-items:center;gap:10px;padding:10px 16px;background:var(--navy);color:#fff;flex-wrap:wrap}
#num{font:700 28px/1 -apple-system,sans-serif;direction:ltr;min-width:110px;text-align:center}
#num small{font-size:15px;opacity:.6;font-weight:500}
#bar button{background:rgba(255,255,255,.12);color:#fff;border:1px solid rgba(255,255,255,.25);border-radius:6px;padding:6px 12px;font-size:16px;cursor:pointer}
#bar button:hover{background:rgba(255,255,255,.25)}
#goto{width:64px;padding:6px;border-radius:6px;border:0;font-size:16px;text-align:center;direction:ltr}
#clock{margin-inline-start:auto;font:600 18px/1 ui-monospace,Menlo,monospace;direction:ltr;cursor:pointer;opacity:.85}
#titles{padding:12px 20px 10px;border-bottom:1px solid var(--line)}
#titles .ar{font-size:24px;font-weight:700;color:var(--navy)}
#titles .en{font-size:15px;color:var(--muted);direction:ltr;text-align:left;margin-top:2px}
#notes{flex:1;overflow-y:auto;padding:16px 24px 40px;font-size:var(--notes-size);line-height:1.75}
#notes ol,#notes ul{padding-inline-start:1.3em;margin:0}
#notes li{margin:0 0 .7em}
#notes p{margin:0 0 .7em}
#notes strong{background:var(--instr-bg);color:var(--instr-ink);padding:.05em .25em;border-radius:4px;font-weight:700}
#notes em{font-style:normal}
#notes table{border-collapse:collapse;font-size:.85em;margin:.5em 0}
#notes td,#notes th{border:1px solid var(--line);padding:.3em .6em}
#notes .empty{color:var(--muted);font-style:italic}
#next{padding:8px 20px;border-top:1px solid var(--line);color:var(--muted);font-size:15px;background:#f7f8fa}
#next b{color:var(--ink);font-weight:600}
#help{font-size:12px;opacity:.6;direction:ltr}
#lang{display:inline-flex;border:1px solid rgba(255,255,255,.25);border-radius:6px;overflow:hidden;direction:ltr}
#bar #lang button{border:0;border-radius:0;padding:6px 10px;background:transparent;opacity:.6}
#bar #lang button.on{background:var(--accent);opacity:1;font-weight:700}
body.en #titles .ar{direction:ltr;text-align:left}
body.en #titles .en{direction:rtl;text-align:right}
body.en #notes,body.en #next{direction:ltr;text-align:left}
</style></head>
<body>
<div id="app">
  <div id="slides">
    <div class="pane"><div class="tag">عربي · ON SCREEN</div><div class="box"><iframe id="fAR" src="__AR__"></iframe><div class="shield"></div></div></div>
    <div class="pane"><div class="tag">ENGLISH</div><div class="box"><iframe id="fEN" src="__EN__"></iframe><div class="shield"></div></div></div>
  </div>
  <div id="drag" title="Drag to resize"></div>
  <div id="right">
    <div id="bar">
      <button id="prev" title="Previous (← / PageUp)">السابق</button>
      <div id="num"></div>
      <button id="nextb" title="Next (→ / Space / PageDown)">التالي</button>
      <input id="goto" type="number" min="1" placeholder="#" title="Type a slide number, press Enter">
      <button id="smaller" title="Smaller notes text">A−</button>
      <button id="bigger" title="Bigger notes text">A+</button>
      <span id="lang" title="Notes language (L)"><button data-l="ar">عربي</button><button data-l="en">EN</button></span>
      <span id="clock" title="Lecture time — click to reset">00:00</span>
    </div>
    <div id="titles"><div class="ar"></div><div class="en"></div></div>
    <div id="notes"></div>
    <div id="next"></div>
  </div>
</div>
<script>
const S = __DATA__;
const N = S.length;
const fAR = document.getElementById('fAR'), fEN = document.getElementById('fEN');
const store = {get(k){try{return localStorage.getItem('lv:'+k)}catch(e){return null}}, set(k,v){try{localStorage.setItem('lv:'+k,v)}catch(e){}}};
let cur = Math.min(Math.max(parseInt(store.get('slide')||'0',10)||0,0),N-1);

function tell(frame, i){
  // Reveal 5 swaps into "scroll view" when a pane is under 435px wide, which breaks slide() and hides fragments.
  try{
    frame.contentWindow.postMessage(JSON.stringify({method:'configure',args:[{scrollActivationWidth:0}]}),'*');
    frame.contentWindow.postMessage(JSON.stringify({method:'slide',args:[i,0,999]}),'*');
  }catch(e){}
}
function syncFrames(){ tell(fAR,cur); tell(fEN,cur); }
const HAS_EN = S.some(s=>s.notesEn);
let lang = HAS_EN && store.get('lang')==='en' ? 'en' : 'ar';
if (!HAS_EN) document.getElementById('lang').style.display = 'none';
const titleAr = s=>s.nt||s.ar, titleEn = s=>s.nte||s.en;
function render(){
  const s = S[cur], E = lang==='en';
  document.body.classList.toggle('en', E);
  document.querySelectorAll('#lang button').forEach(b=>b.classList.toggle('on', b.dataset.l===lang));
  document.getElementById('num').innerHTML = (cur+1)+' <small>/ '+N+'</small>';
  document.querySelector('#titles .ar').textContent = E ? titleEn(s) : titleAr(s);
  document.querySelector('#titles .en').textContent = E ? titleAr(s) : s.en;
  const nb = document.getElementById('notes');
  nb.innerHTML = (E ? s.notesEn : s.notes) || '<p class="empty">ما في ملاحظات لهالشريحة بعد — no notes yet for this slide.</p>';
  nb.scrollTop = 0;
  const nx = S[cur+1];
  document.getElementById('next').innerHTML = nx ? (E ? 'Next: ' : 'التالي: ')+'<b></b>' : '<b>آخر شريحة · last slide</b>';
  if (nx) document.querySelector('#next b').textContent = (cur+2)+' — '+(E ? titleEn(nx) : titleAr(nx));
  store.set('slide', cur);
  syncFrames();
}
function setLang(l){ if(!HAS_EN) return; lang = l; store.set('lang', l); render(); window.focus(); }
document.querySelectorAll('#lang button').forEach(b=>b.onclick = ()=>setLang(b.dataset.l));
function go(i){ cur = Math.min(Math.max(i,0),N-1); render(); window.focus(); }

document.getElementById('prev').onclick = ()=>go(cur-1);
document.getElementById('nextb').onclick = ()=>go(cur+1);
const gt = document.getElementById('goto');
gt.addEventListener('keydown', e=>{ if(e.key==='Enter'){ const v=parseInt(gt.value,10); if(v) go(v-1); gt.value=''; gt.blur(); } e.stopPropagation(); });

document.addEventListener('keydown', e=>{
  if (e.target === gt) return;
  const k = e.key;
  if (['ArrowRight','ArrowDown','PageDown',' ','Enter'].includes(k)) { e.preventDefault(); go(cur+1); }
  else if (['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(k)) { e.preventDefault(); go(cur-1); }
  else if (k==='Home') go(0);
  else if (k==='End') go(N-1);
  else if (k==='g' || k==='G') { e.preventDefault(); gt.focus(); }
  else if (k==='l' || k==='L') setLang(lang==='en' ? 'ar' : 'en');
  else if (k==='+' || k==='=') size(2);
  else if (k==='-') size(-2);
});

let fs = parseInt(store.get('fs')||'24',10);
function size(d){ fs = Math.min(Math.max(fs+d,14),48); document.documentElement.style.setProperty('--notes-size', fs+'px'); store.set('fs',fs); }
size(0);
document.getElementById('smaller').onclick = ()=>{size(-2); window.focus();};
document.getElementById('bigger').onclick = ()=>{size(2); window.focus();};

// draggable divider
const savedLeft = store.get('left'); if (savedLeft) document.documentElement.style.setProperty('--left', savedLeft);
const drag = document.getElementById('drag'); let dragging=false;
drag.addEventListener('mousedown', e=>{dragging=true; document.querySelectorAll('.shield').forEach(x=>x.style.pointerEvents='auto'); e.preventDefault();});
window.addEventListener('mousemove', e=>{ if(!dragging) return; const p = Math.min(Math.max(e.clientX/window.innerWidth*100,20),75).toFixed(1)+'%'; document.documentElement.style.setProperty('--left', p); });
window.addEventListener('mouseup', ()=>{ if(dragging){dragging=false; store.set('left', getComputedStyle(document.documentElement).getPropertyValue('--left').trim());} });

// lecture clock
let t0 = Date.now();
const clock = document.getElementById('clock');
clock.onclick = ()=>{ t0 = Date.now(); };
setInterval(()=>{ const s=Math.floor((Date.now()-t0)/1000); clock.textContent = (s>=3600? Math.floor(s/3600)+':' : '') + String(Math.floor(s/60)%60).padStart(2,'0')+':'+String(s%60).padStart(2,'0'); }, 1000);

// frames: re-sync once each deck has loaded (and a couple of retries while Reveal initialises)
[fAR,fEN].forEach(f=>f.addEventListener('load', ()=>{ [200,700,1500,3000].forEach(ms=>setTimeout(()=>{tell(f,cur); window.focus();}, ms)); }));
render();
</script>
</body></html>'''
page = (page.replace('__DATA__', data)
            .replace('__AR__', H.escape(src_from_out(ar)))
            .replace('__EN__', H.escape(src_from_out(en))))
open(out, 'w', encoding='utf-8').write(page)
print(f'Wrote {out}: {n} slides, notes for {n-len(missing)}.')
if missing:
    print('No notes for slides:', missing[0], '...', missing[-1] if len(missing) > 1 else '', f'({len(missing)} total)')
if notes_en:
    print(f'English notes for {n-len(missing_en)} slides.' + (f' Missing: {missing_en}' if missing_en else ''))
