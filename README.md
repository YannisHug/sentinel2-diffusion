# Mini Projet Deep Learning

**Yannis HUGUENIN**
**Brieuc TREMEMBER**

## Partie : Création de la base de données

Dans ce document, nous détaillons la structure et le fonctionnement de la partie **get_box** du projet, qui est responsable de la récupération et du prétraitement des données brutes nécessaires pour les analyses ultérieures.

Nous avons choisi de travailler sur des **images satellitaires Sentinel-2** pour la zone d'étude de Brest et ses environs.
Nous avons mis en place un système automatisé pour télécharger, stocker et prétraiter ces images.

Pour obtenir des images suffisamment propres pour l’entraînement d’un modèle de diffusion, nous avons découpé les images en **petits patchs de 64×64 pixels**, adaptés aux modèles de diffusion.
Nous avons également filtré les images pour exclure les nuages et les zones d’eau, afin de ne conserver que les zones urbaines et forestières.

L’objectif principal est d’avoir un **aperçu du fonctionnement d’un modèle de diffusion** pour la génération d’images satellitaires.

---

## Partie **get_box** du projet

Cette section regroupe l’ensemble des scripts permettant de **récupérer les données brutes** (depuis Google Earth Engine ou localement depuis la base de données) ainsi que de réaliser les **prétraitements nécessaires**.

Elle comprend les éléments suivants :

---

### 1. Téléchargement des images Sentinel-2 pour la zone d'étude

Télécharge les nouvelles images Sentinel-2 de la zone d'étude avec les bandes pertinentes et les enregistre dans la base de données (`data/s2/TARGET`).

---

### 2. Découpage des images en patchs 64×64

Découpe les images déjà téléchargées en patchs pour l’ensemble de la zone d’étude.
Des filtres sont appliqués sur le pourcentage de nuages présents, le ratio de pixels valides (à cause des bords) et le ratio de pixels d’eau, afin de ne conserver que les patchs intéressants.

---

### 3. Stockage des patchs dans la base de données

Enregistre les patchs filtrés dans la base de données (`data/s2/patches_64`).
