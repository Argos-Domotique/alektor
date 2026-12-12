/**
 * Un seul contexte WebGL pour toutes les petites vues d’une page (repris du
 * site de Thyra) : les navigateurs en limitent le nombre. Un rendu three.js
 * hors de l’écran dessine la scène d’une vue dans le coin de son tampon (qui
 * ne fait que grandir), puis l’image est recopiée sur le canevas 2D de la vue.
 */
import type {PerspectiveCamera, Scene, Texture, WebGLRenderer} from 'three';

export type RenduPartage = {
  THREE: typeof import('three');
  renderer: WebGLRenderer;
  environnement: Texture;
};

/** Les vues montées, à redessiner si le contexte WebGL est perdu puis rendu. */
export const vuesMontees = new Set<() => void>();
let rendu: Promise<RenduPartage> | null = null;

async function eclairage(THREE: typeof import('three'), renderer: WebGLRenderer): Promise<Texture> {
  const {RoomEnvironment} = await import('three/examples/jsm/environments/RoomEnvironment.js');
  const pmrem = new THREE.PMREMGenerator(renderer);
  const texture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  pmrem.dispose();
  return texture;
}

/** Le rendu unique de la page, créé à la première vue. */
export function renduPartage(): Promise<RenduPartage> {
  if (!rendu) {
    rendu = (async () => {
      const THREE = await import('three');
      const canevas = document.createElement('canvas');
      const renderer = new THREE.WebGLRenderer({canvas: canevas, antialias: true});
      renderer.setPixelRatio(1);
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFShadowMap;
      const partage = {THREE, renderer, environnement: await eclairage(THREE, renderer)};
      canevas.addEventListener('webglcontextlost', (e) => e.preventDefault());
      canevas.addEventListener('webglcontextrestored', async () => {
        partage.environnement = await eclairage(THREE, renderer);
        vuesMontees.forEach((dessiner) => dessiner());
      });
      return partage;
    })();
    rendu.catch(() => {
      rendu = null;
    });
  }
  return rendu;
}

/** Rend la scène à la taille du canevas 2D et l’y recopie. Un canevas caché
 *  (taille nulle) ne se dessine pas. */
export function rendreSur(
  {THREE, renderer, environnement}: RenduPartage,
  element: HTMLCanvasElement,
  contexte: CanvasRenderingContext2D,
  scene: Scene,
  camera: PerspectiveCamera,
  ratioMax = 2,
): void {
  const {clientWidth: l, clientHeight: h} = element;
  if (l === 0 || h === 0 || renderer.getContext().isContextLost()) return;
  const ratio = Math.min(window.devicePixelRatio || 1, ratioMax);
  const largeur = Math.round(l * ratio);
  const hauteur = Math.round(h * ratio);
  if (element.width !== largeur || element.height !== hauteur) {
    element.width = largeur;
    element.height = hauteur;
  }
  const tampon = renderer.getSize(new THREE.Vector2());
  if (tampon.x < largeur || tampon.y < hauteur) {
    renderer.setSize(Math.max(tampon.x, largeur), Math.max(tampon.y, hauteur), false);
    renderer.getSize(tampon);
  }
  renderer.setViewport(0, 0, largeur, hauteur);
  renderer.setScissor(0, 0, largeur, hauteur);
  renderer.setScissorTest(true);
  camera.aspect = l / h;
  camera.updateProjectionMatrix();
  scene.environment = environnement;
  renderer.render(scene, camera);
  // Recopié tout de suite, avant que le navigateur n’efface le tampon.
  contexte.drawImage(renderer.domElement, 0, tampon.y - hauteur, largeur, hauteur, 0, 0, largeur, hauteur);
}
