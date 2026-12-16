---
name: fiche-feature
description: Redige la fiche d'une nouvelle fonctionnalite de GearShare dans
  docs/features/<nom>/fiche.md. A utiliser quand on demande de cadrer, specifier,
  decrire ou rediger la PRD d'une feature, avant tout plan ou tout code.
---

# Rediger une fiche feature

1. Ne redige rien tout de suite. Pose d'abord des questions, une serie a la fois, sur :
   le probleme, les utilisateurs, les cas de refus, ce qui est hors perimetre.
2. Lis le code concerne (modeles, services, routers) pour remplir l'evaluation technique.
   Signale explicitement tout prerequis absent de l'existant.
3. Remplis docs/templates/fiche-feature.md et ecris le resultat dans
   docs/features/<nom>/fiche.md.
4. Dans la section « Options et compromis », propose des options mais laisse la colonne
   « Decision » vide : c'est a l'utilisateur de trancher.
5. Chaque user story doit avoir au moins un critere de refus (non connecte, pas le droit,
   ressource absente, doublon, donnee invalide) : si une story n'en a pas, pose la question
   plutot que d'en inventer un.
6. Les criteres d'acceptation decrivent un comportement observable de l'exterieur (ce que
   l'utilisateur voit), jamais une route, un code HTTP ou un nom de table : le comment
   appartient au plan d'implementation, pas a la fiche.
7. Ne marque jamais la fiche « validee » toi-meme : laisse ce changement de statut a
   l'utilisateur, une fois qu'il a relu et tranche les compromis.
