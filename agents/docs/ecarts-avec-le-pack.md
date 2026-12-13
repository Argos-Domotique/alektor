# Écarts avec le pack

Modifications faites dans ce dépôt sur des fichiers qui viennent de `workflow-agents-pack` (skills, hooks, scripts, `agents/docs/`, modèles docs-site). Un `/up` (`update-from-pack.sh`) **écrase** ces fichiers : tant qu’une ligne est **à reporter**, le hook `bloque-up-ecarts-pack` refuse `/up`. Reporter d’abord dans le pack (skill **`remonter-au-pack`**, `/rap`), puis passer le statut à **reporté** (ou **abandonné** si la modification ne doit pas survivre).

Ce qui est propre au projet (skill ou hook absent du pack, valeurs de `agents/roles.yml`, `AGENTS.md`) n’a pas sa place ici : `/up` ne l’écrase pas.

| Date | Sujet | Fichiers du dépôt | Où dans le pack | Statut |
| --- | --- | --- | --- | --- |
| 2026-12-10 | Bandeau d’avancement : le nom du projet est lu dans le titre `# <Nom>` du README au lieu de « BBASS AGENTS IA » écrit en dur | `scripts/avancement-feuille-de-route.mjs`, `scripts/deblocages-feuille-de-route.test.mjs`, copies sous `agents/skills/process/initialise-le-repo/references/scripts/` (et `.claude/`, `.cursor/`) | `skills/process/initialise-le-repo/references/scripts/avancement-feuille-de-route.mjs` | reporté (branche `remontee-alektor-2026-12-11` du pack) |
| 2026-12-10 | Bloqueur d’un autre dépôt (`- **<dépôt>/<nom>** — raison`), levé par une section `## Livré ailleurs` | `scripts/deblocages-feuille-de-route.mjs`, `scripts/deblocages-feuille-de-route.test.mjs`, `docs/dev/feuille-de-route/README.md`, copies sous `agents/skills/process/initialise-le-repo/references/` (et `.claude/`, `.cursor/`) | `skills/process/initialise-le-repo/references/scripts/deblocages-feuille-de-route.mjs`, `references/feuille-de-route/README.md` | reporté (branche `remontee-alektor-2026-12-11` du pack) |
| 2026-12-11 | Couleurs du thème du site : `--bbass-*` renommées `--alektor-*` (ticket #44). Dans le pack, nommer la palette d’un nom neutre (ou remplacé au scaffold) pour qu’un `/up` ne réintroduise pas `bbass` | `docs-site/src/components/*.module.css` (listés dans `docs-site/PACK_OWNED.txt`) | modèles `docs-site/src/components/*.module.css` | à reporter |
