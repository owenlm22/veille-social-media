# Instructions pour un agent IA

Ce dépôt contient le code d'une application locale de veille TikTok, YouTube Shorts et Instagram Reels.

## Avant l'installation

1. Lire `README.md` et `.env.example`.
2. Ne jamais copier une base SQLite, une miniature, une transcription, un modèle IA ou un fichier `.env` depuis une autre machine.
3. Vérifier les outils disponibles (`yt-dlp`, `ffmpeg`, `ffprobe`, `whisper-cli`) avant de lancer une veille.
4. Détecter le CLI IA déjà installé et choisir `VEILLE_AI_PROVIDER=claude`, `codex` ou `generic`.
5. Ne jamais configurer Apify sans confirmation humaine : les relevés Instagram peuvent consommer des crédits.

## Données et secrets

- Les données restent dans `data/` et ne doivent pas être committées.
- Les clés restent dans l'environnement (`APIFY_TOKEN`) ou dans des fichiers ignorés.
- L'agent ne doit jamais afficher ou recopier une clé, un token, une transcription privée ou une liste de comptes.

## Vérification minimale

Après installation, lancer une vérification de syntaxe Python puis `python3 serveur.py`. Ne lancer `veille.py run` qu'après confirmation de la configuration des marchés et des éventuels services payants.
