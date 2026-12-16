#!/usr/bin/env python3
"""Application locale Veille Social Media : http://localhost:3220

Une page (app.html) + une petite API JSON sur la base data/veille.db. N'écoute que sur 127.0.0.1.
"""

import datetime as dt
import json
import re
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import base
import veille

PORT = 3220
PAGE = base.RACINE / "app.html"
VERROU_ECRITURE = threading.Lock()

TYPES_ACCROCHE = {"I": "incident / erreur", "E": "histoire perso / confession", "R": "résultat, avant/après, chiffre",
                  "RC": "réponse à un commentaire", "J": "regard d'un tiers (streamer, presse)", "Q": "question / appel au public",
                  "D": "défi", "CU": "intrigue / angle décalé", "PR": "présentation plate du projet", "N": "nouveauté / processus",
                  "P": "problème ou intérêt du spectateur", "POV": "POV, scène relatable, mème", "S": "épisode de série sans enjeu",
                  "AN": "annonce (date, démo, promo)", "A": "aucune accroche (visuel seul)"}


def niveau_projet(total, max_compte):
    if total is None:
        return "inconnu"
    if total >= 100_000:
        return "franche"
    if (max_compte or 0) >= 50_000:
        return "assez_bien"
    if total < 10_000:
        return "echec"
    return "progression"


NT = re.compile(r"⟦non traduit :\s*([^⟧]*)⟧")


def premiere_phrase(texte, n=150):
    texte = " ".join(NT.sub(r"\1", texte or "").split())
    m = re.match(r"(.{20,}?[.!?…])(\s|$)", texte)
    phrase = m.group(1) if m else texte
    return phrase if len(phrase) <= n else phrase[:n].rsplit(" ", 1)[0] + "…"


def legende_propre(leg, n=150):
    leg = re.sub(r"#\S+", "", leg or "")
    leg = " ".join(leg.split())
    return leg if len(leg) <= n else leg[:n].rsplit(" ", 1)[0] + "…"


def texte_fr(r):
    if r["traduction"] and r["traduction_statut"] in ("ok", "partielle"):
        return r["traduction"]
    return r["texte"]


def resume_video(r):
    transcrite = r["transcription"] == "faite" and r["voix_off_ia"] != 0
    if r["accroche"]:
        hook, src = r["accroche"], "ia"
    elif transcrite and r["texte"]:
        hook, src = premiere_phrase(texte_fr(r)), "transcription"
    elif r["legende"]:
        hook, src = legende_propre(r["legende"]), "legende"
    else:
        hook, src = "(sans texte)", "aucun"
    ratio = r["ratio"] or 0
    niv = "A" if ratio >= 5 else ("B" if r["verdict"] == "marche" else "C")
    return dict(
        id=r["id"], compte=r["nom"], handle=r["handle"], abonnes=r["abonnes"], plat=r["plateforme"],
        vues=r["vues"], likes=r["likes"], comm=r["commentaires"], part=r["partages"], enr=r["enregistrements"],
        ratio=round(ratio, 2), duree=r["duree"], langue=r["langue"], url=r["url"], date=r["date_pub"], niv=niv,
        hook=hook, hook_src=src, concept=r["concept"], concept_src=r["concept_source"],
        fam=base.FAMILLES.get(r["famille_accroche"]), typ=r["type_accroche"], enjeu=r["enjeu"], fore=r["foreshadow"],
        tr="complete" if transcrite and r["type_transcription"] == "complete" else ("debut" if transcrite else "aucune"),
        th=veille.nom_miniature(r["id"]) if r["miniature"] == "ok" else None,
        ia=1 if (r["classe_par"] or "").startswith("ia") else 0, verifie=r["verifie"], vo=r["voix_off_ia"],
        manuel=1 if r["origine"] == "manuel" else 0,
        ecran=r["texte_ecran"], hvis=r["hook_visuel"], trame=r["trame"],
        mosa=r["mosaique"] if r["mosaique"] and r["mosaique"] != "echec" else None,
    )


def etat_veille(con, c):
    etat = {}
    try:
        etat = json.loads(veille.ETAT.read_text())
    except Exception:
        pass
    if etat.get("en_cours") and not veille.verrou_actif():
        etat = {"en_cours": False}
    h = dt.datetime.now().hour
    if etat.get("en_cours"):
        prochaine = None
    elif veille.veille_du_jour_finie(con) or h >= c["heure_fin"]:
        prochaine = f"demain vers {c['heure_debut']} h"
    elif h < c["heure_debut"]:
        prochaine = f"aujourd'hui vers {c['heure_debut']} h"
    else:
        prochaine = "dans moins de 30 min, dès que le Mac est libre"
    return etat, prochaine


def donnees(marche):
    con = base.connexion()
    c = veille.cfg()
    q = lambda sql, *a: con.execute(sql, a).fetchone()[0]
    marches = base.marches(con, False)  # les marchés en pause restent visibles, avec leurs données
    for m in marches:
        m["depense_instagram"] = round(veille.depense_instagram_du_mois(con, m["id"]), 4)
        m["reels_instagram"] = veille.reels_instagram_du_mois(con, m["id"])
        m["videos"] = q("SELECT COUNT(*) FROM videos v JOIN comptes c ON c.id=v.compte_id WHERE c.marche_id=? "
                        "AND COALESCE(c.erreur,'') NOT LIKE 'hors langue%'", m["id"])
        m["comptes"] = q("SELECT COUNT(*) FROM comptes WHERE marche_id=? AND actif=1", m["id"])
    if not any(m["id"] == marche for m in marches):
        marche = marches[0]["id"] if marches else "jeux"

    lignes = con.execute("SELECT v.*, c.nom, c.handle, c.abonnes FROM videos v JOIN comptes c ON c.id=v.compte_id "
                         "WHERE c.marche_id=? AND v.verdict IS NOT NULL AND COALESCE(c.erreur,'') NOT LIKE 'hors langue%'",
                         (marche,)).fetchall()
    videos = [resume_video(r) for r in lignes]

    plateformes = {p: dict(comptes=q("SELECT COUNT(*) FROM comptes WHERE actif=1 AND plateforme=? AND marche_id=?", p, marche),
                           videos=q("SELECT COUNT(*) FROM videos v JOIN comptes c ON c.id=v.compte_id WHERE v.plateforme=? AND c.marche_id=?", p, marche))
                   for p in ("tiktok", "youtube", "instagram")}
    projets = {}
    for r in con.execute("SELECT projet, abonnes FROM comptes WHERE actif=1 AND marche_id=?", (marche,)):
        pr = projets.setdefault(r["projet"], dict(total=None, max=0))
        if r["abonnes"] is not None:
            pr["total"] = (pr["total"] or 0) + r["abonnes"]
            pr["max"] = max(pr["max"], r["abonnes"])
    niveaux = {k: 0 for k in ("franche", "assez_bien", "progression", "echec", "inconnu")}
    for pr in projets.values():
        niveaux[niveau_projet(pr["total"], pr["max"])] += 1

    etat, prochaine = etat_veille(con, c)
    filtre_m = "AND compte_id IN (SELECT id FROM comptes WHERE marche_id=?)"
    a_faire = dict(
        instagram=not veille.jeton_apify() and plateformes["instagram"]["comptes"] > 0,
        a_retranscrire=q(f"SELECT COUNT(*) FROM videos WHERE ratio>=5 AND COALESCE(tentatives,0)<2 AND NOT (transcription='faite' "
                         f"AND type_transcription='complete') AND transcription!='sans_voix' {filtre_m}", marche),
        a_verifier=q(f"SELECT COUNT(*) FROM videos WHERE classe_par LIKE 'ia%' AND verifie IS NULL AND voix_off_ia=1 {filtre_m}", marche),
        bloquees_youtube=q(f"SELECT COUNT(*) FROM videos WHERE transcription='echec' AND texte LIKE '%Sign in to confirm%' {filtre_m}", marche),
        non_classees=q(f"SELECT COUNT(*) FROM videos WHERE verdict IS NOT NULL AND concept IS NULL {filtre_m}", marche),
    )
    collections = {}
    for r in con.execute("SELECT c.nom, cv.video_id FROM collections c LEFT JOIN collection_videos cv ON cv.collection_id=c.id "
                         "WHERE c.marche_id=? ORDER BY c.id", (marche,)):
        collections.setdefault(r["nom"], [])
        if r["video_id"]:
            collections[r["nom"]].append(r["video_id"])
    sauvegardes = [dict(r) for r in con.execute("SELECT le, fichier, taille, videos, comptes, statut, drive FROM sauvegardes ORDER BY id DESC LIMIT 6")]
    # L'analyse des accroches (5 oct.) porte sur les jeux vidéo indés : elle ne s'affiche que dans le marché de ses comptes,
    # jamais dans un autre marché (sinon Bijoux montrait les accroches des jeux).
    analyse = [dict(r) for r in con.execute(
        "SELECT * FROM analyse_accroches a WHERE COALESCE((SELECT c.marche_id FROM comptes c WHERE c.handle=a.compte LIMIT 1),'jeux')=?",
        (marche,))]
    return dict(
        marche=marche, marches=marches, videos=videos,
        etat=dict(etat=etat, prochaine=prochaine, instagram_connecte=bool(veille.jeton_apify()), comptes_apify=len(veille.jetons_apify()), prix_reel=veille.PRIX_REEL_USD, plateformes=plateformes,
                  niveaux=niveaux, videos_suivies=sum(m["videos"] for m in marches if m["id"] == marche),
                  comptes=q("SELECT COUNT(*) FROM comptes WHERE actif=1 AND marche_id=?", marche),
                  en_attente=q(f"SELECT COUNT(*) FROM videos WHERE verdict IS NULL {filtre_m}", marche),
                  veilles=[dict(r) for r in con.execute("SELECT * FROM veilles ORDER BY debut DESC LIMIT 30")],
                  regles=dict(heure=c["heure_debut"], duree=c["duree_max_minutes"])),
        a_faire=a_faire, collections=collections, sauvegardes=sauvegardes,
        reglages={r["cle"]: r["valeur"] for r in con.execute("SELECT * FROM reglages")},
        concepts={k: dict(nom=n, desc=d) for k, (n, d) in base.CONCEPTS.items()},
        analyse=dict(A=analyse, AT=TYPES_ACCROCHE),
    )


def video(vid):
    con = base.connexion()
    r = con.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
    if not r:
        return None
    ok = r["transcription"] == "faite"
    note = {}
    try:
        note = json.loads(r["note_ia"] or "{}")
    except Exception:
        pass
    photos, titre_carrousel = [], ""
    try:
        c = json.loads(r["photos"] or "{}")
        if isinstance(c, dict):
            dossier = re.sub(r"[^\w.-]", "_", r["id"])
            photos = [f"/carrousels/{dossier}/{f}" for f in c.get("fichiers", [])]
            titre_carrousel = c.get("titre") or ""
    except Exception:
        pass
    return dict(id=r["id"], texte_fr=texte_fr(r) if ok else None, texte_vo=r["texte"] if ok else None,
                legende=r["legende"], transcription=r["transcription"], note=note, traduction_statut=r["traduction_statut"],
                photos=photos, titre_carrousel=titre_carrousel)


def creer_id(nom, existants):
    base_id = re.sub(r"[^a-z0-9]+", "-", nom.lower()).strip("-")[:30] or "marche"
    i, mid = 2, base_id
    while mid in existants:
        mid, i = f"{base_id}-{i}", i + 1
    return mid


def action(chemin, d):
    with VERROU_ECRITURE:
        con = base.connexion()
        if chemin == "/api/lancer":
            if veille.verrou_actif():
                return dict(ok=False, message="Une veille tourne déjà.")
            subprocess.Popen([sys.executable, str(base.RACINE / "veille.py"), "run", "--manuel"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return dict(ok=True)
        if chemin == "/api/collection":
            m, nom = d["marche"], d["nom"].strip()[:60]
            if not nom:
                return dict(ok=False, message="Nom vide.")
            con.execute("INSERT OR IGNORE INTO collections(marche_id,nom,cree_le) VALUES(?,?,?)", (m, nom, base.maintenant()))
            cid = con.execute("SELECT id FROM collections WHERE marche_id=? AND nom=?", (m, nom)).fetchone()[0]
            if d.get("video"):
                if d.get("retirer"):
                    con.execute("DELETE FROM collection_videos WHERE collection_id=? AND video_id=?", (cid, d["video"]))
                else:
                    con.execute("INSERT OR IGNORE INTO collection_videos VALUES(?,?,?)", (cid, d["video"], base.maintenant()))
            con.commit()
            return dict(ok=True)
        if chemin == "/api/ajout-comptes":
            return ajout_comptes(con, d)
        if chemin == "/api/collection/renommer":
            m, ancien, nom = d["marche"], d["ancien"], d["nom"].strip()[:60]
            if ancien == "Favoris":
                return dict(ok=False, message="Favoris est lié à l'étoile : il garde son nom.")
            if not nom:
                return dict(ok=False, message="Le nom ne peut pas être vide.")
            if nom != ancien and con.execute("SELECT 1 FROM collections WHERE marche_id=? AND nom=?", (m, nom)).fetchone():
                return dict(ok=False, message=f"« {nom} » existe déjà.")
            con.execute("UPDATE collections SET nom=? WHERE marche_id=? AND nom=?", (nom, m, ancien))
            con.commit()
            return dict(ok=True, nom=nom)
        if chemin == "/api/collection/supprimer":
            m, nom = d["marche"], d["nom"]
            if nom == "Favoris":
                return dict(ok=False, message="Favoris ne peut pas être supprimé.")
            r = con.execute("SELECT id FROM collections WHERE marche_id=? AND nom=?", (m, nom)).fetchone()
            if r:
                con.execute("DELETE FROM collection_videos WHERE collection_id=?", (r[0],))
                con.execute("DELETE FROM collections WHERE id=?", (r[0],))
                con.commit()
            return dict(ok=True)
        if chemin == "/api/verifier":
            con.execute("UPDATE videos SET verifie=? WHERE id=?", (1 if d.get("juste") else -1, d["id"]))
            con.commit()
            return dict(ok=True)
        if chemin == "/api/reglage":
            con.execute("INSERT OR REPLACE INTO reglages VALUES(?,?)", (d["cle"], str(d["valeur"])))
            con.commit()
            return dict(ok=True)
        if chemin == "/api/marche":
            nom = (d.get("nom") or "").strip()[:60]
            if not nom:
                return dict(ok=False, message="Donne un nom au marché.")
            lignes = lambda s: [x.strip() for x in (s or "").splitlines() if x.strip()]
            langues = json.dumps([l for l in (d.get("langues") or []) if l in base.LANGUES])
            try:
                budget = min(max(float(str(d.get("budget_instagram_usd", 1)).replace(",", ".")), 0), 4.5)
            except ValueError:
                return dict(ok=False, message="Budget Instagram : un nombre en dollars, par exemple 1 ou 0,5.")
            if d.get("id"):
                con.execute("UPDATE marches SET nom=?, but=?, plateformes=?, requetes=?, mots_cles=?, langues=?, budget_instagram_usd=? WHERE id=?",
                            (nom, d.get("but"), json.dumps(d.get("plateformes") or []), json.dumps(lignes(d.get("requetes")), ensure_ascii=False),
                             json.dumps(lignes(d.get("mots_cles")), ensure_ascii=False), langues, budget, d["id"]))
                mid = d["id"]
            else:
                mid = creer_id(nom, {r[0] for r in con.execute("SELECT id FROM marches")})
                couleurs = ["#0f9b4f", "#c2410c", "#7c3aed", "#db2777", "#0891b2"]
                n = con.execute("SELECT COUNT(*) FROM marches").fetchone()[0]
                con.execute("INSERT INTO marches(id,nom,couleur,but,plateformes,requetes,mots_cles,langues,budget_instagram_usd,cree_le) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (mid, nom, couleurs[n % len(couleurs)], d.get("but"), json.dumps(d.get("plateformes") or []),
                             json.dumps(lignes(d.get("requetes")), ensure_ascii=False), json.dumps(lignes(d.get("mots_cles")), ensure_ascii=False),
                             langues, budget, base.maintenant()))
                con.execute("INSERT OR IGNORE INTO collections(marche_id,nom,cree_le) VALUES(?,'Favoris',?)", (mid, base.maintenant()))
            ajoutes = 0
            for ligne in lignes(d.get("comptes")):
                plat, h = compte_depuis(ligne)
                if plat and veille.ajouter_compte(con, plat, h, "ajout manuel", marche=mid):
                    ajoutes += 1
            con.commit()
            return dict(ok=True, id=mid, comptes_ajoutes=ajoutes)
        if chemin == "/api/marche-pause":
            # Pause : plus de recherche, de relevé, de transcription ni de classement pour ce marché. Les données restent.
            con.execute("UPDATE marches SET actif=? WHERE id=?", (1 if d.get("actif") else 0, d["id"]))
            con.commit()
            return dict(ok=True)
        if chemin == "/api/sauvegarder":
            import sauvegarde
            f = sauvegarde.faire("manuelle")
            return dict(ok=True, fichier=f.name)
        return None


def ajout_videos(d):
    """Ajout manuel de vidéos par leurs liens. La lecture (yt-dlp, quelques secondes par lien) se fait hors du verrou
    d'écriture, 6 liens à la fois ; seule l'écriture en base est verrouillée.
    Le compte de la vidéo est créé s'il manque, mais pas suivi (actif=0) : suivre un compte = la case « Comptes »."""
    from concurrent.futures import ThreadPoolExecutor
    marche, coll = d["marche"], (d.get("collection") or "").strip()
    liens = [l.strip() for l in (d.get("liens") or "").splitlines() if l.strip()][:25]
    if not liens:
        return dict(ok=False, message="Colle au moins un lien de vidéo.")
    con_lecture = base.connexion()

    def lire(lien):
        plat, url = veille.lien_video(lien)
        if not plat:
            return dict(lien=lien, ok=False, message="Lien non reconnu (TikTok, YouTube ou Instagram).")
        try:
            handle, nom, v = veille.lire_video(plat, url)
        except Exception as e:
            return dict(lien=lien, ok=False, message="Vidéo illisible : " + str(e)[:140])
        mediane = veille.mediane_compte(base.connexion(), plat, handle, v["vid"])
        mini = None
        if v.get("miniature_url"):
            dest = veille.MINIATURES / veille.nom_miniature(f"{plat}:{v['vid']}")
            try:
                data = urllib.request.urlopen(urllib.request.Request(v["miniature_url"], headers={"User-Agent": veille.UA}), timeout=15).read()
                if len(data) > 3000:
                    veille.MINIATURES.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", "-Z", "420", str(dest), "--out", str(dest)],
                                   capture_output=True, timeout=30)
                    mini = "ok"
            except Exception:
                pass
        return dict(lien=lien, ok=True, plat=plat, handle=handle, nom=nom, v=v, mediane=mediane, mini=mini)

    with ThreadPoolExecutor(6) as ex:
        lus = list(ex.map(lire, liens))
    con_lecture.close()

    resultats, noms_marches = [], {m["id"]: m["nom"] for m in base.marches(base.connexion(), False)}
    with VERROU_ECRITURE:
        con = base.connexion()
        cid_coll = None
        if coll:
            con.execute("INSERT OR IGNORE INTO collections(marche_id,nom,cree_le) VALUES(?,?,?)", (marche, coll, base.maintenant()))
            cid_coll = con.execute("SELECT id FROM collections WHERE marche_id=? AND nom=?", (marche, coll)).fetchone()[0]
        for r in lus:
            if not r["ok"]:
                resultats.append(dict(lien=r["lien"], ok=False, message=r["message"]))
                continue
            plat, v = r["plat"], r["v"]
            cid, vid = f"{plat}:{r['handle']}", f"{plat}:{v['vid']}"
            if veille.ajouter_compte(con, plat, r["handle"], "ajout manuel (vidéo)", nom=r["nom"], marche=marche):
                con.execute("UPDATE comptes SET actif=0 WHERE id=?", (cid,))
            compte = con.execute("SELECT * FROM comptes WHERE id=?", (cid,)).fetchone()
            deja = not veille.enregistrer_video(con, compte, v)
            ratio = round(v["vues"] / r["mediane"], 3) if v.get("vues") is not None and r["mediane"] else None
            verdict = "manuel" if ratio is None else ("marche" if ratio >= veille.cfg()["seuil_marche"] else "ne_marche_pas")
            if deja:
                con.execute("UPDATE videos SET verdict=COALESCE(verdict,?), ratio=COALESCE(?,ratio) WHERE id=?", (verdict, ratio, vid))
            else:
                # Ajoutée à la main = jugée intéressante : transcription complète à la prochaine veille.
                con.execute("UPDATE videos SET origine='manuel', verdict=?, ratio=?, transcription='a_faire', type_transcription='complete' WHERE id=?",
                            (verdict, ratio, vid))
            if r["mini"]:
                con.execute("UPDATE videos SET miniature='ok' WHERE id=?", (vid,))
            if cid_coll:
                con.execute("INSERT OR IGNORE INTO collection_videos VALUES(?,?,?)", (cid_coll, vid, base.maintenant()))
            ligne = con.execute("SELECT v.*, c.nom, c.handle, c.abonnes FROM videos v JOIN comptes c ON c.id=v.compte_id WHERE v.id=?", (vid,)).fetchone()
            autre = compte["marche_id"] != marche
            resultats.append(dict(lien=r["lien"], ok=True, deja=deja, video=resume_video(ligne),
                                  message=(f"Ce compte est suivi dans « {noms_marches.get(compte['marche_id'], compte['marche_id'])} » : "
                                           "la vidéo y est rangée.") if autre else ("Déjà dans la veille." if deja else "")))
        con.commit()
    n = sum(1 for r in resultats if r["ok"])
    return dict(ok=True, resultats=resultats, ajoutees=n)


def ajout_comptes(con, d):
    """Comptes à suivre, ajoutés à la main : relevés à la prochaine veille, sans le filtre « hors sujet »."""
    marche = d["marche"]
    m = next((x for x in base.marches(con, False) if x["id"] == marche), None)
    noms = {x["id"]: x["nom"] for x in base.marches(con, False)}
    noms_plat = {"tiktok": "TikTok", "youtube": "YouTube", "instagram": "Instagram"}
    resultats = []
    for ligne in [l.strip() for l in (d.get("comptes") or "").splitlines() if l.strip()][:50]:
        plat, h = compte_depuis(ligne)
        if not plat:
            resultats.append(dict(ligne=ligne, ok=False, message="Colle le lien du profil, ou écris « tiktok @pseudo »."))
            continue
        cid = f"{plat}:{h}"
        ex = con.execute("SELECT marche_id, actif, source FROM comptes WHERE id=?", (cid,)).fetchone()
        if ex and ex["marche_id"] != marche:
            resultats.append(dict(ligne=ligne, ok=False, compte=f"{noms_plat[plat]} · {h}",
                                  message=f"Déjà suivi dans « {noms.get(ex['marche_id'], ex['marche_id'])} »."))
            continue
        if ex and ex["actif"] and not (ex["source"] or "").startswith("ajout manuel (vidéo)"):
            resultats.append(dict(ligne=ligne, ok=True, compte=f"{noms_plat[plat]} · {h}", message="Déjà suivi."))
            continue
        if ex:
            con.execute("UPDATE comptes SET actif=1, source='ajout manuel', erreur=NULL, maj_le=NULL WHERE id=?", (cid,))
            msg = "Ajouté." if (ex["source"] or "").startswith("ajout manuel (vidéo)") else "Suivi à nouveau."
        else:
            veille.ajouter_compte(con, plat, h, "ajout manuel", marche=marche)
            msg = "Ajouté."
        if m and plat not in m["plateformes"]:
            msg += f" {noms_plat[plat]} n'est pas coché pour ce marché : coche-le dans Réglages pour qu'il soit relevé."
        resultats.append(dict(ligne=ligne, ok=True, compte=f"{noms_plat[plat]} · {h}", message=msg, nouveau=True))
    con.commit()
    return dict(ok=True, resultats=resultats, ajoutes=sum(1 for r in resultats if r.get("nouveau")))


def compte_depuis(ligne):
    """« https://www.tiktok.com/@pseudo », « tiktok @pseudo », « youtube.com/@chaine »… → (plateforme, pseudo)."""
    l = ligne.strip()
    m = re.search(r"tiktok\.com/@([\w.\-]+)", l)
    if m:
        return "tiktok", m.group(1)
    m = re.search(r"youtube\.com/(@[\w.\-]+)", l)
    if m:
        return "youtube", m.group(1)
    m = re.search(r"youtube\.com/channel/(UC[\w-]{22})", l)
    if m:
        return "youtube", m.group(1)
    m = re.search(r"instagram\.com/([\w.\-]+)", l)
    if m and m.group(1).lower() not in ("reel", "reels", "p", "tv", "stories", "explore", "accounts"):
        return "instagram", m.group(1)
    m = re.match(r"(tiktok|youtube|instagram)\s+(\S+)", l, re.I)
    if m:
        p, h = m.group(1).lower(), m.group(2)
        return p, (h if p == "youtube" and h.startswith("@") else ("@" + h.lstrip("@") if p == "youtube" else h.lstrip("@")))
    return None, None


class Gestion(BaseHTTPRequestHandler):
    def envoyer(self, code, corps, type_="application/json; charset=utf-8", cache=False):
        self.send_response(code)
        self.send_header("Content-Type", type_)
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def json(self, obj, code=200):
        self.envoyer(code, json.dumps(obj, ensure_ascii=False, default=str).encode())

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        try:
            if u.path in ("/", "/index.html"):
                return self.envoyer(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if u.path == "/app.js":
                return self.envoyer(200, (base.RACINE / "app.js").read_bytes(), "text/javascript; charset=utf-8")
            if u.path == "/api/donnees":
                return self.json(donnees(qs.get("marche", ["jeux"])[0]))
            if u.path == "/api/video":
                v = video(qs.get("id", [""])[0])
                return self.json(v) if v else self.json({}, 404)
            if u.path == "/api/etat":
                con = base.connexion()
                etat, prochaine = etat_veille(con, veille.cfg())
                return self.json(dict(etat=etat, prochaine=prochaine))
            if u.path.startswith("/miniatures/"):
                nom = urllib.parse.unquote(u.path.rsplit("/", 1)[1])
                f = veille.MINIATURES / nom
                if "/" not in nom and f.exists():
                    return self.envoyer(200, f.read_bytes(), "image/jpeg", cache=True)
            if u.path.startswith("/mosaiques/"):
                nom = urllib.parse.unquote(u.path.rsplit("/", 1)[1])
                f = base.DATA / "mosaiques" / nom
                if re.fullmatch(r"[\w.-]+", nom) and ".." not in nom and f.is_file():
                    return self.envoyer(200, f.read_bytes(), "image/jpeg", cache=True)
            if u.path.startswith("/carrousels/"):
                parts = [urllib.parse.unquote(p) for p in u.path.split("/")[2:]]
                if len(parts) == 2 and all(re.fullmatch(r"[\w.-]+", p) and ".." not in p for p in parts):
                    f = veille.CARROUSELS / parts[0] / parts[1]
                    if f.is_file():
                        return self.envoyer(200, f.read_bytes(), "image/jpeg", cache=True)
            self.json({}, 404)
        except Exception as e:
            veille.log(f"serveur GET {u.path} : {type(e).__name__} : {e}")
            self.json({"erreur": str(e)}, 500)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            d = json.loads(self.rfile.read(n) or b"{}")
            r = ajout_videos(d) if self.path == "/api/ajout-videos" else action(self.path, d)
            self.json(r) if r is not None else self.json({}, 404)
        except Exception as e:
            veille.log(f"serveur POST {self.path} : {type(e).__name__} : {e}")
            self.json({"ok": False, "message": str(e)}, 500)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Gestion).serve_forever()
