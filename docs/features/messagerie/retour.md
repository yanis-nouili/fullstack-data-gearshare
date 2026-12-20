# Retour d'experience — messagerie

## Ce qui a bien fonctionne

- **Le motif "repository construit directement, pas de service intermediaire"** (deja etabli
  avec `FavoriService`/`AvisService`) a tenu sans friction pour `MessagerieService`, meme avec
  deux tables (`Conversation`, `Message`) et un seul repository couvrant les deux — pas besoin
  de `MessageRepository` separe, la table `messages` n'a pas d'existence independante de
  `conversations` dans ce MVP.
- **Le reflexe "mutation-tester tout nouveau test de tri"**, acquis sur la feature favoris
  (piège `now()` fige par transaction), a ete applique proactivement cette fois des l'ecriture
  du premier test de tri (`test_list_messages_tries_par_date_ascendante`), sans attendre qu'un
  relecteur le signale. Ca a aussi permis de detecter, plus tard dans la meme feature, qu'un
  DEUXIEME test de tri ecrit avec la meme vigilance apparente (`test_list_for_user_trie_par_dernier_message_pas_par_creation`)
  etait en realite insuffisant a la premiere ecriture : les timestamps "explicites" choisis ne
  contredisaient pas vraiment le mauvais tri, donc le test passait aussi avec le code casse.
  Le test de mutation volontaire (casser le code, verifier le rouge, restaurer) a rattrape ça
  immediatement — c'est exactement le genre d'erreur silencieuse que la discipline de ce
  projet est faite pour intercepter.
- **La revue en contexte frais a trouve un vrai probleme non-bloquant** (422 mal gere cote
  frontend, l'utilisateur atterrissait sur la page d'erreur generique au lieu de revoir son
  formulaire avec l'erreur) et a verifie empiriquement tout le reste avant de dire "rien a
  signaler" — aucune suggestion de nettoyage non verifiee cette fois, contrairement a la revue
  de mes-reservations.

## Ce qui a ete complique ou incomplet au premier jet

- **Le modele a deux participants legitimes est une vraie rupture** avec toutes les features
  precedentes de ce projet (avis, favoris, reservations), qui n'avaient qu'un seul proprietaire
  par ressource. Ca a demande une methode `_verifier_participant` dediee et de verifier
  soigneusement qu'elle est bien appelee sur TOUS les chemins (`repondre`, `messages_de`) — un
  oubli ici aurait ete une vraie faille de confidentialite (lire les messages prives d'un
  tiers), pas juste un bug fonctionnel.
- **Le badge "non lus" n'etait pas prevu dans la fiche/le plan initial** : c'est une demande
  venue apres coup ("avoir une pastille rouge... avec le nombre de nouveau message"), qui a
  impose une deuxieme migration (colonnes `lu_initiateur_at`/`lu_proprietaire_at`) alors que la
  feature avait deja ete revue et mergee une fois dans les etapes precedentes. Ca a bien
  fonctionne, mais ca confirme — comme pour favoris — qu'une partie non negligeable du perimetre
  reel d'une feature "sociale" (avec affichage/etat utilisateur) se decouvre seulement en
  l'utilisant, pas en l'ecrivant.
- **Comptes de test pour la recette manuelle** : contrairement aux features precedentes qui
  reutilisaient des comptes de seed existants (Alice/Bob/Eve), aucun compte de seed n'etait
  disponible avec un mot de passe connu cette fois ; il a fallu creer des comptes dedies via
  `/inscription` + `/connexion` (et decouvrir au passage que l'inscription ne connecte pas
  automatiquement, contrairement a une hypothese implicite au debut de la recette).

## Pour la prochaine feature

- Partir du principe qu'une feature avec un affichage "vivant" (badges, compteurs, tri par
  activite recente) va presque certainement recevoir des demandes de style/UX apres la
  premiere version fonctionnelle — les anticiper un minimum dans le plan (ou au moins ne pas
  s'etonner qu'elles arrivent) plutot que de les traiter comme des extras a chaque fois.
- Pour toute nouvelle regle de tri base sur une sous-requete ou une colonne calculee, verifier
  le test de tri avec des valeurs EXPLICITEMENT contradictoires entre le "bon" critere et le
  critere qu'on redoute de voir confondu par erreur (ici : dernier message vs date de
  creation), pas seulement des valeurs distinctes.
