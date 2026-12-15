# Davos: Agenda & Kontakte

Mobile Web-App (iPhone, Safari) für das WEF in Davos: Karls persönliche Agenda und ein Networking-Mini-CRM.
Läuft komplett im Browser, ohne Server, ohne API-Schlüssel, auch offline. Die drei Punkte oben rechts
wechseln zwischen **Kontakte** und **Agenda**.

## Passwortschutz
Die App startet mit einem Sperrbildschirm. Die Agenda liegt nur verschlüsselt im Repository
(`agenda.enc.json`, AES-256-GCM, Schlüssel per PBKDF2 aus dem Passwort). Wer das Passwort nicht hat,
sieht weder Termine noch QR-Codes, auch nicht im Quelltext auf GitHub. Mit „Angemeldet bleiben“
merkt sich das iPhone einen nicht auslesbaren Schlüssel; „Sperren“ im Menü löscht ihn.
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
Neuer Kontakt › QR-Code scannen › „In LinkedIn vernetzen“ › zurück in die App › Notiz per
Tastatur-Mikrofon einsprechen, Felder ergänzen. Alles wird sofort gespeichert.

Name fehlt (der LinkedIn-QR-Code enthält oft keinen)? Im Kontakt „Badge oder Visitenkarte fotografieren“.
Ist im Menü unter **Badge-Erkennung** ein Anthropic-API-Schlüssel hinterlegt, liest Claude (`claude-opus-5-5`)
Name, Firma und Rolle aus dem Foto und füllt die leeren Felder (Ausgefülltes wird nie überschrieben).
Der Schlüssel liegt nur im Speicher des iPhones, nie im Repository. Ohne Netz oder Schlüssel: im Foto
auf den Namen tippen und halten (Live Text), kopieren, einfügen. Im Export heißen diese Fotos `…_Badge-1.jpg`.

Hinweis: Die App ruft die Anthropic-API direkt aus dem Browser auf. Das ist nur vertretbar, weil der Schlüssel
von Karl selbst eingetragen wird und nur auf seinem Gerät liegt. Am besten einen eigenen Schlüssel mit
Ausgabenlimit (Console › Limits) anlegen.

Fotos & Dateien: Im Kontakt „Foto aufnehmen“ (Kamera) oder „Hinzufügen“ (Fotomediathek, Dateien).
Fotos werden auf max. 2560 px verkleinert und im Gerätespeicher (IndexedDB) abgelegt.

## Export (jeden Abend)
Export › „CSV sichern oder senden“ (Mail, AirDrop, Dateien) oder „Als Text kopieren“.
Die Spalten entsprechen der Notion-Datenbank: Name, Firma, Rolle, LinkedIn, Datum,
Ort / Anlass, Gesprächsnotiz, Follow-up, Priorität, Dateien.
„Fotos & Dateien sichern“ exportiert alle Anhänge mit Namen wie `2027-01-20_Anna-Beispiel_1.jpg`;
die Spalte „Dateien“ in der CSV nennt genau diese Namen.

## Dateien
- `index.html` – die ganze App
- `agenda.enc.json` – die verschlüsselte Agenda
- `tools/agenda-verschluesseln.mjs` – verschlüsselt `privat/agenda.json` (nur Node, keine Pakete)
- `tools/agenda-vorlage/` – Beispielagenda, auch für die Vorschau
- `jsQR.js` – QR-Erkennung (jsQR 1.4.0, Apache-2.0), lokal eingebunden für Offline-Betrieb
- `vorschau.html` – Vorschau mit Demo-Daten im iPhone-Rahmen (neu bauen: `python3 tools/build-vorschau.py`)
- `sw.js` – Offline-Cache. Nach Änderungen an der App `VERSION` erhöhen (für die Agenda nicht nötig).
- `manifest.json`, `icon-*.png` – Home-Bildschirm
