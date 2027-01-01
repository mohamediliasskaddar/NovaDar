"""Lot 3 — Extraction des sources vers la zone de transit (bronze Parquet) et le schéma raw.

Contrôles à chaque fichier : empreinte SHA-256 (livraison deux fois ignorée),
fichier vide bloqué avec alerte, contrôle de volume pour les flux quotidiens
(< 50 % de la moyenne des 30 derniers chargements -> bloqué, sauf forçage humain
tracé par le Data Steward). Journalisation audit.etl_journal ; le repère
(audit.etl_controle) n'avance qu'après un chargement réussi. Idempotent :
relancer ne recharge aucun fichier déjà chargé.

Usage :
    python ingestion/extraire.py historique
    python ingestion/extraire.py nuits 2026-01-01 2026-02-28
    python ingestion/extraire.py forcer tickets 2026-02-02 "nouvel outil, CR du 21/01/2026"
"""
import datetime as dt
import hashlib
import os
import re
import subprocess
import sys
import uuid

import pandas as pd
import psycopg2

SRC = os.environ.get("NOVADAR_SOURCES", "data/sources/novadar_donnees")
BRONZE = os.environ.get("NOVADAR_BRONZE", "data/bronze")
DSN = os.environ.get(
    "NOVADAR_DSN", "host=localhost dbname=novadar user=novadar password=novadar"
)
try:
    VERSION = (
        subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        .stdout.strip()
        or "dev"
    )
except Exception:  # git absent/non exécutable (conteneur Airflow) : version dégradée tracée
    VERSION = os.environ.get("NOVADAR_VERSION", "dev")

SCHEMAS = {
    "ventes": ["id_commande", "num_ligne", "date_commande", "id_client", "canal", "magasin",
               "ville_livraison", "sku", "quantite", "prix_unitaire", "remise_pct"],
    "retours": ["id_retour", "id_commande", "num_ligne", "sku", "quantite", "date_retour",
                "motif", "montant"],
    "livraisons": ["id_commande", "transporteur", "evenement", "horodatage", "date_promise", "etat_colis"],
    "avis": ["id_avis", "date_avis", "source", "id_commande", "sku", "id_client", "note",
             "echelle", "titre", "texte"],
    "avis_annotes": ["id_avis", "texte", "themes", "polarite"],
    "nps": ["id_reponse", "date_reponse", "id_commande", "id_client", "score", "verbatim"],
    "tickets": ["id_ticket", "date_ouverture", "date_cloture", "id_client", "id_commande",
                "canal", "categorie", "priorite", "description", "satisfaction"],
    "clients": ["id_client", "nom", "prenom", "email", "telephone", "ville", "date_creation",
                "consentement_marketing"],
    "segments_fidelite": ["id_client", "date_effet", "segment"],
}
FLUX = ["ventes", "retours", "livraisons", "avis", "nps", "tickets"]
ALIASES = {  # nouvel outil support (02/02/2026) : colonnes renommées
    "ticket_id": "id_ticket", "code_motif": "categorie", "csat": "satisfaction",
}
VOLUME_CONTROLE = {"tickets"}  # flux quotidiens soumis au contrôle de volume


def cnx():
    return psycopg2.connect(DSN)


def init_audit(cur):
    cur.execute("""
    CREATE TABLE IF NOT EXISTS audit.etl_controle (
        flux TEXT PRIMARY KEY, dernier_repere TEXT NOT NULL,
        mis_a_jour_le TIMESTAMP NOT NULL DEFAULT now());
    CREATE TABLE IF NOT EXISTS audit.etl_journal (
        id_execution UUID PRIMARY KEY, flux TEXT, fichier TEXT, segment TEXT,
        debut TIMESTAMP, fin TIMESTAMP, lignes_lues INT, lignes_chargees INT,
        lignes_rejetees INT,
        statut TEXT CHECK (statut IN ('succes', 'echec', 'bloque', 'ignore')),
        message TEXT, version_code TEXT);
    CREATE TABLE IF NOT EXISTS audit.fichiers_charges (
        empreinte TEXT PRIMARY KEY, fichier TEXT, charge_le TIMESTAMP DEFAULT now());
    CREATE TABLE IF NOT EXISTS audit.alertes (
        id SERIAL PRIMARY KEY, emise_le TIMESTAMP DEFAULT now(),
        niveau TEXT, flux TEXT, message TEXT);
    CREATE TABLE IF NOT EXISTS audit.publication (
        id SERIAL PRIMARY KEY, publie_le TIMESTAMP NOT NULL DEFAULT now(),
        date_donnees DATE, id_execution TEXT, statut TEXT, message TEXT);
    CREATE TABLE IF NOT EXISTS audit.forcages (
        flux TEXT, depuis_fichier TEXT, motif TEXT,
        force_le TIMESTAMP DEFAULT now(),
        PRIMARY KEY (flux, depuis_fichier));
    """)
    for flux, cols in SCHEMAS.items():
        colonnes = ", ".join(f'"{c}" TEXT' for c in cols)
        cur.execute(
            f'CREATE TABLE IF NOT EXISTS raw."{flux}" ({colonnes}, '
            "_fichier TEXT, _id_execution UUID, _charge_le TIMESTAMP)"
        )


def empreinte(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def lire(chemin, flux):
    """Lit un fichier source (CSV FR/EN ou JSONL) en DataFrame texte."""
    if os.path.getsize(chemin) == 0:
        return pd.DataFrame(columns=SCHEMAS.get(flux, []))
    if str(chemin).endswith(".jsonl"):
        df = pd.read_json(chemin, lines=True, dtype=str).fillna("")
    else:
        with open(chemin, encoding="utf-8", errors="ignore") as f:
            premiere = f.readline()
        sep = ";" if premiere.count(";") > premiere.count(",") else ","
        df = pd.read_csv(chemin, sep=sep, dtype=str, keep_default_na=False)
    if flux == "tickets":  # renommages du nouvel outil support (02/02/2026) uniquement
        df = df.rename(columns=ALIASES)
    if flux in SCHEMAS:
        for c in SCHEMAS[flux]:
            if c not in df.columns:
                df[c] = ""
        df = df[SCHEMAS[flux]]
    return df


def journaliser(cur, j):
    cur.execute(
        """INSERT INTO audit.etl_journal VALUES (%(id)s, %(flux)s, %(fichier)s, %(segment)s,
           %(debut)s, now(), %(lues)s, %(chargees)s, %(rejetees)s, %(statut)s,
           %(message)s, %(version)s)""", j)


def alerter(cur, niveau, flux, message):
    cur.execute("INSERT INTO audit.alertes (niveau, flux, message) VALUES (%s,%s,%s)",
                (niveau, flux, message))


def _base(cur, flux, fichier, segment, lignes):
    return {"id": str(uuid.uuid4()), "flux": flux, "fichier": fichier, "segment": segment,
            "debut": dt.datetime.now(), "lues": lignes, "chargees": 0, "rejetees": 0,
            "statut": "succes", "message": "", "version": VERSION}


def charger_fichier(chemin, flux, segment):
    """Charge un fichier : contrôles -> bronze Parquet -> raw. Retourne le statut."""
    nom = os.path.basename(chemin)
    with cnx() as c, c.cursor() as cur:
        init_audit(cur)
        c.commit()
        j = _base(cur, flux, nom, segment, 0)
        sha = empreinte(chemin)
        cur.execute("SELECT 1 FROM audit.fichiers_charges WHERE empreinte=%s", (sha,))
        if cur.fetchone():
            j.update(statut="ignore", message="empreinte SHA-256 déjà connue")
            journaliser(cur, j); c.commit()
            print(f"IGNORÉ (déjà chargé) {flux}/{nom}")
            return "ignore"
        df = lire(chemin, flux)
        j["lues"] = len(df)
        if len(df) == 0:
            j.update(statut="bloque", message="fichier vide : rien n'est publié pour ce flux")
            journaliser(cur, j)
            alerter(cur, "critique", flux, f"{nom} : fichier vide bloqué")
            c.commit()
            print(f"BLOQUÉ (vide) {flux}/{nom}")
            return "bloque"
        force = None
        if segment == "quotidien" and flux in VOLUME_CONTROLE:
            cur.execute("""SELECT count(*), avg(lignes_chargees) FROM
                           (SELECT lignes_chargees FROM audit.etl_journal
                            WHERE flux=%s AND segment='quotidien' AND statut='succes'
                            ORDER BY debut DESC LIMIT 30) t""", (flux,))
            n, moy = cur.fetchone()
            if n >= 10 and moy and len(df) < 0.5 * float(moy):
                cur.execute("SELECT motif FROM audit.forcages WHERE flux=%s AND depuis_fichier<=%s "
                            "ORDER BY depuis_fichier DESC LIMIT 1", (flux, nom))
                row = cur.fetchone()
                if not row:
                    j.update(statut="bloque",
                             message=f"volume anormal : {len(df)} lignes vs moyenne {moy:.1f} (30 derniers)")
                    journaliser(cur, j)
                    alerter(cur, "critique", flux, j["message"])
                    c.commit()
                    print(f"BLOQUÉ (volume) {flux}/{nom} : {len(df)} vs moy {moy:.1f}")
                    return "bloque"
                force = row[0]
        # Bronze Parquet daté (rejouable)
        dest = os.path.join(BRONZE, flux, os.path.splitext(nom)[0] + ".parquet")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        df.to_parquet(dest, index=False)
        # Insertion raw (tout texte, schéma du flux)
        cols = list(df.columns)
        if flux.startswith("ref_"):  # référentiels : table créée d'après l'en-tête
            colonnes = ", ".join(f'"{c}" TEXT' for c in cols)
            cur.execute(f'CREATE TABLE IF NOT EXISTS raw."{flux}" ({colonnes}, '
                        "_fichier TEXT, _id_execution UUID, _charge_le TIMESTAMP)")
        rows = [(tuple(r[c] for c in cols) + (nom, j["id"],))
                for _, r in df.iterrows()]
        colnames = ", ".join(f'"{c}"' for c in cols)
        placeholders = ", ".join(["%s"] * len(cols))
        cur.executemany(
            f'INSERT INTO raw."{flux}" ({colnames}, _fichier, _id_execution, _charge_le) '
            f"VALUES ({placeholders}, %s, %s, now())", rows)
        cur.execute("INSERT INTO audit.fichiers_charges (empreinte, fichier) VALUES (%s,%s)",
                    (sha, nom))
        j.update(chargees=len(df),
                 message=f"chargé après validation humaine : {force}" if force else "ok")
        journaliser(cur, j)
        cur.execute("""INSERT INTO audit.etl_controle (flux, dernier_repere) VALUES (%s,%s)
                       ON CONFLICT (flux) DO UPDATE SET dernier_repere=EXCLUDED.dernier_repere,
                       mis_a_jour_le=now()""", (flux, nom))
        c.commit()
        print(f"CHARGÉ {flux}/{nom} : {len(df)} lignes" + (f" [forçage: {force}]" if force else ""))
        return "succes"


def _fichiers(flux, quotidconnes=False, dates=None):
    d = os.path.join(SRC, flux)
    fichiers = []
    if os.path.isdir(d):
        for p in sorted(os.listdir(d)):
            if not p.endswith((".csv", ".jsonl")):
                continue
            if not p.startswith(flux + "_") or p.startswith("avis_annotes"):
                continue
            m = re.search(r"_(\d{8})\b", p)
            est_quotidien = bool(m)
            if quotidconnes and not est_quotidien:
                continue
            if not quotidconnes and est_quotidien:
                continue
            if dates and m:
                jour = dt.date(int(m.group(1)[:4]), int(m.group(1)[4:6]), int(m.group(1)[6:8]))
                if not (dates[0] <= jour <= dates[1]):
                    continue
            fichiers.append(os.path.join(d, p))
    return sorted(fichiers)


def _charger_liste(items):
    """items: [(chemin, flux, segment)] ; arrête chaque flux à son premier blocage."""
    resultats, bloques = [], set()
    for chemin, flux, segment in items:
        if flux in bloques:
            continue
        statut = charger_fichier(chemin, flux, segment)
        resultats.append({"fichier": os.path.basename(chemin), "statut": statut})
        if statut == "bloque":
            bloques.add(flux)
    return resultats


def historique():
    with cnx() as c, c.cursor() as cur:
        init_audit(cur); c.commit()
    items = []
    # référentiels d'abord (tables raw.ref_<nom> créées à la volée)
    refdir = os.path.join(SRC, "referentiels")
    for nom in sorted(os.listdir(refdir)):
        if nom.endswith(".csv"):
            flux = "ref_" + os.path.splitext(nom)[0]
            items.append((os.path.join(refdir, nom), flux, "referentiel"))
    items.append((os.path.join(SRC, "avis", "avis_annotes_qualite.csv"), "avis_annotes", "referentiel"))
    items.append((os.path.join(SRC, "crm", "clients.csv"), "clients", "referentiel"))
    items.append((os.path.join(SRC, "crm", "segments_fidelite.csv"), "segments_fidelite", "referentiel"))
    for flux in FLUX:
        for p in _fichiers(flux, quotidconnes=False):
            items.append((p, flux, "historique"))
    return _charger_liste(items)


def nuits(debut, fin):
    items = []
    jour = debut
    while jour <= fin:
        for flux in FLUX:
            for p in _fichiers(flux, quotidconnes=True, dates=(jour, jour)):
                items.append((p, flux, "quotidien"))
        jour += dt.timedelta(days=1)
    return _charger_liste(items)


def forcer(flux, depuis_date, motif):
    nom = f"{flux}_{depuis_date:%Y%m%d}.csv"
    with cnx() as c, c.cursor() as cur:
        init_audit(cur)
        cur.execute("INSERT INTO audit.forcages (flux, depuis_fichier, motif) VALUES (%s,%s,%s) "
                    "ON CONFLICT (flux, depuis_fichier) DO UPDATE SET motif=EXCLUDED.motif",
                    (flux, nom, motif))
        alerter(cur, "info", flux, f"forçage validé depuis {nom} : {motif}")
        c.commit()
    print(f"FORÇAGE {flux} depuis {nom} : {motif}")


def _assurer_tables_ref(cur):
    refdir = os.path.join(SRC, "referentiels")
    for nom in sorted(os.listdir(refdir)):
        if not nom.endswith(".csv"):
            continue
        flux = "ref_" + os.path.splitext(nom)[0]
        df = lire(os.path.join(refdir, nom), flux)
        colonnes = ", ".join(f'"{c}" TEXT' for c in df.columns)
        cur.execute(f'CREATE TABLE IF NOT EXISTS raw."{flux}" ({colonnes}, _fichier TEXT, _id_execution UUID, _charge_le TIMESTAMP)')


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__); raise SystemExit(2)
    if args[0] == "historique":
        res = historique()
    elif args[0] == "nuits":
        res = nuits(dt.date.fromisoformat(args[1]), dt.date.fromisoformat(args[2]))
    elif args[0] == "forcer":
        forcer(args[1], dt.date.fromisoformat(args[2]), " ".join(args[3:])); res = []
    else:
        print(f"mode inconnu: {args[0]}"); raise SystemExit(2)
    if res:
        bloques = [r for r in res if r["statut"] == "bloque"]
        print(f"\n{len(res)} fichiers traités, {len(bloques)} bloqué(s): {[b['fichier'] for b in bloques]}")
        raise SystemExit(1 if bloques else 0)
