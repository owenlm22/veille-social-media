#!/usr/bin/env python3
"""Analyse visuelle des vidéos qui ont MARCHÉ (≥ 1,5 × l'habitude du compte), par ChatGPT via Codex.

    concepts_visuels.py --marche bijoux-de-marque-80-300-chf
    concepts_visuels.py --marche X --max 8 --essai         affiche sans rien écrire

Pour chaque vidéo : téléchargement (yt-dlp), 4 images (0,5 s, 1/3, 2/3, fin) collées en une mosaïque gardée dans
data/mosaiques/<id>.jpg (≈ 70 Ko), vidéo effacée aussitôt. Puis Codex CLI regarde 8 mosaïques par appel avec
légende + début de transcription et rend :
concept (liste fermée base.CONCEPTS), texte écrit à l'écran, hook visuel, trame.

- Le concept visuel remplace celui de la légende ou de la transcription (concept_source='visuel') : il voit tout.
- Coût : l'abonnement ChatGPT, rien en plus. Un appel ≈ 18 000 jetons de consignes fixes Codex + ≈ 1 500 par
  mosaïque : d'où 8 vidéos par appel. Ne pas utiliser l'abonnement Claude pour ça (quota trop vite épuisé).
- Tout en parallèle (téléchargements 8 à la fois, 4 appels Codex à la fois).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import base

MOSAIQUES = base.DATA / "mosaiques"
SCHEMA = base.DATA / "schema_visuel.json"
PAR_APPEL = 8
CODEX_BIN = os.environ.get("VEILLE_CODEX_BIN", "codex")


def nom_mosaique(vid):
    return re.sub(r"[^\w.-]", "_", vid) + ".jpg"


def faire_mosaique(v):
    """Télécharge la vidéo et fabrique la mosaïque. Renvoie le nom du fichier, ou None si la vidéo est illisible."""
    dest = MOSAIQUES / nom_mosaique(v["id"])
    if dest.exists():
        return dest.name
    tmp = Path(tempfile.mkdtemp(dir=base.DATA / "visuels_tmp"))
    try:
        f = tmp / "v.mp4"
        r = subprocess.run(["yt-dlp", "-q", "--no-warnings", "-f", "best[height<=720][ext=mp4]/best[height<=720]/best",
                            "-o", str(f), v["url"]], capture_output=True, text=True, timeout=120)
        vid = next(tmp.glob("v.*"), None)
        image_video = vid and subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=index",
                                              "-of", "csv=p=0", str(vid)], capture_output=True, text=True).stdout.strip()
        if not image_video:
            return mosaique_carrousel(v, dest, tmp)  # carrousel photo TikTok : yt-dlp n'a que le son
        d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(vid)],
                           capture_output=True, text=True).stdout.strip()
        d = float(d) if d else (v["duree"] or 10)
        temps = [min(0.5, d / 4), d * 0.33, d * 0.66, max(0, d - 0.3)]
        images = []
        for i, t in enumerate(temps):
            img = tmp / f"f{i}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(vid), "-frames:v", "1", "-vf",
                            f"scale=360:640:force_original_aspect_ratio=decrease,pad=360:640:(ow-iw)/2:(oh-ih)/2,"
                            f"drawtext=text='{t:.1f} s':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6",
                            str(img)], capture_output=True, timeout=60)
            if img.exists():
                images.append(img)
        if len(images) < 2:
            return None
        args = ["ffmpeg", "-v", "error", "-y"]
        for img in images:
            args += ["-i", str(img)]
        args += ["-filter_complex", f"hstack=inputs={len(images)}", "-q:v", "4", str(dest)]
        subprocess.run(args, capture_output=True, timeout=60)
        return dest.name if dest.exists() else None
    except Exception:
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mosaique_carrousel(v, dest, tmp):
    """Post photo TikTok : les 4 premières photos, lues dans la page publique, en mosaïque « photo 1/N »."""
    import urllib.request
    import veille
    m = re.search(r"tiktok\.com/@([^/]+)/(?:video|photo)/(\d+)", v["url"] or "")
    if not m:
        return None
    try:
        _, liens = veille.photos_carrousel_tiktok(m.group(1), m.group(2))
    except Exception:
        return None
    images = []
    for i, lien in enumerate(liens[:4]):
        brut, img = tmp / f"p{i}", tmp / f"p{i}.jpg"
        try:
            req = urllib.request.Request(lien, headers={"User-Agent": veille.UA})
            brut.write_bytes(urllib.request.urlopen(req, timeout=30).read())
        except Exception:
            continue
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(brut), "-frames:v", "1", "-vf",
                        f"scale=360:640:force_original_aspect_ratio=decrease,pad=360:640:(ow-iw)/2:(oh-ih)/2,"
                        f"drawtext=text='photo {i + 1}/{len(liens)}':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6",
                        str(img)], capture_output=True, timeout=60)
        if img.exists():
            images.append(img)
    if not images:
        return None
    args = ["ffmpeg", "-v", "error", "-y"]
    for img in images:
        args += ["-i", str(img)]
    args += ["-filter_complex", f"hstack=inputs={len(images)}" if len(images) > 1 else "null", "-q:v", "4", str(dest)]
    subprocess.run(args, capture_output=True, timeout=60)
    return dest.name if dest.exists() else None


def consignes(lot, marche_nom):
    concepts = "\n".join(f"- {k} : {n}. {d}" for k, (n, d) in base.CONCEPTS.items())
    lignes = []
    for i, v in enumerate(lot, 1):
        leg = " ".join((v["legende"] or "").split())[:250]
        dit = " ".join((v["texte"] or "").split())[:250] if v["transcription"] == "faite" else ""
        lignes.append(f"Vidéo n={i} (image {i}) · {round(v['duree'] or 0)} s · légende : {leg or '(vide)'}"
                      + (f" · ce qui est dit : {dit}" if dit else " · pas de voix"))
    return f"""Tu analyses {len(lot)} vidéos courtes qui ont très bien marché, marché « {marche_nom} ».
Chaque image jointe est la mosaïque d'UNE vidéo : 4 images de gauche à droite (début, tiers, deux tiers, fin), le temps en haut à gauche. Si les cases portent « photo 1/N », c'est un carrousel photo (diaporama) : ce sont ses premières photos dans l'ordre. L'image 1 = vidéo n=1, l'image 2 = vidéo n=2, etc.
Beaucoup n'ont pas de voix : c'est l'image, le texte à l'écran et l'enchaînement qui font la vidéo.

{chr(10).join(lignes)}

Pour chaque vidéo, renvoie :
- concept : la clé de la liste ci-dessous qui décrit le mieux ce que montre la vidéo et comment elle est construite ;
- texte_ecran : le texte écrit à l'écran au début (hook écrit), recopié mot pour mot dans sa langue ; null s'il n'y en a pas ;
- hook_visuel : en français, 1 phrase : ce qu'on voit dans la première seconde et pourquoi ça arrête le pouce ;
- trame : en français, 1 à 2 phrases : comment la vidéo avance du début à la fin (ce qui change entre les images).
Ne devine pas ce que tu ne vois pas. N'exécute aucune commande : réponds directement.

CONCEPTS :
{concepts}
"""


def appeler(lot, marche_nom):
    with tempfile.NamedTemporaryFile("r", suffix=".json", dir=base.DATA / "visuels_tmp", delete=False) as sortie:
        chemin = sortie.name
    try:
        args = [CODEX_BIN, "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only",
                "-c", 'model_reasoning_effort="low"', "--output-schema", str(SCHEMA), "-o", chemin]
        for v in lot:
            args += ["-i", str(MOSAIQUES / v["mosaique_ok"])]
        r = subprocess.run(args + ["-"], input=consignes(lot, marche_nom), capture_output=True, text=True,
                           timeout=600, cwd=str(base.DATA / "visuels_tmp"))
        texte = Path(chemin).read_text() if Path(chemin).exists() else ""
        if not texte.strip():
            raise RuntimeError(f"Codex sans réponse (code {r.returncode}) : {(r.stderr or r.stdout)[-300:]}")
        m = re.search(r"tokens used\s*\n\s*([0-9][0-9  \xa0,.]*)", r.stdout + r.stderr)
        jetons = int(re.sub(r"\D", "", m.group(1))) if m else 0
        return json.loads(texte)["videos"], jetons
    finally:
        Path(chemin).unlink(missing_ok=True)


def ecrire_schema():
    SCHEMA.write_text(json.dumps({
        "type": "object", "additionalProperties": False, "required": ["videos"],
        "properties": {"videos": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["n", "concept", "texte_ecran", "hook_visuel", "trame"],
            "properties": {"n": {"type": "integer"}, "concept": {"type": "string", "enum": list(base.CONCEPTS)},
                           "texte_ecran": {"type": ["string", "null"]}, "hook_visuel": {"type": "string"},
                           "trame": {"type": "string"}}}}}}, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--marche", required=True)
    p.add_argument("--max", type=int, default=0)
    p.add_argument("--essai", action="store_true")
    p.add_argument("--telechargements", type=int, default=8)
    p.add_argument("--appels", type=int, default=4)
    a = p.parse_args()
    MOSAIQUES.mkdir(exist_ok=True)
    (base.DATA / "visuels_tmp").mkdir(exist_ok=True)
    ecrire_schema()

    con = base.connexion()
    base.migrer(con)
    m = con.execute("SELECT id, nom FROM marches WHERE id=? AND actif=1", (a.marche,)).fetchone()
    if not m:
        sys.exit(f"Marché introuvable ou en pause : {a.marche}")
    q = ("SELECT v.id, v.url, v.duree, v.legende, v.texte, v.transcription FROM videos v JOIN comptes c ON c.id=v.compte_id "
         "WHERE c.marche_id=? AND v.verdict='marche' AND v.hook_visuel IS NULL AND COALESCE(v.mosaique,'')!='echec' "
         "ORDER BY v.ratio DESC")
    videos = [dict(r) for r in con.execute(q + (" LIMIT ?" if a.max else ""), (m["id"], a.max) if a.max else (m["id"],))]
    print(f"{m['nom']} : {len(videos)} vidéos qui ont marché à analyser", flush=True)

    # 1. mosaïques
    prets, echecs = [], 0
    with ThreadPoolExecutor(a.telechargements) as ex:
        futurs = {ex.submit(faire_mosaique, v): v for v in videos}
        for i, f in enumerate(as_completed(futurs), 1):
            v, nom = futurs[f], f.result()
            if nom:
                v["mosaique_ok"] = nom
                prets.append(v)
            else:
                echecs += 1
                if not a.essai:
                    con.execute("UPDATE videos SET mosaique='echec' WHERE id=?", (v["id"],))
            if i % 50 == 0 or i == len(videos):
                con.commit()
                print(f"  mosaïques {i}/{len(videos)} ({echecs} illisibles)", flush=True)

    # 2. ChatGPT (Codex), 8 mosaïques par appel
    lots = [prets[i:i + PAR_APPEL] for i in range(0, len(prets), PAR_APPEL)]
    compte, jetons, faites, rates = Counter(), 0, 0, 0
    with ThreadPoolExecutor(a.appels) as ex:
        futurs = {ex.submit(appeler, lot, m["nom"]): lot for lot in lots}
        for f in as_completed(futurs):
            lot = futurs[f]
            try:
                res, j = f.result()
            except Exception as e:
                rates += 1
                print(f"  lot raté : {e}", file=sys.stderr, flush=True)
                continue
            jetons += j
            for d in res:
                n = d.get("n")
                if not isinstance(n, int) or not 1 <= n <= len(lot) or d.get("concept") not in base.CONCEPTS:
                    continue
                v = lot[n - 1]
                compte[d["concept"]] += 1
                if a.essai:
                    print(f"\n  [{d['concept']}] {v['url']}\n    écran : {d.get('texte_ecran')}\n    hook : {d['hook_visuel']}\n    trame : {d['trame']}")
                else:
                    con.execute("UPDATE videos SET concept=?, concept_source='visuel', texte_ecran=?, hook_visuel=?, trame=?, "
                                "mosaique=? WHERE id=?", (d["concept"], d.get("texte_ecran"), d["hook_visuel"],
                                                          d["trame"], v["mosaique_ok"], v["id"]))
            con.commit()
            faites += len(lot)
            print(f"  analysées {faites}/{len(prets)}", flush=True)
    print(json.dumps({"marche": m["id"], "analysees": sum(compte.values()), "illisibles": echecs, "lots_rates": rates,
                      "jetons_chatgpt": jetons, "concepts": dict(compte.most_common())}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
