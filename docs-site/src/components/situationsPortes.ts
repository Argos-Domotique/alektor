/**
 * Les Situations des portes (ticket #57), lues dans les `extras` de la scène
 * glTF (clé `portes`, écrite par `plans/alektor/situations.py`) : les portes
 * ouvertes dans chacune, et pour chaque porte les pièces qui suivent son vantail
 * et leur course. Sans three.js : la vue pose les pièces là où ce module le dit.
 */

type Vecteur = [number, number, number];

/** Une porte : les noms des pièces de son vantail, et leur déplacement de fermé
 *  à ouvert (repère du .glb, mètres). Le modèle dessine la porte fermée. */
export type Vantail = {porte: string; course: Vecteur; pieces: string[]};

/** Une Situation : les portes ouvertes, les autres sont fermées. */
export type Situation = {nom: string; ouvertes: string[]};

export type Portes = {vantaux: Vantail[]; situations: Situation[]};

const noms = (v: unknown): string[] =>
  Array.isArray(v) ? v.filter((n) => typeof n === 'string') : [];

/** Les portes et leurs Situations, ou rien si le modèle n’en a pas (le choix
 *  n’est alors pas affiché). */
export function portesDeLaScene(userData: Record<string, unknown>): Portes | null {
  const brut = userData?.portes as Record<string, unknown> | undefined;
  if (!brut || !Array.isArray(brut.vantaux) || !Array.isArray(brut.situations)) return null;
  const vantaux = brut.vantaux.flatMap((v): Vantail[] => {
    const course: unknown = v?.course;
    if (typeof v?.porte !== 'string' || !Array.isArray(course) || course.length !== 3) return [];
    if (!course.every((c) => typeof c === 'number')) return [];
    return [{porte: v.porte, course: course as Vecteur, pieces: noms(v.pieces)}];
  });
  const situations = brut.situations.flatMap((s): Situation[] =>
    typeof s?.nom === 'string' ? [{nom: s.nom, ouvertes: noms(s.ouvertes)}] : [],
  );
  return vantaux.length > 0 && situations.length > 0 ? {vantaux, situations} : null;
}

/** Le déplacement de chaque pièce de vantail, par nom de pièce : la part de sa
 *  course que dit l’ouverture de sa porte, de 0 (fermée) à 1 (ouverte). */
export function deplacementsPartiels(
  portes: Portes,
  ouverture: (porte: string) => number,
): Map<string, Vecteur> {
  return new Map(
    portes.vantaux.flatMap(({porte, course: [x, y, z], pieces}) => {
      const u = ouverture(porte);
      return pieces.map((nom): [string, Vecteur] => [nom, [x * u, y * u, z * u]]);
    }),
  );
}

/** Le déplacement de chaque pièce de vantail dans la Situation. */
export function deplacements(portes: Portes, {ouvertes}: Situation): Map<string, Vecteur> {
  return deplacementsPartiels(portes, (porte) => (ouvertes.includes(porte) ? 1 : 0));
}

/** « Ouvertes : porte des poules, trappe vers le Parc A. Toute autre porte est fermée. » */
export function phraseDeLaSituation({ouvertes}: Situation): string {
  if (ouvertes.length === 0) return 'Toutes les portes sont fermées.';
  const liste = ouvertes.map((p) => p.charAt(0).toLowerCase() + p.slice(1)).join(', ');
  return ouvertes.length === 1
    ? `Ouverte : ${liste}. Les autres portes sont fermées.`
    : `Ouvertes : ${liste}. Toute autre porte est fermée.`;
}
