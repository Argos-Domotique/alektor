import {useEffect, useId, useRef, useState, type ReactNode} from 'react';
import BrowserOnly from '@docusaurus/BrowserOnly';
import useBaseUrl from '@docusaurus/useBaseUrl';

import {preparerAnimation, type AnimationNettoyage} from './animationNettoyage';
import {preparerVie, type AnimationPoulailler} from './animationPoulailler';
import CommandesPoulailler, {departVie, type AnimationVie} from './CommandesPoulailler';
import {
  debutDePhase,
  instant,
  scenarioDeLaScene,
  SEMAINES,
  VITESSES,
  type Scenario,
  type Semaine,
} from './cycleNettoyage';
import {etapesDeLaScene, posee, type Etape} from './etapesMontage';
import {ancreFiche} from './ficheCatalogue';
import {ELEMENT_COFFRET, estUnElement, visibleAOuverture} from './groupes';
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
import {
  deplacements,
  deplacementsPartiels,
  phraseDeLaSituation,
  portesDeLaScene,
  type Portes,
} from './situationsPortes';
import {instantDeVie, leverDuJour, vieDeLaScene, type Vie} from './viePoulailler';
import styles from './vue3D.module.css';

type Props = {
  /** Chemin du glTF binaire sous static/, ex. « /plans/abri-preau.glb ». */
  src: string;
  /** Ouvre la vue directement sur l’animation du nettoyage. */
  animer?: boolean;
};

/** L’animation du nettoyage en cours : ses commandes et la phase affichée. */
type Animation = {lecture: boolean; semaine: Semaine; vitesse: number; indice: number};

// nom : celui du nœud three.js, unique ; libelle : celui du glTF, avec ses
// espaces (le chargeur les remplace par « _ » dans le nom du nœud). Un groupe
// en éléments (le Lavage) a une case par élément sous la sienne.
type Groupe = {nom: string; libelle: string; visible: boolean; elements: Groupe[]};

/** Opacité du coffret de la nourrice ouvert : on voit ses organes à travers. */
const OPACITE_COFFRET_OUVERT = 0.2;

/**
 * Vue 3D à faire tourner (glisser), zoomer (molette) et déplacer (clic droit).
 * Chaque nœud racine du glTF est un groupe (Châssis, Pieux, Réservations…)
 * que l’on affiche ou masque ; tous sont affichés à l’ouverture, sauf les
 * Réservations. Sous la case « Lavage », une case par élément (coffret de la
 * nourrice, nourrice, lignes, buses) l’affiche ou le masque seul ; « Ouvrir »
 * rend le coffret transparent pour montrer le réducteur, le manomètre, les
 * vannes et la purge (ticket #41). Un clic sur une pièce la met en surbrillance et
 * ouvre son panneau (données lues dans les extras de son nœud) ; un clic dans
 * le vide ou sur la croix le ferme. Sous la vue, le curseur des étapes de
 * montage n’affiche que les pièces posées jusqu’à l’étape choisie (les
 * Réservations, sans étape, ne suivent que leur case), avec la phrase et la
 * liste des pièces de l’étape.
 *
 * « Situation des portes » place les vantaux des trois portes (Nuit, Confinement,
 * Jour parc A ou B, situationsPortes) : seules leurs pièces changent de place,
 * les cases, la sélection et les étapes n’en dépendent pas.
 *
 * Le rendu reste simple : soleil qui projette les ombres des pièces sur le
 * terrain, lumière d’environnement douce (aucune face noire), terrain herbeux
 * translucide (les pieux restent visibles dessous) que la case « Terrain »
 * masque. « Capture d’écran » télécharge la vue courante en PNG.
 *
 * Sous la vue, une légende repliable donne la couleur de chaque Réservation et
 * de chaque matériau des pièces, lue dans les matériaux du modèle chargé.
 *
 * Quand le modèle porte le scénario du nettoyage, « Animer le nettoyage » le
 * joue (cycleNettoyage, animationNettoyage) : lecture et pause, curseur par
 * phase, semaine paire ou impaire, vitesse. Pendant l’animation, les cases des
 * groupes, la sélection, la Situation et les étapes de montage sont retirées ; « Arrêter »
 * rend la vue d’avant.
 *
 * « Animer le poulailler » joue de même deux semaines de vie (viePoulailler,
 * animationPoulailler, CommandesPoulailler) : jour et nuit, portes, tapis, lavage,
 * avec ou sans confinement. Une seule des deux animations à la fois.
 */
function Visionneuse({src, animer = false}: Props): ReactNode {
  const canevas = useRef<HTMLCanvasElement>(null);
  // Les nœuds que les cases affichent ou masquent : groupes et éléments.
  const racines = useRef(new Map<string, {visible: boolean}>());
  const ouvrirCoffret = useRef<(ouvert: boolean) => void>(() => {});
  const [coffretOuvert, setCoffretOuvert] = useState(false);
  // Les nœuds des pièces qui ont une étape de montage.
  const piecesEtapees = useRef<{visible: boolean; userData: Record<string, unknown>}[]>([]);
  // Les pièces des vantaux, par nom, et leur place porte fermée.
  const piecesVantaux = useRef(
    new Map<string, {noeud: {position: {set: (x: number, y: number, z: number) => void}}; fermee: number[]}>(),
  );
  const placerLesVantaux = (places: ReturnType<typeof deplacements>) => {
    for (const [nom, [dx, dy, dz]] of places) {
      const piece = piecesVantaux.current.get(nom);
      if (!piece) continue;
      const [x, y, z] = piece.fermee;
      piece.noeud.position.set(x + dx, y + dy, z + dz);
    }
  };
  const [portes, setPortes] = useState<Portes | null>(null);
  const [situation, setSituation] = useState(0);
  const idSituation = useId();
  const rendre = useRef<() => void>(() => {});
  const capturer = useRef<() => void>(() => {});
  const terrain = useRef<{visible: boolean}[]>([]);
  const [terrainVisible, setTerrainVisible] = useState(true);
  // Retire la surbrillance et ferme le panneau ; avec `siMasquee`, seulement
  // si la pièce choisie n’est plus affichée (groupe masqué, étape à venir).
  const deselectionner = useRef<(siMasquee?: boolean) => void>(() => {});
  const [piece, setPiece] = useState<DonneesPiece | null>(null);
  const [groupes, setGroupes] = useState<Groupe[]>([]);
  // La liste des cases se replie ; fermée d’abord sur un téléphone, où elle
  // couvrirait la vue.
  const [casesOuvertes, setCasesOuvertes] = useState(
    () => !window.matchMedia(TELEPHONE).matches,
  );
  const [etapes, setEtapes] = useState<Etape[]>([]);
  const [legende, setLegende] = useState<Legende | null>(null);
  const [curseur, setCurseur] = useState(0);
  const [etat, setEtat] = useState<string | null>('Chargement de la vue 3D…');
  const [scenario, setScenario] = useState<Scenario | null>(null);
  const [animation, setAnimation] = useState<Animation | null>(null);
  const animateur = useRef<AnimationNettoyage | null>(null);
  const [scenarioVie, setScenarioVie] = useState<Vie | null>(null);
  const [vie, setVie] = useState<AnimationVie | null>(null);
  const animateurVie = useRef<AnimationPoulailler | null>(null);
  // Le temps joué depuis le début de l’animation en cours, avancé à chaque image.
  const temps = useRef(0);
  const enAnimation = useRef(false);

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
        if (enAnimation.current) return;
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
        animateurVie.current?.arreter();
        animateurVie.current = null;
        animateur.current?.liberer();
        animateur.current = null;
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
        const libelle = (n: {name: string}) => {
          const indice = gltf.parser.associations.get(n as never)?.nodes;
          return (indice !== undefined && gltf.parser.json.nodes?.[indice]?.name) || n.name;
        };
        const elementsDe = (n: InstanceType<typeof THREE.Object3D>) => n.children.filter(estUnElement);
        racines.current = new Map(
          gltf.scene.children.flatMap((n) => [n, ...elementsDe(n)]).map((n) => [n.name, n]),
        );
        // Les Réservations sont masquées à l’ouverture ; leur case les affiche.
        setGroupes(
          gltf.scene.children.map((n) => {
            n.visible = visibleAOuverture(libelle(n));
            const elements = elementsDe(n).map((e) => ({
              nom: e.name,
              libelle: libelle(e),
              visible: true,
              elements: [],
            }));
            return {nom: n.name, libelle: libelle(n), visible: n.visible, elements};
          }),
        );
        // Le coffret ouvert : chaque maillage de son élément reçoit une copie
        // transparente de son matériau, rendue à la fermeture.
        const coffret = gltf.scene.children
          .flatMap(elementsDe)
          .find((e) => libelle(e) === ELEMENT_COFFRET);
        type Materiau = InstanceType<typeof THREE.Material>;
        const parois: {maillage: InstanceType<typeof THREE.Mesh>; fermee: Materiau; ouverte: Materiau}[] = [];
        coffret?.traverse((m) => {
          if (m instanceof THREE.Mesh && m.material instanceof THREE.Material) {
            const ouverte = m.material.clone();
            ouverte.transparent = true;
            ouverte.opacity = OPACITE_COFFRET_OUVERT;
            ouverte.depthWrite = false;
            parois.push({maillage: m, fermee: m.material, ouverte});
          }
        });
        ouvrirCoffret.current = (ouvert) => {
          // La surbrillance garde le matériau d’avant : on la retire d’abord.
          deselectionner.current();
          for (const {maillage, fermee, ouverte} of parois) maillage.material = ouvert ? ouverte : fermee;
          dessiner();
        };
        const nettoyerAvant = nettoyer;
        nettoyer = () => {
          nettoyerAvant();
          for (const {ouverte} of parois) ouverte.dispose();
        };
        const etapesLues = etapesDeLaScene(gltf.scene.userData);
        const etapees: InstanceType<typeof THREE.Object3D>[] = [];
        gltf.scene.traverse((n) => {
          if (typeof n.userData?.etape === 'number') etapees.push(n);
        });
        piecesEtapees.current = etapees;
        setEtapes(etapesLues);
        // À la dernière étape, tout est posé.
        setCurseur(etapesLues.length > 0 ? etapesLues[etapesLues.length - 1].numero : 0);
        // Les vantaux : le modèle les dessine fermés.
        const portesLues = portesDeLaScene(gltf.scene.userData);
        const mobiles = new Set(portesLues?.vantaux.flatMap((v) => v.pieces));
        piecesVantaux.current = new Map();
        gltf.scene.traverse((n) => {
          const nom: unknown = n.userData?.nom;
          if (typeof nom === 'string' && mobiles.has(nom)) {
            piecesVantaux.current.set(nom, {noeud: n, fermee: n.position.toArray()});
          }
        });
        setPortes(portesLues);
        const scenarioLu = scenarioDeLaScene(gltf.scene.userData);
        if (scenarioLu) {
          animateur.current = preparerAnimation(vue, gltf.scene, libelle, etapees);
          setScenario(scenarioLu);
        }
        const vieLue = vieDeLaScene(gltf.scene.userData);
        if (vieLue && portesLues && animateur.current) {
          animateurVie.current = preparerVie(vue, gltf.scene, soleil, animateur.current, (ouvertures) =>
            placerLesVantaux(deplacementsPartiels(portesLues, (porte) => ouvertures.get(porte) ?? 0)),
          );
          setScenarioVie(vieLue);
        }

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
        if (scenarioLu && animer) setAnimation(departAnimation);
      } catch (erreur) {
        // La cause reste lisible dans la console du navigateur.
        console.error('Vue 3D :', erreur);
        if (!abandon) setEtat('La vue 3D n’a pas pu être chargée.');
      }
    })();

    return () => {
      abandon = true;
      nettoyer();
    };
  }, [src, animer]);

  // L’animation : à son début, la vue se prépare ; en lecture, le temps avance
  // à chaque image (à la vitesse choisie) ; en pause, l’instant est redessiné
  // quand la semaine ou la phase change. Son arrêt rend la vue d’avant.
  const actif = animation !== null;
  useEffect(() => {
    const anim = animateur.current;
    if (!actif || !anim) return undefined;
    enAnimation.current = true;
    deselectionner.current();
    temps.current = 0;
    anim.demarrer();
    return () => {
      enAnimation.current = false;
      anim.arreter();
      requestAnimationFrame(() => rendre.current());
    };
  }, [actif]);

  const lecture = animation?.lecture ?? false;
  const semaine = animation?.semaine ?? 'paire';
  const vitesse = animation?.vitesse ?? 1;
  const indice = animation?.indice ?? 0;
  useEffect(() => {
    const anim = animateur.current;
    if (!actif || !anim || !scenario) return undefined;
    const montrer = () => {
      const i = instant(scenario, temps.current, semaine);
      anim.afficher(i);
      rendre.current();
      setAnimation((avant) => (avant && avant.indice !== i.indice ? {...avant, indice: i.indice} : avant));
    };
    if (!lecture) {
      montrer();
      return undefined;
    }
    return aChaqueImage((secondes) => {
      temps.current += secondes * vitesse;
      montrer();
    });
  }, [actif, lecture, semaine, vitesse, scenario]);

  // Les deux semaines du poulailler : même déroulé, avec ses propres commandes.
  const vieActive = vie !== null;
  const enCours = actif || vieActive;
  useEffect(() => {
    const anim = animateurVie.current;
    if (!vieActive || !anim) return undefined;
    enAnimation.current = true;
    deselectionner.current();
    temps.current = 0;
    anim.demarrer();
    return () => {
      enAnimation.current = false;
      anim.arreter();
      requestAnimationFrame(() => rendre.current());
    };
  }, [vieActive]);

  const confinement = vie?.confinement ?? false;
  const montrerLaVie = () => {
    const anim = animateurVie.current;
    if (!anim || !scenarioVie || !portes) return;
    const i = instantDeVie(scenarioVie, scenario, portes, temps.current, confinement);
    anim.afficher(i);
    rendre.current();
    setVie((avant) =>
      avant && (avant.indice !== i.indice || avant.phrase !== i.phrase)
        ? {...avant, indice: i.indice, phrase: i.phrase}
        : avant,
    );
  };
  const lectureVie = vie?.lecture ?? false;
  const vitesseVie = vie?.vitesse ?? 1;
  useEffect(() => {
    if (!vieActive) return undefined;
    montrerLaVie();
    if (!lectureVie) return undefined;
    return aChaqueImage((secondes) => {
      temps.current += secondes * vitesseVie;
      montrerLaVie();
    });
    // montrerLaVie ne dépend que de ces valeurs.
  }, [vieActive, lectureVie, vitesseVie, confinement, scenarioVie, scenario, portes]);

  const allerAuJour = (i: number) => {
    if (!scenarioVie) return;
    temps.current = leverDuJour(scenarioVie, i);
    montrerLaVie();
  };

  const allerALaPhase = (i: number) => {
    if (!scenario) return;
    temps.current = debutDePhase(scenario, i);
    // En lecture, l’image suivante part de là ; en pause, on la dessine ici.
    setAnimation((avant) => avant && {...avant, indice: i});
    const anim = animateur.current;
    if (anim && !lecture) {
      anim.afficher(instant(scenario, temps.current, semaine));
      requestAnimationFrame(() => rendre.current());
    }
  };
  const regler = (changement: Partial<Animation>) =>
    setAnimation((avant) => avant && {...avant, ...changement});

  // Un groupe ou un élément.
  const basculer = (nom: string) => {
    const groupe = groupes.flatMap((g) => [g, ...g.elements]).find((g) => g.nom === nom);
    if (!groupe) return;
    const visible = !groupe.visible;
    const noeud = racines.current.get(nom);
    if (noeud) noeud.visible = visible;
    // Une pièce d’un groupe qu’on masque ne reste pas sélectionnée.
    if (!visible) deselectionner.current(true);
    const changer = (g: Groupe): Groupe =>
      g.nom === nom ? {...g, visible} : {...g, elements: g.elements.map(changer)};
    setGroupes((avant) => avant.map(changer));
    requestAnimationFrame(() => rendre.current());
  };

  const basculerCoffret = () => {
    const ouvert = !coffretOuvert;
    ouvrirCoffret.current(ouvert);
    setCoffretOuvert(ouvert);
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

  // La Situation choisie place les vantaux ; rien d’autre ne bouge. L’animation du
  // poulailler les déplace elle-même : à son arrêt, ils reprennent cette place.
  useEffect(() => {
    if (!portes || vieActive) return;
    placerLesVantaux(deplacements(portes, portes.situations[situation]));
    requestAnimationFrame(() => rendre.current());
  }, [portes, situation, vieActive]);

  const etape = etapes.find((e) => e.numero === curseur);
  const premiere = etapes[0]?.numero ?? 0;
  const derniere = etapes[etapes.length - 1]?.numero ?? 0;
  const deplacer = (pas: number) =>
    setCurseur((avant) => Math.min(derniere, Math.max(premiere, avant + pas)));

  return (
    <div className={styles.vue}>
      <div className={styles.cadre}>
        <canvas ref={canevas} className={styles.canevas} />
        {groupes.length > 0 && !enCours && (
          <details
            className={styles.groupes}
            open={casesOuvertes}
            onToggle={(e) => setCasesOuvertes(e.currentTarget.open)}>
            <summary>Groupes affichés</summary>
            <fieldset>
              {groupes.map((g) => (
                <div key={g.nom}>
                  <label>
                    <input type="checkbox" checked={g.visible} onChange={() => basculer(g.nom)} />
                    {g.libelle}
                  </label>
                  {g.elements.length > 0 && (
                    <div className={styles.elements}>
                      {g.elements.map((e) => (
                        <div key={e.nom}>
                          <label>
                            <input
                              type="checkbox"
                              checked={e.visible}
                              onChange={() => basculer(e.nom)}
                            />
                            {e.libelle}
                          </label>
                          {e.libelle === ELEMENT_COFFRET && (
                            <label className={styles.ouvrir}>
                              <input
                                type="checkbox"
                                checked={coffretOuvert}
                                onChange={basculerCoffret}
                              />
                              Ouvrir
                            </label>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
              <label>
                <input type="checkbox" checked={terrainVisible} onChange={basculerTerrain} />
                Terrain
              </label>
            </fieldset>
          </details>
        )}
        {groupes.length > 0 && (
          <div className={styles.boutons}>
            {scenarioVie && !enCours && (
              <button type="button" onClick={() => setVie(departVie)}>
                Animer le poulailler
              </button>
            )}
            {scenario && !enCours && (
              <button type="button" onClick={() => setAnimation(departAnimation)}>
                Animer le nettoyage
              </button>
            )}
            <button type="button" onClick={() => capturer.current()}>
              Capture d’écran
            </button>
          </div>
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
            {piece.lien && (
              <a className={styles.lienFiche} href={piece.lien}>
                Voir la porte sur le site de Thyra
              </a>
            )}
          </section>
        )}
        {etat && <div className={styles.etat}>{etat}</div>}
      </div>
      {portes && !enCours && (
        <fieldset className={styles.situations}>
          <legend>Situation des portes</legend>
          <div className={styles.choix}>
            {portes.situations.map((s, i) => (
              <label key={s.nom}>
                <input
                  type="radio"
                  name={idSituation}
                  checked={i === situation}
                  onChange={() => setSituation(i)}
                />
                {s.nom}
              </label>
            ))}
          </div>
          <p className={styles.phrase} aria-live="polite">
            {phraseDeLaSituation(portes.situations[situation])}
          </p>
        </fieldset>
      )}
      {legende && <LegendeCouleurs legende={legende} />}
      {scenario && animation && (
        <CommandesAnimation
          scenario={scenario}
          animation={animation}
          allerALaPhase={allerALaPhase}
          regler={regler}
          arreter={() => setAnimation(null)}
        />
      )}
      {scenarioVie && vie && (
        <CommandesPoulailler
          vie={scenarioVie}
          animation={vie}
          allerAuJour={allerAuJour}
          regler={(changement) => setVie((avant) => avant && {...avant, ...changement})}
          arreter={() => setVie(null)}
        />
      )}
      {etape && !enCours && (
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

const departAnimation: Animation = {lecture: true, semaine: 'paire', vitesse: 1, indice: 0};

/** Appelle `avancer` à chaque image, avec les secondes écoulées depuis la
 *  précédente ; rend de quoi l’arrêter. */
function aChaqueImage(avancer: (secondes: number) => void): () => void {
  let avant = performance.now();
  let image = 0;
  const suivante = (maintenant: number) => {
    // Un onglet en arrière-plan ne fait pas sauter des phases au retour.
    const secondes = Math.min(maintenant - avant, 250) / 1000;
    avant = maintenant;
    avancer(secondes);
    image = requestAnimationFrame(suivante);
  };
  image = requestAnimationFrame(suivante);
  return () => cancelAnimationFrame(image);
}

/** Sous la vue, pendant l’animation : lecture et pause, curseur par phase,
 *  semaine, vitesse, arrêt ; puis la phase en cours et sa phrase. */
function CommandesAnimation({
  scenario,
  animation,
  allerALaPhase,
  regler,
  arreter,
}: {
  scenario: Scenario;
  animation: Animation;
  allerALaPhase: (indice: number) => void;
  regler: (changement: Partial<Animation>) => void;
  arreter: () => void;
}): ReactNode {
  const phase = scenario.phases[animation.indice];
  const total = scenario.phases.length;
  const variante = phase.selonLaSemaine[animation.semaine];
  return (
    <section className={styles.etapes} aria-label="Animation du nettoyage">
      <div className={styles.curseur}>
        <button
          type="button"
          className={styles.lecture}
          aria-label={animation.lecture ? 'Pause' : 'Lecture'}
          onClick={() => regler({lecture: !animation.lecture})}>
          {animation.lecture ? '❚❚' : '▶'}
        </button>
        <input
          type="range"
          min={0}
          max={total - 1}
          step={1}
          value={animation.indice}
          aria-label="Phases du nettoyage"
          aria-valuetext={`Phase ${phase.numero} : ${phase.nom}`}
          onChange={(e) => allerALaPhase(Number(e.target.value))}
        />
        <select
          aria-label="Semaine"
          value={animation.semaine}
          onChange={(e) => regler({semaine: e.target.value as Semaine})}>
          {SEMAINES.map((s) => (
            <option key={s} value={s}>
              Semaine {s}
            </option>
          ))}
        </select>
        <select
          aria-label="Vitesse"
          value={animation.vitesse}
          onChange={(e) => regler({vitesse: Number(e.target.value)})}>
          {VITESSES.map((v) => (
            <option key={v} value={v}>
              × {String(v).replace('.', ',')}
            </option>
          ))}
        </select>
        <button type="button" className={styles.arreter} onClick={arreter}>
          Arrêter
        </button>
      </div>
      <h3 className={styles.nomEtape}>
        Phase {phase.numero} sur {total} : {phase.nom}
      </h3>
      <p className={styles.phrase}>
        {phase.phrase}
        {variante && ` Cette semaine (${animation.semaine}), l’eau va au drain du ${variante.parcAuRepos}.`}
      </p>
      <p className={styles.remarque}>
        {phase.frequence.charAt(0).toUpperCase() + phase.frequence.slice(1)}, ≈ {dureeReelle(phase.dureeReelle)} en
        vrai ; le temps est compressé. {scenario.avertissement}
      </p>
    </section>
  );
}

/** 45 → « 45 s », 300 → « 5 min ». */
function dureeReelle(secondes: number): string {
  return secondes < 60 ? `${secondes} s` : `${Math.round(secondes / 60)} min`;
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

/** La largeur d’un téléphone, celle de `vue3D.module.css`. */
const TELEPHONE = '(max-width: 600px)';

/** « /plans/abri-preau.glb » → « abri-preau-vue-3d.png ». */
function nomCapture(src: string): string {
  const fichier = src.split('/').pop()?.replace(/\.[^.]*$/, '') || 'vue';
  return `${fichier}-vue-3d.png`;
}

export default function Vue3D({src, animer}: Props): ReactNode {
  const url = useBaseUrl(src);
  return (
    <BrowserOnly fallback={<div className={styles.cadre} />}>
      {() => <Visionneuse src={url} animer={animer} />}
    </BrowserOnly>
  );
}
