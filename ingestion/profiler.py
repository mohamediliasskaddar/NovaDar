"""Lot 1 — Profilage des sources brutes NovaDar (stdlib uniquement).

Inventaire les fichiers par flux, compte les lignes, repère les incidents
plantés (fichier vide, fichier livré deux fois, notes sur 10, doublons clients)
et la confidentialité des documents. Sortie texte : captures/profilage_sources.txt

Usage : python ingestion/profiler.py [dossier_donnees]   # défaut data/sources/novadar_donnees
"""
import csv, json, os, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "data/sources/novadar_donnees")
FLUX = ["ventes", "retours", "livraisons", "avis", "nps", "tickets", "crm", "referentiels", "documents"]


def lignes(f: Path) -> int:
    try:
        with open(f, encoding="utf-8", errors="ignore") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0


def main():
    out = [f"Profilage des sources : {ROOT}", "=" * 60]
    total_lignes = 0
    for flux in FLUX:
        d = ROOT / flux
        if not d.is_dir():
            out.append(f"{flux}: ABSENT")
            continue
        fichiers = sorted(p for p in d.rglob("*") if p.is_file())
        n = sum(max(lignes(p) - 1, 0) if p.suffix in (".csv", ".jsonl") else 0 for p in fichiers)
        total_lignes += n
        out.append(f"{flux}: {len(fichiers)} fichiers, ~{n} lignes de données")

    out += ["", "Incidents / défauts repérés :"]
    vide = ROOT / "tickets/tickets_20260114.csv"
    out.append(f"- tickets vide 2026-01-14 : {'présent (0 octet)' if vide.exists() and vide.stat().st_size == 0 else 'absent'}")
    dups = [p.name for p in (ROOT / "ventes").glob("*(1)*")] if (ROOT / "ventes").is_dir() else []
    out.append(f"- fichiers ventes livrés deux fois '(1)' : {dups or 'aucun'}")

    # Notes sur 10 (EchoAvis) dans les avis JSONL
    notes10 = 0
    for p in sorted((ROOT / "avis").glob("*.jsonl")):
        with open(p, encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                try:
                    a = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if str(a.get("echelle")) == "10":
                    notes10 += 1
    out.append(f"- avis avec echelle=10 (à convertir /5) : {notes10}")

    # Doublons clients sur courriel normalisé
    clients = ROOT / "crm/clients.csv"
    if clients.exists():
        with open(clients, encoding="utf-8", newline="") as fh:
            emails = [r["email"].strip().lower() for r in csv.DictReader(fh) if r.get("email")]
        d = sum(c - 1 for c in Counter(emails).values() if c > 1)
        out.append(f"- fiches clients {len(emails)}, doublons courriel normalisé : {d}")

    # Documents par niveau de confidentialité + consigne piégée éventuelle
    conf = Counter()
    for p in sorted((ROOT / "documents").glob("*.md")):
        txt = p.read_text(encoding="utf-8", errors="ignore")[:500]
        m = re.search(r"confidentialite:\s*(\S+)", txt)
        conf[m.group(1) if m else "?"] += 1
    out.append(f"- documents par confidentialité : {dict(conf)}")

    out.append("")
    out.append(f"TOTAL lignes de données (tous flux) : ~{total_lignes}")
    texte = "\n".join(out) + "\n"
    print(texte)
    cap = Path("captures/profilage_sources.txt")
    cap.parent.mkdir(exist_ok=True)
    cap.write_text(texte, encoding="utf-8")


if __name__ == "__main__":
    main()
