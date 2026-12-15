// Proxy für die Hintergrundrecherche der Davos-App.
//
//   POST /recherche        { name, company, role, linkedin }  → { id }
//   GET  /recherche/:id                                       → { status, text, quellen, fehler }
//
// Der Anthropic-Schlüssel liegt nur hier (Secret ANTHROPIC_API_KEY), nie auf dem iPhone.
// Die App weist sich mit APP_TOKEN aus. Die eigentliche Recherche läuft in der Warteschlange,
// damit sie weiterläuft, wenn Karl die App schließt. Ergebnisse bleiben 30 Tage im KV-Speicher.

import Anthropic from '@anthropic-ai/sdk';

const MODEL = 'claude-opus-5-5';
const AUFBEWAHRUNG = 60 * 60 * 24 * 30;   // Sekunden

const SYSTEM = `Du recherchierst für Karl, Geschäftsführer der Gedankenfabrik, Hintergrundinformationen zu einer Person, die er beim World Economic Forum in Davos getroffen hat. Karl liest das Ergebnis auf dem iPhone, kurz vor oder nach einem Gespräch.

Suche im Web nach öffentlich verfügbaren, beruflichen Informationen. Prüfe zuerst, ob du die richtige Person gefunden hast: Name, Firma und Rolle müssen zusammenpassen. Gibt es mehrere Personen gleichen Namens, sag das und nenne, woran du die richtige erkannt hast. Findest du nichts Belastbares, schreib das offen, statt zu raten.

Nur Berufliches: Werdegang, aktuelle Rolle, öffentliche Aussagen, Veröffentlichungen, Auftritte, Themen ihrer Firma. Nichts Privates (Familie, Wohnort, Gesundheit, Vermögen, Religion, Politik als Privatperson).

Schreib auf Deutsch, knapp und konkret, ohne Einleitung und ohne Schlussformel. Nutze genau diese Abschnitte, jeweils mit „## “ am Zeilenanfang, Stichpunkte mit „- “:
## Kurzprofil
## Werdegang
## Aktuelle Themen
## Firma
## Anknüpfungspunkte für Karl
## Unsicherheiten
Lass einen Abschnitt weg, wenn du dazu nichts Belastbares hast. „Anknüpfungspunkte“ heißt: zwei bis vier konkrete Gesprächsthemen, die zu Karls Arbeit passen (Management-Innovation, KI in Unternehmen, Re-Invention von Organisationen).`;

export default {
  async fetch(req, env) {
    const cors = corsHeaders(req, env);
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
    if (!cors['Access-Control-Allow-Origin']) return json({ fehler: 'Herkunft nicht erlaubt.' }, 403, cors);
    if (!authorized(req, env)) return json({ fehler: 'Nicht berechtigt.' }, 401, cors);

    const url = new URL(req.url);
    try {
      if (req.method === 'POST' && url.pathname === '/recherche') return await start(req, env, cors);
      const m = url.pathname.match(/^\/recherche\/([\w-]{8,64})$/);
      if (req.method === 'GET' && m) {
        const job = await env.RECHERCHE.get('job:' + m[1], 'json');
        return job ? json(job, 200, cors) : json({ fehler: 'Unbekannte Recherche.' }, 404, cors);
      }
      return json({ fehler: 'Nicht gefunden.' }, 404, cors);
    } catch (e) {
      console.error(e);
      return json({ fehler: 'Interner Fehler im Proxy.' }, 500, cors);
    }
  },

  // Warteschlange: eine Recherche pro Nachricht
  async queue(batch, env) {
    for (const msg of batch.messages) {
      const { id, person } = msg.body;
      const key = 'job:' + id;
      try {
        const ergebnis = await recherchieren(env, person);
        await env.RECHERCHE.put(key, JSON.stringify({ status: 'fertig', ...ergebnis, fertigAm: new Date().toISOString() }), { expirationTtl: AUFBEWAHRUNG });
        msg.ack();
      } catch (e) {
        console.error('Recherche fehlgeschlagen', id, e);
        const letzter = msg.attempts > 1;
        const fehler = fehlertext(e);
        if (letzter || !wiederholbar(e)) {
          await env.RECHERCHE.put(key, JSON.stringify({ status: 'fehler', fehler }), { expirationTtl: AUFBEWAHRUNG });
          msg.ack();
        } else {
          msg.retry({ delaySeconds: 30 });
        }
      }
    }
  },
};

async function start(req, env, cors) {
  let body;
  try { body = await req.json(); } catch { return json({ fehler: 'Ungültige Anfrage.' }, 400, cors); }
  const clip = (v, n) => String(v ?? '').trim().slice(0, n);
  const person = { name: clip(body.name, 120), company: clip(body.company, 160), role: clip(body.role, 160), linkedin: clip(body.linkedin, 300) };
  if (!person.name && !person.linkedin) return json({ fehler: 'Für die Recherche braucht es mindestens einen Namen oder einen LinkedIn-Link.' }, 400, cors);

  // Kostenbremse: Zähler pro Tag (KV ist nicht streng atomar, als Bremse reicht das)
  const tag = 'zaehler:' + new Date().toISOString().slice(0, 10);
  const n = Number(await env.RECHERCHE.get(tag)) || 0;
  if (n >= (Number(env.MAX_PRO_TAG) || 40)) return json({ fehler: 'Das Tageslimit für Recherchen ist erreicht. Morgen geht es wieder.' }, 429, cors);
  await env.RECHERCHE.put(tag, String(n + 1), { expirationTtl: 60 * 60 * 48 });

  const id = crypto.randomUUID();
  await env.RECHERCHE.put('job:' + id, JSON.stringify({ status: 'laeuft', gestartet: new Date().toISOString() }), { expirationTtl: AUFBEWAHRUNG });
  await env.AUFTRAEGE.send({ id, person });
  return json({ id, status: 'laeuft' }, 202, cors);
}

async function recherchieren(env, p) {
  const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY, ...(env.ANTHROPIC_BASE_URL ? { baseURL: env.ANTHROPIC_BASE_URL } : {}) });   // BASE_URL nur für lokale Tests
  const angaben = [
    p.name && `Name: ${p.name}`,
    p.company && `Firma: ${p.company}`,
    p.role && `Rolle: ${p.role}`,
    p.linkedin && `LinkedIn: ${p.linkedin}`,
  ].filter(Boolean).join('\n');

  const tools = [{ type: 'web_search_20260318', name: 'web_search', max_uses: 8 }];
  const messages = [{ role: 'user', content: `Bitte recherchiere zu dieser Person:\n\n${angaben}` }];
  let container, res;

  // pause_turn: Antwort unverändert anhängen und weiterlaufen lassen (höchstens 5 Mal)
  for (let i = 0; i < 6; i++) {
    const stream = client.beta.messages.stream({
      model: MODEL,
      max_tokens: 16000,
      system: SYSTEM,
      thinking: { type: 'adaptive' },
      output_config: { effort: 'medium' },
      betas: ['server-side-fallback-2026-07-01'],
      fallbacks: 'default',
      tools,
      messages,
      ...(container ? { container } : {}),
    });
    res = await stream.finalMessage();
    if (res.container?.id) container = res.container.id;
    if (res.stop_reason !== 'pause_turn') break;
    messages.push({ role: 'assistant', content: res.content });
  }

  if (res.stop_reason === 'refusal') throw new Error('ABGELEHNT');
  if (res.stop_reason === 'pause_turn') throw new Error('ZU_LANG');

  // Text aus allen Antworten dieses Laufs (bei pause_turn verteilt sich der Text)
  const blocks = [...messages.slice(1).flatMap(m => m.content), ...res.content];
  const text = blocks.filter(b => b.type === 'text').map(b => b.text).join('').trim();
  if (!text) throw new Error('LEER');

  // Quellen: zuerst die zitierten, dann die übrigen Suchtreffer
  const quellen = new Map();
  for (const b of blocks) {
    if (b.type === 'text') for (const c of b.citations ?? []) if (c.url) quellen.set(c.url, c.title || c.url);
  }
  for (const b of blocks) {
    if (b.type === 'web_search_tool_result' && Array.isArray(b.content)) {
      for (const r of b.content) if (r.url && quellen.size < 12 && !quellen.has(r.url)) quellen.set(r.url, r.title || r.url);
    }
  }
  return { text, quellen: [...quellen].filter(([url]) => /^https?:\/\//i.test(url)).map(([url, titel]) => ({ url, titel })) };
}

function wiederholbar(e) {
  return e instanceof Anthropic.RateLimitError || e instanceof Anthropic.InternalServerError || e instanceof Anthropic.APIConnectionError;
}
function fehlertext(e) {
  if (e?.message === 'ABGELEHNT') return 'Claude hat die Recherche zu dieser Person abgelehnt.';
  if (e?.message === 'ZU_LANG') return 'Die Recherche hat zu lange gedauert. Bitte noch einmal starten.';
  if (e?.message === 'LEER') return 'Claude hat keine Antwort geliefert. Bitte noch einmal starten.';
  if (e instanceof Anthropic.AuthenticationError) return 'Der API-Schlüssel im Proxy ist ungültig.';
  if (e instanceof Anthropic.PermissionDeniedError) return 'Der API-Schlüssel darf das nicht (Web-Suche in der Anthropic Console freigeschaltet?).';
  if (e instanceof Anthropic.RateLimitError) return 'Claude ist gerade ausgelastet. Bitte in ein paar Minuten noch einmal.';
  if (e instanceof Anthropic.BadRequestError) return 'Claude hat die Anfrage abgelehnt: ' + (e.message || '').slice(0, 200);
  return 'Die Recherche ist fehlgeschlagen. Bitte noch einmal starten.';
}

function authorized(req, env) {
  const h = req.headers.get('Authorization') || '';
  const token = h.startsWith('Bearer ') ? h.slice(7) : '';
  if (!env.APP_TOKEN || !token || token.length !== env.APP_TOKEN.length) return false;
  let diff = 0;   // Vergleich in konstanter Zeit
  for (let i = 0; i < token.length; i++) diff |= token.charCodeAt(i) ^ env.APP_TOKEN.charCodeAt(i);
  return diff === 0;
}
function corsHeaders(req, env) {
  const origin = req.headers.get('Origin') || '';
  const erlaubt = String(env.ERLAUBTE_HERKUNFT || '').split(',').map(s => s.trim()).filter(Boolean);
  const h = { 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS', 'Access-Control-Allow-Headers': 'Authorization, Content-Type', 'Access-Control-Max-Age': '86400', Vary: 'Origin' };
  if (erlaubt.includes(origin)) h['Access-Control-Allow-Origin'] = origin;
  return h;
}
function json(data, status, headers) {
  return new Response(JSON.stringify(data), { status, headers: { ...headers, 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });
}
