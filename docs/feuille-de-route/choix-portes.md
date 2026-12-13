---
sidebar_label: "Intégrer la porte Thyra dans les plans"
sidebar_position: 1
---

# Intégrer la porte Thyra dans les plans

> Extrait de la feuille de route.

**État.** Bloquée : il reste **thyra/conception-porte** (1 sur 2).

**Nom.** `choix-portes`

**Type.** documentation

**N° prévu.** Aucun (pas de Release).

**Objectif.** Le propriétaire voit ses vraies portes dans les plans et dans le prix : la porte automatique Thyra, conçue comme un produit à part entière dans son propre dépôt (mécanique, électronique, boîtier, matériaux, API), est dessinée pour de vrai à la place des Réservations de la porte abri → préau et des trappes vers le Parc A et le Parc B, et entre dans la liste des pièces chiffrée. La façade suit la porte (la fenêtre est remontée si la porte ouverte la masque) ; la place de deux antennes RFID, une de chaque côté de chaque passage, reste réservée.

**Bloquée par.**

- **plans-abri-preau** — les Réservations à remplacer sont dans les plans de l’abri et du préau.
- **thyra/conception-porte** — la porte, ses cotes, ses pièces et son API sont conçues dans le dépôt Thyra.

**Hors périmètre.**

- La conception de la porte, son programme et son essai physique → dépôt Thyra.
- Les règles du poulailler qui commandent les portes → `portes-automatiques`.
- L’alimentation et le câblage des portes depuis le coffret → `choix-coffret`.
- Le lecteur RFID et la logique d’entrée et de sortie des poules → *Suivi individuel par bague RFID* (Plus tard).
