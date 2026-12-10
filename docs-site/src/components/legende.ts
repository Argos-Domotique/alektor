/**
 * La légende des couleurs de la vue 3D, lue dans les matériaux du .glb chargé
 * (plans/alektor/export.py) : un matériau « Réservation : <désignation> » par
 * Réservation, et un matériau par matériau réel des pièces, nommé comme lui.
 * Aucune liste recopiée : un matériau ajouté au modèle apparaît ici. Sans three.js.
 */

/** Le préfixe des matériaux des Réservations (export.PREFIXE_RESERVATION). */
export const PREFIXE_RESERVATION = 'Réservation : ';

/** Une pastille : son nom et sa couleur CSS (« #rrggbb », en sRGB). */
export type Teinte = {nom: string; couleur: string};

export type Legende = {reservations: Teinte[]; materiaux: Teinte[]};

/**
 * Les matériaux du modèle triés en Réservations (dans l’ordre du modèle, sans
 * le préfixe) et Matériaux (par ordre alphabétique), chacun une seule fois.
 */
export function legendeDesMateriaux(materiaux: Iterable<{nom: string; couleur: string}>): Legende {
  const vus = new Set<string>();
  const reservations: Teinte[] = [];
  const reels: Teinte[] = [];
  for (const {nom, couleur} of materiaux) {
    if (!nom || vus.has(nom)) continue;
    vus.add(nom);
    if (nom.startsWith(PREFIXE_RESERVATION)) {
      reservations.push({nom: nom.slice(PREFIXE_RESERVATION.length), couleur});
    } else {
      reels.push({nom, couleur});
    }
  }
  reels.sort((a, b) => a.nom.localeCompare(b.nom, 'fr'));
  return {reservations, materiaux: reels};
}
