/**
 * Le dessin de « Animer le poulailler » dans la vue 3D (ticket #58) : ce que
 * `viePoulailler` calcule, posé sur la scène three.js. La lumière et le ciel suivent
 * le jour et la nuit, les vantaux glissent ; murs transparents, pièces du nettoyage
 * en marche, fientes et gouttes viennent de l’animation du nettoyage, la caméra
 * cadrant tout le poulailler. L’arrêt rend la vue d’avant ; la Situation choisie
 * replace ensuite les vantaux (Vue3D).
 */
import type {DirectionalLight, Object3D} from 'three';

import type {AnimationNettoyage} from './animationNettoyage';
import type {Scene3D} from './scene3D';
import type {InstantDeVie} from './viePoulailler';

const CIEL_DE_NUIT = 0x111b2e;
/** La part de chaque lumière qui reste la nuit : on devine encore les portes. */
const NUIT = {soleil: 0, ciel: 0.25, environnement: 0.2};

export type AnimationPoulailler = {
  demarrer: () => void;
  afficher: (instant: InstantDeVie) => void;
  arreter: () => void;
};

export function preparerVie(
  {THREE, scene, ciel}: Scene3D,
  modele: Object3D,
  soleil: DirectionalLight,
  nettoyage: AnimationNettoyage,
  placerLesVantaux: (ouvertures: InstantDeVie['ouvertures']) => void,
): AnimationPoulailler {
  const jour = {
    fond: scene.background,
    soleil: soleil.intensity,
    ciel: ciel.intensity,
    environnement: scene.environmentIntensity,
  };
  const fond = new THREE.Color();
  const [fondDeNuit, fondDeJour] = [new THREE.Color(CIEL_DE_NUIT), new THREE.Color()];
  if (jour.fond instanceof THREE.Color) fondDeJour.copy(jour.fond);

  const eclairer = (lumiere: number) => {
    const part = (nuit: number) => nuit + (1 - nuit) * lumiere;
    soleil.intensity = jour.soleil * part(NUIT.soleil);
    // L’ombre au sol s’efface avec lui.
    soleil.shadow.intensity = lumiere;
    ciel.intensity = jour.ciel * part(NUIT.ciel);
    scene.environmentIntensity = jour.environnement * part(NUIT.environnement);
    scene.background = fond.lerpColors(fondDeNuit, fondDeJour, lumiere);
  };

  return {
    demarrer: () => nettoyage.demarrer({objets: [modele], direction: [-1, 0.6, 1.2], recul: 0.68}),
    afficher: (instant) => {
      eclairer(instant.lumiere);
      placerLesVantaux(instant.ouvertures);
      nettoyage.afficher(instant);
    },
    arreter: () => {
      nettoyage.arreter();
      eclairer(1);
      scene.background = jour.fond;
    },
  };
}
