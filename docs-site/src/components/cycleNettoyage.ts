/**
 * Le cycle du nettoyage, tel que la vue 3D l’anime (ticket #32) : le scénario
 * lu dans les `extras` de la scène glTF (clé `nettoyage`, écrite par
 * `plans/alektor/scenario.py`), le temps compressé, et pour un instant donné
 * la phase, les pièces actives et la position des fientes et des gouttes sur
 * leurs trajets. Sans three.js : la vue ne fait que dessiner ce que ce module
 * lui dit.
 *
 * Une illustration du principe, pas le programme du boîtier.
 */

/** Un point dans le repère du .glb : mètres, y vers le haut. */
export type Point = [number, number, number];

export type Nature = 'fientes' | 'eau';

/** Un trajet de fientes ou d’eau : une polyligne, d’une pièce à une autre. */
export type Trajet = {nature: Nature; de: string; vers: string; points: Point[]};

/** Semaine paire, le Parc A est ouvert : l’eau va au drain du Parc B (et
 *  inversement). */
export type Semaine = 'paire' | 'impaire';
export const SEMAINES: Semaine[] = ['paire', 'impaire'];

/** Ce qui, dans une phase, dépend de la semaine (le drain du parc au repos). */
export type Variante = {parcAuRepos: string; pieces: string[]; trajets: Trajet[]};

export type PhaseNettoyage = {
  numero: number;
  nom: string;
  frequence: string;
  /** Durée réelle, ordre de grandeur. */
  dureeReelle: number;
  phrase: string;
  pieces: string[];
  trajets: Trajet[];
  selonLaSemaine: Partial<Record<Semaine, Variante>>;
};

export type Scenario = {avertissement: string; phases: PhaseNettoyage[]};

/** Les groupes de la vue rendus transparents pendant l’animation : murs
 *  (ossature, isolation et doublage), bardage, toit et plancher (caillebotis).
 *  Noms des nœuds racines du .glb. */
export const GROUPES_TRANSPARENTS = [
  'Ossature',
  'Isolation et doublage',
  'Bardage',
  'Toit',
  'Plancher',
];

/** Le groupe que la caméra cadre pendant l’animation : le pignon technique. */
export const GROUPE_CADRE = 'Console du pignon technique';

/** Les vitesses proposées (1 : le temps compressé de `dureeJouee`). */
export const VITESSES = [0.5, 1, 2, 4];

const texte = (v: unknown) => (typeof v === 'string' ? v : '');
const nombre = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : 0);
const noms = (v: unknown) => (Array.isArray(v) ? v.filter((n) => typeof n === 'string') : []);

function point(v: unknown): Point | null {
  if (!Array.isArray(v) || v.length !== 3 || !v.every((c) => typeof c === 'number')) return null;
  return [v[0], v[1], v[2]];
}

function trajets(v: unknown): Trajet[] {
  if (!Array.isArray(v)) return [];
  return v.flatMap((t) => {
    if (!t || (t.nature !== 'fientes' && t.nature !== 'eau')) return [];
    const points = (Array.isArray(t.points) ? t.points : []).map(point);
    if (points.length < 2 || points.some((p) => p === null)) return [];
    return [{nature: t.nature, de: texte(t.de), vers: texte(t.vers), points: points as Point[]}];
  });
}

/** Le scénario porté par la scène, ou rien si le modèle n’en a pas (le
 *  bouton « Animer le nettoyage » n’est alors pas affiché). */
export function scenarioDeLaScene(userData: Record<string, unknown>): Scenario | null {
  const brut = userData?.nettoyage as Record<string, unknown> | undefined;
  if (!brut || !Array.isArray(brut.phases)) return null;
  const phases = brut.phases
    .filter((p) => p && typeof p.numero === 'number' && typeof p.nom === 'string')
    .map((p): PhaseNettoyage => {
      const selon: Partial<Record<Semaine, Variante>> = {};
      for (const semaine of SEMAINES) {
        const v = p.selon_la_semaine?.[semaine];
        if (v) {
          selon[semaine] = {
            parcAuRepos: texte(v.parc_au_repos),
            pieces: noms(v.pieces),
            trajets: trajets(v.trajets),
          };
        }
      }
      return {
        numero: p.numero,
        nom: p.nom,
        frequence: texte(p.frequence),
        dureeReelle: nombre(p.duree_s),
        phrase: texte(p.phrase),
        pieces: noms(p.pieces),
        trajets: trajets(p.trajets),
        selonLaSemaine: selon,
      };
    })
    .sort((a, b) => a.numero - b.numero);
  if (phases.length === 0) return null;
  return {avertissement: texte(brut.avertissement), phases};
}

/** Le temps compressé : une minute réelle dure une seconde à l’écran, entre
 *  4 et 12 s par phase (≈ 45 s pour tout le cycle à la vitesse 1). */
export function dureeJouee(dureeReelle: number): number {
  return Math.min(12, Math.max(4, dureeReelle / 60));
}

/** La durée jouée du cycle entier, en secondes. */
export function dureeDuCycle(scenario: Scenario): number {
  return scenario.phases.reduce((s, p) => s + dureeJouee(p.dureeReelle), 0);
}

/** L’instant où commence la phase d’indice donné. */
export function debutDePhase(scenario: Scenario, indice: number): number {
  return scenario.phases.slice(0, indice).reduce((s, p) => s + dureeJouee(p.dureeReelle), 0);
}

/** Le point à la fraction `u` (0 à 1) de la longueur de la polyligne. */
export function surLeTrajet(points: Point[], u: number): Point {
  const longueurs = points.slice(1).map((b, i) => distance(points[i], b));
  const total = longueurs.reduce((s, l) => s + l, 0);
  if (total === 0) return [...points[0]];
  let reste = Math.min(1, Math.max(0, u)) * total;
  for (let i = 0; i < longueurs.length; i++) {
    if (reste <= longueurs[i] || i === longueurs.length - 1) {
      const f = longueurs[i] === 0 ? 0 : Math.min(1, reste / longueurs[i]);
      const [a, b] = [points[i], points[i + 1]];
      return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
    }
    reste -= longueurs[i];
  }
  return [...points[points.length - 1]];
}

function distance(a: Point, b: Point): number {
  return Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
}

/** Une fiente ou une goutte, à sa place sur son trajet. */
export type Mobile = {nature: Nature; trajet: number; position: Point};

export type Instant = {
  indice: number;
  phase: PhaseNettoyage;
  /** Avancement dans la phase, de 0 à 1. */
  progression: number;
  /** Les pièces actives (noms des nœuds du .glb) : la phase et sa variante. */
  piecesActives: string[];
  /** Le parc dont le drain reçoit l’eau, pour une phase qui dépend de la semaine. */
  parcAuRepos: string | null;
  trajets: Trajet[];
  mobiles: Mobile[];
};

/** Par trajet : combien de fientes ou de gouttes le parcourent à la suite, et
 *  en combien de secondes jouées chacune le parcourt. Les fientes font un seul
 *  voyage dans la phase ; l’eau coule en filet continu. */
const FLUX: Record<Nature, {nombre: number; periode: (duree: number) => number}> = {
  fientes: {nombre: 4, periode: (duree) => duree * 0.6},
  eau: {nombre: 10, periode: (duree) => Math.min(2.5, duree * 0.5)},
};

/** Les fientes et les gouttes sur leurs trajets, `reste` secondes après le début
 *  d’une phase jouée en `duree` secondes. Elles partent de leur source au début de
 *  la phase : la première aussitôt, les suivantes à intervalles réguliers. */
export function mobilesDesTrajets(trajets: Trajet[], reste: number, duree: number): Mobile[] {
  const mobiles: Mobile[] = [];
  trajets.forEach((trajet, k) => {
    const {nombre: n, periode} = FLUX[trajet.nature];
    const p = periode(duree);
    const ecart = trajet.nature === 'fientes' ? (duree - p) / n : p / n;
    for (let i = 0; i < n; i++) {
      const depuis = reste - i * ecart;
      if (depuis < 0) continue;
      const u = trajet.nature === 'fientes' ? depuis / p : (depuis % p) / p;
      if (u > 1) continue; // la fiente est dans son bac
      mobiles.push({nature: trajet.nature, trajet: k, position: surLeTrajet(trajet.points, u)});
    }
  });
  return mobiles;
}

/** L’instant `t` (secondes jouées depuis le début du cycle, ramené au cycle :
 *  l’animation tourne en boucle) pour la semaine donnée. */
export function instant(scenario: Scenario, t: number, semaine: Semaine): Instant {
  const cycle = dureeDuCycle(scenario);
  let reste = cycle > 0 ? ((t % cycle) + cycle) % cycle : 0;
  let indice = 0;
  while (indice < scenario.phases.length - 1) {
    const d = dureeJouee(scenario.phases[indice].dureeReelle);
    if (reste < d) break;
    reste -= d;
    indice++;
  }
  const phase = scenario.phases[indice];
  const duree = dureeJouee(phase.dureeReelle);
  const variante = phase.selonLaSemaine[semaine];
  const suivis = [...phase.trajets, ...(variante?.trajets ?? [])];
  return {
    indice,
    phase,
    progression: Math.min(1, reste / duree),
    piecesActives: [...phase.pieces, ...(variante?.pieces ?? [])],
    parcAuRepos: variante?.parcAuRepos ?? null,
    trajets: suivis,
    mobiles: mobilesDesTrajets(suivis, reste, duree),
  };
}
