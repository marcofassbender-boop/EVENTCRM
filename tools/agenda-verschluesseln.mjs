#!/usr/bin/env node
// Verschlüsselt die Agenda, damit sie öffentlich gehostet werden kann und trotzdem nur
// mit Passwort lesbar ist. Nur Node-Bordmittel, keine Pakete nötig.
//
//   node tools/agenda-verschluesseln.mjs              liest privat/agenda.json, schreibt agenda.enc.json
//   node tools/agenda-verschluesseln.mjs --neues-salz Pflicht nach einem Passwortwechsel (meldet alle Geräte ab)
//
// Passwort: Umgebungsvariable AGENDA_PASSWORT, sonst privat/passwort.txt, sonst wird gefragt.
// Bilder und PDFs, auf die agenda.json mit einem relativen Pfad verweist (z. B. "bilder/qr.png"),
// werden eingebettet und mitverschlüsselt. Der Ordner privat/ wird nie committet.

import { readFile, writeFile, access } from 'node:fs/promises';
import { dirname, resolve, join, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createInterface } from 'node:readline/promises';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const newSalt = args.includes('--neues-salz');
const input = resolve(args.find(a => !a.startsWith('--')) || join(root, 'privat', 'agenda.json'));
const output = join(root, 'agenda.enc.json');
const ITER = 600000;
const MIME = { '.png':'image/png', '.jpg':'image/jpeg', '.jpeg':'image/jpeg', '.gif':'image/gif', '.webp':'image/webp', '.svg':'image/svg+xml', '.pdf':'application/pdf', '.pkpass':'application/vnd.apple.pkpass' };
const exists = p => access(p).then(() => true, () => false);
const fail = msg => { console.error('Fehler: ' + msg); process.exit(1); };

// 1) Agenda lesen und prüfen
let data;
try { data = JSON.parse(await readFile(input, 'utf8')); }
catch (e) { fail(`${input} lässt sich nicht lesen: ${e.message}`); }
if (!Array.isArray(data.termine)) fail('In agenda.json fehlt die Liste "termine".');
data.termine.forEach((t, i) => {
  const wo = `Termin ${i + 1} (${t.titel || t.id || 'ohne Titel'})`;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(t.datum || '')) fail(`${wo}: "datum" muss so aussehen: 2027-01-19`);
  for (const k of ['von', 'bis', 'einlass']) if (t[k] && !/^\d{2}:\d{2}$/.test(t[k])) fail(`${wo}: "${k}" muss so aussehen: 18:30`);
});

// 2) Dateien einbetten
const base = dirname(input);
let embedded = 0;
async function inline(v) {
  if (Array.isArray(v)) return Promise.all(v.map(inline));
  if (v && typeof v === 'object') { const o = {}; for (const [k, x] of Object.entries(v)) o[k] = await inline(x); return o; }
  if (typeof v === 'string' && MIME[extname(v).toLowerCase()] && !/^(https?:|data:)/i.test(v)) {
    const p = resolve(base, v);
    if (!(await exists(p))) fail(`Datei nicht gefunden: ${v} (gesucht in ${p})`);
    embedded++;
    return `data:${MIME[extname(v).toLowerCase()]};base64,` + (await readFile(p)).toString('base64');
  }
  return v;
}
data = await inline(data);

// 3) Passwort
let pw = process.env.AGENDA_PASSWORT;
const pwFile = join(root, 'privat', 'passwort.txt');
if (!pw && await exists(pwFile)) pw = (await readFile(pwFile, 'utf8')).trim();
if (!pw) { const rl = createInterface({ input:process.stdin, output:process.stdout }); pw = (await rl.question('Passwort für die Agenda: ')).trim(); rl.close(); }
if (pw.length < 10) fail('Das Passwort ist zu kurz. Bitte mindestens 10 Zeichen, besser eine Passphrase aus mehreren Wörtern.');

// 4) Verschlüsseln. Das Salz bleibt gleich, damit Karls Geräte nach einem Update angemeldet bleiben.
const { subtle, getRandomValues } = globalThis.crypto;
const b64 = u => Buffer.from(u).toString('base64');
let salt;
if (!newSalt && await exists(output)) { try { salt = JSON.parse(await readFile(output, 'utf8')).salt; } catch (e) {} }
const saltBytes = salt ? Buffer.from(salt, 'base64') : getRandomValues.call(globalThis.crypto, new Uint8Array(16));
const iv = getRandomValues.call(globalThis.crypto, new Uint8Array(12));
const keyBase = await subtle.importKey('raw', new TextEncoder().encode(pw.normalize('NFC')), 'PBKDF2', false, ['deriveKey']);
const key = await subtle.deriveKey({ name:'PBKDF2', salt:saltBytes, iterations:ITER, hash:'SHA-256' }, keyBase, { name:'AES-GCM', length:256 }, false, ['encrypt']);
const ct = await subtle.encrypt({ name:'AES-GCM', iv }, key, new TextEncoder().encode(JSON.stringify(data)));

const out = { v:1, kdf:'PBKDF2-SHA256', iter:ITER, salt:b64(saltBytes), iv:b64(iv), ct:b64(new Uint8Array(ct)) };
await writeFile(output, JSON.stringify(out) + '\n');
console.log(`agenda.enc.json geschrieben: ${data.termine.length} Termine, ${embedded} Dateien eingebettet, ${Math.round(JSON.stringify(out).length / 1024)} KB${newSalt || !salt ? ', neues Salz (alle Geräte müssen sich neu anmelden)' : ''}.`);
console.log('Jetzt agenda.enc.json committen und pushen. Die App lädt die neue Fassung beim nächsten Öffnen.');
