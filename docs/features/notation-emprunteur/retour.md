# Retour d'experience : feature "notation-emprunteur" (bonus V2)

## Ce qui a bien fonctionne

- Deduire le role (emprunteur/proprietaire) cote serveur plutot que de le lire dans la
  requete a ete simple a mettre en place et a elimine par construction tout risque
  qu'un utilisateur se fasse passer pour l'autre role - une decision prise des la
  fiche qui a simplifie tout le reste de l'implementation.
- Faire relire par un agent en contexte neuf a de nouveau trouve un vrai defaut :
  aucun test ne prouvait que les deux reputations (objet vs personne) restent isolees
  quand les DEUX roles existent reellement sur la meme reservation - c'etait pourtant
  exactement le risque identifie dans la fiche elle-meme, et personne (y compris
  l'agent qui a ecrit le code) ne l'avait teste explicitement avant la revue.
- Le mutation testing a confirme le correctif : retrait tour a tour de chaque filtre
  `role` dans les requetes d'agregation -> test rouge a chaque fois -> restaure.

## Ce qui s'est revele faux ou incomplet

- Le plan n'avait pas anticipe que renommer `AvisRepository.get_by_reservation` en
  `get_by_reservation_and_role` (etape 1) casserait immediatement le seul appelant,
  `AvisService.creer()` (dont la logique complete n'arrivait qu'a l'etape 2). Il a
  fallu un patch minimal et transitoire (role="emprunteur" en dur) pour garder
  l'application fonctionnelle entre les deux etapes - le plan supposait a tort que les
  etapes seraient totalement independantes au niveau execution, alors qu'elles
  partagent le meme fichier appelant.
- Meme type de probleme qu'en V1 : changer la signature du constructeur de
  `ReservationService` (ajout d'`AvisRepository`) a casse 3 fichiers de tests qui
  l'instanciaient directement sans passer par `deps.py`.
- Un test de la V1 encodait une regle devenue fausse par design en V2 :
  `test_ac_02_3_avis_refuse_si_pas_emprunteur` verifiait que le proprietaire ne
  pouvait pas noter - exactement le comportement que la V2 vient activer
  volontairement. Pas une erreur de l'agent a proprement parler, mais ca montre
  qu'une feature qui etend volontairement une regle precedente oblige a revisiter les
  tests qui encodaient l'ancienne regle, pas seulement a en ajouter de nouveaux.

## Decision explicitement laissee de cote

Le plan a souleve un cas limite (auto-reservation : un utilisateur qui reserve son
propre objet) non traite par la fiche. Decision prise avec l'utilisateur : l'ignorer
pour l'instant et le documenter comme limitation connue plutot que de l'empecher - une
vraie feature separee serait necessaire pour corriger ca proprement.
