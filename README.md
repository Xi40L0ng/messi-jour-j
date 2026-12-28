# Messi, le jour J

Messi a-t-il marqué le jour de ton anniversaire ? Entre ta date de naissance : le site affiche les buts marqués ce jour-là, avec le match, le score, la minute, l'âge que tu avais et, quand elle existe, la vidéo.

- 937 buts, jusqu'au 1er novembre 2026 (matchs officiels et sélection, sans les amicaux de clubs)
- 292 jours de l'année avec but, 74 sans
- Une vidéo proposée pour 617 matchs sur 618 : le but seul pour 173 matchs, une vidéo du match trouvée automatiquement pour les autres (certaines peuvent refuser la lecture hors de YouTube)

## Fichiers

- `index.html` : la page, sans dépendance ni étape de build
- `buts.js` : les données, une ligne par match

Pour ajouter une vidéo, compléter le dernier champ de la ligne du match : `[["17"],"IDENTIFIANT"]`.

## Compléter les vidéos

Onglet Actions → « Chercher les vidéos manquantes » → Run workflow. Le résultat arrive sur la branche `videos-auto`, à relire avant fusion. En local : `pip install yt-dlp` puis `python outils/videos.py`.

## Sources

[lm10-career-analysis](https://github.com/Mohaiminul2/lm10-career-analysis), [MessiStat](https://www.messistat.com/en/days), [messivsronaldo.info](https://www.messivsronaldo.info/messi-goal-explorer), [Wikipédia](https://en.wikipedia.org/wiki/List_of_international_goals_scored_by_Lionel_Messi), et [leancorv sur Kaggle](https://www.kaggle.com/datasets/leancorv/all-messi-goals-20052026) pour les liens vidéo.

Les dates sont celles du lieu du match. Les vidéos appartiennent à leurs ayants droit et restent hébergées sur YouTube. Site de fan, sans lien avec Lionel Messi ni ses clubs.
