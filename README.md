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

## Export (jeden Abend)
Export › „CSV sichern oder senden“ (Mail, AirDrop, Dateien) oder „Als Text kopieren“.
Die Spalten entsprechen der Notion-Datenbank: Name, Firma, Rolle, LinkedIn, Datum,
Ort / Anlass, Gesprächsnotiz, Follow-up, Priorität.

## Dateien
- `index.html` – die ganze App
- `jsQR.js` – QR-Erkennung (jsQR 1.4.0, Apache-2.0), lokal eingebunden für Offline-Betrieb
- `sw.js` – Offline-Cache. Nach Änderungen `VERSION` erhöhen.
- `manifest.json`, `icon-*.png` – Home-Bildschirm
