# Veille Social Media

Application locale de veille des vidéos courtes sur TikTok, YouTube Shorts et Instagram Reels.

Elle compare chaque vidéo aux performances habituelles du compte, transcrit localement la voix off, puis classe les vidéos par concept, accroche, enjeu et foreshadow. L'interface tourne sur `localhost` et les données restent dans une base SQLite locale.

Ce dépôt contient le code, pas les données d'une installation réelle. Il n'est pas une instance SaaS hébergée multi-utilisateur : il faut l'installer sur la machine de la personne qui l'utilise.

## Installation rapide

Prérequis : Python 3.11+, `yt-dlp`, `ffmpeg`, `ffprobe`, `whisper-cli` et les modèles Whisper indiqués plus bas.

```bash
git clone https://github.com/OWNER/veille-social-media.git
cd veille-social-media
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
mkdir -p data modeles
python serveur.py
```

Ouvrir ensuite <http://localhost:3220>.

Les chemins des exécutables peuvent être fournis dans le `PATH` ou adaptés dans le script de lancement de la machine. Les modèles lourds ne sont volontairement pas inclus dans Git : placer le modèle Whisper et le modèle VAD aux chemins suivants si la transcription locale est activée :

```text
modeles/ggml-large-v3-turbo-q5_0.bin
modeles/ggml-silero-v5.1.2.bin
```

## Choisir l'IA déjà installée

Le classement textuel s'adapte au CLI IA disponible :

```bash
# Détection automatique : Claude Code, puis Codex CLI.
VEILLE_AI_PROVIDER=auto

# Choix explicite.
VEILLE_AI_PROVIDER=claude
VEILLE_AI_PROVIDER=codex

# Commande locale quelconque : elle lit le prompt sur stdin et renvoie uniquement le JSON demandé.
VEILLE_AI_PROVIDER=generic
VEILLE_AI_COMMAND="ollama run NOM_DU_MODELE"
```

Pour un binaire installé dans un emplacement particulier :

```bash
VEILLE_CLAUDE_BIN=/chemin/vers/claude
VEILLE_CODEX_BIN=/chemin/vers/codex
```

L'analyse visuelle utilise Codex CLI lorsqu'elle est activée. Elle peut être ignorée si la machine ne possède pas de CLI capable de recevoir des images.

## Instagram et sauvegardes distantes

Instagram utilise Apify uniquement si une clé est configurée et si Instagram est activé pour un marché. Cela peut consommer des crédits : ne pas renseigner `APIFY_TOKEN` sans validation humaine.

Les sauvegardes restent locales par défaut. Une destination rclone peut être ajoutée avec `VEILLE_RCLONE_DESTINATION`.

## Commandes utiles

```bash
python veille.py etat
python veille.py run --manuel
python classer.py --max 50
python sauvegarde.py --liste
```

## Pour un agent qui installe ce dépôt

Lire [`AGENTS.md`](AGENTS.md) avant toute action. Créer une base vierge dans `data/`, détecter les outils déjà disponibles et configurer le provider IA local. Ne jamais importer les données d'une autre installation, ne jamais committer `.env`, `data/`, `modeles/` ou une clé, et demander confirmation avant tout service payant.

## Limites actuelles

- Le serveur est conçu pour un usage local, sans authentification réseau.
- Les plateformes sociales peuvent modifier leurs pages ou bloquer les téléchargements.
- Le relevé Instagram dépend d'Apify.
- Les modèles Whisper et de traduction sont téléchargés séparément et peuvent prendre plusieurs gigaoctets.
