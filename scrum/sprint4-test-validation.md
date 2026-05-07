# Sprint 4 - Validation des tests

Commande lancee avant integration finale :

```bash
python -m unittest discover -s tests -v
```

Resultat :

```text
Ran 11 tests
OK
```

Elements verifies :
- sortie texte conservee ;
- sortie XML enrichie ;
- selection partielle des PDF ;
- menu graphique disponible avec l'option `--gui` ;
- option `--all` conservee.
