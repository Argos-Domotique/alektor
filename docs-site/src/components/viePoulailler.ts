/**
 * Deux semaines de vie du poulailler, telles que la vue 3D les anime (ticket #58) :
 * le scénario lu dans les `extras` de la scène glTF (clé `poulailler`, écrite par
 * `plans/alektor/vie_poulailler.py`), et pour un instant donné le jour, l’heure, la
 * lumière, l’ouverture de chaque porte, et les pièces, fientes et gouttes du
 * nettoyage en version courte. Sans three.js : la vue ne fait que dessiner ce que ce
 * module lui dit.
 *
 * Une illustration avec des heures d’exemple, pas le programme du boîtier.
 */
import {mobilesDesTrajets, SEMAINES, type Mobile, type Scenario, type Semaine} from './cycleNettoyage';
import type {Portes} from './situationsPortes';

/** Une Situation des portes (son nom) et la phrase de l’instant. */
type Etat = {situation: string; phrase: string};

/** Un moment d’un jour : ses heures, sa durée jouée (secondes), la lumière à son
 *  début et à sa fin (0 la nuit, 1 le jour), les phases du nettoyage qu’il rejoue. */
export type Moment = Etat & {
  debut: number;
  fin: number;
  duree: number;
  lumiere: [number, number];
  confinement: Etat;
  phases: number[];
};

export type Jour = {semaine: Semaine; jour: string; moments: Moment[]};

/** `lever` : l’heure d’exemple où le jour se lève. */
export type Vie = {avertissement: string; lever: number; jours: Jour[]};

const estUnNombre = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);

function etat(v: any): Etat | null {
  return typeof v?.situation === 'string' && typeof v.phrase === 'string'
    ? {situation: v.situation, phrase: v.phrase}
    : null;
}

function moment(v: any): Moment[] {
  const normal = etat(v);
  const confinement = etat(v?.confinement);
  if (!normal || !confinement || !Array.isArray(v.lumiere) || v.lumiere.length !== 2) return [];
  if (![v.debut_h, v.fin_h, v.duree_s, ...v.lumiere].every(estUnNombre) || v.duree_s <= 0) return [];
  return [
    {
      ...normal,
      confinement,
      debut: v.debut_h,
      fin: v.fin_h,
      duree: v.duree_s,
      lumiere: [v.lumiere[0], v.lumiere[1]],
      phases: Array.isArray(v.phases) ? v.phases.filter(estUnNombre) : [],
    },
  ];
}

/** Le scénario porté par la scène, ou rien si le modèle n’en a pas (le bouton
 *  « Animer le poulailler » n’est alors pas affiché). */
export function vieDeLaScene(userData: Record<string, unknown>): Vie | null {
  const brut = userData?.poulailler as any;
  if (!Array.isArray(brut?.jours) || !estUnNombre(brut.lever_h)) return null;
  const jours = brut.jours.flatMap((j: any): Jour[] => {
    const moments = Array.isArray(j?.moments) ? j.moments.flatMap(moment) : [];
    if (!SEMAINES.includes(j?.semaine) || typeof j.jour !== 'string' || moments.length === 0) return [];
    return [{semaine: j.semaine, jour: j.jour, moments}];
  });
  if (jours.length === 0) return null;
  return {
    avertissement: typeof brut.avertissement === 'string' ? brut.avertissement : '',
    lever: brut.lever_h,
    jours,
  };
}

const dureeDe = (moments: Moment[]) => moments.reduce((s, m) => s + m.duree, 0);

/** La durée jouée des deux semaines, en secondes. */
export function dureeDeLaVie(vie: Vie): number {
  return vie.jours.reduce((s, j) => s + dureeDe(j.moments), 0);
}

/** L’instant joué où le jour d’indice donné se lève : le curseur y mène. */
export function leverDuJour(vie: Vie, indice: number): number {
  const avant = vie.jours.slice(0, indice).reduce((s, j) => s + dureeDe(j.moments), 0);
  return avant + dureeDe(vie.jours[indice].moments.filter((m) => m.fin <= vie.lever));
}

export type InstantDeVie = {
  /** Indice du jour, de 0 à 13. */
  indice: number;
  /** « Semaine paire, mercredi, 8 h : le jour se lève… » */
  phrase: string;
  /** De 0 (nuit) à 1 (jour). */
  lumiere: number;
  /** Par porte : de 0 (fermée) à 1 (ouverte). */
  ouvertures: Map<string, number>;
  /** Les pièces du nettoyage en marche (noms des nœuds du .glb). */
  piecesActives: string[];
  mobiles: Mobile[];
};

/** L’instant `t` (secondes jouées depuis le premier minuit, ramené aux deux
 *  semaines : l’animation tourne en boucle). En confinement, les Parcs restent
 *  fermés. Un vantail glisse pendant tout le moment qui change sa Situation. */
export function instantDeVie(
  vie: Vie,
  nettoyage: Scenario | null,
  portes: Portes,
  t: number,
  confinement: boolean,
): InstantDeVie {
  const suite = vie.jours.flatMap((jour, indice) => jour.moments.map((m) => ({jour, indice, moment: m})));
  const total = dureeDeLaVie(vie);
  let reste = ((t % total) + total) % total;
  let k = 0;
  while (k < suite.length - 1 && reste >= suite[k].moment.duree) {
    reste -= suite[k].moment.duree;
    k++;
  }
  const {jour, indice, moment: m} = suite[k];
  const u = Math.min(1, reste / m.duree);

  const etatDe = (x: Moment): Etat => (confinement ? x.confinement : x);
  const ouvertes = (x: Moment) =>
    portes.situations.find((s) => s.nom === etatDe(x).situation)?.ouvertes ?? [];
  const avant = ouvertes(suite[(k + suite.length - 1) % suite.length].moment);
  const apres = ouvertes(m);
  const ouvertures = new Map(
    portes.vantaux.map(({porte}): [string, number] => {
      const [de, a] = [avant, apres].map((o) => (o.includes(porte) ? 1 : 0));
      return [porte, de + (a - de) * u];
    }),
  );

  const phases = nettoyage?.phases.filter((p) => m.phases.includes(p.numero)) ?? [];
  const variantes = phases.flatMap((p) => p.selonLaSemaine[jour.semaine] ?? []);
  return {
    indice,
    phrase: `Semaine ${jour.semaine}, ${jour.jour}, ${heure(m, u)} : ${etatDe(m).phrase}`,
    lumiere: m.lumiere[0] + (m.lumiere[1] - m.lumiere[0]) * u,
    ouvertures,
    piecesActives: [...phases, ...variantes].flatMap((p) => p.pieces),
    mobiles: mobilesDesTrajets([...phases, ...variantes].flatMap((p) => p.trajets), reste, m.duree),
  };
}

/** 8,5 → « 8 h 30 » : l’heure où commence un moment court, l’heure qui passe
 *  (entière) pendant un long. */
function heure({debut, fin}: Moment, u: number): string {
  const h = fin - debut <= 1 ? debut : Math.max(debut, Math.floor(debut + (fin - debut) * u));
  const minutes = Math.round((h % 1) * 60);
  return minutes === 0 ? `${h} h` : `${Math.floor(h)} h ${minutes}`;
}
