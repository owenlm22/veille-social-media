#!/usr/bin/env python3
"""Veille Social Media : veille quotidienne des vidéos courtes par marché (TikTok, YouTube Shorts, Instagram Reels).

Commandes :
    veille.py tick            appelée par cron toutes les 30 min : lance la veille du jour si c'est le moment
    veille.py run [--manuel]  lance une veille tout de suite (2 h maximum)
    veille.py import-initial  importe un jeu de données historique configuré par VEILLE_LEGACY_DATA
    veille.py etat            affiche les compteurs
    veille.py miniatures      télécharge les miniatures manquantes (les vidéos qui ont percé d'abord)

Un marché en pause n'est plus du tout traité : ni recherche de comptes, ni relevé, ni transcription, ni classement.

Règles :
- une vidéo « marche » si ses vues dépassent 1,5 × la médiane de son compte (vidéos d'au moins 3 jours) ;
- vidéo qui marche → transcription quasi complète (3 min max) ; sinon → seulement les 5 premières secondes ;
- vidéo qui a percé (≥ 5 × la médiane) → toujours transcrite en entier, quel que soit son âge ;
- transcription gardée seulement s'il y a une voix (détecteur de voix Silero + Whisper large-v3-turbo, local).
- Instagram : la liste des Reels vient d'Apify (≈ 0,26 centime le Reel, sans compte Instagram), un relevé par compte
  et par semaine, un budget en dollars par marché et par mois (réglable dans l'app) ; seuls les Reels qui ont surperformé leur compte
  ou dépassé 500 000 vues sont analysés.
Le reste tourne en local et gratuitement : yt-dlp, ffmpeg, whisper-cli.
"""

import argparse
import datetime as dt
import json
import os
import re
import signal
import sqlite3
import statistics
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import base

RACINE = Path(__file__).resolve().parent
DATA = RACINE / "data"
MEDIA = DATA / "media"            # fichiers temporaires de transcription, vidés après chaque veille
MINIATURES = DATA / "miniatures"  # miniatures gardées pour l'application
CARROUSELS = DATA / "carrousels"  # photos des carrousels TikTok qui surperforment, un dossier par post
DB = DATA / "veille.db"
ETAT = DATA / "etat.json"
VERROU = DATA / "veille.lock"
JOURNAL = DATA / "journal.log"
CONFIG = RACINE / "config.json"
COMPTES_MANUELS = RACINE / "comptes.txt"
COOKIES_IG = RACINE / "instagram-cookies.txt"  # facultatif : Instagram passe par Apify, sans compte
JETONS_APIFY = [RACINE / ".apify_token", RACINE / ".apify_token_2"]
MODELE = RACINE / "modeles" / "ggml-large-v3-turbo-q5_0.bin"
MODELE_VAD = RACINE / "modeles" / "ggml-silero-v5.1.2.bin"
LIFEMON = Path(os.environ.get("VEILLE_LEGACY_DATA", str(RACINE / "legacy-data"))).expanduser()

os.environ["PATH"] = "/opt/homebrew/bin:/usr/local/bin:" + os.environ.get("PATH", "")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130 Safari/537.36")


class Delai(Exception):
    """Les 2 heures du jour sont écoulées."""


# ---------- outils ----------

def cfg():
    return json.loads(CONFIG.read_text())


def maintenant():
    return dt.datetime.now().replace(microsecond=0)


def log(msg):
    DATA.mkdir(exist_ok=True)
    with JOURNAL.open("a") as f:
        f.write(f"{maintenant():%Y-%m-%d %H:%M:%S}  {msg}\n")


def connexion():
    return base.connexion()


def ecrire_etat(**champs):
    ETAT.write_text(json.dumps(champs, ensure_ascii=False))


def commande(args, delai=300):
    r = subprocess.run(args, capture_output=True, text=True, timeout=delai)
    if r.returncode != 0:
        lignes = (r.stderr or r.stdout).strip().splitlines()
        raise RuntimeError(lignes[-1].replace("ERROR: ", "") if lignes else "échec")
    return r.stdout


def ytdlp_json(args, delai=180):
    extra = ["--cookies", str(COOKIES_IG)] if any("instagram.com" in a for a in args) and COOKIES_IG.exists() else []
    return json.loads(commande(["yt-dlp", "-J", "--no-warnings", *extra, *args], delai))


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def date_ts(ts):
    return dt.date.fromtimestamp(ts).isoformat() if ts else None


def date_yyyymmdd(s):
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if s and len(s) == 8 else None


def parle_du_sujet(texte, mots):
    """Le texte parle-t-il du sujet du marché ? Sans mots-clés, tout est accepté."""
    if not mots:
        return True
    texte = (texte or "").lower()
    return any(m.lower() in texte for m in mots)


def cle_projet(handle):
    """Même pseudo sur deux plateformes = même projet (abonnés additionnés)."""
    return re.sub(r"[^a-z0-9]", "", handle.lower().lstrip("@"))


# ---------- plateformes ----------

def lister_tiktok(handle, n):
    d = ytdlp_json(["--flat-playlist", "--playlist-end", str(n), f"https://www.tiktok.com/@{handle}"])
    videos = [dict(vid=e["id"], url=e.get("url") or f"https://www.tiktok.com/@{handle}/video/{e['id']}",
                   legende=e.get("description") or e.get("title"), date_pub=date_ts(e.get("timestamp")),
                   duree=e.get("duration"), vues=e.get("view_count"), likes=e.get("like_count"),
                   commentaires=e.get("comment_count"), partages=e.get("repost_count"),
                   enregistrements=e.get("save_count"), son=e.get("track"))
              for e in d.get("entries") or []]
    return videos, abonnes_tiktok(handle), d.get("uploader") or handle


def abonnes_tiktok(handle):
    try:
        html = http_get(f"https://www.tiktok.com/@{handle}")
    except Exception:
        return None
    m = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', html, re.S)
    try:
        return int(json.loads(m.group(1))["__DEFAULT_SCOPE__"]["webapp.user-detail"]["userInfo"]["stats"]["followerCount"])
    except Exception:
        m = re.search(r'"followerCount":(\d+)', html)
        return int(m.group(1)) if m else None


def url_youtube(handle):
    return f"https://www.youtube.com/{handle}" if handle.startswith("@") else f"https://www.youtube.com/channel/{handle}"


def lister_youtube(handle, n):
    d = ytdlp_json(["--flat-playlist", "--playlist-end", str(n), url_youtube(handle) + "/shorts"])
    videos = [dict(vid=e["id"], url=f"https://www.youtube.com/shorts/{e['id']}", legende=e.get("title"),
                   vues=e.get("view_count"))
              for e in d.get("entries") or []]
    return videos, d.get("channel_follower_count"), d.get("channel") or handle


def details_youtube(vid):
    d = ytdlp_json(["--skip-download", f"https://www.youtube.com/shorts/{vid}"], 120)
    return dict(date_pub=date_yyyymmdd(d.get("upload_date")), duree=d.get("duration"),
                likes=d.get("like_count"), commentaires=d.get("comment_count"),
                legende=d.get("title"), vues=d.get("view_count"))


def details_surs(vid):
    try:
        return details_youtube(vid)
    except Exception as e:
        log(f"détails YouTube {vid} : {e}")
        return None


def jetons_apify():
    """Toutes les clés Apify configurées, dans l'ordre d'usage."""
    jetons = [os.environ["APIFY_TOKEN"].strip()] if os.environ.get("APIFY_TOKEN") else []
    for p in JETONS_APIFY:
        if p.exists():
            j = p.read_text().strip()
            if j and j not in jetons:
                jetons.append(j)
    return jetons


def jeton_apify():
    """Première clé Apify (sert à savoir si Instagram est branché)."""
    jetons = jetons_apify()
    return jetons[0] if jetons else None


def apify(chemin, jeton, corps=None, delai=60):
    req = urllib.request.Request(f"https://api.apify.com/v2/{chemin}", headers={
        "Authorization": f"Bearer {jeton}", "Content-Type": "application/json"},
        data=json.dumps(corps).encode() if corps is not None else None)
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read())


def depense_apify(jeton):
    """Dollars déjà dépensés sur Apify ce mois-ci (tous usages confondus, pas seulement la veille)."""
    return apify("users/me/limits", jeton)["data"]["current"]["monthlyUsageUsd"]


PRIX_REEL_USD = 0.0027   # mesuré le 10/11/2026 : 3,2 centimes pour 12 Reels, 2,2 pour 8
PRIX_LANCEMENT_USD = 0.001


def cout_estime(n):
    return n * PRIX_REEL_USD + PRIX_LANCEMENT_USD


def depense_instagram_du_mois(con, marche):
    """Dollars déjà payés à Apify ce mois-ci pour les Reels de ce marché."""
    return con.execute("SELECT COALESCE(SUM(usd), 0) FROM depenses_apify WHERE marche_id=? AND le>=?",
                       (marche, f"{dt.date.today():%Y-%m}-01")).fetchone()[0]


def reels_instagram_du_mois(con, marche):
    return con.execute("SELECT COALESCE(SUM(reels), 0) FROM depenses_apify WHERE marche_id=? AND le>=?",
                       (marche, f"{dt.date.today():%Y-%m}-01")).fetchone()[0]


def lister_instagram(handle, n, jeton=None):
    """Reels d'un compte via le robot Apify « Instagram Reel Scraper » : aucun compte Instagram nécessaire.
    Environ 0,26 centime par Reel. Seule la liste est payée : téléchargement et transcription restent en local.
    `jeton` : la clé du compte Apify qui a encore du budget (choisie par reels_instagram_a_relever)."""
    jeton = jeton or jeton_apify()
    lister_instagram.dernier_cout = (0, 0)
    if not jeton:
        raise RuntimeError("Instagram en attente : clé Apify introuvable")
    run = apify("acts/apify~instagram-reel-scraper/runs?waitForFinish=300", jeton,
                {"username": [handle], "resultsLimit": n}, 330)["data"]
    while run["status"] in ("READY", "RUNNING"):
        time.sleep(5)
        run = apify(f"actor-runs/{run['id']}?waitForFinish=60", jeton, delai=90)["data"]
    usd = run.get("usageTotalUsd")
    items = apify(f"datasets/{run['defaultDatasetId']}/items?clean=true", jeton, delai=90) if run.get("defaultDatasetId") else []
    # Juste après la fin, Apify n'a souvent facturé que le lancement (les Reels arrivent quelques secondes plus tard) :
    # on garde le plus haut des deux, pour ne jamais sous-compter le budget.
    usd = max(usd or 0, cout_estime(len(items)))
    lister_instagram.dernier_cout = (usd, len(items))
    if run["status"] != "SUCCEEDED":
        raise RuntimeError(f"Apify : relevé {run['status'].lower()}")
    if items and items[0].get("error"):
        raise RuntimeError(f"Apify : {items[0].get('errorDescription') or items[0]['error']}")
    videos, nom = [], handle
    for r in items:
        code = r.get("shortCode")
        if not code or any(v["vid"] == code for v in videos):
            continue
        nom = r.get("ownerFullName") or nom
        positif = lambda x: x if isinstance(x, (int, float)) and x >= 0 else None  # -1 = likes masqués
        videos.append(dict(vid=code, url=f"https://www.instagram.com/reel/{code}/", legende=r.get("caption"),
                           date_pub=(r.get("timestamp") or "")[:10] or None, duree=r.get("videoDuration"),
                           vues=positif(r.get("videoPlayCount") or r.get("videoViewCount")),
                           likes=positif(r.get("likesCount")), commentaires=positif(r.get("commentsCount")),
                           miniature_url=r.get("displayUrl")))
    return videos, None, nom


LISTER = {"tiktok": lister_tiktok, "youtube": lister_youtube, "instagram": lister_instagram}


def url_compte(plateforme, handle):
    return {"tiktok": f"https://www.tiktok.com/@{handle}", "youtube": url_youtube(handle),
            "instagram": f"https://www.instagram.com/{handle}/"}[plateforme]


def lien_video(lien):
    """Lien collé → (plateforme, lien à lire). Accepte les liens courts TikTok (vm.tiktok.com, tiktok.com/t/…)."""
    l = lien.strip().split()[0] if lien.strip() else ""
    if not re.match(r"https?://", l):
        l = "https://" + l
    if re.search(r"(^|\.)tiktok\.com/", l):
        m = re.search(r"tiktok\.com/@([\w.\-]+)/(?:video|photo)/(\d+)", l)
        return "tiktok", (f"https://www.tiktok.com/@{m.group(1)}/video/{m.group(2)}" if m else l)
    m = re.search(r"(?:youtube\.com/(?:shorts/|watch\?(?:.*&)?v=|live/)|youtu\.be/)([\w-]{11})", l)
    if m:
        return "youtube", f"https://www.youtube.com/shorts/{m.group(1)}"
    m = re.search(r"instagram\.com/(?:[\w.]+/)?(reels?|p|tv)/([\w-]+)", l)
    if m:
        return "instagram", f"https://www.instagram.com/{'p' if m.group(1) == 'p' else 'reel'}/{m.group(2)}/"
    return None, None


def lire_video(plateforme, lien):
    """Toutes les infos d'une vidéo à partir de son lien (yt-dlp, sans compte).
    Instagram : pas de nombre de vues sans connexion (yt-dlp ne le donne pas)."""
    d = ytdlp_json(["--skip-download", lien], 90)
    vid = d["id"]
    if plateforme == "tiktok":
        handle = d.get("uploader") or (d.get("uploader_url") or "").rsplit("@", 1)[-1]
        url = f"https://www.tiktok.com/@{handle}/video/{vid}"
    elif plateforme == "youtube":
        handle = d["uploader_id"] if (d.get("uploader_id") or "").startswith("@") else d.get("channel_id")
        url = f"https://www.youtube.com/shorts/{vid}" if (d.get("duration") or 0) <= 180 else f"https://www.youtube.com/watch?v={vid}"
    else:
        handle = d.get("channel") or d.get("uploader_id")
        url = lien
    if not handle:
        raise RuntimeError("compte de la vidéo introuvable")
    titre = d.get("title") or ""
    legende = d.get("description") if plateforme != "youtube" or not titre else titre
    v = dict(vid=vid, url=url, legende=legende or titre or None,
             date_pub=date_ts(d.get("timestamp")) or date_yyyymmdd(d.get("upload_date")), duree=d.get("duration"),
             vues=d.get("view_count"), likes=d.get("like_count"), commentaires=d.get("comment_count"),
             partages=d.get("repost_count"), enregistrements=d.get("save_count"), son=d.get("track"),
             miniature_url=d.get("thumbnail"))
    return handle, d.get("channel") or d.get("uploader") or handle, v


def mediane_compte(con, plateforme, handle, sauf_vid):
    """Vues habituelles du compte : d'abord ses vidéos déjà en base (comme le verdict de la veille),
    sinon ses 30 dernières vidéos lues tout de suite (TikTok, YouTube). None si inconnu (Instagram nouveau)."""
    limite = (dt.date.today() - dt.timedelta(days=cfg()["age_min_jours_verdict"])).isoformat()
    ref = [r[0] for r in con.execute(
        "SELECT vues FROM videos WHERE compte_id=? AND id!=? AND date_pub<=? AND vues IS NOT NULL ORDER BY date_pub DESC LIMIT 30",
        (f"{plateforme}:{handle}", f"{plateforme}:{sauf_vid}", limite))]
    if len(ref) < 5 and plateforme in ("tiktok", "youtube"):
        try:
            videos, _, _ = LISTER[plateforme](handle, 30)
            ref = [v["vues"] for v in videos if v.get("vues") is not None and v["vid"] != sauf_vid]
        except Exception as e:
            log(f"médiane {plateforme}:{handle} : {e}")
    return statistics.median(ref) if len(ref) >= 5 else None


# ---------- base ----------

def ajouter_compte(con, plateforme, handle, source, projet=None, nom=None, abonnes=None, marche="jeux"):
    cid = f"{plateforme}:{handle}"
    if con.execute("SELECT 1 FROM comptes WHERE id=?", (cid,)).fetchone():
        return False
    con.execute("INSERT INTO comptes(id,plateforme,handle,nom,url,abonnes,projet,source,ajoute_le,marche_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (cid, plateforme, handle, nom or handle, url_compte(plateforme, handle), abonnes,
                 projet or cle_projet(handle), source, maintenant().isoformat(), marche))
    return True


CHAMPS_STATS = ["legende", "date_pub", "duree", "vues", "likes", "commentaires", "partages", "enregistrements", "son"]


def son_musique(son):
    """Sur TikTok, une voix off est publiée en « son original » ; un titre de chanson veut dire musique seule."""
    return bool(son) and not re.search(r"original|originale|son d'origine|sonido original|originalton", son, re.I)


def enregistrer_video(con, compte, v, details=None):
    vid = f"{compte['plateforme']}:{v['vid']}"
    existe = con.execute("SELECT 1 FROM videos WHERE id=?", (vid,)).fetchone()
    now = maintenant().isoformat()
    if existe:
        maj = {k: v[k] for k in CHAMPS_STATS if v.get(k) is not None}
        if maj:
            con.execute(f"UPDATE videos SET {', '.join(f'{k}=?' for k in maj)}, maj_le=? WHERE id=?",
                        (*maj.values(), now, vid))
        return False
    if details:
        v = {**v, **{k: x for k, x in details.items() if x is not None}}
    con.execute(f"INSERT INTO videos(id,compte_id,plateforme,url,{','.join(CHAMPS_STATS)},vu_le,maj_le,origine) "
                f"VALUES(?,?,?,?,{','.join('?' * len(CHAMPS_STATS))},?,?,'veille')",
                (vid, compte["id"], compte["plateforme"], v["url"], *[v.get(k) for k in CHAMPS_STATS], now, now))
    return True


# ---------- étapes ----------

class Veille:
    def __init__(self, declencheur, minutes):
        self.c = cfg()
        self.con = connexion()
        self.fin_max = time.time() + minutes * 60
        self.debut = maintenant()
        cur = self.con.execute("INSERT INTO veilles(debut,statut,declencheur) VALUES(?, 'en_cours', ?)",
                               (self.debut.isoformat(), declencheur))
        self.id = cur.lastrowid
        self.con.commit()
        self.etape = ""

    def compter(self, champ, n=1):
        self.con.execute(f"UPDATE veilles SET {champ}={champ}+? WHERE id=?", (n, self.id))
        self.con.commit()

    def etat(self, etape, detail="", fait=0, total=0):
        self.etape = etape
        ecrire_etat(en_cours=True, veille_id=self.id, debut=self.debut.isoformat(), etape=etape,
                    detail=detail, fait=fait, total=total, fin_max=int(self.fin_max))

    def verifier_delai(self):
        if time.time() > self.fin_max:
            raise Delai()

    # 1. découverte de nouveaux comptes, marché par marché
    def decouvrir(self):
        self.importer_comptes_manuels()
        for m in base.marches(self.con):
            if m["requetes"] and "youtube" in m["plateformes"]:
                self.decouvrir_marche(m)

    def decouvrir_marche(self, m):
        deja = self.con.execute("SELECT COUNT(*) FROM comptes WHERE ajoute_le >= ? AND source LIKE 'découverte%' AND marche_id=?",
                                (dt.date.today().isoformat(), m["id"])).fetchone()[0]
        place = (m["nouveaux_comptes_max"] or 12) - deja
        if place <= 0:
            return
        candidats = {}
        # Chaque requête deux fois : par pertinence (comptes installés qui marchent) et « cette semaine » (nouveaux venus).
        recherches = [(q, u) for q in m["requetes"] for u in (
            f"ytsearch25:{q}",
            "https://www.youtube.com/results?search_query=" + urllib.parse.quote(q) + "&sp=EgIIAw%253D%253D")]
        for i, (q, url) in enumerate(recherches, 1):
            self.verifier_delai()
            self.etat("Découverte de nouveaux comptes", f"{m['nom']} · YouTube : « {q} »", i, len(recherches))
            try:
                d = ytdlp_json(["--flat-playlist", "--playlist-end", "25", url])
            except Exception as e:
                log(f"recherche « {q} » : {e}")
                continue
            for e in d.get("entries") or []:
                if not parle_du_sujet(f"{e.get('title', '')} {e.get('description', '')}", m["mots_cles"]):
                    continue
                h = e.get("uploader_id") if str(e.get("uploader_id", "")).startswith("@") else e.get("channel_id")
                if h:
                    candidats.setdefault(h, e.get("channel") or h)
            time.sleep(1)
        for h, nom in candidats.items():
            if place <= 0:
                break
            self.verifier_delai()
            if not ajouter_compte(self.con, "youtube", h, "découverte YouTube", nom=nom, marche=m["id"]):
                continue
            place -= 1
            self.compter("nouveaux_comptes")
            log(f"nouveau compte YouTube {h} ({m['nom']})")
            # Même pseudo sur TikTok ? C'est souvent le même créateur qui publie partout.
            if h.startswith("@") and "tiktok" in m["plateformes"]:
                self.etat("Découverte de nouveaux comptes", f"{h} existe-t-il aussi sur TikTok ?")
                try:
                    d = ytdlp_json(["--flat-playlist", "--playlist-end", "1", f"https://www.tiktok.com/{h}"], 60)
                    if d.get("entries") and ajouter_compte(self.con, "tiktok", h[1:], "découverte (même pseudo que YouTube)",
                                                           projet=cle_projet(h), marche=m["id"]):
                        self.compter("nouveaux_comptes")
                        log(f"nouveau compte TikTok {h}")
                except Exception:
                    pass
            self.con.commit()

    def importer_comptes_manuels(self):
        if not COMPTES_MANUELS.exists():
            return
        for ligne in COMPTES_MANUELS.read_text().splitlines():
            ligne = ligne.split("#")[0].strip()
            # « tiktok @pseudo » ou « motion tiktok @pseudo » (identifiant du marché en premier, sinon jeux)
            m = re.match(r"(?:(\S+)\s+)?(tiktok|youtube|instagram)\s+(\S+)", ligne, re.I)
            if m:
                marche, plat, h = m.group(1) or "jeux", m.group(2).lower(), m.group(3)
                h = h if plat == "youtube" else h.lstrip("@")
                if ajouter_compte(self.con, plat, h, "ajout manuel", marche=marche):
                    self.compter("nouveaux_comptes")
        self.con.commit()

    # 2. mise à jour des comptes (abonnés + 30 dernières vidéos)
    def rafraichir(self):
        aujourd_hui = dt.date.today().isoformat()
        # Seulement les marchés actifs, et seulement les plateformes cochées dans les réglages du marché.
        plateformes = {m["id"]: m["plateformes"] for m in base.marches(self.con)}
        comptes = [c for c in self.con.execute(
            "SELECT * FROM comptes WHERE actif=1 AND (maj_le IS NULL OR maj_le < ?) ORDER BY maj_le IS NOT NULL, maj_le",
            (aujourd_hui,)).fetchall() if c["plateforme"] in plateformes.get(c["marche_id"], [])]
        for i, compte in enumerate(comptes, 1):
            self.verifier_delai()
            n = self.c["videos_par_compte"]
            if compte["plateforme"] == "instagram":
                n = self.reels_instagram_a_relever(compte)
                if not n:
                    continue
            self.etat("Mise à jour des comptes", f"{compte['plateforme']} · {compte['nom']}", i, len(comptes))
            try:
                try:
                    if compte["plateforme"] == "instagram":
                        videos, abonnes, nom = lister_instagram(compte["handle"], n, self.jeton_ig)
                    else:
                        videos, abonnes, nom = LISTER[compte["plateforme"]](compte["handle"], n)
                finally:
                    if compte["plateforme"] == "instagram" and lister_instagram.dernier_cout[0]:
                        usd, reels = lister_instagram.dernier_cout
                        self.con.execute("INSERT INTO depenses_apify(le,marche_id,compte_id,reels,usd) VALUES(?,?,?,?,?)",
                                         (maintenant().isoformat(), compte["marche_id"], compte["id"], reels, usd))
                        self.con.commit()
            except Exception as e:
                sans_shorts = "does not have a shorts tab" in str(e)
                self.con.execute("UPDATE comptes SET maj_le=?, erreur=?, actif=? WHERE id=?",
                                 (maintenant().isoformat(), "pas de Shorts" if sans_shorts else str(e)[:300],
                                  0 if sans_shorts else 1, compte["id"]))
                self.con.commit()
                log(f"compte {compte['id']} : {e}")
                continue
            # Compte découvert automatiquement qui ne parle pas de son jeu (gameplay, musique…) : on arrête de le suivre.
            if compte["source"].startswith("découverte") and compte["maj_le"] is None:
                mots = next((m["mots_cles"] for m in base.marches(self.con, False) if m["id"] == compte["marche_id"]), [])
                sujet = sum(parle_du_sujet(v.get("legende"), mots) for v in videos)
                if len(videos) < 3 or sujet < self.c["part_min_sujet"] * len(videos):
                    self.con.execute("UPDATE comptes SET actif=0, maj_le=?, erreur=? WHERE id=?",
                                     (maintenant().isoformat(), f"hors sujet ({sujet}/{len(videos)} vidéos sur le sujet du marché)", compte["id"]))
                    self.con.commit()
                    log(f"compte {compte['id']} écarté : hors sujet")
                    continue
            details = {}
            if compte["plateforme"] == "youtube":
                # YouTube ne donne la date et la durée qu'en ouvrant chaque Short : 6 requêtes à la fois.
                nouveaux = [v["vid"] for v in videos if not self.con.execute(
                    "SELECT 1 FROM videos WHERE id=?", (f"youtube:{v['vid']}",)).fetchone()]
                with ThreadPoolExecutor(6) as pool:
                    for vid, d in zip(nouveaux, pool.map(details_surs, nouveaux)):
                        details[vid] = d
            nouvelles = sum(enregistrer_video(self.con, compte, v, details.get(v["vid"])) for v in videos)
            if compte["plateforme"] == "instagram":
                # Le lien de l'image donné par Apify expire en quelques jours : la miniature est prise tout de suite.
                for v in videos:
                    sauver_miniature_directe(self.con, f"instagram:{v['vid']}", v.get("miniature_url"))
            self.con.execute("UPDATE comptes SET abonnes=COALESCE(?, abonnes), nom=?, maj_le=?, erreur=NULL WHERE id=?",
                             (abonnes, nom, maintenant().isoformat(), compte["id"]))
            self.compter("comptes_verifies")
            self.compter("nouvelles_videos", nouvelles)
            time.sleep(1.5)

        # Rattrapage : une chanson transcrite avant que le son soit connu n'est pas une voix off.
        for v in self.con.execute("SELECT id, son FROM videos WHERE transcription='faite' AND origine='veille' AND son IS NOT NULL").fetchall():
            if son_musique(v["son"]):
                self.con.execute("UPDATE videos SET transcription='sans_voix', texte=? WHERE id=?", (f"musique : {v['son']}", v["id"]))
        self.con.commit()

    def reels_instagram_a_relever(self, compte):
        """Combien de Reels demander à Apify pour ce compte (0 = pas cette fois). Trois garde-fous :
        un relevé par compte et par semaine, un budget en dollars par marché et par mois, un plafond de dépense
        par compte Apify (on passe au compte suivant quand le premier est plein)."""
        self.jeton_ig = None
        if not jetons_apify():
            return 0
        if compte["maj_le"] and dt.datetime.fromisoformat(compte["maj_le"]) > maintenant() - dt.timedelta(
                days=self.c["instagram_jours_entre_releves"]):
            return 0
        deja = self.con.execute("SELECT COUNT(*) FROM videos WHERE compte_id=?", (compte["id"],)).fetchone()[0]
        # Premier relevé plus large pour connaître l'habitude du compte, ensuite seulement les derniers Reels.
        n = self.c["instagram_reels_releve"] if deja >= 5 else self.c["instagram_reels_premier_releve"]
        budget = next((m["budget_instagram_usd"] for m in base.marches(self.con) if m["id"] == compte["marche_id"]), 0) or 0
        if depense_instagram_du_mois(self.con, compte["marche_id"]) + cout_estime(n) > budget:
            self.prevenir_une_fois(f"budget:{compte['marche_id']}",
                                   f"Instagram : budget du mois atteint pour le marché {compte['marche_id']} ({budget:.2f} $)")
            return 0
        depenses = []
        for i, jeton in enumerate(jetons_apify(), 1):
            try:
                depense = depense_apify(jeton)
            except Exception as e:
                self.prevenir_une_fois(f"apify:{i}", f"Instagram : compte Apify n°{i} injoignable ({e})")
                continue
            if depense + cout_estime(n) <= self.c["apify_plafond_usd"]:
                self.jeton_ig = jeton
                return n
            depenses.append(f"n°{i} à {depense:.2f} $")
        self.prevenir_une_fois("plafond", f"Instagram : tous les comptes Apify sont au plafond de "
                                          f"{self.c['apify_plafond_usd']} $ ce mois-ci ({', '.join(depenses) or 'aucun joignable'})")
        return 0

    def prevenir_une_fois(self, cle, msg):
        deja = self.__dict__.setdefault("_prevenu", set())
        if cle not in deja:
            deja.add(cle)
            log(msg)

    # 3. verdict « marche / ne marche pas » pour les vidéos assez anciennes
    def juger(self):
        limite = (dt.date.today() - dt.timedelta(days=self.c["age_min_jours_verdict"])).isoformat()
        recent = (dt.date.today() - dt.timedelta(days=self.c["age_max_jours_transcription"])).isoformat()
        n = 0
        for (cid,) in self.con.execute("SELECT DISTINCT compte_id FROM videos WHERE verdict IS NULL").fetchall():
            ref = self.con.execute(
                "SELECT vues FROM videos WHERE compte_id=? AND date_pub<=? AND vues IS NOT NULL ORDER BY date_pub DESC LIMIT 30",
                (cid, limite)).fetchall()
            instagram = cid.startswith("instagram:")
            vues_min = self.c["instagram_vues_retenue"]
            if len(ref) < 5:
                # Pas encore d'habitude connue : sur Instagram, un Reel à 500 000 vues est quand même retenu.
                if instagram:
                    n += self.con.execute(
                        "UPDATE videos SET verdict='marche', transcription='a_faire', type_transcription='complete' "
                        "WHERE compte_id=? AND verdict IS NULL AND date_pub<=? AND vues>=?", (cid, limite, vues_min)).rowcount
                continue
            mediane = statistics.median(r[0] for r in ref) or 1
            for v in self.con.execute(
                    "SELECT id, vues, date_pub FROM videos WHERE compte_id=? AND verdict IS NULL AND date_pub<=? AND vues IS NOT NULL",
                    (cid, limite)).fetchall():
                ratio = v["vues"] / mediane
                marche = ratio >= self.c["seuil_marche"]
                a_transcrire = v["date_pub"] >= recent
                transcription = "a_faire" if a_transcrire else "trop_ancienne"
                if instagram:
                    # Instagram : on n'analyse que les Reels qui ont surperformé leur compte ou dépassé 500 000 vues.
                    gros = v["vues"] >= vues_min
                    marche = marche or gros
                    transcription = "a_faire" if (marche and a_transcrire) or gros else (
                        "trop_ancienne" if marche else "non_transcrite")
                self.con.execute("UPDATE videos SET verdict=?, ratio=?, transcription=?, type_transcription=? WHERE id=?",
                                 ("marche" if marche else "ne_marche_pas", round(ratio, 3), transcription,
                                  "complete" if marche else "accroche", v["id"]))
                n += 1
        self.compter("videos_analysees", n)
        self.nouvelles_percees = [r["id"] for r in self.con.execute(
            "SELECT id FROM videos WHERE ratio>=10 AND verdict IS NOT NULL AND maj_le>=?", (self.debut.isoformat(),))]
        # Une vidéo qui a percé est toujours transcrite en entier, même ancienne ou déjà transcrite en partie.
        # Deux essais au plus (YouTube bloque parfois le téléchargement).
        self.con.execute(
            "UPDATE videos SET transcription='a_faire', type_transcription='complete', tentatives=COALESCE(tentatives,0)+1 "
            "WHERE ratio>=5 AND COALESCE(tentatives,0)<2 AND (transcription IN ('trop_ancienne','non_transcrite','echec') "
            "OR (transcription='faite' AND type_transcription='accroche'))")

    # 4. transcription (les vidéos qui marchent d'abord)
    def langues_exigees(self):
        """Comptes découverts dont le marché n'accepte que certaines langues : {compte_id: [codes]}."""
        langues = {m["id"]: m["langues"] for m in base.marches(self.con) if m["langues"]}
        if not langues:
            return {}
        return {r["id"]: langues[r["marche_id"]] for r in self.con.execute(
            "SELECT id, marche_id FROM comptes WHERE actif=1 AND source LIKE 'découverte%'") if r["marche_id"] in langues}

    def ecarter_si_hors_langue(self, compte_id, langues):
        """Écarte le compte si plus de la moitié de ses voix off (3 au moins) sont dans une autre langue."""
        dites = [r[0] for r in self.con.execute(
            "SELECT langue FROM videos WHERE compte_id=? AND transcription='faite' AND langue IS NOT NULL", (compte_id,))]
        autres = [l for l in dites if l not in langues]
        if len(dites) < 3 or len(autres) * 2 <= len(dites):
            return False
        self.con.execute("UPDATE comptes SET actif=0, erreur=? WHERE id=?",
                         (f"hors langue ({len(autres)}/{len(dites)} voix off ni en {', '.join(langues)})", compte_id))
        self.con.commit()
        log(f"compte {compte_id} écarté : hors langue ({len(autres)}/{len(dites)})")
        return True

    def transcrire_tout(self):
        exigees = self.langues_exigees()
        ecartes = {cid for cid, langues in exigees.items() if self.ecarter_si_hors_langue(cid, langues)}
        file_ = self.con.execute(
            "SELECT * FROM videos WHERE transcription='a_faire' "
            "AND compte_id NOT IN (SELECT id FROM comptes WHERE erreur LIKE 'hors langue%') "
            "AND compte_id IN (SELECT c.id FROM comptes c JOIN marches m ON m.id=c.marche_id WHERE m.actif=1) "
            "ORDER BY ratio>=5 DESC, verdict='marche' DESC, date_pub DESC").fetchall()
        for i, v in enumerate(file_, 1):
            self.verifier_delai()
            if v["compte_id"] in ecartes:
                continue
            compte = v["compte_id"].split(":", 1)[1]
            if v["plateforme"] == "tiktok" and son_musique(v["son"]):
                self.con.execute("UPDATE videos SET transcription='sans_voix', texte=?, transcrit_le=? WHERE id=?",
                                 (f"musique : {v['son']}", maintenant().isoformat(), v["id"]))
                self.compter("sans_voix")
                continue
            quoi = "complète" if v["type_transcription"] == "complete" else f"{self.c['accroche_secondes']} premières secondes"
            self.etat("Transcription", f"{v['plateforme']} · {compte} · {quoi}", i, len(file_))
            try:
                statut, langue, texte = transcrire(v, self.c)
            except Exception as e:
                log(f"transcription {v['id']} : {e}")
                statut, langue, texte = "echec", None, str(e)[:200]
            # Une transcription refaite repart sans traduction ni classement (ils dépendaient de l'ancien texte).
            self.con.execute("UPDATE videos SET transcription=?, langue=?, texte=?, transcrit_le=?, traduction=NULL, "
                             "traduction_statut=NULL, classe_le=NULL WHERE id=?",
                             (statut, langue, texte, maintenant().isoformat(), v["id"]))
            self.con.commit()
            if statut == "faite":
                self.compter("transcriptions")
                if v["compte_id"] in exigees and self.ecarter_si_hors_langue(v["compte_id"], exigees[v["compte_id"]]):
                    ecartes.add(v["compte_id"])
            elif statut == "sans_voix":
                self.compter("sans_voix")

    # 5. traduction en français (modèles Opus-MT locaux, dans .venv : voir traduction.py)
    def traduire(self):
        self.verifier_delai()
        python = RACINE / ".venv" / "bin" / "python"
        if not python.exists():
            log("traduction impossible : .venv absent")
            return
        self.etat("Traduction en français")
        reste = max(60, self.fin_max - time.time())
        r = subprocess.run([str(python), str(RACINE / "traduction.py"), "--fin-max", str(self.fin_max),
                            "--veille-id", str(self.id), "--debut", self.debut.isoformat()],
                           capture_output=True, text=True, timeout=reste + 120)
        if r.returncode != 0:
            log(f"traduction : {(r.stderr or '').strip().splitlines()[-1:]}")
        self.verifier_delai()

    # 3 bis. carrousels photo TikTok qui surperforment : on garde leurs photos pour voir le concept
    def carrousels(self):
        file_ = self.con.execute(
            "SELECT id, compte_id, transcription FROM videos WHERE plateforme='tiktok' AND verdict='marche' AND photos IS NULL "
            "ORDER BY ratio DESC LIMIT 60").fetchall()
        for i, v in enumerate(file_, 1):
            self.verifier_delai()
            self.etat("Carrousels photo", v["id"], i, len(file_))
            try:
                n = sauver_carrousel(self.con, v)
            except Exception as e:
                log(f"carrousel {v['id']} : {e}")
                continue
            self.con.commit()
            if n:
                log(f"carrousel {v['id']} : {n} photos gardées")
            time.sleep(1)

    # 6. miniatures des vidéos (pour l'application)
    def miniatures(self):
        self.etat("Miniatures")
        telecharger_miniatures(self.con, limite=1500, fin_max=self.fin_max)

    # 7. classement par l'IA (concept, accroche, enjeu, foreshadow), seulement si activé dans les réglages
    def classer(self):
        if base.reglage(self.con, "classement_auto") != "1":
            return
        self.verifier_delai()
        self.etat("Classement des vidéos par l'IA")
        r = subprocess.run([sys.executable, str(RACINE / "classer.py"), "--max", "60"], capture_output=True, text=True,
                           timeout=max(120, self.fin_max - time.time()))
        if r.returncode != 0:
            log(f"classement : {(r.stderr or '').strip().splitlines()[-1:]}")

    # 8. alertes sur le Mac
    def alerter(self):
        if base.reglage(self.con, "alerte_x10") == "1" and getattr(self, "nouvelles_percees", None):
            n = len(self.nouvelles_percees)
            notifier("Veille Social Media", f"{n} vidéo{'s' if n > 1 else ''} à plus de 10 fois l'habitude de {'leurs comptes' if n > 1 else 'son compte'}.")

    def lancer(self):
        statut, note = "terminee", None
        try:
            for etape in (self.decouvrir, self.rafraichir, self.juger, self.carrousels, self.transcrire_tout, self.traduire,
                          self.miniatures, self.classer, self.alerter):
                etape()
                self.con.commit()
        except Delai:
            statut, note = "limite_2h", f"Arrêtée à la limite de temps pendant : {self.etape}. La suite reprend demain."
        except Exception as e:
            statut, note = "erreur", f"{type(e).__name__} : {e}"
            log(f"veille {self.id} : {note}")
        except BaseException:
            statut, note = "interrompue", "Arrêtée avant la fin : la suite reprend au prochain créneau."
            raise
        finally:
            self.con.commit()
            self.con.execute("UPDATE veilles SET fin=?, statut=?, note=? WHERE id=?",
                             (maintenant().isoformat(), statut, note, self.id))
            self.con.commit()
            for f in MEDIA.glob("*"):
                f.unlink(missing_ok=True)
            ecrire_etat(en_cours=False)
            log(f"veille {self.id} : {statut}")


def notifier(titre, texte):
    try:
        subprocess.run(["osascript", "-e", f"display notification {json.dumps(texte)} with title {json.dumps(titre)}"],
                       capture_output=True, timeout=10)
    except Exception:
        pass


def nom_miniature(vid):
    return re.sub(r"[^\w.-]", "_", vid) + ".jpg"


def photos_carrousel_tiktok(handle, vid):
    """Photos d'un post photo TikTok, lues dans sa page publique (adresse /video/, sans compte).
    Renvoie (titre, [liens]) ; liste vide si ce n'est pas un carrousel. Lève une exception si la page est illisible."""
    page = http_get(f"https://www.tiktok.com/@{handle}/video/{vid}")
    m = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        raise RuntimeError("page TikTok sans données")
    detail = json.loads(m.group(1))["__DEFAULT_SCOPE__"].get("webapp.video-detail")
    if not detail:
        raise RuntimeError("page TikTok sans détail du post")
    post = ((detail.get("itemInfo") or {}).get("itemStruct") or {}).get("imagePost") or {}
    liens = [((i.get("imageURL") or {}).get("urlList") or [None])[0] for i in post.get("images") or []]
    return post.get("title") or "", [l for l in liens if l]


def sauver_carrousel(con, v):
    """Télécharge les photos d'un carrousel TikTok (1080 px max) dans data/carrousels/<post>/.
    Le son d'un carrousel n'est que de la musique : il n'est pas transcrit."""
    handle, vid = v["compte_id"].split(":", 1)[1], v["id"].split(":", 1)[1]
    titre, liens = photos_carrousel_tiktok(handle, vid)
    if not liens:
        con.execute("UPDATE videos SET photos='[]' WHERE id=?", (v["id"],))
        return 0
    dossier = CARROUSELS / re.sub(r"[^\w.-]", "_", v["id"])
    dossier.mkdir(parents=True, exist_ok=True)
    fichiers = []
    for i, lien in enumerate(liens, 1):
        dest = dossier / f"{i:02d}.jpg"
        try:
            data = urllib.request.urlopen(urllib.request.Request(lien, headers={"User-Agent": UA}), timeout=20).read()
        except Exception:
            continue
        if len(data) < 3000:
            continue
        dest.write_bytes(data)
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "80", "-Z", "1080", str(dest), "--out", str(dest)],
                       capture_output=True, timeout=30)
        fichiers.append(dest.name)
    if not fichiers:
        raise RuntimeError("photos du carrousel non téléchargées")
    con.execute("UPDATE videos SET photos=? WHERE id=?", (json.dumps(dict(titre=titre, fichiers=fichiers), ensure_ascii=False), v["id"]))
    if v["transcription"] != "faite":
        con.execute("UPDATE videos SET transcription='sans_voix', texte=? WHERE id=?",
                    (f"carrousel photo : {len(fichiers)} photos", v["id"]))
    return len(fichiers)


def url_miniature(v):
    if v["plateforme"] == "youtube":
        code = v["id"].split(":", 1)[1]
        for q in ("oardefault", "oar2", "hqdefault"):
            yield f"https://i.ytimg.com/vi/{code}/{q}.jpg"
    elif v["plateforme"] == "tiktok":
        # 1. Page publique de la vidéo (rapide). L'oEmbed de TikTok ne donne plus de thumbnail_url depuis novembre 2026.
        try:
            handle, vid = v["url"].split("/@", 1)[1].split("/video/", 1)
            page = http_get(f"https://www.tiktok.com/@{handle}/video/{vid.split('?')[0]}")
            m = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', page, re.S)
            item = (((json.loads(m.group(1))["__DEFAULT_SCOPE__"].get("webapp.video-detail") or {})
                     .get("itemInfo") or {}).get("itemStruct") or {})
            video = item.get("video") or {}
            for k in ("cover", "originCover", "dynamicCover"):
                if video.get(k):
                    yield video[k]
            for i in ((item.get("imagePost") or {}).get("images") or [])[:1]:  # carrousel photo : 1re photo
                l = ((i.get("imageURL") or {}).get("urlList") or [None])[0]
                if l:
                    yield l
        except Exception:
            pass
        try:
            d = json.loads(http_get("https://www.tiktok.com/oembed?url=" + urllib.parse.quote(v["url"])))
            if d.get("thumbnail_url"):
                yield d["thumbnail_url"]
        except Exception:
            pass
        # Secours : yt-dlp lit la page de la vidéo (plus lent).
        try:
            d = ytdlp_json(["--skip-download", v["url"]], 60)
            for t in sorted(d.get("thumbnails") or [], key=lambda t: t.get("preference") or 0, reverse=True):
                if t.get("url"):
                    yield t["url"]
                    break
        except Exception:
            pass


def sauver_miniature_directe(con, vid, url):
    """Miniature depuis un lien direct (Instagram via Apify), réduite à 420 px de haut."""
    if not url or con.execute("SELECT 1 FROM videos WHERE id=? AND miniature='ok'", (vid,)).fetchone():
        return
    MINIATURES.mkdir(parents=True, exist_ok=True)
    dest = MINIATURES / nom_miniature(vid)
    statut = "absente"
    try:
        data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=15).read()
        if len(data) > 3000:
            dest.write_bytes(data)
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", "-Z", "420",
                            str(dest), "--out", str(dest)], capture_output=True, timeout=30)
            statut = "ok"
    except Exception:
        pass
    con.execute("UPDATE videos SET miniature=? WHERE id=?", (statut, vid))


def telecharger_miniatures(con, limite=400, fin_max=None):
    """Miniatures manquantes, réduites à 420 px de haut. Les vidéos qui ont le mieux marché d'abord.
    12 téléchargements en parallèle (≈ 13 par seconde) : un nouveau marché de 1 000 vidéos est couvert en 2 minutes."""
    from concurrent.futures import ThreadPoolExecutor
    MINIATURES.mkdir(parents=True, exist_ok=True)
    # Trois essais par vidéo (TikTok répond parfois vide quand on enchaîne les demandes) : essai1, essai2, puis absente.
    file_ = [dict(r) for r in con.execute(
        "SELECT id, plateforme, url, miniature FROM videos WHERE (miniature IS NULL OR miniature IN ('essai1','essai2')) "
        "AND plateforme IN ('tiktok','youtube') ORDER BY miniature IS NOT NULL, ratio IS NULL, ratio DESC LIMIT ?",
        (limite,)).fetchall()]

    def une(v):
        if fin_max and time.time() > fin_max:
            return v["id"], v["miniature"]  # pas essayée : on la laisse pour la prochaine fois
        dest = MINIATURES / nom_miniature(v["id"])
        # Chaque lien est essayé à part : un 404 (oardefault absent sur YouTube) ne doit pas arrêter les suivants.
        for u in url_miniature(v):
            try:
                data = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=15).read()
            except Exception:
                continue
            if len(data) > 3000:
                dest.write_bytes(data)
                subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", "-Z", "420",
                                str(dest), "--out", str(dest)], capture_output=True, timeout=30)
                return v["id"], "ok"
        return v["id"], {None: "essai1", "essai1": "essai2"}.get(v["miniature"], "absente")

    faites = 0
    with ThreadPoolExecutor(12) as ex:
        for n, (vid, statut) in enumerate(ex.map(une, file_), 1):
            con.execute("UPDATE videos SET miniature=? WHERE id=?", (statut, vid))
            faites += statut == "ok"
            if n % 50 == 0:
                con.commit()
    con.commit()
    return faites


MUSIQUE = re.compile(r"\[[^\]]*\]|\([^)]*\)|♪|♫|\*[^*]*\*")


# Phrases que Whisper invente sur du silence ou de la musique (génériques de sous-titreurs, « merci d'avoir regardé »…).
HALLUCINATIONS = re.compile(
    r"субтитр|dimatorzok|продолжение следует|музыкальная заставка|редактор субтитров|amara\.org|"
    r"sous-titr|thanks? (you )?for watching|please subscribe|ご視聴|字幕|mbc 뉴스|구독과 좋아요|"
    r"untertitel|subtítulos realizados|legendas pela comunidade|legenda por|다음 영상에서 만나요|we'll be right back|thank you for joining us|thank you|merci\.", re.I)


def voix_off(texte):
    """Whisper note le chant entre ♪ et les bruits entre crochets : il faut au moins 3 vrais mots parlés."""
    texte = texte or ""
    if "♪" in texte or "♫" in texte:
        return False
    mots = re.findall(r"[^\W\d_]{2,}", MUSIQUE.sub(" ", texte).lower())
    # « Music Music Music », « The The The… », refrains : trop peu de mots différents pour être une voix off.
    if mots and (all(m == "music" for m in mots) or (len(mots) >= 6 and len(set(mots)) / len(mots) < (0.4 if len(mots) <= 40 else 0.25))):
        return False
    propre = HALLUCINATIONS.sub(" ", texte)
    if HALLUCINATIONS.search(texte) and len(re.findall(r"[^\W\d_]{2,}", MUSIQUE.sub(" ", propre))) < 3:
        return False
    return len(re.findall(r"[^\W\d_]{2,}", MUSIQUE.sub(" ", texte))) >= 3


def transcrire(v, c):
    MEDIA.mkdir(parents=True, exist_ok=True)
    base = MEDIA / v["id"].replace(":", "_")
    for f in MEDIA.glob(base.name + ".*"):
        f.unlink()
    extra = ["--cookies", str(COOKIES_IG)] if v["plateforme"] == "instagram" and COOKIES_IG.exists() else []
    commande(["yt-dlp", "-q", "--no-warnings", *extra, "-f", "ba/b[height<=540]/b", "-o", f"{base}.%(ext)s", v["url"]], 300)
    source = next(f for f in MEDIA.glob(base.name + ".*") if f.suffix not in (".wav", ".json"))
    secondes = c["complete_max_secondes"] if v["type_transcription"] == "complete" else c["accroche_secondes"]
    wav = base.with_suffix(".wav")
    try:
        commande(["ffmpeg", "-loglevel", "error", "-y", "-t", str(secondes), "-i", str(source),
                  "-vn", "-ac", "1", "-ar", "16000", str(wav)], 120)
    except RuntimeError:
        return "sans_voix", None, "pas de piste audio"
    finally:
        source.unlink(missing_ok=True)
    commande(["nice", "-n", "10", "whisper-cli", "-m", str(MODELE), "-l", "auto", "--vad", "-vm", str(MODELE_VAD),
              "-t", "6", "-oj", "-of", str(base), "-f", str(wav)], 600)
    d = json.loads(base.with_suffix(".json").read_text())
    wav.unlink(missing_ok=True)
    base.with_suffix(".json").unlink(missing_ok=True)
    texte = " ".join(s["text"].strip() for s in d.get("transcription", [])).strip()
    if not voix_off(texte):
        return "sans_voix", None, None
    return "faite", (d.get("result") or {}).get("language"), texte


# ---------- verrou et déclenchement ----------

def verrou_actif():
    try:
        pid = int(VERROU.read_text())
        os.kill(pid, 0)
        return pid
    except (FileNotFoundError, ValueError, ProcessLookupError, PermissionError):
        return None


def minutes_utilisees_aujourdhui(con):
    total = 0
    for d, f in con.execute("SELECT debut, fin FROM veilles WHERE debut >= ? AND fin IS NOT NULL AND declencheur IN ('midi','rattrapage')",
                            (dt.date.today().isoformat(),)):
        total += (dt.datetime.fromisoformat(f) - dt.datetime.fromisoformat(d)).total_seconds() / 60
    return total


def veille_du_jour_finie(con):
    return con.execute("SELECT 1 FROM veilles WHERE debut >= ? AND statut IN ('terminee','limite_2h') AND declencheur IN ('midi','rattrapage')",
                       (dt.date.today().isoformat(),)).fetchone() is not None


def batterie_faible(seuil):
    try:
        sortie = commande(["pmset", "-g", "batt"], 10)
    except Exception:
        return False
    m = re.search(r"(\d+)%; discharging", sortie)
    return bool(m) and int(m.group(1)) < seuil


def nettoyer_veilles_orphelines(con):
    """Une veille « en cours » sans processus vivant (Mac éteint, mis en veille trop longtemps…) est close."""
    if verrou_actif():
        return
    con.execute("UPDATE veilles SET statut='interrompue', fin=COALESCE(fin, debut), "
                "note='Interrompue (Mac éteint ou mis en veille) : reprise au prochain créneau.' WHERE statut='en_cours'")
    con.commit()
    ecrire_etat(en_cours=False)


def executer(declencheur, minutes):
    if verrou_actif():
        print("Une veille tourne déjà.")
        return
    VERROU.write_text(str(os.getpid()))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    try:
        os.nice(10)
        Veille(declencheur, minutes).lancer()
    finally:
        VERROU.unlink(missing_ok=True)


def tick():
    c = cfg()
    con = connexion()
    # Sauvegarde du jour (une fois par jour, vérifiée, copie sur le Drive), avant tout le reste.
    try:
        import sauvegarde
        if not sauvegarde.du_jour_faite():
            sauvegarde.faire("quotidienne")
    except Exception as e:
        log(f"sauvegarde du jour : {e}")
    nettoyer_veilles_orphelines(con)
    h = maintenant().hour
    if not (c["heure_debut"] <= h < c["heure_fin"]) or verrou_actif() or veille_du_jour_finie(con):
        return
    reste = c["duree_max_minutes"] - minutes_utilisees_aujourdhui(con)
    if reste < 5:
        return
    charge = os.getloadavg()[0]
    # Le soir, on accepte un Mac plus chargé pour ne pas perdre la journée (la veille reste en priorité basse).
    limite = c.get("charge_max_soir", c["charge_max"]) if h >= c.get("heure_souple", 24) else c["charge_max"]
    if charge > limite:
        log(f"reportée : Mac occupé (charge {charge:.1f})")
        return
    if batterie_faible(c["batterie_min_pct"]):
        log("reportée : batterie faible")
        return
    con.close()
    executer("midi" if h == c["heure_debut"] else "rattrapage", reste)


# ---------- import d'un jeu de données historique optionnel ----------

def import_initial():
    con = connexion()
    if con.execute("SELECT 1 FROM videos WHERE origine='initiale' LIMIT 1").fetchone():
        print("Déjà importé.")
        return
    videos = json.loads((LIFEMON / "tout.json").read_text())
    voix_non = set((LIFEMON / "accroches" / "voix_non.txt").read_text().split())
    plat_handle = {}
    for v in videos:
        brut = v["compte"]
        handle = brut.split("·")[0]
        if v["plateforme"] == "youtube":
            handle = "@" + handle
        cid = f"{v['plateforme']}:{handle}"
        plat_handle[brut] = cid
        if ajouter_compte(con, v["plateforme"], handle, "jeu de données historique",
                          projet=v.get("projet") or cle_projet(handle), abonnes=v.get("abonnes")):
            con.execute("UPDATE comptes SET maj_le=? WHERE id=?", ("2026-10-05T00:00:00", cid))
    n_tr = 0
    for v in videos:
        cid = plat_handle[v["compte"]]
        texte, typ, statut, langue = None, None, None, None
        for dossier, t in ((LIFEMON / "transcripts", "complete"), (LIFEMON / "accroches" / "transcripts", "accroche")):
            f = dossier / f"{v['id']}.json"
            if f.exists():
                d = json.loads(f.read_text())
                if v["id"] in voix_non or not voix_off(d.get("text")):
                    statut, typ = "sans_voix", t
                else:
                    statut, typ, texte, langue = "faite", t, d["text"].strip(), d.get("language")
                break
        n_tr += statut == "faite"
        ratio = v.get("ratio")
        con.execute("INSERT OR IGNORE INTO videos(id,compte_id,plateforme,url,legende,date_pub,duree,vues,likes,commentaires,"
                    "partages,enregistrements,vu_le,maj_le,verdict,ratio,transcription,type_transcription,langue,texte,"
                    "transcrit_le,origine) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'initiale')",
                    (f"{v['plateforme']}:{v['id']}", cid, v["plateforme"], v.get("url"), v.get("legende"), v.get("date"),
                     v.get("duree_s"), v.get("vues"), v.get("likes"), v.get("commentaires"), v.get("partages"),
                     v.get("enregistrements"), "2026-10-05T00:00:00", "2026-10-05T00:00:00",
                     None if ratio is None else ("marche" if ratio >= cfg()["seuil_marche"] else "ne_marche_pas"),
                     ratio, statut or "non_transcrite", typ, langue, texte, "2026-10-05T00:00:00" if statut else None))
    con.execute("INSERT INTO veilles(debut,fin,statut,declencheur,comptes_verifies,nouveaux_comptes,nouvelles_videos,"
                "videos_analysees,transcriptions,note) VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("2026-10-05T00:00:00", "2026-10-05T23:59:00", "terminee", "analyse initiale",
                 len(plat_handle), len(set(plat_handle.values())), len(videos), len(videos), n_tr,
                 "Jeu de données historique importé comme point de départ de la veille."))
    con.commit()
    print(f"{len(videos)} vidéos, {len(set(plat_handle.values()))} comptes, {n_tr} transcriptions importées.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("commande", choices=["tick", "run", "import-initial", "etat", "miniatures"])
    p.add_argument("--manuel", action="store_true")
    p.add_argument("--minutes", type=float)
    a = p.parse_args()
    if a.commande == "tick":
        tick()
    elif a.commande == "run":
        executer("manuel" if a.manuel else "lancement direct", a.minutes or cfg()["duree_max_minutes"])
    elif a.commande == "import-initial":
        import_initial()
    elif a.commande == "miniatures":
        con = connexion()
        while con.execute("SELECT 1 FROM videos WHERE (miniature IS NULL OR miniature IN ('essai1','essai2')) "
                          "AND plateforme IN ('tiktok','youtube') LIMIT 1").fetchone():
            telecharger_miniatures(con, limite=200)
        print(con.execute("SELECT miniature, COUNT(*) FROM videos GROUP BY miniature").fetchall())
    else:
        con = connexion()
        for r in con.execute("SELECT plateforme, COUNT(*) n FROM comptes GROUP BY plateforme"):
            print(dict(r))
        for r in con.execute("SELECT transcription, COUNT(*) n FROM videos GROUP BY transcription"):
            print(dict(r))


if __name__ == "__main__":
    main()
