import {useEffect, useRef, useState, type ReactNode} from 'react';
import BrowserOnly from '@docusaurus/BrowserOnly';
import useBaseUrl from '@docusaurus/useBaseUrl';
import type {Object3D} from 'three';

import {rendreSur, renduPartage, vuesMontees} from './renduPartage';
import {chargerGlbUneFois} from './scene3D';
import styles from './vuePiece.module.css';

type Props = {
  /** Chemin du .glb sous static/, ex. « /plans/abri-preau.glb ». */
  src: string;
  /** La pièce à montrer, choisie sur ses extras glTF : la première qui convient. */
  garder: (donnees: Record<string, unknown>) => boolean;
  titre: string;
};

function Vue({url, garder, titre}: Omit<Props, 'src'> & {url: string}): ReactNode {
  const canevas = useRef<HTMLCanvasElement>(null);
  const [etat, setEtat] = useState<string | null>('Chargement…');

  useEffect(() => {
    const element = canevas.current;
    const contexte = element?.getContext('2d');
    if (!element || !contexte) return undefined;
    let abandon = false;
    let nettoyer = () => {};

    (async () => {
      try {
        const [partage, gltf] = await Promise.all([renduPartage(), chargerGlbUneFois(url)]);
        const {OrbitControls} = await import('three/examples/jsm/controls/OrbitControls.js');
        if (abandon) return;
        const {THREE} = partage;
        gltf.scene.updateMatrixWorld(true);
        const trouves: Object3D[] = [];
        gltf.scene.traverse((n) => {
          if ((n as {isMesh?: boolean}).isMesh && garder(n.userData ?? {})) trouves.push(n);
        });
        const noeud = trouves[0];
        if (!noeud) {
          setEtat('Pas de vue 3D pour cette pièce.');
          return;
        }
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0xe4edf4);
        scene.environmentIntensity = 0.6;
        scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7f70, 1.2));
        const soleil = new THREE.DirectionalLight(0xfff4e0, 1.6);
        soleil.position.set(1, 2, 1.5);
        // Une copie (géométrie et matériaux partagés), orientée comme posée.
        const copie = noeud.clone();
        noeud.matrixWorld.decompose(copie.position, copie.quaternion, copie.scale);
        scene.add(soleil, copie);

        // Recul calé sur la sphère qui l’entoure : la pièce reste entière
        // dans la vue quel que soit le sens où on la tourne.
        const camera = new THREE.PerspectiveCamera(35, 1, 0.001, 100);
        const sphere = new THREE.Box3().setFromObject(copie).getBoundingSphere(new THREE.Sphere());
        const recul = ((sphere.radius || 0.005) / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2))) * 1.05;
        camera.position
          .copy(sphere.center)
          .addScaledVector(new THREE.Vector3(-0.55, 0.45, 0.75).normalize(), recul);
        camera.near = recul / 100;
        camera.far = recul * 100;

        // Tourner seulement : la molette fait défiler la page, pas la vue.
        const controles = new OrbitControls(camera, element);
        controles.enableZoom = false;
        controles.enablePan = false;
        controles.target.copy(sphere.center);
        controles.update();

        const dessiner = () => rendreSur(partage, element, contexte, scene, camera);
        controles.addEventListener('change', dessiner);
        const observateur = new ResizeObserver(dessiner);
        observateur.observe(element);
        vuesMontees.add(dessiner);
        nettoyer = () => {
          vuesMontees.delete(dessiner);
          observateur.disconnect();
          controles.dispose();
          scene.clear();
        };
        setEtat(null);
        dessiner();
      } catch (erreur) {
        console.error('Vue de la pièce :', erreur);
        if (!abandon) setEtat('La vue 3D n’a pas pu être chargée.');
      }
    })();

    return () => {
      abandon = true;
      nettoyer();
    };
    // garder suit la pièce : la vue se remonte (key) pour une autre pièce.
  }, [url]);

  return (
    <div className={styles.cadre}>
      <canvas
        ref={canevas}
        className={styles.canevas}
        role="img"
        aria-label={`Vue 3D : ${titre}. Glisser pour la tourner.`}
        title="Glisser pour tourner"
      />
      {etat && <div className={styles.etat}>{etat}</div>}
    </div>
  );
}

/** Une pièce (ou une quincaillerie) seule en 3D, dans une petite vue qui se
 *  tourne à la souris. Rien ne tourne seul. */
export default function VuePiece({src, ...reste}: Props): ReactNode {
  const url = useBaseUrl(src);
  return (
    <BrowserOnly fallback={<div className={styles.cadre} />}>{() => <Vue url={url} {...reste} />}</BrowserOnly>
  );
}
