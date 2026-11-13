# Choix de la strategie de migration au demarrage

## Les quatre questions

**1. Que se passe-t-il au deuxieme `docker compose up`, quand la base est deja a jour ?**

Dans les deux options, `alembic upgrade head` compare la revision courante (table
`alembic_version`) a la derniere revision disponible. Si elles sont deja identiques, la
commande ne fait rien et se termine avec succes immediatement. Aucun risque a la relancer a
chaque demarrage.

**2. Si une migration echoue, que voit-on dans `docker compose ps` et dans les logs ? Le
backend demarre-t-il quand meme ?**

Avec un service `migrate` dedie : le service `migrate` apparait `Exited (1)` dans
`docker compose ps`, la trace de l'erreur Alembic est dans ses logs
(`docker compose logs migrate`), et le `backend` ne demarre **pas** : sa condition
`depends_on: migrate: condition: service_completed_successfully` exige un code de sortie 0,
pas juste que le conteneur se termine. Compose refuse de lancer le backend et le signale.

Avec un `entrypoint.sh` dans l'image du backend : le `set -e` du script stoppe avant
`exec uvicorn`, donc le conteneur `backend` lui-meme sort en erreur et apparait `Exited (1)`.
Meme resultat final (l'API ne sert jamais de requete sur une base mal migree), mais l'erreur
est melangee aux logs du backend plutot qu'isolee dans son propre service.

**3. En production, que se passerait-il si trois instances du backend demarraient en meme
temps sur une base pas encore migree ?**

Avec un `entrypoint.sh` : les trois instances executeraient `alembic upgrade head`
simultanement, sans verrou entre elles. Risque reel de competition sur la meme transaction DDL
(deux instances qui tentent de creer la meme table en meme temps), ou d'erreurs si l'une finit
avant que l'autre ait fini de lire l'etat de la base.

Avec un service `migrate` dedie : il n'existe qu'**une seule** instance du service `migrate`
par defaut, meme si `backend` est scale a trois instances (`docker compose up --scale
backend=3`). Les trois replicas de `backend` dependent tous du meme `migrate`, qui s'execute
une fois, serialisant naturellement la migration sans configuration supplementaire.

**4. Le backend tourne en `--reload` en developpement : l'option fonctionne-t-elle toujours ?**

Oui dans les deux cas. `--reload` ne redemarre que le processus Python a l'interieur du
conteneur backend deja lance ; il ne relance jamais l'entrypoint ni un service separe. Avec un
service `migrate`, la migration tourne une fois au demarrage de la stack, independamment du
cycle de reload du backend.

## Choix du groupe

**Service `migrate` dedie.** Les deux options repondent correctement aux questions 1, 2 et 4,
mais seule l'option `migrate` protege reellement contre la question 3 (plusieurs instances du
backend sans configuration de verrou supplementaire) : c'est l'ecart le plus important entre
les deux, et c'est un vrai risque de production. Le cout (un service de plus dans le fichier
compose) est faible, et l'erreur de migration est aussi plus facile a lire, isolee dans ses
propres logs plutot que melangee a ceux du backend.
