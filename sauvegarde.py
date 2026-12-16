#!/usr/bin/env python3
"""Sauvegardes de la base de Veille Social Media.

    sauvegarde.py                 sauvegarde du jour si elle n'est pas encore faite (appelée à chaque tick du cron)
    sauvegarde.py --maintenant    sauvegarde tout de suite
    sauvegarde.py --liste         liste les sauvegardes locales
    sauvegarde.py --restaurer F   remet la base dans l'état de la sauvegarde F (la base actuelle est sauvegardée avant)

Chaque sauvegarde est une copie cohérente faite par SQLite (même pendant une veille), puis vérifiée :
intégrité complète et nombre de vidéos. Elle est gardée dans data/sauvegardes/ et peut être envoyée,
compressée, vers une destination rclone configurée.
Conservation locale : 14 derniers jours, 1 par semaine sur 8 semaines, les 10 dernières sauvegardes « avant- ».
"""

import argparse
import datetime as dt
import gzip
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DATA = RACINE / "data"
DB = DATA / "veille.db"
DOSSIER = DATA / "sauvegardes"
DRIVE = os.environ.get("VEILLE_RCLONE_DESTINATION", "").strip()
RCLONE = "/opt/homebrew/bin/rclone"


def log(msg):
    with (DATA / "journal.log").open("a") as f:
        f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}  sauvegarde : {msg}\n")


def verifier(fichier):
    """Ouvre la copie en lecture seule : intégrité complète + comptage. Lève une erreur si elle est abîmée."""
    c = sqlite3.connect(f"file:{fichier}?mode=ro", uri=True)
    try:
        ok = c.execute("PRAGMA integrity_check").fetchone()[0]
        if ok != "ok":
            raise RuntimeError(f"copie abîmée : {ok}")
        videos = c.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
        comptes = c.execute("SELECT COUNT(*) FROM comptes").fetchone()[0]
        return videos, comptes
    finally:
        c.close()


def copie_locale(con, etiquette):
    """Copie cohérente de la base ouverte `con` dans data/sauvegardes/, vérifiée. Renvoie (fichier, videos, comptes)."""
    DOSSIER.mkdir(parents=True, exist_ok=True)
    fichier = DOSSIER / f"veille-{dt.datetime.now():%Y-%m-%d-%Hh%M}-{etiquette}.db"
    dest = sqlite3.connect(fichier)
    try:
        con.backup(dest)
        dest.execute("PRAGMA journal_mode=DELETE")  # un seul fichier, sans -wal à côté
    finally:
        dest.close()
    videos, comptes = verifier(fichier)
    log(f"{fichier.name} : {videos} vidéos, {comptes} comptes, intégrité OK")
    return fichier, videos, comptes


def envoyer_drive(fichier):
    if not DRIVE:
        return "désactivé"
    gz = fichier.with_suffix(".db.gz")
    with fichier.open("rb") as src, gzip.open(gz, "wb", compresslevel=6) as dst:
        shutil.copyfileobj(src, dst)
    try:
        r = subprocess.run([RCLONE, "copy", str(gz), DRIVE, "--contimeout", "20s", "--timeout", "60s", "-q"],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or "rclone a échoué").strip().splitlines()[-1])
        # Sur le Drive, on garde 90 jours d'historique.
        subprocess.run([RCLONE, "delete", DRIVE, "--min-age", "90d", "-q"], capture_output=True, timeout=120)
        return "ok"
    finally:
        gz.unlink(missing_ok=True)


def faire(etiquette="quotidienne", drive=True):
    import base
    con = base.connexion()
    try:
        fichier, videos, comptes = copie_locale(con, etiquette)
        statut_drive = "non demandé"
        if drive and base.reglage(con, "sauvegarde_drive", "1") == "1":
            try:
                statut_drive = envoyer_drive(fichier)
            except Exception as e:
                statut_drive = f"échec : {e}"[:200]
                log(f"Drive : {statut_drive}")
        con.execute("INSERT INTO sauvegardes(le,fichier,taille,videos,comptes,statut,drive) VALUES(?,?,?,?,?,?,?)",
                    (dt.datetime.now().replace(microsecond=0).isoformat(), fichier.name, fichier.stat().st_size,
                     videos, comptes, "ok", statut_drive))
        con.commit()
        nettoyer()
        return fichier
    finally:
        con.close()


def nettoyer():
    fichiers = sorted(DOSSIER.glob("veille-*.db"))
    garder = set()
    quotidiennes = [f for f in fichiers if f.stem.endswith(("quotidienne", "manuelle"))]
    aujourd_hui = dt.date.today()
    for f in quotidiennes:
        jour = dt.date.fromisoformat(f.name[7:17])
        age = (aujourd_hui - jour).days
        if age < 14 or (age < 56 and jour.weekday() == 6):
            garder.add(f)
    autres = [f for f in fichiers if f not in quotidiennes]
    garder.update(autres[-10:])
    for f in fichiers:
        if f not in garder:
            f.unlink()
            for ext in ("-wal", "-shm"):
                Path(str(f) + ext).unlink(missing_ok=True)


def du_jour_faite():
    return any(DOSSIER.glob(f"veille-{dt.date.today():%Y-%m-%d}-*-quotidienne.db"))


def restaurer(nom):
    import base
    src = (DOSSIER / nom) if not Path(nom).is_absolute() else Path(nom)
    verifier(src)
    con = base.connexion()
    copie_locale(con, "avant-restauration")
    s = sqlite3.connect(src)
    try:
        s.backup(con)
    finally:
        s.close()
    con.close()
    log(f"base restaurée depuis {src.name}")
    print(f"Base restaurée depuis {src.name}.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--maintenant", action="store_true")
    p.add_argument("--liste", action="store_true")
    p.add_argument("--restaurer")
    a = p.parse_args()
    if a.liste:
        for f in sorted(DOSSIER.glob("veille-*.db")):
            print(f.name, f"{f.stat().st_size / 1e6:.1f} Mo")
    elif a.restaurer:
        restaurer(a.restaurer)
    elif a.maintenant:
        print(faire("manuelle"))
    elif not du_jour_faite():
        faire("quotidienne")


if __name__ == "__main__":
    sys.exit(main())
