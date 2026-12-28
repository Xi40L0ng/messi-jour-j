# Messi, le jour J

Messi a-t-il marqué le jour de ton anniversaire ? Entre ta date de naissance : le site affiche les buts marqués ce jour-là, avec le match, le score, la minute, l'âge que tu avais et, quand elle existe, la vidéo.

- 937 buts, jusqu'au 1er novembre 2026 (matchs officiels et sélection, sans les amicaux de clubs)
- 292 jours de l'année avec but, 74 sans
- Une vidéo pour la grande majorité des 618 matchs, lue dans la page quand YouTube le permet ; sinon un lien direct vers YouTube, ou une recherche

## La 3D

`but3d.html` rejoue les 937 buts en 3D (three.js), avec une qualité affichée pour chacun :

- 506 buts : ballon mesuré, et position des joueurs au moment du tir pour 448 d'entre eux ([StatsBomb Open Data](https://github.com/statsbomb/open-data))
- 21 buts : circulation du ballon et tir mesurés (ESPN)
- 264 buts : point de tir et d'arrivée mesurés (ESPN), joueurs repris d'un but similaire
- 76 buts : point de tir mesuré (ESPN), le reste estimé
- 30 buts : point de tir placé à l'œil d'après des images de la vidéo
- 8 buts : placés d'après les comptes rendus
- 24 buts : position supposée, faute d'image de l'action
- 8 penaltys sans mesure

Données dans `buts3d.js`. `outils/espn.py` récupère les positions ESPN, `outils/places_a_la_main.py` contient les 62 placements manuels. `placer.html` sert à les corriger devant la vidéo.

![StatsBomb](img/statsbomb.png)

## Fichiers

- `index.html` : la page, sans dépendance ni étape de build
- `buts.js` : les données, une ligne par match

Pour ajouter une vidéo, compléter le dernier champ de la ligne du match : `[["17"],"IDENTIFIANT"]`.

## Compléter les vidéos

Onglet Actions → « Chercher les vidéos manquantes » → Run workflow. Le résultat arrive sur la branche `videos-auto`, à relire avant fusion. En local : `pip install yt-dlp` puis `python outils/videos.py`.

`outils/test-lecture.html` teste la lecture réelle dans le navigateur, `outils/images.html` montre trois images de chaque vidéo à relire.

## Sources

[lm10-career-analysis](https://github.com/Mohaiminul2/lm10-career-analysis), [MessiStat](https://www.messistat.com/en/days), [messivsronaldo.info](https://www.messivsronaldo.info/messi-goal-explorer), [Wikipédia](https://en.wikipedia.org/wiki/List_of_international_goals_scored_by_Lionel_Messi), et [leancorv sur Kaggle](https://www.kaggle.com/datasets/leancorv/all-messi-goals-20052026) pour les liens vidéo.

Les dates sont celles du lieu du match. Les vidéos appartiennent à leurs ayants droit et restent hébergées sur YouTube. Site de fan, sans lien avec Lionel Messi ni ses clubs.
