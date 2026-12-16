"""Adaptateur IA local pour le classement des vidéos.

Le projet ne dépend pas d'une API IA payante. Il peut utiliser une CLI déjà
installée sur la machine : Claude Code, Codex CLI, ou une commande générique
qui lit le prompt sur stdin et renvoie du JSON sur stdout.
"""

import json
import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path


def _commande_env(nom):
    valeur = os.environ.get(nom, "").strip()
    return shlex.split(valeur) if valeur else None


def _trouver(nom, chemins=()):
    explicite = _commande_env(nom)
    if explicite:
        return explicite
    trouve = shutil.which(nom.removeprefix("VEILLE_").removesuffix("_BIN").lower())
    if trouve:
        return [trouve]
    for chemin in chemins:
        trouve = next(iter(Path().glob(chemin)), None) if not Path(chemin).is_absolute() else None
        if trouve:
            return [str(trouve)]
    return None


def commande_claude():
    explicite = _commande_env("VEILLE_CLAUDE_BIN")
    if explicite:
        return explicite
    trouve = shutil.which("claude")
    if trouve:
        return [trouve]
    vscode = list(Path.home().glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude"))
    return [str(sorted(vscode)[-1])] if vscode else None


def commande_codex():
    explicite = _commande_env("VEILLE_CODEX_BIN")
    if explicite:
        return explicite
    trouve = shutil.which("codex")
    return [trouve] if trouve else None


def provider():
    choisi = os.environ.get("VEILLE_AI_PROVIDER", "auto").strip().lower()
    if choisi != "auto":
        return choisi
    if commande_claude():
        return "claude"
    if commande_codex():
        return "codex"
    if _commande_env("VEILLE_AI_COMMAND"):
        return "generic"
    return "none"


def appeler(prompt, system_prompt, modele, cwd):
    """Exécute le provider choisi et renvoie (texte_final, coût éventuel).

    Le provider generic doit lire stdin et renvoyer le JSON demandé, sans
    markdown ni commentaire autour.
    """
    choix = provider()
    if choix == "claude":
        commande = commande_claude()
        if not commande:
            raise RuntimeError("Claude Code introuvable. Configurez VEILLE_CLAUDE_BIN ou VEILLE_AI_PROVIDER.")
        args = commande + ["-p", "--model", modele, "--output-format", "json", "--system-prompt", system_prompt,
                           "--tools", "", "--setting-sources", ""]
        r = subprocess.run(args, input=prompt, capture_output=True, text=True, timeout=300, cwd=str(cwd))
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout).strip()[-300:])
        sortie = json.loads(r.stdout)
        return sortie.get("result", ""), sortie.get("total_cost_usd")

    if choix == "codex":
        commande = commande_codex()
        if not commande:
            raise RuntimeError("Codex CLI introuvable. Configurez VEILLE_CODEX_BIN ou VEILLE_AI_PROVIDER.")
        modele_codex = os.environ.get("VEILLE_CODEX_MODEL", "").strip()
        with tempfile.NamedTemporaryFile("w", suffix=".txt", dir=str(cwd), delete=False) as sortie:
            fichier = Path(sortie.name)
        try:
            args = commande + ["exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only",
                               "--output-last-message", str(fichier)]
            if modele_codex:
                args += ["--model", modele_codex]
            texte = system_prompt + "\n\n--- DONNÉES À CLASSER ---\n" + prompt
            r = subprocess.run(args + ["-"], input=texte, capture_output=True, text=True, timeout=600,
                               cwd=str(cwd))
            resultat = fichier.read_text() if fichier.exists() else ""
            if not resultat.strip():
                raise RuntimeError(f"Codex sans réponse (code {r.returncode}) : {(r.stderr or r.stdout)[-300:]}")
            return resultat, None
        finally:
            fichier.unlink(missing_ok=True)

    if choix == "generic":
        commande = _commande_env("VEILLE_AI_COMMAND")
        if not commande:
            raise RuntimeError("VEILLE_AI_COMMAND est requis pour le provider generic.")
        texte = system_prompt + "\n\n--- DONNÉES À CLASSER ---\n" + prompt
        r = subprocess.run(commande, input=texte, capture_output=True, text=True, timeout=600, cwd=str(cwd))
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout).strip()[-300:])
        return r.stdout, None

    raise RuntimeError("Aucun provider IA disponible. Installez Claude Code, Codex CLI, ou configurez VEILLE_AI_COMMAND.")
