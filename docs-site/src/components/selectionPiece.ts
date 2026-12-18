/**
 * Sélection d’une pièce dans la vue 3D : quelle pièce un clic touche, et ce
 * que son panneau en affiche. Sans three.js : on ne manipule que la forme des
 * objets (parent, visible, userData), ce qui garde cette logique lisible.
 */

/** Les données d’une pièce, portées par les `extras` de son nœud glTF
 *  (le chargeur les recopie dans `userData`). */
export type DonneesPiece = {
  nom: string;
  designation: string;
  section: string;
  materiau: string;
  longueur_mm: number;
  identiques: number;
  /** Référence de la liste chiffrée d’une quincaillerie dessinée, qui mène à
   *  sa fiche du catalogue ; vide pour toute autre pièce (et pour une ferrure
   *  vendue avec sa pièce, jamais chiffrée à part). */
  reference: string;
  /** Où est le détail d’une pièce achetée avec un produit (une pièce d’une
   *  porte Thyra : la page de cette porte) ; vide pour toute autre pièce. */
  lien: string;
};

type Noeud = {
  visible: boolean;
  parent: Noeud | null;
  userData: Record<string, unknown>;
};

/** Le nœud de la pièce qui porte l’objet touché (lui-même, ou un ancêtre). */
function noeudPiece<N extends Noeud>(objet: N): N | null {
  for (let n: Noeud | null = objet; n; n = n.parent) {
    if (typeof n.userData?.nom === 'string') return n as N;
  }
  return null;
}

/** Visible à l’écran : lui et tous ses ancêtres le sont (un groupe masqué
 *  masque ses pièces, mais le lancer de rayon de three.js les touche quand
 *  même). */
export function affiche(objet: Noeud): boolean {
  for (let n: Noeud | null = objet; n; n = n.parent) {
    if (!n.visible) return false;
  }
  return true;
}

/** La pièce touchée par un clic : la plus proche des intersections (déjà
 *  triées par distance) qui est affichée et porte des données ; aucune sinon. */
export function pieceTouchee<N extends Noeud>(touches: readonly {object: N}[]): N | null {
  for (const {object} of touches) {
    if (!affiche(object)) continue;
    const piece = noeudPiece(object);
    if (piece) return piece;
  }
  return null;
}

/** Les données d’une pièce lues dans son `userData`, ou rien s’il en manque. */
export function donneesPiece(userData: Record<string, unknown>): DonneesPiece | null {
  const {nom, designation, section, materiau, longueur_mm, identiques, reference, lien} = userData;
  if (typeof nom !== 'string' || typeof designation !== 'string') return null;
  return {
    nom,
    designation,
    section: typeof section === 'string' ? section : '',
    materiau: typeof materiau === 'string' ? materiau : '',
    longueur_mm: typeof longueur_mm === 'number' ? longueur_mm : 0,
    identiques: typeof identiques === 'number' ? identiques : 1,
    reference: typeof reference === 'string' ? reference : '',
    lien: typeof lien === 'string' ? lien : '',
  };
}

/** « 1 des 6 identiques », ou « Pièce unique ». */
export function quantite(identiques: number): string {
  return identiques > 1 ? `1 des ${identiques} identiques` : 'Pièce unique';
}

/** « 2 418 mm », avec l’espace des milliers à la française. */
export function longueur(mm: number): string {
  return `${new Intl.NumberFormat('fr-FR').format(mm)} mm`;
}

/** Un clic, et non un glisser pour faire tourner la vue : le pointeur a bougé
 *  de moins de quelques pixels entre l’appui et le relâchement. */
export function estUnClic(
  appui: {x: number; y: number},
  relache: {x: number; y: number},
  tolerance = 4,
): boolean {
  return Math.hypot(relache.x - appui.x, relache.y - appui.y) <= tolerance;
}
