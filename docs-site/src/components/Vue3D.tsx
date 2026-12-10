import {useEffect, useRef, useState, type ReactNode} from 'react';
import BrowserOnly from '@docusaurus/BrowserOnly';
import useBaseUrl from '@docusaurus/useBaseUrl';

import styles from './vue3D.module.css';

type Props = {
  /** Chemin du glTF binaire sous static/, ex. « /plans/abri-preau.glb ». */
  src: string;
};

// nom : celui du nœud three.js, unique ; libelle : celui du glTF, avec ses
// espaces (le chargeur les remplace par « _ » dans le nom du nœud).
type Groupe = {nom: string; libelle: string; visible: boolean};

/**
 * Vue 3D à faire tourner (glisser), zoomer (molette) et déplacer (clic droit).
 * Chaque nœud racine du glTF est un groupe (Châssis, Pieux, Réservations…)
 * que l’on affiche ou masque.
 */
function Visionneuse({src}: Props): ReactNode {
  const canevas = useRef<HTMLCanvasElement>(null);
  const racines = useRef(new Map<string, {visible: boolean}>());
  const rendre = useRef<() => void>(() => {});
  const [groupes, setGroupes] = useState<Groupe[]>([]);
  const [etat, setEtat] = useState<string | null>('Chargement de la vue 3D…');

  useEffect(() => {
    const element = canevas.current;
    if (!element) return undefined;
    let abandon = false;
    let nettoyer = () => {};

    (async () => {
      const THREE = await import('three');
      const {OrbitControls} = await import('three/examples/jsm/controls/OrbitControls.js');
      const {GLTFLoader} = await import('three/examples/jsm/loaders/GLTFLoader.js');
      if (abandon) return;

      const renderer = new THREE.WebGLRenderer({canvas: element, antialias: true});
      renderer.setPixelRatio(window.devicePixelRatio);
      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0xeef1f4);
      const camera = new THREE.PerspectiveCamera(40, 1, 0.05, 200);
      scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7f70, 2.2));
      const soleil = new THREE.DirectionalLight(0xffffff, 2);
      soleil.position.set(6, 10, 8);
      scene.add(soleil);

      // Le terrain naturel (z = 0), translucide : les pieux passent dessous.
      const sol = new THREE.Mesh(
        new THREE.PlaneGeometry(30, 30),
        new THREE.MeshStandardMaterial({
          color: 0x7a9a5a,
          transparent: true,
          opacity: 0.35,
          side: THREE.DoubleSide,
          depthWrite: false,
        }),
      );
      sol.rotation.x = -Math.PI / 2;
      scene.add(sol);

      const controles = new OrbitControls(camera, element);
      const dessiner = () => renderer.render(scene, camera);
      rendre.current = dessiner;
      controles.addEventListener('change', dessiner);

      const ajuster = () => {
        const {clientWidth: l, clientHeight: h} = element;
        renderer.setSize(l, h, false);
        camera.aspect = l / h;
        camera.updateProjectionMatrix();
        dessiner();
      };
      const observateur = new ResizeObserver(ajuster);
      observateur.observe(element);

      nettoyer = () => {
        observateur.disconnect();
        controles.dispose();
        renderer.dispose();
      };

      try {
        const gltf = await new GLTFLoader().loadAsync(src);
        if (abandon) return;
        scene.add(gltf.scene);
        racines.current = new Map(gltf.scene.children.map((n) => [n.name, n]));
        const libelle = (n: {name: string}) => {
          const indice = gltf.parser.associations.get(n as never)?.nodes;
          return (indice !== undefined && gltf.parser.json.nodes?.[indice]?.name) || n.name;
        };
        setGroupes(
          gltf.scene.children.map((n) => ({nom: n.name, libelle: libelle(n), visible: true})),
        );

        const boite = new THREE.Box3().setFromObject(gltf.scene);
        const centre = boite.getCenter(new THREE.Vector3());
        const rayon = boite.getSize(new THREE.Vector3()).length();
        sol.position.x = centre.x;
        sol.position.z = centre.z;
        controles.target.copy(centre);
        camera.position.set(centre.x - rayon, centre.y + rayon * 0.6, centre.z + rayon * 1.2);
        controles.update();
        setEtat(null);
        ajuster();
      } catch {
        if (!abandon) setEtat('La vue 3D n’a pas pu être chargée.');
      }
    })();

    return () => {
      abandon = true;
      nettoyer();
    };
  }, [src]);

  const basculer = (nom: string) => {
    setGroupes((avant) =>
      avant.map((g) => {
        if (g.nom !== nom) return g;
        const noeud = racines.current.get(nom);
        if (noeud) noeud.visible = !g.visible;
        return {...g, visible: !g.visible};
      }),
    );
    requestAnimationFrame(() => rendre.current());
  };

  return (
    <div className={styles.cadre}>
      <canvas ref={canevas} className={styles.canevas} />
      {groupes.length > 0 && (
        <fieldset className={styles.groupes}>
          {groupes.map((g) => (
            <label key={g.nom}>
              <input type="checkbox" checked={g.visible} onChange={() => basculer(g.nom)} />
              {g.libelle}
            </label>
          ))}
        </fieldset>
      )}
      {etat && <div className={styles.etat}>{etat}</div>}
    </div>
  );
}

export default function Vue3D({src}: Props): ReactNode {
  const url = useBaseUrl(src);
  return (
    <BrowserOnly fallback={<div className={styles.cadre} />}>
      {() => <Visionneuse src={url} />}
    </BrowserOnly>
  );
}
