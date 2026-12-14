/**
 * Le dessin de l’animation du nettoyage dans la vue 3D (ticket #32) : ce que
 * `cycleNettoyage` calcule, posé sur la scène three.js. Au départ, la caméra
 * se place sur le pignon technique, murs, bardage, toit et caillebotis
 * deviennent transparents, la console s’estompe, les Réservations sont
 * masquées et toutes les pièces posées ; à chaque image, les pièces actives
 * s’allument, les autres pièces du nettoyage s’estompent (le chemin de l’eau
 * sous la console se voit à travers les bacs), et les fientes et
 * les gouttes prennent leur place. L’arrêt rend la vue d’avant.
 *
 * « Animer le poulailler » (animationPoulailler) s’en sert aussi, avec son cadrage.
 */
import type {Material, Mesh, Object3D} from 'three';

import {estUnElement, GROUPE_RESERVATIONS} from './groupes';
import {GROUPES_TRANSPARENTS, type Instant} from './cycleNettoyage';
import {cadrer, type Scene3D} from './scene3D';

/** Les trois blocs du nettoyage (nettoyage.GROUPES, ticket #37), chacun sa
 *  case dans la vue : leurs pièces s’allument ou s’estompent, et la caméra
 *  les cadre ensemble, depuis le pignon technique (côté x négatifs), un peu
 *  vers l’arrière : le préau, devant la façade, ne cache rien. */
export const GROUPES_NETTOYAGE = [
  'Tapis et bacs de rétention',
  'Bacs à fientes et filtre',
  'Lavage',
];
const GROUPE_CONSOLE = 'Console du pignon technique';
const DEPUIS_LE_PIGNON: [number, number, number] = [-1, 0.6, -0.6];
const RECUL = 1.05;
const OPACITE = 0.12;
const OPACITE_ESTOMPEE = 0.3;
const RAYON: Record<'fientes' | 'eau', number> = {fientes: 0.035, eau: 0.025};

/** Ce que la caméra cadre au départ, et d’où. */
export type Cadrage = {objets: Object3D[]; direction: [number, number, number]; recul: number};

export type AnimationNettoyage = {
  /** Sans cadrage, le pignon technique. */
  demarrer: (cadrage?: Cadrage) => void;
  /** Sans pièce active, les pièces du nettoyage gardent leur aspect. */
  afficher: (instant: Pick<Instant, 'piecesActives' | 'mobiles'>) => void;
  arreter: () => void;
  liberer: () => void;
};

/**
 * Prépare l’animation sur le modèle chargé. `libelle` rend le nom glTF d’un
 * nœud (celui du scénario, avec ses espaces) ; `etapees` sont les pièces que
 * le curseur des étapes de montage masque ou affiche.
 */
export function preparerAnimation(
  vue: Scene3D,
  modele: Object3D,
  libelle: (n: Object3D) => string,
  etapees: Object3D[],
): AnimationNettoyage {
  const {THREE, scene, camera, controles} = vue;
  const racines = new Map(modele.children.map((n) => [libelle(n), n]));

  // Les maillages de chaque pièce du Nettoyage (les enfants de ses trois
  // groupes, ou de leurs éléments pour le Lavage), par nom glTF.
  const blocs = GROUPES_NETTOYAGE.flatMap((nom) => racines.get(nom) ?? []);
  // Array.from, pas [...iterateur] : Docusaurus compile en mode « loose », où
  // [...x] devient [].concat(x), qui ne déplie ni un itérateur ni un Set.
  const elements = Array.from(racines.values()).flatMap((r) => r.children.filter(estUnElement));
  const pieces = new Map<string, Mesh[]>();
  for (const n of blocs
    .flatMap((b) => b.children)
    .flatMap((n) => (estUnElement(n) ? n.children : [n]))) {
    const maillages: Mesh[] = [];
    n.traverse((m) => {
      if (m instanceof THREE.Mesh) maillages.push(m);
    });
    pieces.set(libelle(n), maillages);
  }

  // Une copie par matériau d’origine : transparente, ou allumée.
  const transparents = new Map<Material, Material>();
  const estompes = new Map<Material, Material>();
  const allumes = new Map<Material, Material>();
  const copie = (cache: Map<Material, Material>, m: Material, regler: (c: Material) => void) => {
    let c = cache.get(m);
    if (!c) {
      c = m.clone();
      regler(c);
      cache.set(m, c);
    }
    return c;
  };
  const rendreTransparent = (c: Material) => {
    c.transparent = true;
    c.opacity = OPACITE;
    c.depthWrite = false;
  };
  const estomper = (c: Material) => {
    c.transparent = true;
    c.opacity = OPACITE_ESTOMPEE;
    c.depthWrite = false;
  };
  const allumer = (c: Material) => {
    if (c instanceof THREE.MeshStandardMaterial) {
      c.emissive = new THREE.Color(0x22a7f0);
      c.emissiveIntensity = 0.7;
    }
  };

  // Ce que l’animation change, pour le rendre à l’arrêt.
  const materiaux = new Map<Mesh, Mesh['material']>();
  const visibles = new Map<Object3D, boolean>();
  let vueAvant: {position: number[]; cible: number[]; near: number; far: number} | null = null;
  let allumees: Set<string> | null = null;

  const mobiles = new THREE.Group();
  mobiles.name = 'Animation du nettoyage';
  const geometrie = new THREE.SphereGeometry(1, 10, 8);
  const teintes = {
    fientes: new THREE.MeshStandardMaterial({color: 0x6b4a2b, roughness: 0.9}),
    eau: new THREE.MeshStandardMaterial({
      color: 0x2f8fe0,
      emissive: 0x1060b0,
      emissiveIntensity: 0.4,
      transparent: true,
      opacity: 0.85,
    }),
  };
  const reserve: Mesh[] = [];

  const changerVisible = (n: Object3D, visible: boolean) => {
    if (!visibles.has(n)) visibles.set(n, n.visible);
    n.visible = visible;
  };
  const changerMateriau = (m: Mesh, materiau: Mesh['material']) => {
    if (!materiaux.has(m)) materiaux.set(m, m.material);
    m.material = materiau;
  };
  const origine = (m: Mesh) => (materiaux.get(m) ?? m.material) as Material;

  const demarrer = (
    cadrage: Cadrage = {objets: blocs, direction: DEPUIS_LE_PIGNON, recul: RECUL},
  ) => {
    vueAvant = {
      position: camera.position.toArray(),
      cible: controles.target.toArray(),
      near: camera.near,
      far: camera.far,
    };
    for (const [nom, racine] of racines) {
      changerVisible(racine, nom !== GROUPE_RESERVATIONS);
    }
    for (const n of elements) changerVisible(n, true);
    for (const n of etapees) changerVisible(n, true);
    const voiler = (nom: string, cache: Map<Material, Material>, regler: (c: Material) => void) =>
      racines.get(nom)?.traverse((m) => {
        if (m instanceof THREE.Mesh && !Array.isArray(m.material)) {
          changerMateriau(m, copie(cache, m.material, regler));
          m.castShadow = false;
        }
      });
    for (const nom of GROUPES_TRANSPARENTS) voiler(nom, transparents, rendreTransparent);
    voiler(GROUPE_CONSOLE, estompes, estomper);
    scene.add(mobiles);
    const {objets, direction, recul} = cadrage;
    if (objets.length > 0) cadrer(vue, objets, direction, recul);
  };

  const afficher: AnimationNettoyage['afficher'] = (instant) => {
    const actives = new Set(instant.piecesActives);
    // Seulement quand la phase (ou la semaine) change.
    if (!allumees || allumees.size !== actives.size || Array.from(actives).some((n) => !allumees?.has(n))) {
      for (const [nom, maillages] of pieces) {
        for (const m of maillages) {
          if (Array.isArray(m.material)) continue;
          const actif = actives.has(nom);
          const propre = origine(m);
          if (actives.size === 0) changerMateriau(m, propre);
          else changerMateriau(m, actif ? copie(allumes, propre, allumer) : copie(estompes, propre, estomper));
          m.castShadow = actif || actives.size === 0;
        }
      }
      allumees = actives;
    }
    instant.mobiles.forEach((mobile, i) => {
      let boule = reserve[i];
      if (!boule) {
        boule = new THREE.Mesh(geometrie, teintes.eau);
        reserve.push(boule);
        mobiles.add(boule);
      }
      boule.visible = true;
      boule.material = teintes[mobile.nature];
      boule.scale.setScalar(RAYON[mobile.nature]);
      boule.position.set(...mobile.position);
    });
    for (let i = instant.mobiles.length; i < reserve.length; i++) reserve[i].visible = false;
  };

  const arreter = () => {
    scene.remove(mobiles);
    for (const [m, materiau] of materiaux) {
      m.material = materiau;
      m.castShadow = true;
    }
    materiaux.clear();
    for (const [n, visible] of visibles) n.visible = visible;
    visibles.clear();
    allumees = null;
    if (vueAvant) {
      camera.position.fromArray(vueAvant.position);
      controles.target.fromArray(vueAvant.cible);
      camera.near = vueAvant.near;
      camera.far = vueAvant.far;
      camera.updateProjectionMatrix();
      controles.update();
      vueAvant = null;
    }
  };

  const liberer = () => {
    arreter();
    for (const cache of [transparents, estompes, allumes]) {
      for (const c of cache.values()) c.dispose();
    }
    geometrie.dispose();
    teintes.fientes.dispose();
    teintes.eau.dispose();
  };

  return {demarrer, afficher, arreter, liberer};
}
