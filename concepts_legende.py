#!/usr/bin/env python3
"""Concept de chaque vidéo d'un marché, lu dans sa légende (et le début de la transcription s'il y en a une).

    concepts_legende.py --marche bijoux-de-marque-80-300-chf     un marché (id de la table marches)
    concepts_legende.py --marche tous                            tous les marchés actifs
    concepts_legende.py --marche X --max 40 --essai              essai : affiche sans rien écrire

Même méthode que la veille jeux vidéo (3 389 vidéos classées d'après la légende le 5/10) :
- liste fermée base.CONCEPTS, rien d'autre n'est accepté ;
- seules les vidéos SANS concept sont traitées : on n'écrase jamais un concept existant ;
- concept_source = 'légende' (l'app affiche « lu dans la légende ») ; classer.py (Haiku, transcription complète)
  remplacera plus tard ce concept par le sien quand la vidéo est transcrite ;
- passe par le provider choisi dans `.env` : aucune clé IA n'est requise si une CLI locale est déjà installée ;
- appels en parallèle (6 par défaut).
"""
import argparse
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

import base
import ia
from classer import cle_liste

MODELE = "claude-sonnet-5-5"  # plus fiable que Haiku sur les légendes faites de hashtags (essai du 12/11)

CONSIGNES = """Tu ranges des vidéos courtes (TikTok, YouTube Shorts, Instagram Reels) du marché « {marche} » dans une liste fermée de concepts.
Tu ne vois que la légende de la vidéo (texte écrit par le créateur, hashtags compris) et parfois le début de ce qui est dit.
Choisis le concept qui décrit le mieux CE QUE MONTRE la vidéo et la manière dont elle est racontée, pas le produit.

CONCEPTS (réponds par la clé) :
{concepts}

Règles :
- Une seule clé par vidéo, prise dans la liste. Aucune autre valeur.
- Légende vide, seulement des hashtags génériques, ou rien qui permette de trancher : "aucun". Ne devine pas.
- « Démonstration brute » (gameplay_brut) seulement si la légende montre que c'est un simple plan du produit sans histoire.
- Code promo, soldes, lancement, « disponible maintenant » : annonce.
- Réponds uniquement par un tableau JSON, sans texte autour : [{{"n": 1, "c": "cle"}}, ...] avec n = le numéro de la ligne.
"""


def appeler(lot, marche_nom, modele):
    consignes = CONSIGNES.format(marche=marche_nom,
                                 concepts="\n".join(f"- {k} : {n}. {d}" for k, (n, d) in base.CONCEPTS.items()))
    lignes = []
    for i, v in enumerate(lot, 1):
        leg = " ".join((v["legende"] or "").split())[:300]
        dit = " ".join((v["texte"] or "").split())[:200] if v["transcription"] == "faite" else ""
        lignes.append(f"{i}. LÉGENDE : {leg or '(vide)'}" + (f" | DIT : {dit}" if dit else ""))
    texte, cout = ia.appeler("\n".join(lignes), consignes, modele, base.DATA)
    m = re.search(r"\[.*\]", texte, re.S)
    if not m:
        raise RuntimeError("réponse sans JSON : " + texte[:200])
    res = {}
    for d in json.loads(m.group(0)):
        if isinstance(d, dict) and isinstance(d.get("n"), int) and 1 <= d["n"] <= len(lot):
            res[lot[d["n"] - 1]["id"]] = cle_liste(d.get("c"), {k: n for k, (n, _) in base.CONCEPTS.items()})
    return res, cout or 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--marche", required=True, help="id du marché, ou « tous »")
    p.add_argument("--max", type=int, default=0, help="0 = toutes les vidéos sans concept")
    p.add_argument("--par-appel", type=int, default=40)
    p.add_argument("--paralleles", type=int, default=6)
    p.add_argument("--modele", default=MODELE)
    p.add_argument("--essai", action="store_true", help="affiche les résultats sans rien écrire")
    a = p.parse_args()

    con = base.connexion()
    marches = con.execute("SELECT id, nom FROM marches WHERE actif=1" + ("" if a.marche == "tous" else " AND id=?"),
                          () if a.marche == "tous" else (a.marche,)).fetchall()
    if not marches:
        sys.exit(f"Marché introuvable ou en pause : {a.marche}")

    for mid, mnom in marches:
        q = ("SELECT v.id, v.legende, v.texte, v.transcription FROM videos v JOIN comptes c ON c.id=v.compte_id "
             "WHERE c.marche_id=? AND v.concept IS NULL "
             "AND (TRIM(COALESCE(v.legende,''))!='' OR (v.transcription='faite' AND TRIM(COALESCE(v.texte,''))!='')) "
             "ORDER BY v.ratio IS NULL, v.ratio DESC")
        videos = con.execute(q + (" LIMIT ?" if a.max else ""), (mid, a.max) if a.max else (mid,)).fetchall()
        sans_texte = con.execute("SELECT COUNT(*) FROM videos v JOIN comptes c ON c.id=v.compte_id WHERE c.marche_id=? "
                                 "AND v.concept IS NULL AND TRIM(COALESCE(v.legende,''))='' "
                                 "AND NOT (v.transcription='faite' AND TRIM(COALESCE(v.texte,''))!='')", (mid,)).fetchone()[0]
        print(f"{mnom} : {len(videos)} vidéos à classer ({sans_texte} sans légende ni transcription, laissées de côté)", flush=True)
        if not videos:
            continue
        lots = [videos[i:i + a.par_appel] for i in range(0, len(videos), a.par_appel)]
        compte, cout, faites, erreurs = Counter(), 0.0, 0, 0
        with ThreadPoolExecutor(a.paralleles) as ex:
            futurs = {ex.submit(appeler, lot, mnom, a.modele): lot for lot in lots}
            for f in as_completed(futurs):
                lot = futurs[f]
                try:
                    res, c = f.result()
                except Exception as e:
                    erreurs += 1
                    print(f"  lot raté : {e}", file=sys.stderr, flush=True)
                    continue
                cout += c
                for v in lot:
                    k = res.get(v["id"])
                    if not k:
                        continue
                    compte[k] += 1
                    if a.essai:
                        print(f"  {k:20} | {' '.join((v['legende'] or '').split())[:110]}")
                    else:
                        con.execute("UPDATE videos SET concept=?, concept_source='légende' WHERE id=? AND concept IS NULL",
                                    (k, v["id"]))
                con.commit()
                faites += len(lot)
                print(f"  {faites}/{len(videos)}", flush=True)
        print(json.dumps({"marche": mid, "concepts": dict(compte.most_common()), "lots_rates": erreurs,
                          "equivalent_api_usd_non_facture": round(cout, 3)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
