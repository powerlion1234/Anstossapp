#!/usr/bin/env python3
"""Validate the Anstoß 2026/27 squad import CSV.

A club counts as complete only when it has at least 11 unique players and
every imported player row has a source URL.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATALOG = json.loads((ROOT / "club_catalog_2026_27.json").read_text(encoding="utf-8"))
CSV_PATH = ROOT / "roster_import_2026_27.csv"

clubs = {(c["league"], c["club"]) for c in CATALOG["clubs"]}
players = defaultdict(dict)
errors = []

with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        league, club = row["league"], row["club"]
        name = row["player_name"].strip()
        if not name:
            continue
        if (league, club) not in clubs:
            errors.append(f"Unbekannter Verein: {league} / {club}")
            continue
        key = name.casefold()
        if key in players[(league, club)]:
            errors.append(f"Doppelter Spieler: {league} / {club} / {name}")
        players[(league, club)][key] = row
        if not row["source_url"].strip():
            errors.append(f"Quelle fehlt: {league} / {club} / {name}")

incomplete = []
for league, club in sorted(clubs):
    count = len(players[(league, club)])
    if count < 11:
        incomplete.append((league, club, count))

print(f"Vereine: {len(clubs)}")
print(f"Vollständige Kader: {len(clubs) - len(incomplete)} / {len(clubs)}")
print(f"Fehlende Spieler bis 11: {sum(11 - n for _, _, n in incomplete)}")
for league, club, count in incomplete:
    print(f"OFFEN  {league:16} {club:28} {count}/11")
for err in errors:
    print("FEHLER", err)

if incomplete or errors:
    sys.exit(1)
print("OK: Alle 96 Kader haben mindestens 11 eindeutige Spieler mit Quellenangabe.")
