/**
 * Ce que la vue d’ensemble (Vue3D) et la vue du catalogue
 * (CatalogueQuincaillerie) partagent : la scène three.js éclairée, la caméra,
 * les contrôles (glisser pour tourner, molette pour zoomer, clic droit pour
 * déplacer), le rendu à la demande qui suit la taille du canevas, le chargement
 * d’un .glb et le cadrage d’un objet. three.js n’est importé qu’à l’appel :
 * le rendu côté serveur de Docusaurus n’en voit rien.
 */
import type {HemisphereLight, Object3D, PerspectiveCamera, Scene, Texture, WebGLRenderer} from 'three';
import type {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import type {GLTF} from 'three/examples/jsm/loaders/GLTFLoader.js';

export type Scene3D = {
  THREE: typeof import('three');
  renderer: WebGLRenderer;
  scene: Scene;
  camera: PerspectiveCamera;
  controles: OrbitControls;
  /** La lumière du ciel et du sol. */
  ciel: HemisphereLight;
  /** Rend une image (la scène ne se redessine qu’à la demande). */
  dessiner: () => void;
  /** Recale le rendu et la caméra sur la taille du canevas, puis dessine. */
  ajuster: () => void;
  /** Libère le rendu, les contrôles et l’observateur de taille. */
  nettoyer: () => void;
};

/** Une scène sur le canevas : fond clair, lumière d’environnement douce (une
 *  pièce neutre floutée éclaire chaque face et donne un reflet aux métaux :
 *  sans elle, l’acier sort noir) et ciel/sol, caméra et contrôles. */
export async function ouvrirScene(element: HTMLCanvasElement): Promise<Scene3D> {
  const THREE = await import('three');
  const {OrbitControls} = await import('three/examples/jsm/controls/OrbitControls.js');
  const {RoomEnvironment} = await import('three/examples/jsm/environments/RoomEnvironment.js');

  const renderer = new THREE.WebGLRenderer({canvas: element, antialias: true});
  renderer.setPixelRatio(window.devicePixelRatio);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xe4edf4);
  const camera = new THREE.PerspectiveCamera(40, 1, 0.005, 200);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const environnement: Texture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  pmrem.dispose();
  scene.environment = environnement;
  scene.environmentIntensity = 0.6;
  const ciel = new THREE.HemisphereLight(0xffffff, 0x8a7f70, 1.2);
  scene.add(ciel);

  const controles = new OrbitControls(camera, element);
  const dessiner = () => renderer.render(scene, camera);
  controles.addEventListener('change', dessiner);

  const ajuster = () => {
    const {clientWidth: l, clientHeight: h} = element;
    if (l === 0 || h === 0) return;
    renderer.setSize(l, h, false);
    camera.aspect = l / h;
    camera.updateProjectionMatrix();
    dessiner();
  };
  const observateur = new ResizeObserver(ajuster);
  observateur.observe(element);

  const nettoyer = () => {
    observateur.disconnect();
    controles.dispose();
    environnement.dispose();
    renderer.dispose();
  };
  return {THREE, renderer, scene, camera, controles, ciel, dessiner, ajuster, nettoyer};
}

/** Un glTF binaire (.glb), lu par le chargeur de three.js. */
export async function chargerGlb(src: string): Promise<GLTF> {
  const {GLTFLoader} = await import('three/examples/jsm/loaders/GLTFLoader.js');
  return new GLTFLoader().loadAsync(src);
}

// Un .glb n’est lu qu’une fois par page, quelle que soit la vue qui le
// demande : les vues en copient les nœuds sans toucher au fichier chargé.
const fichiers = new Map<string, Promise<GLTF>>();

/** Le .glb lu une seule fois par page (relu après un échec). */
export function chargerGlbUneFois(url: string): Promise<GLTF> {
  let promesse = fichiers.get(url);
  if (!promesse) {
    promesse = chargerGlb(url);
    promesse.catch(() => fichiers.delete(url));
    fichiers.set(url, promesse);
  }
  return promesse;
}

/** Vise le centre de l’objet (ou des objets) et recule la caméra de `recul` fois sa taille
 *  dans la direction donnée (depuis le centre). Rend le centre et la taille
 *  (diagonale de la boîte englobante). */
export function cadrer(
  {THREE, camera, controles}: Scene3D,
  objet: Object3D | Object3D[],
  direction: [number, number, number],
  recul = 1,
): {centre: InstanceType<typeof THREE.Vector3>; taille: number} {
  const boite = new THREE.Box3();
  for (const o of [objet].flat()) boite.expandByObject(o);
  const centre = boite.getCenter(new THREE.Vector3());
  const taille = boite.getSize(new THREE.Vector3()).length();
  controles.target.copy(centre);
  camera.position
    .copy(centre)
    .add(new THREE.Vector3(...direction).multiplyScalar(taille * recul));
  camera.near = taille / 100;
  camera.far = taille * 100;
  camera.updateProjectionMatrix();
  controles.update();
  return {centre, taille};
}

/** La première pièce dont les extras glTF conviennent, sa place calculée. */
export function trouverLaPiece(
  scene: Object3D,
  garder: (donnees: Record<string, unknown>) => boolean,
): Object3D | undefined {
  scene.updateMatrixWorld(true);
  const trouvees: Object3D[] = [];
  scene.traverse((n) => {
    if ((n as {isMesh?: boolean}).isMesh && garder(n.userData ?? {})) trouvees.push(n);
  });
  return trouvees[0];
}

/** Une pièce posée comme dans le modèle, avec la quincaillerie dessinée pour elle
 *  (les nœuds voisins dont les extras « fixe » la nomment : charnières,
 *  grenouillères et joint du coffret de la nourrice, qui seul n’est qu’un cube) ;
 *  une pièce d’une porte Thyra amène toute sa porte (extras « kit »).
 *  Des copies, géométrie et matériaux partagés : le fichier chargé reste intact. */
export function copieDeLaPiece(THREE: typeof import('three'), noeud: Object3D): Object3D {
  const groupe = new THREE.Group();
  const {nom, kit} = noeud.userData ?? {};
  const voisins = (noeud.parent?.children ?? []).filter((n) => {
    const fixe: unknown = n.userData?.fixe;
    const avecElle = typeof kit === 'string' && n.userData?.kit === kit;
    return n !== noeud && (avecElle || (Array.isArray(fixe) && fixe.includes(nom)));
  });
  for (const n of [noeud, ...voisins]) {
    const copie = n.clone();
    n.matrixWorld.decompose(copie.position, copie.quaternion, copie.scale);
    groupe.add(copie);
  }
  return groupe;
}
