/**
 * Les groupes de la vue 3D (les nœuds racines du .glb) et leur case à
 * l’ouverture. Sans three.js.
 */

/** Le nom du groupe des Réservations (reservations.GROUPE). */
export const GROUPE_RESERVATIONS = 'Réservations';

/**
 * Coché à l’ouverture de la vue ? Tous les groupes, sauf les Réservations :
 * leurs blocs colorés encombrent la vue et les étapes de montage alors qu’ils
 * ne se montent pas (ticket #23). Leur case les affiche.
 */
export function visibleAOuverture(groupe: string): boolean {
  return groupe !== GROUPE_RESERVATIONS;
}

/**
 * L’élément du Lavage qui ne porte que le coffret de la nourrice
 * (nettoyage.ELEMENTS_LAVAGE, ticket #41) : sa case « Ouvrir » le rend
 * transparent pour montrer le réducteur, le manomètre, les vannes et la purge.
 */
export const ELEMENT_COFFRET = 'Coffret de la nourrice';

/** Un élément d’un groupe, dans le .glb : un nœud sans données de pièce
 *  (le Lavage a ses pièces sous un nœud par élément). */
export function estUnElement(n: {userData?: Record<string, unknown>}): boolean {
  return typeof n.userData?.nom !== 'string';
}
