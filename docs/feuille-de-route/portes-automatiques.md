---
sidebar_label: "Portes automatiques"
sidebar_position: 6
---

# Portes automatiques

> Extrait de la feuille de route.

**État.** Bloquée : il reste [Intégrer la porte Thyra dans les plans](./choix-portes.md), [Choisir le coffret technique et le câblage et les dessiner](./choix-coffret.md) et **thyra/firmware-porte**.

**Nom.** `portes-automatiques`

**Type.** mineure

**N° prévu.** **0.1.0**

**Objectif.** Les trois portes (abri → préau, préau → parc A, préau → parc B) s’ouvrent et se ferment seules : l’abri se ferme à la tombée de la nuit et s’ouvre au lever du jour, les parcs s’ouvrent en alternance une semaine sur deux, et un mode confinement garde les poules dans l’abri et le préau. Les règles vivent dans le boîtier du poulailler, qui commande les portes Thyra par leur API, et s’appliquent même sans ArgOS ; une porte bloquée est signalée.

**Bloquée par.**

- [Intégrer la porte Thyra dans les plans](./choix-portes.md) — les portes Thyra et leur API ne sont pas encore dans les plans du poulailler.
- [Choisir le coffret technique et le câblage et les dessiner](./choix-coffret.md) — le boîtier qui porte les règles et l’alimentation des portes ne sont pas encore choisis.
- **thyra/firmware-porte** — la porte ne répond pas encore à son API.

**Hors périmètre.**

- Voir et modifier les portes depuis ArgOS → *Le poulailler dans ArgOS* (Plus tard).
