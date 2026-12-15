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

# 1b) Ersatz-Speicher, wenn localStorage im Vorschau-Fenster gesperrt ist (dann gilt alles nur bis zum Neuladen)
shim = '''<script>
try { localStorage.setItem('__t', '1'); localStorage.removeItem('__t'); }
catch (e) {
  const m = {};
  Object.defineProperty(window, 'localStorage', { configurable:true, value:{
    getItem:k => (k in m ? m[k] : null), setItem:(k, v) => { m[k] = String(v); }, removeItem:k => { delete m[k]; },
    key:i => Object.keys(m)[i] ?? null, get length(){ return Object.keys(m).length; } } });
}
</script>'''
app = app.replace('<style>', shim + '\n<style>', 1)

# 2) Eigener Speicher für die Demo, damit echte Daten nie berührt werden
app = app.replace("'davos.", "'davos-demo.")

# 3) Demo-Kontakte beim ersten Öffnen
seed = r"""
if (!ls.get('davos-demo.seeded', false)) {
  const ago = m => new Date(Date.now() - m * 60000).toISOString();
  const C = (id, min, name, company, role, slug, place, note, followup, priority) =>
    ({ id, createdAt:ago(min), updatedAt:ago(min), name, company, role, linkedin: slug ? 'https://www.linkedin.com/in/' + slug : '', place, note, followup, priority });
  contacts = [
    C('d1', 26*60, 'Anna Beispiel', 'Musterbank AG', 'Chief Digital Officer', 'anna-beispiel', 'Belvedere, Welcome Dinner',
      'Anna Beispiel von der Musterbank. Will ihren Vorstand zu KI-Agenten fit machen, Interesse an einem Workshop im Februar.', 'Workshop-Angebot bis Ende Januar schicken', 'hoch'),
    C('d2', 25*60, 'Jonas Muster', 'Beispiel Logistics', 'Head of Strategy', 'jonas-muster', 'Belvedere, Welcome Dinner',
      'Jonas Muster, Beispiel Logistics. Sucht Keynote-Speaker für Führungskräftetagung im Mai.', 'Speaker-Profil von Karl schicken', 'mittel'),
    C('d3', 20*60, 'Dr. Sara Probe', 'Probe Pharma', 'CEO', 'sara-probe', 'Beispiel House, Breakfast',
      'Sara Probe, CEO Probe Pharma. Spannende Frage zu Agenten in der Forschung. Kennt das Buch schon.', 'Buch signiert schicken, Termin im März', 'hoch'),
    C('d4', 18*60, 'Tom Test', 'Testwerk GmbH', 'Geschäftsführer', 'tom-test-7a1b2c', 'Pavillon, Panel Future of Work',
      'Tom Test, Testwerk. Mittelständler, 400 Leute. Will Workflow Engineers ausbilden.', '', 'mittel'),
    C('d5', 6*60, 'Lea Probe', 'Beispiel-Wirtschaftsmagazin', 'Redakteurin', 'lea-probe', 'Pressezelt',
      'Interview zu Agents in Management. Video kommt nächste Woche online.', 'Link zum Video teilen, wenn online', 'niedrig'),
    C('d6', 190, 'Marc Dummy', 'Dummy Ventures', 'Partner', 'marc-dummy', 'Lunch Talk, Musterhaus',
      'Marc Dummy, VC. Interesse an AI-Startups aus der China-Reise. Will Liste der besuchten Firmen.', 'Liste China AI Discovery Tour schicken', 'mittel'),
    C('d7', 95, 'Julia Muster', 'Stadtwerke Beispielstadt', 'Leiterin Innovation', 'julia-muster', 'Pavillon, Panel Future of Work',
      'Julia Muster, Stadtwerke. Fragt nach Smart Office Factory, eigenes Projekt läuft.', '', 'niedrig'),
    C('d8', 35, '', '', '', 'xyz-123', 'Nightcap Reception', '', '', 'mittel')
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
assets = {}   # jede Datei nur einmal einbetten, Verweise als "asset:Pfad"
def inline(v):
    if isinstance(v, list): return [inline(x) for x in v]
    if isinstance(v, dict): return {k: inline(x) for k, x in v.items()}
    if isinstance(v, str) and len(v) < 200 and '.' in v and (vorlage / v).is_file():
        if v not in assets:
            mime = mimetypes.guess_type(v)[0] or 'application/octet-stream'
            assets[v] = f'data:{mime};base64,' + base64.b64encode((vorlage / v).read_bytes()).decode()
        return 'asset:' + v
    return v
agenda_demo = inline(json.loads((vorlage / 'agenda.json').read_text(encoding='utf-8')))
demo = json.dumps(agenda_demo, ensure_ascii=False).replace('</', '<\\/')
demo_assets = json.dumps(assets).replace('</', '<\\/')
shift = '''(function(){
  var a = window.DAVOS_DEMO_AGENDA, A = ''' + demo_assets + ''';
  (function res(o){ for (var k in o){ if (typeof o[k] === 'string' && o[k].indexOf('asset:') === 0) o[k] = A[o[k].slice(6)]; else if (o[k] && typeof o[k] === 'object') res(o[k]); } })(a);
  var iso = function(x){ return x.getFullYear() + '-' + ('0' + (x.getMonth() + 1)).slice(-2) + '-' + ('0' + x.getDate()).slice(-2); };
  var first = a.termine.map(function(t){ return t.datum; }).sort()[0].split('-').map(Number);
  var t0 = new Date(); t0.setHours(0, 0, 0, 0); t0.setDate(t0.getDate() - 1);
  var off = Math.round((t0 - new Date(first[0], first[1] - 1, first[2])) / 864e5);
  a.termine.forEach(function(t){ var d = t.datum.split('-').map(Number); t.datum = iso(new Date(d[0], d[1] - 1, d[2] + off)); });
  a.hinweis = 'Vorschau mit Dummy-Daten. Die Termine sind so verschoben, dass heute der zweite Tag ist.';
})();'''
app = app.replace('</head>', '<script>window.DAVOS_DEMO_AGENDA = ' + demo + ';\n' + shift + '</script>\n</head>', 1)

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
  <p>So sieht die App auf dem iPhone aus, mit acht Beispielkontakten und einer Beispielagenda über vier Tage. Alles ist klickbar:</p>
  <ol>
    <li>Schedule: oben einen Tag wählen, dann einen Termin antippen</li>
    <li>Unten „Kontakte“, dann das Plus: Foto und Notiz, speichern</li>
    <li>Kontakt öffnen › drei Punkte › Bearbeiten oder Teilen (PDF)</li>
    <li>„Mehr“ › Alle Kontakte exportieren</li>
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
