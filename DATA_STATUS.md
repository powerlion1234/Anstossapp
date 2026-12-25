# Anstoß V5 – Daten- und Funktionsstand

## In V5 umgesetzt
- Spieler-Karrierepfade werden beim Einlesen dedupliziert. Bei Neymar taucht Santos nicht doppelt auf.
- 34 weitere historische Spielerinnen und Spieler ergänzt; Datenbank jetzt 286 Einträge (146 aktive Spielereinträge + 140 Legenden).
- Zusätzlicher Modus „Karriere-Archiv“: fragt gezielt nach früheren Vereinen statt nur nach dem aktuellen Club.
- Fußball-Zeitreise mischt weiterhin aktive Spieler und Legenden.
- WM-Quiz auf historische Turniere und Ereignisse aus mehreren Jahrzehnten umgestellt.
- Ballon-d’Or-Quiz auf historische Gewinner und Rekorde aus mehreren Jahrzehnten umgestellt.
- 2026er Award-Behauptungen aus dem vorherigen Stand entfernt.
- 96er Vereinskatalog für die Saison 2026/27 ergänzt.
- CSV-Importvorlage und Validator für die Mindestanforderung von 11 Spielern je Verein hinzugefügt.

## Noch nicht abgeschlossen – bewusst nicht als fertig ausgegeben
Die Anforderung von mindestens 11 belegten Spielern pro Verein bedeutet 96 × 11 = 1.056 Spielerzuordnungen.
Der vorhandene aktive Datenbestand enthält 146 Einträge, verteilt auf deutlich weniger als 96 Vereine.
Der Vereins-Katalog ist vollständig, die 96 Kader sind es noch nicht. In `club_catalog_2026_27.json`
ist deshalb kein Kader fälschlich als verifiziert markiert. `roster_import_2026_27.csv` enthält
11 leere Zeilen pro Verein; `validate_rosters.py` prüft die Vollständigkeit nach dem Import.

## Fotos
`get_photos.py` lädt die Wikipedia/Wikimedia-Vorschaubilder für die Spielerdatenbank.
Dafür ist Internetzugriff erforderlich. Der GitHub-Workflow führt das Skript vor dem Android-Build aus.

## Tests
- JSON-Dateien werden separat validiert.
- JavaScript-Syntax wird mit Node.js geprüft.
- Android-APK-Build wurde in dieser Umgebung nicht ausgeführt: Android SDK und Gradle sind hier nicht eingerichtet.
  Der vorhandene GitHub Actions Workflow bleibt der Build-Weg (`gradle assembleDebug`).

## Quellen für Saison- und Vereinslisten
- Premier League 2026/27: https://www.premierleague.com/en/news/4706139
- Bundesliga 2026/27: https://www.bundesliga.com/de/bundesliga/clubs?firsttab=kader
- LaLiga 2026/27: https://www.laliga.com/laliga-easports/clubes
- Serie A 2026/27: https://www.legaseriea.it/serie-a?lang=en
- Ligue 1 2026/27: https://ligue1.com/en/articles/l1_article_5292-
