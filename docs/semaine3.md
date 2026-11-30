# Semaine 3 — Analyse du seuil d'incertitude

Le seuil d'incertitude est fixé à 0,60 : lorsqu'un score est inférieur à 60 %, l'interface affiche le verdict « à vérifier » plutôt qu'une prédiction présentée comme certaine.

Ce mécanisme signale les avis pour lesquels le modèle manque de confiance et aide l'utilisateur à ne pas interpréter une prédiction incertaine comme une vérité absolue.

Augmenter le seuil conduit à signaler davantage d'avis à vérifier, tandis que le diminuer réduit leur nombre mais peut laisser passer davantage de prédictions incertaines. Le seuil doit donc être choisi selon les besoins métier et évalué sur des données représentatives.
