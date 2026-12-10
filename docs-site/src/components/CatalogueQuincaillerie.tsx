import {useEffect, useRef, useState, type ReactNode} from 'react';
import BrowserOnly from '@docusaurus/BrowserOnly';
import useBaseUrl from '@docusaurus/useBaseUrl';
import type {GLTF} from 'three/examples/jsm/loaders/GLTFLoader.js';

import {achat, euros, ficheDuNoeud, nombre, referenceDeAncre, type Fiche} from './ficheCatalogue';
import {cadrer, chargerGlb, ouvrirScene} from './scene3D';
import styles from './catalogueQuincaillerie.module.css';

type Props = {
  /** Chemin du catalogue sous static/, ex. « /plans/catalogue.glb ». */
  src: string;
};

// Le catalogue n’est lu qu’une fois par page, quelle que soit la fiche ouverte.
const catalogues = new Map<string, Promise<GLTF>>();
function catalogue(src: string): Promise<GLTF> {
  let promesse = catalogues.get(src);
  if (!promesse) {
    promesse = chargerGlb(src);
    promesse.catch(() => catalogues.delete(src));
    catalogues.set(src, promesse);
  }
  return promesse;
}

/** La petite vue tournante d’une référence et sa fiche. La vue tourne seule
 *  jusqu’au premier geste ; ensuite on la tourne (glisser), la zoome
 *  (molette) et la déplace (clic droit) comme la vue d’ensemble. */
function VueFiche({src, reference}: {src: string; reference: string}): ReactNode {
  const canevas = useRef<HTMLCanvasElement>(null);
  const [fiche, setFiche] = useState<Fiche | null>(null);
  const [etat, setEtat] = useState<string | null>('Chargement du catalogue…');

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
      const {THREE, renderer, scene, controles, ajuster} = vue;
      const soleil = new THREE.DirectionalLight(0xfff4e0, 1.6);
      soleil.position.set(1, 2, 1.5);
      scene.add(soleil);
      nettoyer = () => {
        renderer.setAnimationLoop(null);
        vue.nettoyer();
      };

      try {
        const gltf = await catalogue(src);
        if (abandon) return;
        let noeud: InstanceType<typeof THREE.Object3D> | undefined;
        gltf.scene.traverse((n) => {
          if (!noeud && n.userData?.reference === reference) noeud = n;
        });
        const lue = noeud && ficheDuNoeud(noeud.userData);
        if (!noeud || !lue) {
          setEtat(`Aucune fiche pour la référence ${reference}.`);
          return;
        }
        // Une copie (géométrie et matériaux partagés) posée à l’origine : le
        // catalogue reste intact pour la fiche suivante.
        const modele = noeud.clone();
        modele.position.set(0, 0, 0);
        scene.add(modele);
        setFiche(lue);
        cadrer(vue, modele, [0.55, 0.35, 0.75], 1.7);

        // Tourne seule jusqu’à ce qu’on prenne la main.
        controles.autoRotate = true;
        controles.autoRotateSpeed = 3;
        renderer.setAnimationLoop(() => controles.update());
        controles.addEventListener('start', () => {
          controles.autoRotate = false;
          renderer.setAnimationLoop(null);
        });
        setEtat(null);
        ajuster();
      } catch {
        if (!abandon) setEtat('Le catalogue n’a pas pu être chargé.');
      }
    })();

    return () => {
      abandon = true;
      nettoyer();
    };
  }, [src, reference]);

  return (
    <div className={styles.contenu}>
      <div className={styles.cadre}>
        <canvas ref={canevas} className={styles.canevas} />
        {etat && <div className={styles.etat}>{etat}</div>}
      </div>
      {fiche && (
        <dl className={styles.fiche}>
          <dt>Article</dt>
          <dd>{fiche.article}</dd>
          <dt>Description</dt>
          <dd>{fiche.description}</dd>
          <dt>Quantité totale</dt>
          <dd>{nombre(fiche.quantiteTotale)}</dd>
          <dt>Achat</dt>
          <dd>{fiche.quantiteAchat === null ? '—' : achat(fiche.quantiteAchat, fiche.uniteAchat)}</dd>
          <dt>Conditionnement</dt>
          <dd>{fiche.uniteAchat || '—'}</dd>
          <dt>Prix unitaire</dt>
          <dd>{euros(fiche.prixUnitaire)}</dd>
          <dt>Montant</dt>
          <dd>{euros(fiche.montant)}</dd>
          <dt>Sous-ensembles</dt>
          <dd>{fiche.sousEnsembles.join(', ') || '—'}</dd>
        </dl>
      )}
    </div>
  );
}

/** Retire l’ancre de l’URL sans recharger ni faire défiler la page. */
function oublierAncre(): void {
  window.history.replaceState(window.history.state, '', window.location.pathname + window.location.search);
}

/**
 * Le catalogue de quincaillerie, monté une fois sur la page : une fenêtre qui
 * s’ouvre quand l’URL porte l’ancre d’une fiche (« #fiche-BOULON-M12x40 »),
 * posée par « Voir en 3D » dans le tableau Quincaillerie ou par le lien du
 * panneau d’une quincaillerie dans la vue d’ensemble. Échap, la croix ou un
 * clic hors de la fenêtre la ferment et retirent l’ancre.
 */
function Catalogue({src}: Props): ReactNode {
  const fenetre = useRef<HTMLDialogElement>(null);
  const [reference, setReference] = useState<string | null>(null);

  useEffect(() => {
    const lire = () => setReference(referenceDeAncre(window.location.hash));
    lire();
    window.addEventListener('hashchange', lire);
    return () => window.removeEventListener('hashchange', lire);
  }, []);

  useEffect(() => {
    const dialogue = fenetre.current;
    if (!dialogue) return;
    if (reference && !dialogue.open) dialogue.showModal();
    if (!reference && dialogue.open) dialogue.close();
  }, [reference]);

  const fermer = () => {
    oublierAncre();
    setReference(null);
  };

  return (
    <dialog
      ref={fenetre}
      className={styles.fenetre}
      aria-label={reference ? `Fiche ${reference}` : 'Catalogue de quincaillerie'}
      onClose={() => reference && fermer()}
      onClick={(e) => e.target === e.currentTarget && fermer()}>
      {reference && (
        <div className={styles.interieur}>
          <header className={styles.entete}>
            <h3 className={styles.titre}>{reference}</h3>
            <button type="button" className={styles.fermer} aria-label="Fermer" onClick={fermer}>
              ×
            </button>
          </header>
          <VueFiche key={reference} src={src} reference={reference} />
        </div>
      )}
    </dialog>
  );
}

export default function CatalogueQuincaillerie({src}: Props): ReactNode {
  const url = useBaseUrl(src);
  return <BrowserOnly>{() => <Catalogue src={url} />}</BrowserOnly>;
}
