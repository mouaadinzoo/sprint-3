# Parseur d'articles scientifiques - Sprint 3

Projet Scrum 2026.

Cette version reprend le fonctionnement du sprint 2 et ajoute une sortie XML UTF-8.
Le parseur prend en entree un dossier contenant des fichiers PDF, convertit chaque
PDF localement avec `pdftotext -raw`, puis cree un sous-dossier de sortie.
Si le sous-dossier existe deja, il est supprime puis recree.

## Sorties disponibles

### Sortie texte sprint 2

Option `-t` :

```bash
python3 parse_articles.py -t /chemin/vers/dossier_pdf
```

Chaque fichier `.txt` contient exactement 4 lignes :

1. nom du fichier PDF d'origine
2. titre
3. auteurs
4. abstract

### Sortie XML sprint 3

Option `-x` :

```bash
python3 parse_articles.py -x /chemin/vers/dossier_pdf
```

Chaque fichier `.xml` est encode en UTF-8 et suit cette structure :

```xml
<article>
  <preamble>nom.pdf</preamble>
  <titre>Titre du papier</titre>
  <auteurs>
    <auteur>
      <name>Auteur 1</name>
      <mail>auteur1@mail.com</mail>
    </auteur>
  </auteurs>
  <abstract>Resume de l'article</abstract>
  <biblio>References bibliographiques</biblio>
</article>
```

Si une section n'est pas trouvee, la balise reste vide.

## Installation GNU/Linux

```bash
sudo apt update
sudo apt install python3 poppler-utils
```

Aucune conversion en ligne via navigateur n'est utilisee.

## Commandes

Depuis le dossier `sprint3` :

```bash
python3 parse_articles.py -t "../Corpus-apprentissage 2026"
python3 parse_articles.py -x "../Corpus-apprentissage 2026"
```

Changer le sous-dossier de sortie :

```bash
python3 parse_articles.py -x "../Corpus-apprentissage 2026" --output-subdir xml_output
```

Sous Windows, si `pdftotext` n'est pas dans le PATH :

```powershell
py parse_articles.py -x "..\Corpus-apprentissage 2026" --pdftotext "C:\chemin\vers\pdftotext.exe"
```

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
