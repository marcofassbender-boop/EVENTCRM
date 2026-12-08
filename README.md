# Davos Kontakte

Mobile Web-App (iPhone, Safari) als Networking-Mini-CRM für das WEF in Davos.
Läuft komplett im Browser, ohne Server, ohne API-Schlüssel, auch offline.

## Auf dem iPhone einrichten
1. Die GitHub-Pages-Adresse in **Safari** öffnen.
2. Teilen › **Zum Home-Bildschirm**. Ab jetzt die App nur noch über das Icon öffnen
   (der Home-Bildschirm hat einen eigenen Speicher, getrennt von Safari).
3. Beim ersten Scan den Kamerazugriff erlauben.
4. Einmal mit Netz öffnen, danach funktioniert sie auch ohne Netz.

## Ablauf
Neuer Kontakt › QR-Code scannen › „In LinkedIn vernetzen“ › zurück in die App › Notiz per
Tastatur-Mikrofon einsprechen, Felder ergänzen. Alles wird sofort gespeichert.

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
- `jsQR.js` – QR-Erkennung (jsQR 1.4.0, Apache-2.0), lokal eingebunden für Offline-Betrieb
- `vorschau.html` – Vorschau mit Demo-Daten im iPhone-Rahmen (neu bauen: `python3 tools/build-vorschau.py`)
- `sw.js` – Offline-Cache. Nach Änderungen `VERSION` erhöhen.
- `manifest.json`, `icon-*.png` – Home-Bildschirm
