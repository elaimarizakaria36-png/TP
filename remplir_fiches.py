
from pathlib import Path

fiches = {
    "cas1-pharmacie.md": {
        "besoin": "Détecter les informations manquantes ou incohérentes dans une ordonnance avant sa validation par le pharmacien.",
        "utilisateur": "Le pharmacien utilise l'application comme aide au contrôle et reste responsable de la décision finale de délivrance.",
        "approche": "Règles métier",
        "justification": "(a) Aucun jeu de données étiquetées n'est nécessaire pour appliquer des règles explicites. (b) Chaque anomalie peut être expliquée par une règle vérifiable. (d) Une erreur peut avoir des conséquences graves sur la santé, donc le pharmacien doit valider la décision.",
        "donnees": "Utiliser des ordonnances fictives, les champs de prescription et des règles de vérification validées par des professionnels. Aucune donnée réelle de patient ne doit être utilisée.",
        "metrique": "Atteindre 100 % de détection des anomalies prévues dans un jeu de tests fictifs défini à l'avance, sans présenter ce résultat comme une garantie médicale réelle.",
        "erreur": "Une anomalie non détectée peut contribuer à une erreur de délivrance. Le pharmacien vérifie les alertes et valide toute ordonnance avant toute décision.",
        "risques": "Les ordonnances contiennent des données de santé sensibles. Utiliser uniquement des données fictives dans le TP, limiter les accès et protéger les informations."
    },
    "cas2-reglement.md": {
        "besoin": "Répondre aux questions des étudiants sur le règlement intérieur en s'appuyant sur les documents officiels de l'établissement.",
        "utilisateur": "Les étudiants qui cherchent une réponse fiable sur les règles de l'établissement et le personnel chargé de les orienter.",
        "approche": "RAG",
        "justification": "(a) Un grand jeu de questions-réponses étiquetées n'est pas indispensable pour commencer. (b) Les réponses peuvent être vérifiées dans les passages du règlement cités comme sources. (d) Une réponse erronée peut induire un étudiant en erreur sur ses obligations, donc les cas ambigus doivent être vérifiés par l'administration.",
        "donnees": "Utiliser les versions officielles et à jour du règlement intérieur, les procédures et les FAQ validées par l'établissement. Indexer uniquement les documents autorisés.",
        "metrique": "Obtenir au moins 90 % de réponses correctes sur un jeu de questions de test validées, avec une source pertinente pour chaque réponse fournie.",
        "erreur": "Une réponse incorrecte peut provoquer une mauvaise compréhension des règles. L'application doit citer ses sources, signaler les réponses incertaines et orienter les cas ambigus vers l'administration.",
        "risques": "Les documents peuvent contenir des informations personnelles ou internes. N'indexer que les documents autorisés, contrôler les accès et éviter d'exposer des données confidentielles."
    },
    "cas3-avis-negatifs.md": {
        "besoin": "Classer et prioriser les avis clients négatifs afin d'aider le service client à traiter en premier les problèmes les plus urgents.",
        "utilisateur": "Les agents du service client et les responsables qualité d'une boutique en ligne.",
        "approche": "Machine learning",
        "justification": "(a) Des avis historiques étiquetés par catégorie et priorité peuvent servir à entraîner et évaluer le modèle. (c) Un modèle automatisé permet de traiter un grand volume d'avis à un coût par requête faible. (d) Une mauvaise priorité peut retarder le traitement d'un problème important, donc un agent doit pouvoir corriger le classement.",
        "donnees": "Utiliser des avis clients historiques anonymisés et étiquetés par catégorie et priorité, provenant du système de service client, ainsi qu'un jeu de test distinct.",
        "metrique": "Atteindre un F1-score macro d'au moins 0,80 sur un jeu de test séparé et mesurer spécifiquement le rappel de la classe urgente.",
        "erreur": "Un avis urgent mal classé peut retarder une réponse au client. Les agents doivent pouvoir modifier la priorité et traiter manuellement les cas urgents ou incertains.",
        "risques": "Les avis peuvent contenir des noms, coordonnées ou informations sensibles. Anonymiser les données, limiter leur conservation et vérifier que le modèle ne défavorise pas certains groupes de clients."
    }
}

base = Path("docs/cadrage")

for nom, f in fiches.items():
    chemin = base / nom
    texte = chemin.read_text(encoding="utf-8")

    valeurs = {
        "Besoin en une phrase": f["besoin"],
        "Utilisateur final": f["utilisateur"],
        "Justification": f["justification"],
        "Données nécessaires": f["donnees"],
        "Métrique de succès": f["metrique"],
        "Conséquence d'une erreur": f["erreur"],
        "Risques éthiques": f["risques"],
    }

    lignes = texte.splitlines()
    resultat = []
    section = None

    for ligne in lignes:
        if ligne.startswith("## "):
            section = next(
                (titre for titre in valeurs if titre in ligne),
                None
            )
            resultat.append(ligne)
            if section:
                resultat.append("")
                resultat.append(valeurs[section])
            continue

        if section and ligne.strip() == "":
            # Conserver une ligne vide après le texte de la rubrique
            resultat.append(ligne)
            section = None
            continue

        if section:
            # Remplacer le contenu vide de la rubrique
            continue

        if ligne.strip() == "- [ ] " + f["approche"]:
            resultat.append("- [x] " + f["approche"])
        elif ligne.startswith("- [ ] "):
            resultat.append(ligne.replace("- [ ] ", "- [ ] ", 1))
        else:
            resultat.append(ligne)

    # Sécuriser le choix unique : décocher les autres approches
    final = []
    for ligne in resultat:
        if ligne.startswith("- [x] "):
            ligne = "- [x] " + f["approche"] if ligne[6:] == f["approche"] else "- [ ] " + ligne[6:]
        final.append(ligne)

    chemin.write_text("\n".join(final) + "\n", encoding="utf-8")
    print("Fiche remplie :", nom)

print("Terminé.")
