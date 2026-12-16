#!/usr/bin/env python3
"""Traduit en français les transcriptions qui ne sont pas en français, en local.

Lancé par veille.py avec le Python de .venv (torch + transformers) :
    .venv/bin/python traduction.py [--fin-max TIMESTAMP]

Pourquoi des modèles Opus-MT et pas une IA générative (Ollama) : un modèle de traduction ne fait que traduire
la phrase qu'on lui donne, il ne peut pas « compléter » ni inventer une suite. On ajoute quand même des garde-fous :
traduction phrase par phrase, recherche déterministe (beam search, aucun tirage au hasard), et chaque phrase traduite
est contrôlée (longueur cohérente, pas de boucle de répétition, les nombres de l'original sont présents).
Une phrase qui échoue n'est pas traduite : l'original est affiché à la place, signalé.
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent
os.environ.setdefault("HF_HOME", str(RACINE / "modeles" / "traduction"))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

sys.path.insert(0, str(RACINE))
import veille  # noqa: E402

import torch  # noqa: E402
from transformers import MarianMTModel, MarianTokenizer  # noqa: E402
from transformers.utils import logging as hf_logging  # noqa: E402

hf_logging.set_verbosity_error()
torch.set_num_threads(4)

LANGUES = {"en": "l'anglais", "es": "l'espagnol", "fi": "le finnois", "ru": "le russe", "ko": "le coréen",
           "pt": "le portugais", "de": "l'allemand", "it": "l'italien", "ja": "le japonais", "nl": "le néerlandais",
           "pl": "le polonais", "sv": "le suédois", "tr": "le turc", "zh": "le chinois", "ar": "l'arabe"}

MOTS_FR = set("le la les des un une est et que qui pour pas dans sur avec je tu il nous vous mon ma mes ce cette c'est ça".split())
MOTS_EN = set("the and is are to of a in that it you i my this we for with on was what your have just so".split())

_modeles = {}


def modele(src, cible):
    cle = f"{src}-{cible}"
    if cle not in _modeles:
        nom = f"Helsinki-NLP/opus-mt-{cle}"
        try:
            _modeles[cle] = (MarianTokenizer.from_pretrained(nom), MarianMTModel.from_pretrained(nom).eval())
        except Exception:
            _modeles[cle] = None
    return _modeles[cle]


def deviner_langue(texte):
    mots = re.findall(r"[a-zà-ÿ']+", texte.lower())
    fr, en = sum(m in MOTS_FR for m in mots), sum(m in MOTS_EN for m in mots)
    if fr + en < 2:
        return "en" if re.fullmatch(r"[\x00-\x7f’‘“”…]+", texte) else None
    return "fr" if fr > en else "en"


def phrases(texte):
    morceaux = []
    for p in re.split(r"(?<=[.!?…])\s+", " ".join(texte.split())):
        # Une « phrase » très longue (voix off sans ponctuation) est recoupée aux virgules.
        while len(p) > 350:
            i = p[:350].rfind(",") + 1 or p[:350].rfind(" ") + 1 or 350
            morceaux.append(p[:i].strip())
            p = p[i:].strip()
        if p:
            morceaux.append(p)
    return morceaux


def nombres(t):
    """Nombres au-delà de 20 (« Day 5 » devient légitimement « cinquième jour ») ; « 80k » vaut 80000."""
    sortie = set()
    for n, suffixe in re.findall(r"(\d[\d,. \u202f]*\d|\d)\s?([kKmM]\b)?", t):
        n = re.sub(r"[,. \u202f]", "", n)
        n = n + ("000" if suffixe.lower() == "k" else "000000" if suffixe.lower() == "m" else "")
        if int(n) > 20:
            sortie.add(n)
    return sortie


def phrase_sure(src, trad):
    if not trad.strip():
        return False
    if len(src) >= 12 and not (0.35 <= len(trad) / len(src) <= 3.0):
        return False
    mots = trad.lower().split()
    trigrammes = [" ".join(mots[i:i + 3]) for i in range(len(mots) - 2)]
    src_l = src.lower()
    if any(trigrammes.count(t) >= 3 and src_l.count(t) < 2 for t in set(trigrammes)):
        return False  # boucle de répétition absente de l'original
    return nombres(src) <= nombres(trad)


def traduire_lot(liste, src, cible):
    m = modele(src, cible)
    if m is None:
        return None
    tok, mod = m
    sorties = []
    for i in range(0, len(liste), 8):
        lot = liste[i:i + 8]
        entree = tok(lot, return_tensors="pt", padding=True, truncation=True, max_length=400)
        with torch.no_grad():
            gen = mod.generate(**entree, num_beams=4, do_sample=False, early_stopping=True,
                               max_new_tokens=min(512, 3 * entree["input_ids"].shape[1] + 10))
        sorties += tok.batch_decode(gen, skip_special_tokens=True)
    return sorties


def traduire(texte, src):
    """Renvoie (traduction, statut) ; statut = ok | partielle | indisponible."""
    liste = phrases(texte)
    if not liste:
        return None, "indisponible"
    sortie = traduire_lot(liste, src, "fr")
    if sortie is None:  # pas de modèle direct : on passe par l'anglais
        anglais = traduire_lot(liste, src, "en")
        if anglais is None:
            return None, "indisponible"
        sortie = traduire_lot(anglais, "en", "fr")
    resultat, ratees = [], 0
    for s, t in zip(liste, sortie):
        if phrase_sure(s, t):
            resultat.append(t)
        else:
            resultat.append(f"⟦non traduit : {s}⟧")
            ratees += 1
    if ratees == len(liste):
        return None, "indisponible"
    return " ".join(resultat), "partielle" if ratees else "ok"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fin-max", type=float, default=time.time() + 3600)
    p.add_argument("--veille-id", type=int)
    p.add_argument("--debut")
    a = p.parse_args()
    con = veille.connexion()
    a_faire = con.execute("SELECT id, texte, langue, plateforme, compte_id FROM videos WHERE transcription='faite' "
                          "AND traduction_statut IS NULL AND compte_id IN (SELECT c.id FROM comptes c JOIN marches m ON m.id=c.marche_id WHERE m.actif=1) ORDER BY verdict='marche' DESC, origine='veille' DESC, "
                          "date_pub DESC").fetchall()
    for i, v in enumerate(a_faire, 1):
        if time.time() > a.fin_max:
            break
        if a.veille_id:
            veille.ecrire_etat(en_cours=True, veille_id=a.veille_id, debut=a.debut, etape="Traduction en français",
                               detail=f"{v['plateforme']} · {v['compte_id'].split(':', 1)[1]}", fait=i,
                               total=len(a_faire), fin_max=int(a.fin_max))
        langue = v["langue"] or deviner_langue(v["texte"])
        if langue == "fr":
            trad, statut = None, "francais"
        elif not langue:
            trad, statut = None, "indisponible"
        else:
            try:
                trad, statut = traduire(v["texte"], langue)
            except Exception as e:
                veille.log(f"traduction {v['id']} : {e}")
                trad, statut = None, "indisponible"
        con.execute("UPDATE videos SET langue=COALESCE(langue, ?), traduction=?, traduction_statut=? WHERE id=?",
                    (langue, trad, statut, v["id"]))
        con.commit()
    print(json.dumps({"traduites": len(a_faire)}))


if __name__ == "__main__":
    main()
