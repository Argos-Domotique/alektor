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
