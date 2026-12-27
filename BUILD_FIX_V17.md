# Anstoß V17 – Build-Fix

## Änderung
Der verpflichtende GitHub-Actions-APK-Build führt `get_photos.py` nicht mehr aus.

Dieses Skript lädt zahlreiche Bilder und fragt zusätzlich Wikipedia/Wikidata für
Spieler, Legenden, Vereinswappen, Karrierestationen und Geburtsjahre ab. Die
Netzwerkabfragen waren der Grund, warum der Job in `Spielerbilder und Zusatzdaten
abrufen` in das 8-Minuten-Limit lief.

## Verhalten
- `squad.py` bleibt im Workflow aktiv.
- Danach wird direkt Java/Gradle eingerichtet und `gradle assembleDebug` ausgeführt.
- `get_photos.py` bleibt im Projekt erhalten und kann später separat manuell
  ausgeführt werden, ohne den APK-Build zu blockieren.
- Vorhandene Bilddateien und Assets werden nicht gelöscht.

## Prüfung
Workflow-YAML und ZIP-Integrität wurden lokal geprüft. Ein echter GitHub-Actions-
Lauf bzw. Android-APK-Build wurde hier nicht ausgeführt.
