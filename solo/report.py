"""Local, self-contained report. All incident content is escaped before formatting."""
import re
from html import escape

def prose(text):
    parts = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        heading = re.match(r'^#{1,6}\s+', line)
        tag = 'h3' if heading else 'p'
        line = line[heading.end():] if heading else re.sub(r'^[-*] ', '• ', line)
        line = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', escape(line))
        line = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', line)
        parts.append(f'<{tag}>{line}</{tag}>')
    return ''.join(parts)

def basic_report(records, mode):
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>OpsMemory AI | Incident review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0a101c;color:#eef3ff;font:16px/1.55 system-ui;overflow-wrap:anywhere}
main{max-width:1120px;margin:auto;padding:28px 5% 80px}header,.line{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{border-bottom:1px solid #2b364a;padding-bottom:20px;font-weight:700;font-size:21px}
i{color:#68dfcb;font-style:normal}small,.meta,dt{font:13px/1.6 ui-monospace,monospace;color:#acbbd4}
h1{letter-spacing:-1.3px;margin:32px 0 0;font-size:clamp(27px,4vw,38px)}h2{line-height:1.3;font-size:22px;letter-spacing:-.4px}
nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:14px;margin:20px 0 32px}
a{color:inherit;text-decoration:none}nav a,article{background:#131e31;border:1px solid #2b3b56;border-radius:16px;padding:20px}
nav a:hover,article:target{border-color:#78a4ff}nav a{display:flex;flex-direction:column;justify-content:space-between;gap:14px}
article{padding:clamp(16px,4vw,32px);margin:20px 0;scroll-margin:15px}
b{font-size:13px;color:#ffd68b;background:#392e24;border-radius:8px;padding:4px 10px}b.done{color:#76e8cd;background:#153936}
details,aside{padding:16px 18px;border-radius:10px;margin:16px 0;background:#1b2b47}
summary{cursor:pointer;color:#c1d5ff;font-weight:650}summary:hover,a:hover{color:#84e7da}
aside{border-left:3px solid #64dabc;background:#102d32}p,dd{color:#cdd9ea;margin:9px 0 14px}
h3{font-size:17px;margin:20px 0 6px}strong{color:#fff}dt{margin-top:12px}li{padding:12px 0;border-top:1px solid #354660}
ol{padding-left:24px;margin-bottom:0}li small{display:block}footer{margin-top:22px}
</style><main id="top"><header><span><i>◈</i> OpsMemory AI</span><small>"""+escape(mode)+"""</small></header>
<h1>Incident review</h1>"""
    resolved = sum(r.get('outcome')=='resolved' for r in records)
    opened = sum('outcome' not in r for r in records)
    page += f'<div class="meta">Synthetic data · {len(records)} total · {opened} open · {resolved} resolved</div>'
    cards, articles = [], []
    for n, r in reversed(list(enumerate(records))):
        status = r.get('outcome','open')
        badge = '<b class="'+('done' if status=='resolved' else '')+'">'+escape(status.title())+'</b>'
        ticket = escape(r['id'])
        title = escape(r['incident'])
        count = len(r['evidence'])
        label = f'{count} recalled '+('entry' if count==1 else 'entries')
        cards.append(f'<a href="#ticket{n}"><div class="line"><small>{ticket}</small>{badge}</div><strong>{title}</strong><small>{label} →</small></a>')
        detail = f'<article id="ticket{n}"><div class="line"><small>{ticket} · {escape(r["time"])}</small>{badge}</div><h2>{title}</h2>'
        for previous in records[:n][::-1]:
            if previous.get("record") and any(previous["id"] in row for row in r["evidence"]):
                detail += f'<aside><i>Earlier incident · {escape(previous["id"])}</i><p>{escape(previous["incident"])}</p><small>From the local history · {escape(previous["outcome"])}</small></aside>'
                break
        if count:
            detail += f'<details><summary>Evidence at analysis time · {label}</summary><ol>'
            for row in r['evidence']:
                source, sep, text = row.partition(' · ')
                if not sep: text,source = row,''
                detail += '<li>'+escape(text)
                if source:
                    detail += '<small title="'+escape(source)+'">Source '+escape(source[:8])+'…</small>'
                detail += '</li>'
            detail += '</ol></details>'
        else:
            detail += '<p>No matching evidence was returned at analysis time.</p>'
        if r.get('record'):
            detail += '<aside><i>Engineer report</i><p>'+escape(r['record'])+'</p></aside>'
        detail += '<div class="meta">Suggested checks · unverified</div>'+prose(r['advice'])
        articles.append(detail+'<footer><a href="#top">↑ Back to overview</a></footer></article>')
    return page+'<nav>'+''.join(cards)+'</nav>'+''.join(articles)+'</main></html>'

def render(records, mode):
    """Embed a local snapshot without exposing raw markup or credentials."""
    import json
    from pathlib import Path
    bundle = Path(__file__).with_name('dashboard.bundle')
    if not bundle.exists():
        return basic_report(records, mode)
    allowed = ('id','time','incident','evidence','advice','record','outcome')
    data = [{k:r[k] for k in allowed if k in r} for r in records]
    snapshot = json.dumps({'mode':mode,'records':data}).replace('<',r'\u003c')
    tag = '<script type="application/json" id="snapshot">'+snapshot+'</script>'
    return bundle.read_text(encoding='utf-8').replace('<body>', '<body>'+tag, 1)
