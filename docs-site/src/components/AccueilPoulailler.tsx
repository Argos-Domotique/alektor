/**
 * L’accueil du site en 3D, sur le modèle de celui de Thyra :
 *
 * - `AnimationPoulailler` : le poulailler se monte en boucle, des pieux aux
 *   accès, dans l’ordre des étapes de montage du modèle (extras de la scène).
 *   Elle s’arrête quand l’onglet est caché, quand elle sort de l’écran ou sur
 *   le bouton pause ; avec « réduire les animations », le poulailler est
 *   montré fini et le bouton la lance.
 * - `VuePoulailler` : le poulailler fini, à tourner et à zoomer.
 *
 * Les deux partagent un seul contexte WebGL (`renduPartage`) et un seul
 * chargement du .glb, dont les quelque mille pièces sont réunies en un maillage
 * par étape et par matériau : l’animation reste fluide.
 */
import {useEffect, useRef, useState, type ReactNode} from 'react';
import BrowserOnly from '@docusaurus/BrowserOnly';
import useBaseUrl from '@docusaurus/useBaseUrl';
import type {BufferGeometry, Group, Material, Mesh, PerspectiveCamera, Scene, Vector3} from 'three';

import {etapeDeLaPiece, etapesDeLaScene} from './etapesMontage';
import styles from './accueilPoulailler.module.css';
import {GROUPE_RESERVATIONS} from './groupes';
import {rendreSur, renduPartage, vuesMontees, type RenduPartage} from './renduPartage';
import {chargerGlbUneFois} from './scene3D';

type Lot = {etape: number; geometrie: BufferGeometry; materiau: Material};
type Maison = {lots: Lot[]; noms: string[]; centre: Vector3; rayon: number};

const maisons = new Map<string, Promise<Maison>>();

/** Les pièces du modèle (sans les Réservations), réunies par étape et matériau. */
function lireMaison(url: string): Promise<Maison> {
  let promesse = maisons.get(url);
  if (!promesse) {
    promesse = (async () => {
      const [{THREE}, gltf, {mergeGeometries}] = await Promise.all([
        renduPartage(),
        chargerGlbUneFois(url),
        import('three/examples/jsm/utils/BufferGeometryUtils.js'),
      ]);
      gltf.scene.updateMatrixWorld(true);
      const etapes = etapesDeLaScene(gltf.scene.userData);
      const paquets = new Map<string, {etape: number; materiau: Material; geometries: BufferGeometry[]}>();
      for (const groupe of gltf.scene.children) {
        if (groupe.name === GROUPE_RESERVATIONS) continue;
        groupe.traverse((n) => {
          const maillage = n as Mesh;
          if (!maillage.isMesh || Array.isArray(maillage.material)) return;
          const etape = etapeDeLaPiece(n.userData) ?? etapes.length;
          const {geometry, material} = maillage;
          const cle = `${etape}|${material.uuid}|${Object.keys(geometry.attributes).sort()}|${!!geometry.index}`;
          let paquet = paquets.get(cle);
          if (!paquet) {
            paquet = {etape, materiau: material, geometries: []};
            paquets.set(cle, paquet);
          }
          paquet.geometries.push(geometry.clone().applyMatrix4(maillage.matrixWorld));
        });
      }
      const lots: Lot[] = [];
      const boite = new THREE.Box3();
      paquets.forEach(({etape, materiau, geometries}) => {
        const geometrie = mergeGeometries(geometries);
        geometries.forEach((g) => g.dispose());
        geometrie.computeBoundingBox();
        if (geometrie.boundingBox) boite.union(geometrie.boundingBox);
        lots.push({etape, geometrie, materiau});
      });
      const sphere = boite.getBoundingSphere(new THREE.Sphere());
      return {lots, noms: etapes.map((e) => e.nom), centre: sphere.center, rayon: sphere.radius};
    })();
    promesse.catch(() => maisons.delete(url));
    maisons.set(url, promesse);
  }
  return promesse;
}

/** Le décor commun : ciel, soleil et ses ombres, pré ; et un groupe par étape. */
function dresser({THREE}: RenduPartage, maison: Maison): {scene: Scene; etapes: Group[]} {
  const {centre, rayon} = maison;
  const scene = new THREE.Scene();
  const ciel = new THREE.Color(0xdfeaf2);
  scene.background = ciel;
  scene.fog = new THREE.Fog(ciel, rayon * 5, rayon * 12);
  scene.environmentIntensity = 0.5;
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7f70, 0.9));
  const soleil = new THREE.DirectionalLight(0xfff0d8, 2.4);
  soleil.castShadow = true;
  soleil.shadow.mapSize.set(2048, 2048);
  soleil.shadow.bias = -0.0005;
  soleil.shadow.normalBias = 0.02;
  soleil.target.position.copy(centre);
  soleil.position.copy(centre).add(new THREE.Vector3(-0.7, 1.1, 0.8).multiplyScalar(rayon * 2));
  const ombre = soleil.shadow.camera;
  ombre.left = ombre.bottom = -rayon * 1.3;
  ombre.right = ombre.top = rayon * 1.3;
  ombre.near = 0.1;
  ombre.far = rayon * 6;
  const pre = new THREE.Mesh(
    new THREE.CircleGeometry(rayon * 14, 48),
    new THREE.MeshStandardMaterial({color: 0x64804a, roughness: 1}),
  );
  pre.rotation.x = -Math.PI / 2;
  pre.position.set(centre.x, 0, centre.z);
  pre.receiveShadow = true;
  scene.add(soleil, soleil.target, pre);

  const etapes = maison.noms.map(() => new THREE.Group());
  for (const {etape, geometrie, materiau} of maison.lots) {
    const maillage = new THREE.Mesh(geometrie, materiau);
    maillage.castShadow = true;
    maillage.receiveShadow = true;
    etapes[etape - 1]?.add(maillage);
  }
  scene.add(...etapes);
  return {scene, etapes};
}

/** Recule la caméra pour que tout le poulailler tienne dans la vue. */
function placer(camera: PerspectiveCamera, {centre, rayon}: Maison, aspect: number, direction: Vector3) {
  const demiV = (camera.fov * Math.PI) / 360;
  const demiH = Math.atan(Math.tan(demiV) * aspect);
  const recul = (rayon / Math.sin(Math.min(demiV, demiH))) * 0.66;
  camera.position.copy(centre).addScaledVector(direction.normalize(), recul);
  camera.lookAt(centre);
}

// Le cycle, en secondes : chaque étape se pose, puis le poulailler fini reste.
const PAR_ETAPE = 0.95;
const FINI = 5;
const CHUTE = 0.9; // m : d’où descend ce qu’une étape pose

function Animation({url}: {url: string}): ReactNode {
  const canevas = useRef<HTMLCanvasElement>(null);
  const reduire = useRef(window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const [lecture, setLecture] = useState(!reduire.current);
  const [etat, setEtat] = useState<string | null>('Chargement du poulailler…');
  const [etape, setEtape] = useState('');
  const commande = useRef<(enLecture: boolean) => void>(() => {});

  useEffect(() => {
    const element = canevas.current;
    const contexte = element?.getContext('2d');
    if (!element || !contexte) return undefined;
    let abandon = false;
    let nettoyer = () => {};

    (async () => {
      try {
        const [partage, maison] = await Promise.all([renduPartage(), lireMaison(url)]);
        if (abandon) return;
        const {THREE} = partage;
        const {scene, etapes} = dresser(partage, maison);
        const camera = new THREE.PerspectiveCamera(30, 1, 0.1, maison.rayon * 40);
        const montage = etapes.length * PAR_ETAPE;
        const cycle = montage + FINI;

        let enLecture = !reduire.current;
        let visible = true;
        // À l’arrêt sans avoir tourné : le poulailler fini.
        let temps = enLecture ? 0 : montage;
        let precedent: number | null = null;
        let image = 0;

        const dessiner = () => {
          const t = temps % cycle;
          etapes.forEach((groupe, i) => {
            const part = Math.min(1, Math.max(0, (t - i * PAR_ETAPE) / (PAR_ETAPE * 0.8)));
            groupe.visible = part > 0;
            groupe.position.y = CHUTE * (1 - part) ** 3;
          });
          const courante = Math.min(etapes.length - 1, Math.floor(t / PAR_ETAPE));
          setEtape(t >= montage ? '' : `${courante + 1}. ${maison.noms[courante]}`);
          // Un lent va-et-vient autour du préau et du pignon technique.
          const angle = -0.65 + 0.35 * Math.sin((temps / cycle) * 2 * Math.PI);
          const aspect = element.clientWidth / (element.clientHeight || 1);
          placer(camera, maison, aspect, new THREE.Vector3(Math.sin(angle), 0.36, Math.cos(angle)));
          rendreSur(partage, element, contexte, scene, camera, 1.5);
        };
        const tourne = () => enLecture && visible && !document.hidden;
        const boucle = (maintenant: number) => {
          image = 0;
          if (!tourne()) {
            precedent = null;
            return;
          }
          if (precedent !== null) temps += Math.min((maintenant - precedent) / 1000, 0.1);
          precedent = maintenant;
          dessiner();
          image = requestAnimationFrame(boucle);
        };
        const relancer = () => {
          precedent = null;
          if (tourne() && !image) image = requestAnimationFrame(boucle);
        };
        commande.current = (lire) => {
          // Relancée depuis le poulailler fini, elle repart des pieux.
          if (lire && !enLecture && temps % cycle >= montage) temps = 0;
          enLecture = lire;
          relancer();
        };
        document.addEventListener('visibilitychange', relancer);
        const surEcran = new IntersectionObserver(([entree]) => {
          visible = entree.isIntersecting;
          relancer();
        });
        surEcran.observe(element);
        const surTaille = new ResizeObserver(dessiner);
        surTaille.observe(element);
        vuesMontees.add(dessiner);
        nettoyer = () => {
          if (image) cancelAnimationFrame(image);
          vuesMontees.delete(dessiner);
          document.removeEventListener('visibilitychange', relancer);
          surEcran.disconnect();
          surTaille.disconnect();
          scene.clear();
        };
        dessiner();
        setEtat(null);
        relancer();
      } catch (erreur) {
        console.error('Animation de l’accueil :', erreur);
        if (!abandon) setEtat('L’animation n’a pas pu être chargée.');
      }
    })();

    return () => {
      abandon = true;
      commande.current = () => {};
      nettoyer();
    };
  }, [url]);

  useEffect(() => {
    commande.current(lecture);
  }, [lecture]);

  return (
    <div className={styles.animation}>
      <canvas
        ref={canevas}
        className={`${styles.canevas} ${etat ? '' : styles.pret}`}
        role="img"
        aria-label="Le poulailler se monte étape par étape, des pieux aux accès."
      />
      {etat && <div className={styles.etat}>{etat}</div>}
      {!etat && etape && <p className={styles.aide}>{etape}</p>}
      {!etat && (
        <button type="button" className={styles.bouton} onClick={() => setLecture((l) => !l)}>
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path d={lecture ? 'M4 3h3v10H4zM9 3h3v10H9z' : 'M5 3l8 5-8 5z'} fill="currentColor" />
          </svg>
          {lecture ? 'Pause' : 'Lecture'}
        </button>
      )}
    </div>
  );
}

function Vue({url}: {url: string}): ReactNode {
  const canevas = useRef<HTMLCanvasElement>(null);
  const [etat, setEtat] = useState<string | null>('Chargement de la vue 3D…');
  const recentrer = useRef<() => void>(() => {});

  useEffect(() => {
    const element = canevas.current;
    const contexte = element?.getContext('2d');
    if (!element || !contexte) return undefined;
    let abandon = false;
    let nettoyer = () => {};

    (async () => {
      try {
        const [partage, maison] = await Promise.all([renduPartage(), lireMaison(url)]);
        const {OrbitControls} = await import('three/examples/jsm/controls/OrbitControls.js');
        if (abandon) return;
        const {THREE} = partage;
        const {scene} = dresser(partage, maison);
        const camera = new THREE.PerspectiveCamera(30, 1, 0.1, maison.rayon * 40);
        const aspect = element.clientWidth / (element.clientHeight || 1);
        placer(camera, maison, aspect, new THREE.Vector3(0.75, 0.45, 1));
        const controles = new OrbitControls(camera, element);
        controles.target.copy(maison.centre);
        controles.minDistance = maison.rayon * 0.3;
        controles.maxDistance = maison.rayon * 6;
        controles.maxPolarAngle = Math.PI / 2 - 0.02; // pas sous le pré
        controles.update();
        controles.saveState();
        // La molette ne zoome qu’une fois la vue prise en main : sinon elle
        // fait défiler la page.
        controles.enableZoom = false;
        const prendre = () => {
          controles.enableZoom = true;
        };
        const lacher = () => {
          controles.enableZoom = false;
        };
        element.addEventListener('pointerdown', prendre);
        element.addEventListener('pointerleave', lacher);
        const dessiner = () => rendreSur(partage, element, contexte, scene, camera);
        controles.addEventListener('change', dessiner);
        recentrer.current = () => {
          controles.reset();
          dessiner();
        };
        const surTaille = new ResizeObserver(dessiner);
        surTaille.observe(element);
        vuesMontees.add(dessiner);
        nettoyer = () => {
          vuesMontees.delete(dessiner);
          surTaille.disconnect();
          element.removeEventListener('pointerdown', prendre);
          element.removeEventListener('pointerleave', lacher);
          controles.dispose();
          scene.clear();
        };
        setEtat(null);
        dessiner();
      } catch (erreur) {
        console.error('Vue de l’accueil :', erreur);
        if (!abandon) setEtat('La vue 3D n’a pas pu être chargée.');
      }
    })();

    return () => {
      abandon = true;
      nettoyer();
    };
  }, [url]);

  return (
    <div className={styles.vue}>
      <canvas
        ref={canevas}
        className={`${styles.canevas} ${etat ? '' : styles.pret}`}
        role="img"
        aria-label="Vue 3D du poulailler. Glisser pour le tourner ; cliquer puis molette, ou pincer, pour zoomer."
      />
      {etat && <div className={styles.etat}>{etat}</div>}
      {!etat && (
        <>
          <p className={styles.aide}>Glisser pour tourner · cliquer puis molette, ou pincer, pour zoomer</p>
          <button type="button" className={styles.bouton} onClick={() => recentrer.current()}>
            Recentrer
          </button>
        </>
      )}
    </div>
  );
}

type Props = {
  /** Le .glb du poulailler sous static/. */
  src: string;
};

/** Le poulailler qui se monte en boucle, étape par étape. */
export function AnimationPoulailler({src}: Props): ReactNode {
  const url = useBaseUrl(src);
  return (
    <BrowserOnly fallback={<div className={styles.animation} />}>{() => <Animation url={url} />}</BrowserOnly>
  );
}

/** Le poulailler fini, à tourner et à zoomer. */
export function VuePoulailler({src}: Props): ReactNode {
  const url = useBaseUrl(src);
  return <BrowserOnly fallback={<div className={styles.vue} />}>{() => <Vue url={url} />}</BrowserOnly>;
}
