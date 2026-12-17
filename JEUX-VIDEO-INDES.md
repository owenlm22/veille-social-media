# Export du marché « Jeux vidéo indés »

Mis à jour le 17 décembre 2026 depuis l'installation locale de Veille Social Media.

## Contenu

- `jeux-video-indes.db.gz.part-00` à `part-03` : export SQLite compressé, découpé en morceaux pour GitHub.
- 1 marché : « Jeux vidéo indés »
- 812 comptes
- 12 221 vidéos
- 3 417 vidéos historiques initiales
- 8 804 vidéos collectées par la veille
- 205 analyses d'accroches
- 5 enregistrements de dépenses Instagram liés à ce marché

Export vérifié avec SQLite : intégrité correcte. Taille recomposée : 2 329 154 octets compressés ; 8 466 432 octets décompressés.

## Recomposer et ouvrir

Depuis la racine du dépôt :

```sh
cat data/jeux-video-indes.db.gz.part-* > /tmp/jeux-video-indes.db.gz
gunzip -c /tmp/jeux-video-indes.db.gz > /tmp/jeux-video-indes.db
sqlite3 /tmp/jeux-video-indes.db 'PRAGMA integrity_check;'
```

## Marchés concernés

La base locale ne contient pas d'autre marché lié aux jeux vidéo ou au gaming.

## Exclusions

Les clés, tokens, modèles locaux et fichiers de configuration personnelle ne sont pas inclus. Les miniatures, carrousels et mosaïques sont des caches locaux dérivés des vidéos ; les URLs et métadonnées nécessaires sont dans la base.
