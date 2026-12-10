/**
 * Étapes de montage de la vue 3D : l’ordre du chantier, lu dans les `extras`
 * de la scène glTF (le chargeur les recopie dans `userData`), et le numéro
 * d’étape de chaque pièce, lu dans les `extras` de son nœud. Sans three.js.
 */

/** Une ligne de la liste des pièces d’une étape : des pièces identiques. */
export type LignePieces = {
  designation: string;
  section: string;
  longueur_mm: number;
  quantite: number;
};

export type Etape = {
  numero: number;
  nom: string;
  phrase: string;
  pieces: LignePieces[];
};

const texte = (v: unknown) => (typeof v === 'string' ? v : '');
const nombre = (v: unknown) => (typeof v === 'number' ? v : 0);

/** Les étapes portées par la scène, dans l’ordre du chantier ; aucune si le
 *  modèle n’en a pas (le curseur n’est alors pas affiché). */
export function etapesDeLaScene(userData: Record<string, unknown>): Etape[] {
  const brutes = userData?.etapes;
  if (!Array.isArray(brutes)) return [];
  return brutes
    .filter((e) => e && typeof e.numero === 'number' && typeof e.nom === 'string')
    .map((e) => ({
      numero: e.numero,
      nom: e.nom,
      phrase: texte(e.phrase),
      pieces: (Array.isArray(e.pieces) ? e.pieces : []).map((l: Record<string, unknown>) => ({
        designation: texte(l.designation),
        section: texte(l.section),
        longueur_mm: nombre(l.longueur_mm),
        quantite: nombre(l.quantite),
      })),
    }))
    .sort((a, b) => a.numero - b.numero);
}

/** Le numéro d’étape d’une pièce, ou rien (une Réservation n’en a pas : elle
 *  ne suit que sa case). */
export function etapeDeLaPiece(userData: Record<string, unknown>): number | null {
  const etape = userData?.etape;
  return typeof etape === 'number' ? etape : null;
}

/** Une pièce est posée quand son étape est au plus celle du curseur ; une
 *  pièce sans étape l’est toujours. */
export function posee(userData: Record<string, unknown>, curseur: number): boolean {
  const etape = etapeDeLaPiece(userData);
  return etape === null || etape <= curseur;
}
