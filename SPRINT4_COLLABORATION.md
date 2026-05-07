# Coordination Sprint 4

Objectif : travailler a deux sans ecraser le travail de l'autre.

Regle principale : avant chaque nouvelle partie, faire un `git pull` et verifier le
contenu actuel avec `git status` et `git log --oneline --decorate -5`.

## Repartition proposee

### Machine 1

1. Creer la branche `sprint-4-parser`.
2. Enrichir la structure XML :
   - `preambule`
   - `titre`
   - `auteurs/auteur/name`
   - `auteurs/auteur/mail`
   - `auteurs/auteur/affiliation`
   - `abstract`
   - `introduction`
   - `corps`
   - `conclusion`
   - `discussion`
   - `biblio`
3. Ajouter ou corriger les tests unitaires du parseur XML.
4. Demander une verification a l'autre machine avant de pousser.

### Machine 2

1. Attendre que la machine 1 annonce que sa partie est prete.
2. Faire `git pull` et verifier la nouvelle version du depot.
3. Creer la branche `sprint-4-menu-docs`.
4. Ajouter ou verifier le menu de selection des PDF :
   - afficher les PDF disponibles ;
   - permettre `1`, `1,3` ou `A` ;
   - ne pas parser tout le repertoire par defaut sans choix utilisateur.
5. Completer le README et ajouter les preuves Scrum :
   - planification du sprint ;
   - melees quotidiennes ;
   - revue de sprint ;
   - retrospective.
6. Lancer les tests avant de demander un push.

## Commandes utiles

```bash
git pull
git status
python3 -m unittest discover -s tests -v
```

Ne pas faire de push sans accord du responsable de l'equipe.

## Verification menu - machine 2

Le menu de selection des PDF a ete verifie sur la branche sprint-4.
Il permet de choisir un PDF, plusieurs PDF, tous les PDF avec A, ou de quitter avec 0.
L'option --all est conservee pour parser tout le dossier sans menu.
