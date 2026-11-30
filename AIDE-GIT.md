# Guide d'utilisation de Git pour le binôme

Ce guide aide les membres du binôme à gérer leurs contributions sans conflit.

---

## 1. Configurer son identité

Chaque membre doit configurer son propre nom avant de faire un commit :

```bash
# Pour le Membre A (Mohammed Haitham Msika)
git config user.name "Mohammed Haitham Msika"
git config user.email "haitham.msika@ecole.ma"

# Pour le Membre B (Zakaria Elaimari)
git config user.name "Zakaria Elaimari"
git config user.email "zakaria.elaimari@ecole.ma"
```

Vérifier la liste des auteurs du projet :
```bash
git shortlog -sn --all
```
*Le test `tests/test_git_history.py` exige au moins 2 auteurs distincts.*

---

## 2. Cycle de travail quotidien

Toujours récupérer les modifications distantes avant de travailler :
```bash
git pull origin main
```

Préparer et commiter ses modifications locales :
```bash
git status
git add <fichiers>
git commit -m "Description claire de la modification"
git push origin main
```

---

## 3. Résolution des conflits sur README.md

Si deux membres modifient le tableau du binôme simultanément :
1. Ouvrir le fichier en conflit (`README.md`).
2. Conserver les deux lignes de contribution (celle de Haitham et celle de Zakaria).
3. Supprimer les balises `<<<<<<< HEAD`, `=======` et `>>>>>>>`.
4. Valider la résolution :
   ```bash
   git add README.md
   git commit -m "Résolution du conflit dans le tableau du binôme"
   git push origin main
   ```

---

## 4. Figer le compte rendu par une étiquette (Tag)

Une fois `docs/compte-rendu.md` finalisé :
```bash
git tag -a compte-rendu -m "Version remise le 19/10/2026"
git push origin compte-rendu
```
