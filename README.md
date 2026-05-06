# Parseur d'articles scientifiques - Sprint 4

Projet Scrum 2026.

Le programme parse des articles scientifiques en PDF avec une conversion locale par
`pdftotext -raw`. Il produit deux formats de sortie :

- une sortie texte simple, conservee depuis les sprints precedents ;
- une sortie XML enrichie pour le sprint 4.

Aucune conversion en ligne via navigateur n'est utilisee.

## Installation GNU/Linux

```bash
sudo apt update
sudo apt install python3 python3-tk poppler-utils
```

## Lancement

Depuis le dossier du projet :

```bash
python3 parse_articles.py -t /chemin/vers/dossier_pdf
python3 parse_articles.py -x /chemin/vers/dossier_pdf
python3 parse_articles.py -x /chemin/vers/dossier_pdf --gui
```

Au demarrage, le programme affiche un menu textuel avec les PDF disponibles.
Il est possible de choisir un seul PDF, plusieurs PDF avec une liste comme `1,3`,
ou tous les PDF avec `A`.

Avec `--gui`, le programme ouvre une fenetre Tkinter avec des cases a cocher.
Si Tkinter n'est pas disponible ou si la fenetre ne peut pas s'ouvrir, le menu
textuel est reutilise automatiquement.

Pour parser tous les PDF sans afficher le menu :

```bash
python3 parse_articles.py -x /chemin/vers/dossier_pdf --all
```

Changer le sous-dossier de sortie :

```bash
python3 parse_articles.py -x /chemin/vers/dossier_pdf --output-subdir xml_output
```

Sous Windows, si `pdftotext` n'est pas dans le PATH :

```powershell
py parse_articles.py -x "..\Corpus-apprentissage 2026" --pdftotext "C:\chemin\vers\pdftotext.exe"
```

## Sortie texte

Option `-t`.

Chaque fichier `.txt` contient 4 lignes :

1. nom du fichier PDF d'origine
2. titre
3. auteurs
4. abstract

## Sortie XML Sprint 4

Option `-x`.

Chaque fichier `.xml` est encode en UTF-8 et suit cette structure :

```xml
<article>
  <preambule>nom.pdf</preambule>
  <titre>Titre du papier</titre>
  <auteurs>
    <auteur>
      <name>Auteur 1</name>
      <mail>auteur1@mail.com</mail>
      <affiliation>Affiliation et adresse</affiliation>
    </auteur>
  </auteurs>
  <abstract>Resume de l'article</abstract>
  <introduction>Introduction</introduction>
  <corps>Developpement du papier</corps>
  <conclusion>Conclusion du papier</conclusion>
  <discussion>Discussion du papier</discussion>
  <biblio>References bibliographiques</biblio>
</article>
```

Si une section n'est pas trouvee, la balise reste vide.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Benchmark

```bash
time python3 benchmark.py
```

Le benchmark sert a justifier le choix de Python 3 selon les criteres du sujet :
maitrise par l'equipe et performance suffisante en temps d'execution.

## Organisation Scrum

Ajouter dans le depot les documents ou photos suivants :

- planification du sprint ;
- melees quotidiennes ;
- revue de sprint ;
- retrospective du sprint.

Chaque version intermediaire doit etre gardee dans une branche Git differente.
