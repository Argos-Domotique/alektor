---
sidebar_label: "Banc d’essai des portes et du nettoyage"
sidebar_position: 6
---

# Banc d’essai des portes et du nettoyage

> Extrait de la feuille de route.

**État.** Bloquée : il reste [Choisir les portes et les dessiner dans les plans](./choix-portes.md), [Choisir le tapis et le lavage et les dessiner dans les plans](./choix-nettoyage.md) et [Choisir le coffret technique et le câblage et les dessiner](./choix-coffret.md).

**Nom.** `banc-essai`

**Type.** analyse

**N° prévu.** Aucun (pas de Release).

**Objectif.** Avant de construire, une maquette à l’échelle 1 dans le hangar prouve que les produits choisis tiennent : une porte motorisée avec ses fins de course, une portion de tapis à fientes avec son moteur et son racleur, une électrovanne et une buse de trempage, branchées sur le coffret choisi. Le propriétaire commande en confiance, et les plans sont corrigés si la maquette le demande.

**Bloquée par.**

- [Choisir les portes et les dessiner dans les plans](./choix-portes.md) — la porte à essayer est choisie et dessinée dans les plans.
- [Choisir le tapis et le lavage et les dessiner dans les plans](./choix-nettoyage.md) — le tapis, le racleur, l’électrovanne et la buse à essayer sont choisis et dessinés dans les plans.
- [Choisir le coffret technique et le câblage et les dessiner](./choix-coffret.md) — la maquette se branche sur le coffret et l’alimentation choisis.

**Hors périmètre.**

- Le choix des produits → `choix-portes`, `choix-nettoyage` et `choix-coffret`.
- Le logiciel qui pilote les portes → `portes-automatiques`.
- Le programme de nettoyage → `nettoyage-automatique`.
