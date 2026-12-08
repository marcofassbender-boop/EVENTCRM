#!/usr/bin/env python3
"""Baut vorschau.html: die App mit Demo-Daten in einem iPhone-Rahmen, als eine einzige Datei.
Aufruf im Ordner davos-app:  python3 tools/build-vorschau.py
"""
import html, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
app = (root / 'index.html').read_text(encoding='utf-8')
jsqr = (root / 'jsQR.js').read_text(encoding='utf-8')

# 1) QR-Bibliothek einbetten, Home-Bildschirm-Links entfernen
app = app.replace('<script src="jsQR.js"></script>', '<script>' + jsqr + '</script>')
for line in ['<link rel="manifest" href="manifest.json">',
             '<link rel="apple-touch-icon" href="icon-180.png">',
             '<link rel="icon" type="image/png" href="icon-192.png">']:
    app = app.replace(line, '')

# 2) Eigener Speicher für die Demo, damit echte Daten nie berührt werden
app = app.replace("'davos.", "'davos-demo.")

# 3) Demo-Kontakte beim ersten Öffnen
seed = r"""
if (!ls.get('davos-demo.seeded', false)) {
  const ago = m => new Date(Date.now() - m * 60000).toISOString();
  contacts = [
    { id:'d1', createdAt:ago(26*60), updatedAt:ago(26*60), name:'Anna Beispiel', company:'Musterbank AG', role:'Chief Digital Officer',
      linkedin:'https://www.linkedin.com/in/anna-beispiel', place:'Belvedere, AI Lunch',
      note:'Anna Beispiel von der Musterbank. Will ihren Vorstand zu KI-Agenten fit machen, Interesse an einem Workshop im Februar.',
      followup:'Workshop-Angebot bis Ende Januar schicken', priority:'hoch' },
    { id:'d2', createdAt:ago(190), updatedAt:ago(190), name:'Jonas Muster', company:'Beispiel Logistics', role:'Head of Strategy',
      linkedin:'https://www.linkedin.com/in/jonas-muster', place:'Promenade, Panel Future of Work',
      note:'Jonas Muster, Beispiel Logistics. Sucht Keynote-Speaker für Führungskräftetagung im Mai.',
      followup:'Speaker-Profil von Karl schicken', priority:'mittel' },
    { id:'d3', createdAt:ago(35), updatedAt:ago(35), name:'', company:'', role:'',
      linkedin:'https://www.linkedin.com/in/xyz-123', place:'Kongresszentrum',
      note:'', followup:'', priority:'mittel' }
  ];
  ls.set(K.contacts, contacts);
  ls.set(K.lastPlace, 'Kongresszentrum');
  ls.set('davos-demo.seeded', true);
  // Beispielfoto (gezeichnet) für Anna
  setTimeout(() => {
    const cv = document.createElement('canvas'); cv.width = 1200; cv.height = 900;
    const g = cv.getContext('2d');
    g.fillStyle = '#DDF3FB'; g.fillRect(0, 0, 1200, 900);
    g.fillStyle = '#126AF8'; g.beginPath(); g.arc(420, 430, 230, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#052599'; g.fillRect(640, 260, 320, 320);
    g.fillStyle = '#69EE71'; g.beginPath(); g.moveTo(820, 760); g.lineTo(960, 520); g.lineTo(1100, 760); g.fill();
    cv.toBlob(b => FDB.put({ id:'demo-foto', cid:'d1', name:'foto.jpg', type:'image/jpeg', size:b.size, blob:b, createdAt:ago(26*60 - 5) })
      .then(() => { if (typeof renderList === 'function' && document.getElementById('list').classList.contains('on')) renderList(); }), 'image/jpeg', .85);
  }, 0);
}
"""
anchor = 'let contacts = ls.get(K.contacts, []);'
assert anchor in app
app = app.replace(anchor, anchor + seed)

# 4) Beispiel-Agenda unverschlüsselt einbetten (nur Beispieldaten, nie die echte Agenda), kein Passwort in der Vorschau
import base64, json, mimetypes
vorlage = root / 'tools' / 'agenda-vorlage'
def inline(v):
    if isinstance(v, list): return [inline(x) for x in v]
    if isinstance(v, dict): return {k: inline(x) for k, x in v.items()}
    if isinstance(v, str) and len(v) < 200 and '.' in v and (vorlage / v).is_file():
        mime = mimetypes.guess_type(v)[0] or 'application/octet-stream'
        return f'data:{mime};base64,' + base64.b64encode((vorlage / v).read_bytes()).decode()
    return v
demo = json.dumps(inline(json.loads((vorlage / 'agenda.json').read_text(encoding='utf-8'))), ensure_ascii=False).replace('</', '<\\/')
app = app.replace('</head>', '<script>window.DAVOS_DEMO_AGENDA = ' + demo + ';</script>\n</head>', 1)

# Service Worker in der Vorschau nicht registrieren
app = app.replace("if ('serviceWorker' in navigator && location.protocol === 'https:')", "if (false)")

page = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vorschau Davos</title>
<style>
:root{{--navy:#052599;--blue:#126AF8;--green:#69EE71;--night:#160123;--ice:#DDF3FB;--white:#fff}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:Inter,-apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;background:var(--ice);color:var(--night);
  min-height:100vh;display:flex;align-items:center;justify-content:center;gap:64px;padding:40px 24px;-webkit-font-smoothing:antialiased}}
.info{{max-width:380px}}
.eyebrow{{font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--blue)}}
h1{{font-size:48px;font-weight:800;line-height:.95;letter-spacing:-.035em;color:var(--navy);margin:14px 0 18px}}
.rule{{height:1px;background:var(--navy);margin-bottom:18px}}
p,li{{font-size:16px;line-height:1.5;font-weight:500}}
ol{{margin:14px 0 22px 20px}} li{{margin-bottom:6px}}
.note{{font-size:14px;color:rgba(22,1,35,.6)}}
button{{font:inherit;font-weight:800;font-size:16px;background:var(--navy);color:#fff;border:0;border-radius:0;min-height:52px;padding:0 22px;cursor:pointer;margin-bottom:16px}}
button:hover{{background:var(--green);color:var(--navy)}}
.phone{{flex:0 0 auto;width:414px;height:868px;background:var(--night);border-radius:58px;padding:12px;box-shadow:0 30px 60px rgba(5,37,153,.18)}}
.phone iframe{{width:390px;height:844px;border:0;border-radius:46px;background:#fff;display:block}}
@media (max-width:900px){{body{{flex-direction:column;gap:32px}}}}
@media (max-width:480px){{body{{padding:0;gap:0;display:block}} .info{{display:none}} .phone{{width:100%;height:100vh;border-radius:0;padding:0;transform:none;box-shadow:none}} .phone iframe{{width:100%;height:100%;border-radius:0}}}}
</style>
</head>
<body>
<div class="info">
  <span class="eyebrow">WEF Davos · Gedankenfabrik</span>
  <h1>Davos<br>Vorschau</h1>
  <div class="rule"></div>
  <p>So sieht die App auf dem iPhone aus, mit Beispielkontakten und einer Beispielagenda. Alles ist klickbar:</p>
  <ol>
    <li>Einen Kontakt antippen und bearbeiten</li>
    <li>„Neuer Kontakt“ › „Ohne QR-Code anlegen“</li>
    <li>„Export“ zeigt CSV und Text</li>
    <li>Drei Punkte oben rechts › „Agenda“, dann einen Termin antippen</li>
  </ol>
  <button type="button" id="reset">Demo zurücksetzen</button>
  <p class="note">Die Kamera und der Sprung in die LinkedIn-App funktionieren nur auf dem iPhone. Die Demo speichert getrennt von den echten Daten. Die echte App fragt zuerst nach dem Passwort, die Vorschau nicht.</p>
</div>
<div class="phone"><iframe id="app" title="Davos Kontakte" allow="camera" srcdoc="{html.escape(app, quote=True)}"></iframe></div>
<script>
const frame = document.getElementById('app'), appDoc = frame.srcdoc, phone = document.querySelector('.phone');
function fit(){{
  if (innerWidth <= 480){{ phone.style.zoom = ''; return; }}
  phone.style.zoom = Math.min(1, (innerHeight - 48) / 868).toFixed(3);
}}
addEventListener('resize', fit); fit();
document.getElementById('reset').addEventListener('click', () => {{
  frame.srcdoc = '<!DOCTYPE html><body></body>';   // App zuerst schließen, damit sie nichts zurückschreibt
  setTimeout(() => {{
    try {{ Object.keys(localStorage).filter(k => k.startsWith('davos-demo.')).forEach(k => localStorage.removeItem(k)); }} catch(e) {{}}
    try {{
      const r = indexedDB.deleteDatabase('davos-demo.files');
      r.onsuccess = r.onerror = r.onblocked = () => {{ frame.srcdoc = appDoc; }};
    }} catch(e) {{ frame.srcdoc = appDoc; }}
  }}, 150);
}});
</script>
</body>
</html>
"""
(root / 'vorschau.html').write_text(page, encoding='utf-8')
print('vorschau.html geschrieben,', len(page) // 1024, 'KB')
