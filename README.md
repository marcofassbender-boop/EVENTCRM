# Davos: Agenda & Kontakte

Mobile Web-App (iPhone, Safari) für das WEF in Davos: Karls persönliche Agenda und ein Networking-Mini-CRM.
Läuft komplett im Browser, auch offline. Nur die optionale Hintergrundrecherche braucht einen kleinen
Proxy-Server (`proxy/`), der den Anthropic-Schlüssel hält. Auf dem iPhone liegt nie ein API-Schlüssel.

Aufbau: Die App startet im **Schedule** (Termine eines Tages, Tage oben wählbar). Die Leiste unten hat
**Kontakte** links, **Schedule** in der Mitte und **Mehr** rechts (Export, Sperren; der Platz ist noch offen).

## Passwortschutz
Die App startet mit einem Sperrbildschirm. Die Agenda liegt nur verschlüsselt im Repository
(`agenda.enc.json`, AES-256-GCM, Schlüssel per PBKDF2 aus dem Passwort). Wer das Passwort nicht hat,
sieht weder Termine noch QR-Codes, auch nicht im Quelltext auf GitHub. Mit „Angemeldet bleiben“
merkt sich das iPhone einen nicht auslesbaren Schlüssel; „Mehr › Sperren“ löscht ihn.
Die Kontakte liegen wie bisher nur auf Karls iPhone, die Sperre davor ist eine Bildschirmsperre.

Wichtig: Das Passwort ist der einzige Schutz. Eine lange Passphrase aus mehreren Wörtern nehmen.

## Agenda befüllen
1. `privat/agenda.json` bearbeiten (Vorlage mit allen Feldern: `tools/agenda-vorlage/agenda.json`).
   QR-Codes und Tickets als Bild oder PDF nach `privat/bilder/` legen und mit relativem Pfad eintragen,
   z. B. `"qr": [{ "bild": "bilder/dinner.png", "titel": "Einladung" }]`.
   Typen: `event`, `termin`, `bahn` (mit `strecke`), `hotel`, `flug`.
2. `node tools/agenda-verschluesseln.mjs` (Passwort aus `privat/passwort.txt`, `AGENDA_PASSWORT` oder Eingabe).
3. `agenda.enc.json` committen und pushen. Die App holt beim nächsten Öffnen die neue Fassung.

Der Ordner `privat/` ist in `.gitignore` und wird nie committet.
Passwort ändern: neues Passwort in `privat/passwort.txt`, dann `node tools/agenda-verschluesseln.mjs --neues-salz`.

Im Termin kann Karl unter „Eigene Fotos & Tickets“ auch selbst Screenshots ablegen (nur auf dem iPhone).

## Auf dem iPhone einrichten
1. Die GitHub-Pages-Adresse in **Safari** öffnen.
2. Teilen › **Zum Home-Bildschirm**. Ab jetzt die App nur noch über das Icon öffnen
   (der Home-Bildschirm hat einen eigenen Speicher, getrennt von Safari).
3. Beim ersten Scan den Kamerazugriff erlauben.
4. Einmal mit Netz öffnen, danach funktioniert sie auch ohne Netz.

## Ablauf
Kontakte › **+** › Fotos hinzufügen (Badge, Visitenkarte, gemeinsames Foto) und Notizen eintragen,
am besten per Tastatur-Mikrofon › **Speichern**. Name, Firma, Priorität, nächster Schritt usw. stehen
optional unter „Weitere Felder“. Alles wird sofort gespeichert; „Abbrechen“ verwirft den neuen Kontakt.

LinkedIn: Im Formular „LinkedIn-QR scannen“ speichert den Link am Kontakt, danach führt
„In LinkedIn vernetzen“ direkt ins Profil. Steckt ein LinkedIn-QR-Code auf einem Foto, erkennt die App
ihn auch dort. Eine Visitenkarte als QR-Code (vCard) füllt Name, Firma und Rolle.

Gespeicherter Kontakt › drei Punkte oben rechts › **Bearbeiten**, **Teilen** oder **Löschen**.
„Teilen“ erzeugt auf dem iPhone ein PDF mit allen Infos und den Fotos (`Anna-Beispiel_Davos.pdf`)
und öffnet das Teilen-Menü: WhatsApp, Teams, Mail, Claude … So kann das Team im Hintergrund recherchieren.

Fotos werden auf max. 2560 px verkleinert und im Gerätespeicher (IndexedDB) abgelegt.

## Hintergrundrecherche (Claude)
Kontaktseite › **Hintergrundrecherche starten** (oder drei Punkte › Hintergrundrecherche). Claude (`claude-opus-5-5`
mit Web-Suche) stellt Kurzprofil, Werdegang, aktuelle Themen, Firma und Anknüpfungspunkte zusammen, mit Quellen.
Mitgeschickt werden nur Name, Firma, Rolle und LinkedIn-Link, keine Notizen und keine Fotos.
Die Recherche läuft auf dem Server weiter, auch wenn Karl die App schließt; beim nächsten Öffnen holt die App
das Ergebnis ab und speichert es am Kontakt. Es steht auch im geteilten PDF.

Aufbau: Die App ruft einen Cloudflare Worker auf (`proxy/`). Der Worker legt den Auftrag in eine Warteschlange,
ruft dort Claude auf und speichert das Ergebnis 30 Tage im KV-Speicher. Der Anthropic-Schlüssel liegt nur als
Secret im Worker. Die App weist sich mit einem eigenen Token aus, das nur verschlüsselt in der Agenda steht.
Zusätzlich lässt der Worker nur Aufrufe von der App-Adresse zu und begrenzt die Zahl der Recherchen pro Tag.

### Einrichten (einmal, etwa 15 Minuten)
Voraussetzung: kostenloses Cloudflare-Konto, Anthropic-API-Schlüssel (am besten ein eigener mit Ausgabenlimit,
Web-Suche in der Anthropic Console unter den Organisationseinstellungen freigeschaltet).
1. `cd proxy && npm install`
2. `npx wrangler login`
3. `npx wrangler kv namespace create RECHERCHE` und die ausgegebene `id` in `proxy/wrangler.toml` eintragen.
4. `npx wrangler queues create davos-recherche`
5. In `proxy/wrangler.toml` bei `ERLAUBTE_HERKUNFT` die GitHub-Pages-Adresse eintragen, nur Schema und Host,
   z. B. `https://name.github.io` (ohne `/davos-app`).
6. Schlüssel setzen (wird abgefragt, landet nur bei Cloudflare):
   `npx wrangler secret put ANTHROPIC_API_KEY`
7. App-Token erzeugen und setzen: `openssl rand -hex 32` ausgeben lassen, dann `npx wrangler secret put APP_TOKEN`
   und den Wert einfügen.
8. `npx wrangler deploy`. Die Ausgabe nennt die Adresse, z. B. `https://davos-recherche.name.workers.dev`.
9. In `privat/agenda.json` eintragen (siehe Vorlage) und neu verschlüsseln:
   `"recherche": { "url": "https://davos-recherche.name.workers.dev", "token": "<APP_TOKEN>" }`,
   dann `node tools/agenda-verschluesseln.mjs`, `agenda.enc.json` committen und pushen.

Danach erscheint der Button nach dem nächsten Entsperren. „Mehr › Sperren“ entfernt die Zugangsdaten vom iPhone.
Token austauschen: neuen Wert per `wrangler secret put APP_TOKEN` setzen und in die Agenda eintragen.
Kosten: Cloudflare-Gratisplan reicht in der Regel; pro Recherche fallen Claude-Kosten und Gebühren für die Web-Suche an.
Tageslimit: `MAX_PRO_TAG` in `proxy/wrangler.toml` (Standard 40).

## Export (jeden Abend)
Mehr › Alle Kontakte exportieren › „CSV sichern oder senden“ (Mail, AirDrop, Dateien) oder „Als Text kopieren“.
Die Spalten entsprechen der Notion-Datenbank: Name, Firma, Rolle, LinkedIn, Datum,
Ort / Anlass, Notizen, Nächster Schritt, Priorität, Dateien.
„Fotos & Dateien sichern“ exportiert alle Anhänge mit Namen wie `2027-01-20_Anna-Beispiel_1.jpg`;
die Spalte „Dateien“ in der CSV nennt genau diese Namen.

## Dateien
- `index.html` – die ganze App
- `agenda.enc.json` – die verschlüsselte Agenda
- `tools/agenda-verschluesseln.mjs` – verschlüsselt `privat/agenda.json` (nur Node, keine Pakete)
- `tools/agenda-vorlage/` – Beispielagenda, auch für die Vorschau
- `proxy/` – Cloudflare Worker für die Hintergrundrecherche (hält den Anthropic-Schlüssel)
- `jsQR.js` – QR-Erkennung (jsQR 1.4.0, Apache-2.0), lokal eingebunden für Offline-Betrieb
- `vorschau.html` – Vorschau mit Demo-Daten im iPhone-Rahmen (neu bauen: `python3 tools/build-vorschau.py`)
- `sw.js` – Offline-Cache. Nach Änderungen an der App `VERSION` erhöhen (für die Agenda nicht nötig).
- `manifest.json`, `icon-*.png` – Home-Bildschirm
