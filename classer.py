#!/usr/bin/env python3
"""Classement des vidéos transcrites par une IA locale : concept, famille d'accroche, enjeu, foreshadow.

    classer.py --max 50          classe les 50 vidéos transcrites non classées qui ont le mieux marché
    classer.py --ids ID ID ...   classe ces vidéos (même déjà classées)

Garde-fous contre les inventions :
- concept et famille d'accroche choisis dans une liste fermée (base.CONCEPTS, base.FAMILLES), sinon rejetés ;
- l'enjeu et le foreshadow doivent citer mot pour mot une phrase de la transcription ; une citation introuvable
  annule le champ ;
- l'IA dit aussi si le texte est une vraie voix off (paroles de chanson, texte incohérent → écarté de la banque) ;
- chaque classement est marqué « à vérifier » tant que l'utilisateur ne l'a pas validé dans l'application.
Le provider est choisi par ia.py : Claude Code, Codex CLI ou une commande locale générique.
"""

import argparse
import json
import re
import sys
import unicodedata

import base
import ia

MODELE = "claude-haiku-4-5-20251001"
PAR_APPEL = 8


CONSIGNES = """Tu classes des vidéos courtes (TikTok, YouTube Shorts, Instagram Reels) d'après leur transcription. Chaque vidéo indique son marché (jeux vidéo, bijoux, esthétique, hébergement…) : lis-la dans ce contexte. Réponds uniquement par un tableau JSON, sans texte autour.

Pour chaque vidéo, renvoie un objet :
{"id": "...",
 "voix_off": true ou false,
 "accroche_vo": "la ou les premières phrases dites, recopiées mot pour mot (30 mots max)",
 "accroche_fr": "la même chose traduite en français naturel (toujours en français, même si la vidéo est en anglais)",
 "famille": une clé de la liste FAMILLES (la clé en minuscules, par exemple "question"),
 "type_accroche": "étiquette courte en français, 2 à 5 mots, qui décrit la forme de l'accroche",
 "concept": une clé de la liste CONCEPTS (la clé, par exemple "incident"),
 "enjeu": null ou {"citation": "phrase recopiée mot pour mot de la transcription", "resume": "l'enjeu en une phrase en français"},
 "foreshadow": null ou {"citation": "phrase recopiée mot pour mot de la transcription", "resume": "ce qui est annoncé pour la suite, en une phrase en français"}}

voix_off = false si le texte est une chanson, des paroles de musique, un dialogue de jeu ou de film sans narrateur, ou un texte incohérent (erreur de transcription). Dans ce cas mets null partout ailleurs sauf id.

ENJEU : quelque chose qui peut être perdu, cassé, gagné ou jugé, posé tôt dans la vidéo. Exemples : un lancement qui tourne mal, un pari, de l'argent en jeu, un avis extérieur, une erreur qui menace le projet, un défi qu'on peut rater, un bijou qui risque de casser ou de noircir, un cadeau qui peut décevoir. La simple curiosité (« voici mon jeu », « voici ma nouvelle bague ») n'est PAS un enjeu. En cas de doute : null.

FORESHADOW : le début annonce explicitement ce qu'on verra plus tard dans la vidéo, ce qui crée une attente. Exemples : « et à la fin je fais une surprise à quelqu'un avec 100 € », « je vais vous montrer le montant dans un moment », « il y a deux raisons », « étape numéro 1… ». Une question posée dont la réponse arrive à la fin compte. Rien d'annoncé : null.

Les citations doivent être recopiées exactement depuis la transcription, dans sa langue d'origine. N'invente rien.

CONCEPTS (choisis la clé) :
{concepts}

FAMILLES (choisis la clé) :
{familles}
"""


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def cite(citation, texte):
    """La citation figure-t-elle dans la transcription ? (comparaison sans accents ni ponctuation ; 80 % des mots suffit
    pour tolérer une ponctuation ou une coupure différente)."""
    c, t = norm(citation), norm(texte)
    if not c:
        return False
    if c in t:
        return True
    mots = c.split()
    if len(mots) < 4:
        return False
    fen = len(mots)
    tm = t.split()
    meilleur = max((sum(1 for a, b in zip(mots, tm[i:i + fen]) if a == b) for i in range(0, max(1, len(tm) - fen + 1))), default=0)
    return meilleur >= 0.8 * fen


def appeler(lot):
    consignes = CONSIGNES.replace("{concepts}", "\n".join(f"- {k} : {n}. {d}" for k, (n, d) in base.CONCEPTS.items())) \
                         .replace("{familles}", "\n".join(f"- {k} : {n}" for k, n in base.FAMILLES.items()))
    videos = [dict(id=v["id"], marche=v["marche"] or "", legende=(v["legende"] or "")[:300], transcription=v["texte"][:3000]) for v in lot]
    texte, cout = ia.appeler(json.dumps(videos, ensure_ascii=False), consignes, MODELE, base.DATA)
    m = re.search(r"\[.*\]", texte, re.S)
    if not m:
        raise RuntimeError("réponse sans JSON : " + texte[:200])
    return json.loads(m.group(0)), cout


def cle_liste(val, liste):
    """Accepte la clé (« question ») ou le libellé (« Question »), sans tenir compte des accents ni de la casse."""
    if not val:
        return None
    if val in liste:
        return val
    n = norm(str(val))
    for k, nom in liste.items():
        if n in (norm(k), norm(nom)):
            return k
    return None


def enregistrer(con, v, d):
    now = base.maintenant()
    if not d.get("voix_off", True):
        con.execute("UPDATE videos SET voix_off_ia=0, classe_le=?, classe_par='ia:haiku', verifie=NULL WHERE id=?", (now, v["id"]))
        return "pas une voix off"
    note = {}
    champs = {}
    for cle in ("enjeu", "foreshadow"):
        x = d.get(cle)
        if isinstance(x, dict) and x.get("resume"):
            if cite(x.get("citation"), v["texte"]):
                champs[cle] = x["resume"]
                note[cle + "_citation"] = x["citation"]
            else:
                note[cle + "_rejete"] = f"citation introuvable : {x.get('citation')}"
                champs[cle] = None
        else:
            champs[cle] = None
    concept = cle_liste(d.get("concept"), {k: n for k, (n, _) in base.CONCEPTS.items()})
    famille = cle_liste(d.get("famille"), base.FAMILLES)
    accroche = d.get("accroche_fr") or d.get("accroche_vo")
    if d.get("accroche_vo") and not cite(d["accroche_vo"], v["texte"]):
        note["accroche_rejetee"] = d["accroche_vo"]
        accroche = None
    else:
        note["accroche_vo"] = d.get("accroche_vo")
    con.execute("UPDATE videos SET voix_off_ia=1, accroche=?, famille_accroche=?, type_accroche=?, enjeu=?, foreshadow=?, "
                # le concept « vu dans la vidéo » (concepts_visuels.py, ChatGPT sur les images) prime : on ne l'écrase pas
                "concept=CASE WHEN concept_source='visuel' THEN concept ELSE COALESCE(?, concept) END, "
                "concept_source=CASE WHEN concept_source='visuel' OR ? IS NULL THEN concept_source ELSE 'ia' END, "
                "note_ia=?, classe_le=?, classe_par='ia:haiku', verifie=NULL WHERE id=?",
                (accroche, famille, (d.get("type_accroche") or "")[:60] or None, champs["enjeu"], champs["foreshadow"],
                 concept, concept, json.dumps(note, ensure_ascii=False), now, v["id"]))
    return "ok"


MARCHE = "(SELECT m.nom FROM comptes c JOIN marches m ON m.id=c.marche_id WHERE c.id=videos.compte_id) AS marche"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--max", type=int, default=50)
    p.add_argument("--ids", nargs="*")
    a = p.parse_args()
    con = base.connexion()
    if a.ids:
        q = f"SELECT *, {MARCHE} FROM videos WHERE id IN ({','.join('?' * len(a.ids))}) AND transcription='faite'"
        file_ = con.execute(q, a.ids).fetchall()
    else:
        file_ = con.execute(f"SELECT *, {MARCHE} FROM videos WHERE transcription='faite' AND classe_le IS NULL AND texte IS NOT NULL "
                            "AND compte_id IN (SELECT c.id FROM comptes c JOIN marches m ON m.id=c.marche_id WHERE m.actif=1) "  # marchés en pause : pas de classement (payant)
                            "ORDER BY ratio IS NULL, ratio DESC LIMIT ?", (a.max,)).fetchall()
    total, cout = {}, 0.0
    for i in range(0, len(file_), PAR_APPEL):
        lot = file_[i:i + PAR_APPEL]
        try:
            res, c = appeler(lot)
            cout += c or 0
        except Exception as e:
            print(f"lot {i // PAR_APPEL + 1} : {e}", file=sys.stderr)
            continue
        par_id = {d.get("id"): d for d in res if isinstance(d, dict)}
        for v in lot:
            d = par_id.get(v["id"])
            statut = enregistrer(con, v, d) if d else "absent de la réponse"
            total[statut] = total.get(statut, 0) + 1
        con.commit()
        print(f"{min(i + PAR_APPEL, len(file_))}/{len(file_)} classées", flush=True)
    print(json.dumps({"resultats": total, "cout_estime_usd": round(cout, 3)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
