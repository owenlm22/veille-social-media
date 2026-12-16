"""Base de données de Veille Social Media (SQLite, data/veille.db).

Fiabilité :
- journal WAL + synchronous=FULL : chaque écriture validée est sur le disque, même en cas de coupure ;
- migrations numérotées (PRAGMA user_version), jouées une seule fois, chacune dans une transaction ;
- une sauvegarde vérifiée est faite avant chaque migration (voir sauvegarde.py).
"""

import csv
import datetime as dt
import json
import os
import sqlite3
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DATA = RACINE / "data"
DB = DATA / "veille.db"
CONFIG = RACINE / "config.json"
LIFEMON = Path(os.environ.get("VEILLE_LEGACY_DATA", str(RACINE / "legacy-data"))).expanduser()

VERSION = 6

# Langues de voix off qu'un marché peut exiger (codes renvoyés par Whisper).
LANGUES = {"fr": "Français", "en": "Anglais", "de": "Allemand", "es": "Espagnol", "it": "Italien", "pt": "Portugais"}

# Liste fermée des concepts utilisés par le classement.
CONCEPTS = {
    # Valables pour tous les marchés (jeux, bijoux, esthétique, hébergement…). Les clés ne changent jamais :
    # des milliers de vidéos déjà classées les utilisent.
    "jour_n": ("Jour N", "Épisode numéroté d'une série (« Day 4 of making… », « jour 12 de ma marque »)."),
    "incident": ("Incident", "Quelque chose a mal tourné ou surprend : erreur, raté, commande perdue, réaction inattendue d'un client."),
    "reponse_commentaire": ("Réponse à un commentaire", "Répond à un commentaire nommé ou reprend l'idée d'un abonné."),
    "premisse": ("Prémisse", "Présente le projet, la marque ou le produit en une phrase ou en fait le tour."),
    "question_public": ("Question au public", "Demande au public de choisir, nommer, proposer, ou lui lance un défi."),
    "ajout": ("Nouveauté", "Montre une nouveauté précise : nouveau produit, nouvelle collection, nouvelle fonction."),
    "annonce": ("Annonce", "Lancement, date, soldes, promotion, concours, code promo : voix de marque."),
    "jalon_preuve": ("Jalon ou preuve", "Chiffres, étape franchie, avant/après, avis, témoignages, presse."),
    "probleme_spectateur": ("Problème du spectateur", "Part du problème ou de l'intérêt de la personne qui regarde, pas du produit."),
    "conseil": ("Conseil ou tuto", "Apprend quelque chose : comment choisir, associer, entretenir, utiliser ; erreurs à éviter."),
    "essayage": ("Essayage ou porté", "Le produit porté ou essayé sur une personne : try-on, tenue du jour, associations, styling."),
    "deballage": ("Déballage ou haul", "Ouvre un colis ou montre ses achats : unboxing, emballage, haul, cadeau ouvert."),
    "pov_tendance": ("POV ou tendance", "Reprend un format, un son ou un mème à la mode, scène POV ou situation relatable."),
    "coulisses": ("Coulisses", "Les personnes et la fabrication : fondateurs, atelier, journée type, emballage des commandes, histoire de création."),
    "gameplay_brut": ("Démonstration brute", "Le produit montré sans récit ni accroche : gameplay, plans produit, vidéos d'ambiance."),
    "aucun": ("Sans concept reconnu", "Rien ne correspond, ou on ne peut pas trancher."),
}

# Liste fermée des familles d'accroche.
FAMILLES = {
    "question": "Question",
    "chiffre": "Chiffre ou résultat",
    "affirmation": "Affirmation choc",
    "mystere": "Mystère ou contradiction",
    "serie": "Épisode de série",
    "defi": "Défi ou consigne",
    "recit": "Récit ou émotion",
    "presentation": "Présentation directe",
}


def connexion():
    DATA.mkdir(exist_ok=True)
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=FULL")
    con.execute("PRAGMA busy_timeout=30000")
    con.execute("PRAGMA foreign_keys=ON")
    migrer(con)
    return con


def script(con, sql):
    for instr in sql.split(";"):
        if instr.strip():
            con.execute(instr)


def _v1(con):
    """Schéma d'origine de la veille jeux vidéo."""
    script(con, """
    CREATE TABLE IF NOT EXISTS comptes(
        id TEXT PRIMARY KEY, plateforme TEXT, handle TEXT, nom TEXT, url TEXT,
        abonnes INTEGER, projet TEXT, source TEXT, ajoute_le TEXT, maj_le TEXT,
        actif INTEGER DEFAULT 1, erreur TEXT);
    CREATE TABLE IF NOT EXISTS videos(
        id TEXT PRIMARY KEY, compte_id TEXT, plateforme TEXT, url TEXT, legende TEXT,
        date_pub TEXT, duree REAL, vues INTEGER, likes INTEGER, commentaires INTEGER,
        partages INTEGER, enregistrements INTEGER, vu_le TEXT, maj_le TEXT,
        verdict TEXT, ratio REAL, transcription TEXT, type_transcription TEXT,
        langue TEXT, texte TEXT, transcrit_le TEXT, origine TEXT);
    CREATE INDEX IF NOT EXISTS videos_compte ON videos(compte_id);
    CREATE INDEX IF NOT EXISTS videos_transcription ON videos(transcription);
    CREATE TABLE IF NOT EXISTS veilles(
        id INTEGER PRIMARY KEY AUTOINCREMENT, debut TEXT, fin TEXT, statut TEXT,
        declencheur TEXT, comptes_verifies INTEGER DEFAULT 0, nouveaux_comptes INTEGER DEFAULT 0,
        nouvelles_videos INTEGER DEFAULT 0, videos_analysees INTEGER DEFAULT 0,
        transcriptions INTEGER DEFAULT 0, sans_voix INTEGER DEFAULT 0, note TEXT);
    """)
    colonnes = {r[1] for r in con.execute("PRAGMA table_info(videos)")}
    for col in ("son", "traduction", "traduction_statut"):
        if col not in colonnes:
            con.execute(f"ALTER TABLE videos ADD COLUMN {col} TEXT")


def _v2(con):
    """Marchés, collections, classement par concept/accroche/enjeu/foreshadow, miniatures, réglages, sauvegardes."""
    script(con, """
    CREATE TABLE IF NOT EXISTS marches(
        id TEXT PRIMARY KEY, nom TEXT NOT NULL, couleur TEXT, but TEXT,
        plateformes TEXT, requetes TEXT, mots_cles TEXT, nouveaux_comptes_max INTEGER DEFAULT 12,
        cree_le TEXT, actif INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS collections(
        id INTEGER PRIMARY KEY AUTOINCREMENT, marche_id TEXT NOT NULL REFERENCES marches(id),
        nom TEXT NOT NULL, cree_le TEXT, UNIQUE(marche_id, nom));
    CREATE TABLE IF NOT EXISTS collection_videos(
        collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
        video_id TEXT NOT NULL, ajoute_le TEXT, PRIMARY KEY(collection_id, video_id));
    CREATE TABLE IF NOT EXISTS analyse_accroches(
        id TEXT PRIMARY KEY, compte TEXT, groupe TEXT, ratio REAL, vues INTEGER, url TEXT, type TEXT,
        enjeu INTEGER, texte_ecran TEXT, dit TEXT, partages_indice REAL, enregistrements_indice REAL);
    CREATE TABLE IF NOT EXISTS reglages(cle TEXT PRIMARY KEY, valeur TEXT);
    CREATE TABLE IF NOT EXISTS sauvegardes(
        id INTEGER PRIMARY KEY AUTOINCREMENT, le TEXT, fichier TEXT, taille INTEGER,
        videos INTEGER, comptes INTEGER, statut TEXT, drive TEXT, note TEXT);
    """)
    for col, typ in (("marche_id", "TEXT DEFAULT 'jeux'"),):
        if col not in {r[1] for r in con.execute("PRAGMA table_info(comptes)")}:
            con.execute(f"ALTER TABLE comptes ADD COLUMN {col} {typ}")
    nouvelles = ("concept TEXT", "concept_source TEXT", "accroche TEXT", "famille_accroche TEXT", "type_accroche TEXT",
                 "enjeu TEXT", "foreshadow TEXT", "note_ia TEXT", "voix_off_ia INTEGER", "classe_le TEXT",
                 "classe_par TEXT", "verifie INTEGER", "miniature TEXT", "tentatives INTEGER DEFAULT 0")
    existantes = {r[1] for r in con.execute("PRAGMA table_info(videos)")}
    for d in nouvelles:
        if d.split()[0] not in existantes:
            con.execute(f"ALTER TABLE videos ADD COLUMN {d}")
    script(con, """
    CREATE INDEX IF NOT EXISTS videos_ratio ON videos(ratio);
    CREATE INDEX IF NOT EXISTS videos_verdict ON videos(verdict);
    CREATE INDEX IF NOT EXISTS comptes_marche ON comptes(marche_id);
    """)

    # Premier marché : un marché de départ, avec ses requêtes et mots-clés de config.json.
    c = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    con.execute("INSERT OR IGNORE INTO marches(id,nom,couleur,but,plateformes,requetes,mots_cles,nouveaux_comptes_max,cree_le) "
                "VALUES('jeux','Jeux vidéo indés','#3355ff','accroches',?,?,?,?,?)",
                (json.dumps(["tiktok", "youtube", "instagram"]), json.dumps(c.get("requetes_youtube", []), ensure_ascii=False),
                 json.dumps(c.get("mots_jeu", []), ensure_ascii=False), c.get("nouveaux_comptes_max_par_jour", 12),
                 "2026-10-12T16:35:00"))
    con.execute("UPDATE comptes SET marche_id='jeux' WHERE marche_id IS NULL")
    con.execute("INSERT OR IGNORE INTO collections(marche_id,nom,cree_le) VALUES('jeux','Favoris',?)", (maintenant(),))
    for cle, val in (("alerte_x10", "1"), ("alerte_concept", "1"), ("alerte_100k", "0"), ("alerte_veille", "1"),
                     ("classement_auto", "0"), ("sauvegarde_drive", "1")):
        con.execute("INSERT OR IGNORE INTO reglages VALUES(?,?)", (cle, val))

    # Concepts déjà connus d'un éventuel jeu de données historique local.
    f = LIFEMON / "formats.csv"
    if f.exists():
        with f.open() as fh:
            for r in csv.DictReader(fh):
                if r.get("format") in CONCEPTS:
                    con.execute("UPDATE videos SET concept=?, concept_source='légende' WHERE id=? AND concept IS NULL",
                                (r["format"], f"{r['plateforme']}:{r['id']}"))
    # Analyse historique optionnelle des accroches : tops et flops par type.
    f = LIFEMON / "decode.html"
    if f.exists():
        import re
        m = re.search(r"const ACC = (\[.*?\]);\n", f.read_text(), re.S)
        if m:
            for a in json.loads(m.group(1)):
                con.execute("INSERT OR IGNORE INTO analyse_accroches VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                            (f"{a['compte']}:{a['id']}:{a['groupe']}", a["compte"], a["groupe"], a["ratio"], a["vues"], a["url"],
                             a["type"], 1 if a.get("enjeu") else 0, a.get("texte_ecran"), a.get("dit"),
                             a.get("partages_indice"), a.get("enregistrements_indice")))


def _v3(con):
    """Langues de voix off acceptées par marché (liste vide : toutes)."""
    if "langues" not in {r[1] for r in con.execute("PRAGMA table_info(marches)")}:
        con.execute("ALTER TABLE marches ADD COLUMN langues TEXT DEFAULT '[]'")


def _v4(con):
    """Budget Instagram (Apify) par marché, en dollars par mois, et journal de chaque dépense Apify."""
    if "budget_instagram_usd" not in {r[1] for r in con.execute("PRAGMA table_info(marches)")}:
        con.execute("ALTER TABLE marches ADD COLUMN budget_instagram_usd REAL DEFAULT 1.0")
    con.execute("""CREATE TABLE IF NOT EXISTS depenses_apify(
        id INTEGER PRIMARY KEY AUTOINCREMENT, le TEXT NOT NULL, marche_id TEXT NOT NULL, compte_id TEXT,
        reels INTEGER, usd REAL NOT NULL)""")
    con.execute("CREATE INDEX IF NOT EXISTS depenses_apify_mois ON depenses_apify(marche_id, le)")


def _v5(con):
    """Photos des carrousels TikTok qui surperforment (JSON {titre, fichiers} ; '[]' = vérifié, pas un carrousel)."""
    if "photos" not in {r[1] for r in con.execute("PRAGMA table_info(videos)")}:
        con.execute("ALTER TABLE videos ADD COLUMN photos TEXT")


def _v6(con):
    """Analyse visuelle des vidéos qui ont marché (concepts_visuels.py, ChatGPT via Codex) : texte écrit à l'écran,
    hook visuel, trame, et nom de la mosaïque de 4 images gardée dans data/mosaiques/."""
    existantes = {r[1] for r in con.execute("PRAGMA table_info(videos)")}
    for col in ("texte_ecran", "hook_visuel", "trame", "mosaique"):
        if col not in existantes:
            con.execute(f"ALTER TABLE videos ADD COLUMN {col} TEXT")


MIGRATIONS = {1: _v1, 2: _v2, 3: _v3, 4: _v4, 5: _v5, 6: _v6}


def maintenant():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def migrer(con):
    v = con.execute("PRAGMA user_version").fetchone()[0]
    if v >= VERSION:
        return
    if v >= 1 or con.execute("SELECT 1 FROM sqlite_master WHERE name='videos'").fetchone():
        # Base existante : sauvegarde vérifiée avant de changer le schéma.
        import sauvegarde
        sauvegarde.copie_locale(con, f"avant-migration-v{max(v, 1)}-vers-v{VERSION}")
    ancien = con.isolation_level
    con.isolation_level = None  # transactions gérées à la main : une migration est appliquée entière ou pas du tout
    try:
        for n in range(v + 1, VERSION + 1):
            con.execute("BEGIN IMMEDIATE")
            try:
                MIGRATIONS[n](con)
                con.execute(f"PRAGMA user_version={n}")
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise
    finally:
        con.isolation_level = ancien


def reglage(con, cle, defaut=None):
    r = con.execute("SELECT valeur FROM reglages WHERE cle=?", (cle,)).fetchone()
    return r[0] if r else defaut


def marches(con, actifs=True):
    out = []
    for r in con.execute("SELECT * FROM marches" + (" WHERE actif=1" if actifs else "") + " ORDER BY cree_le"):
        d = dict(r)
        for k in ("plateformes", "requetes", "mots_cles", "langues"):
            d[k] = json.loads(d.get(k) or "[]")
        out.append(d)
    return out
