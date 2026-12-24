import base64, json, glob, html, pathlib, re, sys, datetime
MEDIA = pathlib.Path(sys.argv[1]).resolve().parent / "media"  # <folder>/media beside <folder>/notes
def image(b):
    """Thumbnail from the local media/ folder, embedded so the preview works offline and wherever it is opened."""
    f = MEDIA / (b["asset"][:-len(".webp")] + ".thumb.webp")
    w, h = b["width"], b["height"]
    credit = md(b["credit"]) + (" · " + md(b["licence"]) if b.get("licence") else "")
    cap = f'<figcaption>{md(b["caption"])}<span class="credit">{credit}</span></figcaption>'
    if not f.exists():
        return f'<figure class="img"><div class="missing">Image not in media/: {html.escape(b["asset"])}</div>{cap}</figure>'
    src = "data:image/webp;base64," + base64.b64encode(f.read_bytes()).decode()
    return f'<figure class="img"><img src="{src}" alt="{html.escape(b["alt"], quote=True)}" width="{w}" height="{h}" loading="lazy">{cap}</figure>'
TODAY = datetime.date(2026,12,12)
def md(t):
    t = html.escape(t or "")
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return t
def tex(t): return f'<span class="tex" data-tex="{html.escape(t, quote=True)}">{html.escape(t)}</span>'

def block(b):
    k=b["type"]
    if k=="paragraph": return f"<p>{md(b['text'])}</p>"
    if k=="bullets":
        return "<ul>"+"".join(f"<li>{'<strong>'+md(i['label'])+':</strong> ' if i.get('label') else ''}{md(i['text'])}</li>" for i in b["items"])+"</ul>"
    if k=="key_terms":
        return '<dl class="terms">'+"".join(f"<dt>{md(i['term'])}</dt><dd>{md(i['definition'])}</dd>" for i in b["items"])+"</dl>"
    if k=="table":
        cap=f"<caption>{md(b['caption'])}</caption>" if b.get("caption") else ""
        head="".join(f"<th>{md(c)}</th>" for c in b["columns"])
        rows="".join("<tr>"+"".join(f"<td>{md(c)}</td>" for c in r)+"</tr>" for r in b["rows"])
        return f'<div class="scroll"><table class="stack">{cap}<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
    if k=="formula":
        lab=f'<div class="lab">{md(b["label"])}</div>' if b.get("label") else ""
        where=""
        if b.get("where"): where="<ul class='where'>"+"".join(f"<li>{tex(w['symbol'])} = {md(w['meaning'])}</li>" for w in b["where"])+"</ul>"
        return f'<div class="formula">{lab}<div class="fx">{tex(b["latex"])}</div>{where}</div>'
    if k=="worked_example":
        steps="".join(f"<li>{md(s)}</li>" for s in b["steps"])
        return f'<div class="box ex"><div class="lab">Worked example</div><p>{md(b["prompt"])}</p><ol>{steps}</ol><p class="ans"><strong>Answer:</strong> {md(b["answer"])}</p></div>'
    if k=="mcq_angles":
        return '<div class="box asked"><div class="lab">How it\'s asked</div><ul>'+"".join(f"<li>{md(i['angle'])}</li>" for i in b["items"])+"</ul></div>"
    if k=="confusion_pair":
        a,bb=b["a"],b["b"]
        return (f'<div class="pair"><div class="side"><div class="term">{md(a["term"])}</div><p>{md(a["definition"])}</p></div>'
                f'<div class="side"><div class="term">{md(bb["term"])}</div><p>{md(bb["definition"])}</p></div>'
                f'<div class="pairfoot"><p><strong>Difference:</strong> {md(b["difference"])}</p><p><strong>Test:</strong> {md(b["test"])}</p><p><strong>Common error:</strong> {md(b["common_error"])}</p></div></div>')
    if k=="figures":
        out=[]
        for f in b["items"]:
            stale = datetime.date.fromisoformat(f["stale_by"]) < TODAY
            badge = '<span class="stale">Re-check</span>' if stale else ""
            val = md(f["value"]) + (md(f.get("unit","")) if f.get("unit") else "")
            src = f' · <a href="{html.escape(f["source_url"])}">source</a>' if f.get("source_url") else ""
            out.append(f'<div class="fig"><div class="figv">{val}</div><div class="figc">{md(f["claim"])} {badge}<div class="figm">{md(f["institution"])}, as of {f["as_of"]} · re-check by {f["stale_by"]}{src}</div></div></div>')
        return '<div class="figs">'+"".join(out)+"</div>"
    if k=="flow":
        cap=f'<div class="lab">{md(b["caption"])}</div>' if b.get("caption") else ""
        return f'<div class="flow">{cap}<ol>'+"".join(f"<li><strong>{md(s['label'])}</strong>{'<span>'+md(s['detail'])+'</span>' if s.get('detail') else ''}</li>" for s in b["steps"])+"</ol></div>"
    if k=="faq":
        return "".join(f"<details><summary>{md(i['q'])}</summary><p>{md(i['a'])}</p></details>" for i in b["items"])
    if k=="svg_figure":
        return f'<figure>{b["svg"]}<figcaption>{md(b.get("caption",""))}</figcaption></figure>'
    if k=="image": return image(b)
    if k=="subsection":
        return f"<h4>{md(b['title'])}</h4>"+"".join(block(x) for x in b["blocks"])
    return ""

def note(n):
    rem="".join(f'<li><span class="q">{md(r["prompt"])}</span><span class="a">{md(r["answer"])}</span><span class="k">{r["key"]}</span></li>' for r in n["remember"])
    secs="".join(f'<section id="s-{s["key"]}"><h3>{md(s["title"])} <span class="k">#{s["key"]}</span></h3>{"".join(block(b) for b in s["blocks"])}</section>' for s in n["sections"])
    toc=" · ".join(f'<a href="#s-{s["key"]}">{md(s["title"])}</a>' for s in n["sections"])
    tr=n["topic_ref"]
    return f'''<article id="{n['card_code']}">
<div class="crumb">{md(tr['topic_name'])} › {md(tr.get('microtopic_name',''))}</div>
<h2>{md(n['title'])}</h2>
<p class="gist">{md(n['one_line'])}</p>
<p class="meta">{n.get('est_minutes','?')} min read · card <code>{n['card_code']}</code></p>
<nav class="toc">{toc}</nav>
<div class="remember"><div class="lab">Remember</div><ul>{rem}</ul></div>
{secs}</article>'''

files=sorted(glob.glob(sys.argv[1]+"/*.json")); notes=[json.load(open(f,encoding="utf-8")) for f in files]
title=sys.argv[2]
nav="".join(f'<a href="#{n["card_code"]}">{md(n["title"])}</a>' for n in notes)
body="".join(note(n) for n in notes)
page=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="claude:search" content="Review copy of study notes for government exam aspirants, rendered the way the learner page will show them. Each note has a gist, a Remember box, sections with tables, formulas, confusion pairs, worked examples and dated figures. Used to proofread notes before publishing.">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.11/katex.min.css">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#101418);--ink:light-dark(#101418,#eef1f4);--mut:light-dark(#5b6670,#9aa6b1);--line:light-dark(#e3e7eb,#26303a);--hl:light-dark(#ffd84a,#6b5a10);--soft:light-dark(#f5f7f9,#171e25)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Manrope,system-ui,sans-serif;overflow-x:clip}}
main{{max-width:860px;margin:0 auto;padding:0 18px 80px}}
h1{{font-size:clamp(30px,5vw,44px);line-height:1.05;margin:28px 0 8px}} h2{{font-size:28px;line-height:1.15;margin:6px 0}} h3{{font-size:20px;margin:34px 0 8px}} h4{{font-size:16px;margin:18px 0 6px}}
a{{color:inherit}} .k{{font-size:13px;color:var(--mut);font-weight:400}} .lab{{font-size:13px;font-weight:700;color:var(--mut);margin-bottom:6px}}
.scroll{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;margin:10px 0;font-size:15px}} th,td{{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}} caption{{text-align:left;font-weight:700;padding:4px 0}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;color:var(--mut)}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').querySelector('thead tr')?.cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<style>
.top{{background:var(--hl);color:#101418;padding:18px}} .top div{{max-width:860px;margin:0 auto}} .top p{{margin:4px 0}}
.notes{{display:flex;flex-wrap:wrap;gap:8px 18px;margin-top:10px;font-weight:600}}
</style>
<header class="top"><div><h1>{html.escape(title)}</h1><p>Review copy. Rendered the way the topic page will show each note. To correct something, reply with the card code and the section key (shown as #key) and what to change.</p><nav class="notes">{nav}</nav></div></header>
<style>
article{{border-top:3px solid var(--ink);margin-top:44px;padding-top:14px}} .crumb{{font-size:14px;color:var(--mut)}} .gist{{font-size:19px;line-height:1.45;margin:8px 0}} .meta{{color:var(--mut);font-size:14px;margin:0 0 10px}}
.toc{{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:14px;margin:8px 0 16px}}
.remember{{background:var(--soft);padding:14px 16px;border-radius:10px}} .remember ul{{list-style:none;padding:0;margin:0}} .remember li{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:4px 16px;padding:8px 0;border-bottom:1px solid var(--line)}} .remember li:last-child{{border:0}} .remember .q{{font-weight:600}} .remember .k{{grid-column:1/-1}}
@media(max-width:600px){{.remember li{{grid-template-columns:1fr}}}}
.box{{border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:14px 0}} .ans{{margin-bottom:0}}
.pair{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);border:1px solid var(--line);border-radius:10px;margin:14px 0;overflow:hidden}} .side{{padding:12px 16px}} .side+.side{{border-left:1px solid var(--line)}} .term{{font-weight:700}} .pairfoot{{grid-column:1/-1;background:var(--soft);padding:8px 16px}} .pairfoot p{{margin:4px 0}}
@media(max-width:600px){{.pair{{grid-template-columns:1fr}}.side+.side{{border-left:0;border-top:1px solid var(--line)}}}}
.figs{{display:grid;gap:10px;margin:14px 0}} .fig{{display:grid;grid-template-columns:auto minmax(0,1fr);gap:14px;align-items:start;background:var(--soft);border-radius:10px;padding:12px 16px}} .figv{{font-size:24px;font-weight:700;line-height:1.2;max-width:14ch}} .figm{{font-size:13px;color:var(--mut)}} .stale{{background:var(--hl);color:#101418;font-size:12px;font-weight:700;padding:2px 8px;border-radius:6px}}
.formula{{margin:14px 0}} .fx{{font-size:18px;overflow-x:auto;padding:6px 0}} .where{{font-size:15px}}
.flow ol{{counter-reset:s;list-style:none;padding:0;margin:8px 0;display:grid;gap:6px}} .flow li{{border-left:3px solid var(--ink);padding:4px 12px}} .flow li span{{display:block;color:var(--mut);font-size:15px}}
figure.img{{margin:14px 0}} figure.img img{{display:block;width:auto;height:auto;max-width:100%;max-height:33vh;border-radius:8px}} figure.img figcaption{{font-size:14px;margin-top:6px}} .credit{{display:block;font-size:12px;color:var(--mut)}} .missing{{border:1px dashed var(--line);border-radius:8px;padding:18px;color:var(--mut);font-size:14px}}
details{{border-bottom:1px solid var(--line);padding:8px 0}} summary{{font-weight:600;cursor:pointer;min-height:32px}} dl.terms dt{{font-weight:700;margin-top:8px}} dl.terms dd{{margin:2px 0 0}}
</style>
<main>{body}</main>
<script src="https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.11/katex.min.js"></script>
<script>{{for(const e of document.querySelectorAll('.tex')){{try{{katex.render(e.dataset.tex,e,{{throwOnError:false,displayMode:e.parentElement.classList.contains('fx')}})}}catch(x){{}}}}}}</script>
</body></html>'''
open(sys.argv[3],"w",encoding="utf-8").write(page)
print("ok", len(page))
