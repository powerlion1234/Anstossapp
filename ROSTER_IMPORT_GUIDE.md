# Kaderdaten 2026/27 – Import

Anstoß enthält jetzt einen vollständigen Katalog der 96 Vereine aus den fünf Topligen.
Die eigentlichen Kader sind **noch nicht vollständig verifiziert**. Es werden bewusst
keine Spielernamen erfunden und keine Vereine mit Platzhaltern aufgefüllt.

## Ziel

- 20 Premier-League-Vereine
- 18 Bundesliga-Vereine
- 20 LaLiga-Vereine
- 20 Serie-A-Vereine
- 18 Ligue-1-Vereine
- mindestens 11 eindeutige Spieler je Verein = mindestens 1.056 Spielerzuordnungen

## Dateien

- `club_catalog_2026_27.json`: alle 96 Vereine und aktueller Datenbank-Abdeckungsstand.
- `roster_import_2026_27.csv`: 11 Importzeilen pro Verein.
- `validate_rosters.py`: prüft eindeutige Spielernamen, mindestens 11 Spieler und Quellen-URLs.

## Quellen für die Vereins- und Kaderprüfung

- Premier League: https://www.premierleague.com/en/news/4706139
- Bundesliga: https://www.bundesliga.com/de/bundesliga/clubs?firsttab=kader
- LaLiga: https://www.laliga.com/laliga-easports/clubes
- Lega Serie A: https://www.legaseriea.it/serie-a?lang=en
- Ligue 1: https://ligue1.com/en/articles/l1_article_5292-

Die Quellenstände können sich während der Saison durch Transfers, Leihen und Nachmeldungen ändern.
Jede Spielerzeile muss deshalb mit einer konkreten, nachprüfbaren Kaderquelle versehen werden.

## Prüfung

Im Projektordner ausführen:

```bash
python3 validate_rosters.py
```

Der Validator gibt für jeden Verein die aktuelle Zahl eindeutiger Spieler aus und endet erst
mit Exit-Code 0, wenn alle 96 Vereine mindestens 11 Spieler mit Quellenangabe haben.
