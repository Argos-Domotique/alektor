import {useEffect, useRef, useState, type ReactNode} from 'react';
import BrowserOnly from '@docusaurus/BrowserOnly';
import useBaseUrl from '@docusaurus/useBaseUrl';

import {etapesDeLaScene, posee, type Etape} from './etapesMontage';
import {ancreFiche} from './ficheCatalogue';
import {visibleAOuverture} from './groupes';
import {legendeDesMateriaux, type Legende} from './legende';
import {cadrer, chargerGlb, ouvrirScene} from './scene3D';
import {
  affiche,
  donneesPiece,
  estUnClic,
  longueur,
  pieceTouchee,
  quantite,
  type DonneesPiece,
} from './selectionPiece';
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
 * que l’on affiche ou masque ; tous sont affichés à l’ouverture, sauf les
 * Réservations. Un clic sur une pièce la met en surbrillance et
 * ouvre son panneau (données lues dans les extras de son nœud) ; un clic dans
 * le vide ou sur la croix le ferme. Sous la vue, le curseur des étapes de
 * montage n’affiche que les pièces posées jusqu’à l’étape choisie (les
 * Réservations, sans étape, ne suivent que leur case), avec la phrase et la
 * liste des pièces de l’étape.
 *
 * Le rendu reste simple : soleil qui projette les ombres des pièces sur le
 * terrain, lumière d’environnement douce (aucune face noire), terrain herbeux
 * translucide (les pieux restent visibles dessous) que la case « Terrain »
 * masque. « Capture d’écran » télécharge la vue courante en PNG.
 *
 * Sous la vue, une légende repliable donne la couleur de chaque Réservation et
 * de chaque matériau des pièces, lue dans les matériaux du modèle chargé.
 */
function Visionneuse({src}: Props): ReactNode {
  const canevas = useRef<HTMLCanvasElement>(null);
  const racines = useRef(new Map<string, {visible: boolean}>());
  // Les nœuds des pièces qui ont une étape de montage.
  const piecesEtapees = useRef<{visible: boolean; userData: Record<string, unknown>}[]>([]);
  const rendre = useRef<() => void>(() => {});
  const capturer = useRef<() => void>(() => {});
  const terrain = useRef<{visible: boolean}[]>([]);
  const [terrainVisible, setTerrainVisible] = useState(true);
  // Retire la surbrillance et ferme le panneau ; avec `siMasquee`, seulement
  // si la pièce choisie n’est plus affichée (groupe masqué, étape à venir).
  const deselectionner = useRef<(siMasquee?: boolean) => void>(() => {});
  const [piece, setPiece] = useState<DonneesPiece | null>(null);
  const [groupes, setGroupes] = useState<Groupe[]>([]);
  const [etapes, setEtapes] = useState<Etape[]>([]);
  const [legende, setLegende] = useState<Legende | null>(null);
  const [curseur, setCurseur] = useState(0);
  const [etat, setEtat] = useState<string | null>('Chargement de la vue 3D…');

  useEffect(() => {
    const element = canevas.current;
    if (!element) return undefined;
    let abandon = false;
    let nettoyer = () => {};

    (async () => {
      const vue = await ouvrirScene(element);
      if (abandon) {
        vue.nettoyer();
        return;
      }
      const {THREE, renderer, scene, camera, dessiner, ajuster} = vue;
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;

      // Le soleil projette les ombres ; sa caméra d’ombre est cadrée sur le
      // modèle une fois chargé.
      const soleil = new THREE.DirectionalLight(0xfff4e0, 2.2);
      soleil.castShadow = true;
      soleil.shadow.mapSize.set(2048, 2048);
      soleil.shadow.bias = -0.0005;
      soleil.shadow.normalBias = 0.02;
      soleil.position.set(6, 10, 8);
      scene.add(soleil, soleil.target);

      // Le terrain naturel (z = 0) : une herbe simple et translucide (les
      // pieux passent dessous), et par-dessus un plan qui ne montre que les ombres.
      const herbe = document.createElement('canvas');
      herbe.width = herbe.height = 256;
      const pinceau = herbe.getContext('2d');
      if (pinceau) {
        pinceau.fillStyle = '#6f9450';
        pinceau.fillRect(0, 0, 256, 256);
        for (let i = 0; i < 3000; i++) {
          const clarte = 30 + Math.random() * 25;
          pinceau.fillStyle = `hsl(${85 + Math.random() * 25}, 38%, ${clarte}%)`;
          pinceau.fillRect(Math.random() * 256, Math.random() * 256, 1.5, 3 + Math.random() * 3);
        }
      }
      const texture = new THREE.CanvasTexture(herbe);
      texture.colorSpace = THREE.SRGBColorSpace;
      texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
      texture.repeat.set(20, 20);
      const sol = new THREE.Mesh(
        new THREE.PlaneGeometry(30, 30),
        new THREE.MeshStandardMaterial({
          map: texture,
          roughness: 1,
          transparent: true,
          opacity: 0.55,
          side: THREE.DoubleSide,
          depthWrite: false,
        }),
      );
      sol.rotation.x = -Math.PI / 2;
      const ombres = new THREE.Mesh(
        new THREE.PlaneGeometry(30, 30),
        new THREE.ShadowMaterial({opacity: 0.35, depthWrite: false}),
      );
      ombres.rotation.x = -Math.PI / 2;
      ombres.position.y = 0.002;
      ombres.receiveShadow = true;
      scene.add(sol, ombres);
      terrain.current = [sol, ombres];

      rendre.current = dessiner;
      // Rendu puis lecture dans la même tâche : le tampon est encore plein.
      capturer.current = () => {
        dessiner();
        element.toBlob((image) => {
          if (!image) return;
          const lien = document.createElement('a');
          lien.href = URL.createObjectURL(image);
          lien.download = nomCapture(src);
          lien.click();
          setTimeout(() => URL.revokeObjectURL(lien.href), 0);
        }, 'image/png');
      };

      // Surbrillance : la pièce choisie reçoit une copie lumineuse de son
      // matériau (partagé avec toutes les pièces du même matériau), rendue à la désélection.
      type Choix = {maillage: InstanceType<typeof THREE.Mesh>; materiau: unknown};
      let choix: Choix | null = null;
      const eteindre = () => {
        if (!choix) return;
        const copie = choix.maillage.material as InstanceType<typeof THREE.Material>;
        choix.maillage.material = choix.materiau as typeof choix.maillage.material;
        copie.dispose();
        choix = null;
      };
      deselectionner.current = (siMasquee) => {
        if (!choix || (siMasquee && affiche(choix.maillage))) return;
        eteindre();
        setPiece(null);
        dessiner();
      };
      const selectionner = (objet: InstanceType<typeof THREE.Object3D> | null) => {
        eteindre();
        const donnees = objet && donneesPiece(objet.userData);
        if (objet && donnees && objet instanceof THREE.Mesh) {
          const materiau = objet.material as InstanceType<typeof THREE.MeshStandardMaterial>;
          const copie = materiau.clone();
          copie.emissive = new THREE.Color(0xff7a00);
          copie.emissiveIntensity = 0.6;
          choix = {maillage: objet, materiau};
          objet.material = copie;
        }
        setPiece(choix ? donnees : null);
        dessiner();
      };

      // Le modèle chargé : seul lui est sélectionnable (pas le sol).
      let modele: InstanceType<typeof THREE.Object3D> | null = null;
      const rayon = new THREE.Raycaster();
      let appui: {x: number; y: number} | null = null;
      const appuyer = (e: PointerEvent) => {
        appui = e.button === 0 && e.isPrimary ? {x: e.clientX, y: e.clientY} : null;
      };
      const relacher = (e: PointerEvent) => {
        const depart = appui;
        appui = null;
        if (!depart || e.button !== 0 || !estUnClic(depart, {x: e.clientX, y: e.clientY})) return;
        const cadre = element.getBoundingClientRect();
        const ecran = new THREE.Vector2(
          ((e.clientX - cadre.left) / cadre.width) * 2 - 1,
          -((e.clientY - cadre.top) / cadre.height) * 2 + 1,
        );
        rayon.setFromCamera(ecran, camera);
        selectionner(modele ? pieceTouchee(rayon.intersectObject(modele, true)) : null);
      };
      element.addEventListener('pointerdown', appuyer);
      element.addEventListener('pointerup', relacher);

      nettoyer = () => {
        element.removeEventListener('pointerdown', appuyer);
        element.removeEventListener('pointerup', relacher);
        eteindre();
        texture.dispose();
        vue.nettoyer();
      };

      try {
        const gltf = await chargerGlb(src);
        if (abandon) return;
        // Les matériaux, lus avant toute surbrillance (qui en pose une copie).
        const teintes: {nom: string; couleur: string}[] = [];
        gltf.scene.traverse((n) => {
          if (n instanceof THREE.Mesh) {
            n.castShadow = true;
            n.receiveShadow = true;
            for (const m of [n.material].flat()) {
              if (m instanceof THREE.MeshStandardMaterial) {
                teintes.push({nom: m.name, couleur: `#${m.color.getHexString()}`});
              }
            }
          }
        });
        setLegende(legendeDesMateriaux(teintes));
        scene.add(gltf.scene);
        modele = gltf.scene;
        racines.current = new Map(gltf.scene.children.map((n) => [n.name, n]));
        const libelle = (n: {name: string}) => {
          const indice = gltf.parser.associations.get(n as never)?.nodes;
          return (indice !== undefined && gltf.parser.json.nodes?.[indice]?.name) || n.name;
        };
        // Les Réservations sont masquées à l’ouverture ; leur case les affiche.
        setGroupes(
          gltf.scene.children.map((n) => {
            n.visible = visibleAOuverture(libelle(n));
            return {nom: n.name, libelle: libelle(n), visible: n.visible};
          }),
        );
        const etapesLues = etapesDeLaScene(gltf.scene.userData);
        const etapees: typeof piecesEtapees.current = [];
        gltf.scene.traverse((n) => {
          if (typeof n.userData?.etape === 'number') etapees.push(n);
        });
        piecesEtapees.current = etapees;
        setEtapes(etapesLues);
        // À la dernière étape, tout est posé.
        setCurseur(etapesLues.length > 0 ? etapesLues[etapesLues.length - 1].numero : 0);

        const {centre, taille} = cadrer(vue, gltf.scene, [-1, 0.6, 1.2]);
        sol.position.x = ombres.position.x = centre.x;
        sol.position.z = ombres.position.z = centre.z;
        // Le soleil vise le centre ; sa caméra d’ombre couvre tout le modèle
        // et l’ombre qu’il porte au sol.
        soleil.target.position.copy(centre);
        soleil.position.copy(centre).add(new THREE.Vector3(0.5, 1, 0.65).multiplyScalar(taille));
        const ombre = soleil.shadow.camera;
        ombre.left = ombre.bottom = -taille;
        ombre.right = ombre.top = taille;
        ombre.near = 0.1;
        ombre.far = taille * 3;
        ombre.updateProjectionMatrix();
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
    const groupe = groupes.find((g) => g.nom === nom);
    if (!groupe) return;
    const visible = !groupe.visible;
    const noeud = racines.current.get(nom);
    if (noeud) noeud.visible = visible;
    // Une pièce d’un groupe qu’on masque ne reste pas sélectionnée.
    if (!visible) deselectionner.current(true);
    setGroupes((avant) => avant.map((g) => (g.nom === nom ? {...g, visible} : g)));
    requestAnimationFrame(() => rendre.current());
  };

  const basculerTerrain = () => {
    const visible = !terrainVisible;
    for (const plan of terrain.current) plan.visible = visible;
    setTerrainVisible(visible);
    requestAnimationFrame(() => rendre.current());
  };

  // Le curseur pose les pièces jusqu’à son étape, dans leurs groupes : une
  // case décochée masque toujours tout son groupe.
  useEffect(() => {
    if (etapes.length === 0) return;
    for (const noeud of piecesEtapees.current) noeud.visible = posee(noeud.userData, curseur);
    deselectionner.current(true);
    requestAnimationFrame(() => rendre.current());
  }, [curseur, etapes]);

  const etape = etapes.find((e) => e.numero === curseur);
  const premiere = etapes[0]?.numero ?? 0;
  const derniere = etapes[etapes.length - 1]?.numero ?? 0;
  const deplacer = (pas: number) =>
    setCurseur((avant) => Math.min(derniere, Math.max(premiere, avant + pas)));

  return (
    <div className={styles.vue}>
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
            <label>
              <input type="checkbox" checked={terrainVisible} onChange={basculerTerrain} />
              Terrain
            </label>
          </fieldset>
        )}
        {groupes.length > 0 && (
          <button type="button" className={styles.capture} onClick={() => capturer.current()}>
            Capture d’écran
          </button>
        )}
        {piece && (
          <section className={styles.panneau} aria-label="Pièce sélectionnée">
            <header className={styles.entete}>
              <h3 className={styles.titre}>{piece.nom}</h3>
              <button
                type="button"
                className={styles.fermer}
                aria-label="Fermer"
                onClick={() => deselectionner.current()}>
                ×
              </button>
            </header>
            <dl className={styles.donnees}>
              <dt>Désignation</dt>
              <dd>{piece.designation}</dd>
              <dt>Section</dt>
              <dd>{piece.section || '—'}</dd>
              <dt>Matériau</dt>
              <dd>{piece.materiau || '—'}</dd>
              <dt>Longueur</dt>
              <dd>{longueur(piece.longueur_mm)}</dd>
              <dt>Quantité</dt>
              <dd>{quantite(piece.identiques)}</dd>
            </dl>
            {piece.reference && (
              <a className={styles.lienFiche} href={`#${ancreFiche(piece.reference)}`}>
                Voir sa fiche du catalogue
              </a>
            )}
          </section>
        )}
        {etat && <div className={styles.etat}>{etat}</div>}
      </div>
      {legende && <LegendeCouleurs legende={legende} />}
      {etape && (
        <section className={styles.etapes} aria-label="Étapes de montage">
          <div className={styles.curseur}>
            <button
              type="button"
              aria-label="Étape précédente"
              disabled={curseur <= premiere}
              onClick={() => deplacer(-1)}>
              ‹
            </button>
            <input
              type="range"
              min={premiere}
              max={derniere}
              step={1}
              value={curseur}
              aria-label="Étapes de montage"
              aria-valuetext={`Étape ${etape.numero} : ${etape.nom}`}
              onChange={(e) => setCurseur(Number(e.target.value))}
            />
            <button
              type="button"
              aria-label="Étape suivante"
              disabled={curseur >= derniere}
              onClick={() => deplacer(1)}>
              ›
            </button>
          </div>
          <h3 className={styles.nomEtape}>
            Étape {etape.numero} sur {derniere} : {etape.nom}
          </h3>
          <p className={styles.phrase}>{etape.phrase}</p>
          <table className={styles.piecesEtape}>
            <thead>
              <tr>
                <th>Désignation</th>
                <th>Section</th>
                <th>Longueur</th>
                <th>Quantité</th>
              </tr>
            </thead>
            <tbody>
              {etape.pieces.map((l) => (
                <tr key={`${l.designation}|${l.section}|${l.longueur_mm}`}>
                  <td>{l.designation}</td>
                  <td>{l.section || '—'}</td>
                  <td>{longueur(l.longueur_mm)}</td>
                  <td>{l.quantite}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}

/** La légende repliable, sous la vue : Réservations puis Matériaux. */
function LegendeCouleurs({legende}: {legende: Legende}): ReactNode {
  const liste = (teintes: Legende['materiaux']) => (
    <ul className={styles.pastilles}>
      {teintes.map((t) => (
        <li key={t.nom}>
          <span className={styles.pastille} style={{background: t.couleur}} aria-hidden="true" />
          {t.nom}
        </li>
      ))}
    </ul>
  );
  return (
    <details className={styles.legende}>
      <summary>Légende des couleurs</summary>
      <div className={styles.colonnes}>
        {legende.reservations.length > 0 && (
          <section aria-label="Réservations">
            <h4>Réservations</h4>
            <p className={styles.remarque}>
              La place gardée pour les automatismes futurs, pas des pièces à acheter : leur
              mécanisme sera choisi au banc d’essai.
            </p>
            {liste(legende.reservations)}
          </section>
        )}
        <section aria-label="Matériaux">
          <h4>Matériaux</h4>
          {liste(legende.materiaux)}
        </section>
      </div>
    </details>
  );
}

/** « /plans/abri-preau.glb » → « abri-preau-vue-3d.png ». */
function nomCapture(src: string): string {
  const fichier = src.split('/').pop()?.replace(/\.[^.]*$/, '') || 'vue';
  return `${fichier}-vue-3d.png`;
}

export default function Vue3D({src}: Props): ReactNode {
  const url = useBaseUrl(src);
  return (
    <BrowserOnly fallback={<div className={styles.cadre} />}>
      {() => <Visionneuse src={url} />}
    </BrowserOnly>
  );
}
