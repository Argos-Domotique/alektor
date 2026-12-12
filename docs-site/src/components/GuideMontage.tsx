import {useEffect, useRef, useState, type ReactNode} from 'react';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Heading from '@theme/Heading';

import {ancreFiche} from './ficheCatalogue';
import styles from './guideMontage.module.css';
import VuePiece from './VuePiece';

/** Le guide d’un bloc tel que l’écrit plans/alektor/guides.py (donnees). */
type Dimension = {section: string; longueur_mm: number; quantite: number};
type PieceListe = {repere: number; designation: string; quantite: number; dimensions: Dimension[]};
type PieceEtape = {repere: number; designation: string; quantite: number};
type Quincaillerie = {article: string; reference: string; quantite: number};
type SousEtape = {
  numero: number;
  titre: string;
  pose: boolean;
  pieces: PieceEtape[];
  quincaillerie: Quincaillerie[];
  outils: string[];
  consignes: string[];
  reglage: string;
  vue: string;
  reperes: number[];
};
export type Guide = {
  bloc: string;
  titre: string;
  etape: {numero: number; nom: string};
  introduction: string;
  pieces: PieceListe[];
  sous_etapes: SousEtape[];
};

const MODELE = '/plans/abri-preau.glb';
const CATALOGUE = '/plans/catalogue.glb';

const dimensions = (p: PieceListe) =>
  p.dimensions
    .map((d) => `${d.section}, ${d.longueur_mm} mm${p.dimensions.length > 1 ? ` (× ${d.quantite})` : ''}`)
    .join(' ; ');

/** Les sections d’une pièce, sans répéter celle de chaque longueur. */
const sections = (p?: PieceListe) =>
  (p?.dimensions ?? [])
    .map((d) => d.section)
    .filter((s, i, toutes) => toutes.indexOf(s) === i)
    .join(' ; ');

/** Une carte par pièce : sa vue 3D à tourner, son repère sur l’image, son nom. */
function Pieces({guide, s}: {guide: Guide; s: SousEtape}): ReactNode {
  return (
    <>
      <h4 className={styles.titreListe}>{s.pose ? 'Pièces' : 'Pièces à régler'}</h4>
      <ul className={styles.cartes}>
        {s.pieces.map((p) => (
          <li key={p.designation} className={styles.carte}>
            <VuePiece
              src={MODELE}
              titre={p.designation}
              garder={(d) => d.designation === p.designation}
            />
            <div className={styles.legende}>
              <span className={styles.repere} title="Son numéro sur l’image">
                {p.repere}
              </span>{' '}
              <strong>{p.designation}</strong>
              {s.pose && <span className={styles.quantite}> × {p.quantite}</span>}
              <div className={styles.section}>
                {sections(guide.pieces.find((x) => x.repere === p.repere))}
              </div>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}

/** La quincaillerie : en 3D quand elle est au catalogue ; sinon (fournie avec
 *  une pièce, ou pas encore chiffrée) son nom seul. */
function QuincaillerieEtape({articles}: {articles: Quincaillerie[]}): ReactNode {
  if (!articles.length) return null;
  return (
    <>
      <h4 className={styles.titreListe}>Quincaillerie</h4>
      <ul className={styles.cartes}>
        {articles.map((q) => (
          <li key={q.article} className={styles.carte}>
            {q.reference && (
              <VuePiece
                src={CATALOGUE}
                titre={q.article}
                garder={(d) => d.reference === q.reference}
              />
            )}
            <div className={styles.legende}>
              <strong>{q.article}</strong>
              <span className={styles.quantite}> × {q.quantite}</span>
              {q.reference && (
                <div>
                  <Link to={`/docs/features/plans-abri-preau#${ancreFiche(q.reference)}`} title="Sa fiche du catalogue">
                    <code>{q.reference}</code>
                  </Link>
                </div>
              )}
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}

function Etape({guide, s}: {guide: Guide; s: SousEtape}): ReactNode {
  const src = useBaseUrl(s.vue);
  return (
    <section className={styles.etape}>
      <h3 className={styles.titre}>
        <span className={styles.numero}>{s.numero}</span> {s.titre}
      </h3>
      <a href={src} target="_blank" rel="noopener" className={styles.image} title="Ouvrir l’image en grand">
        <img
          src={src}
          alt={`Étape ${s.numero}, ${s.titre} : vue tirée du modèle 3D, repères ${s.reperes.join(', ')}`}
        />
      </a>
      <ol className={styles.consignes}>
        {s.consignes.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ol>
      <div className="alert alert--info">
        <strong>C’est bon quand :</strong> {s.reglage}
      </div>
      <Pieces guide={guide} s={s} />
      <QuincaillerieEtape articles={s.quincaillerie} />
      <h4 className={styles.titreListe}>Outils</h4>
      <p>{s.outils.join(', ')}.</p>
    </section>
  );
}

type Props = {
  /** Le JSON du guide, importé par la page depuis static/plans/. */
  guide: Guide;
};

/**
 * Le guide de montage d’un bloc, au format de la notice « Monter la porte » de
 * Thyra : une étape à la fois, Précédent et Suivant au-dessus de l’image (ils
 * restent à la même place d’une étape à l’autre), les consignes, puis une
 * carte 3D par pièce et par quincaillerie. La liste des pièces du bloc est
 * dessous ; ses numéros d’étape y ramènent. « #etape-5 » ouvre l’étape 5.
 */
export default function GuideMontage({guide}: Props): ReactNode {
  const total = guide.sous_etapes.length;
  const [indice, setIndice] = useState(0);
  const haut = useRef<HTMLElement>(null);
  const s = guide.sous_etapes[indice];
  const aller = (i: number) => setIndice(Math.min(total - 1, Math.max(0, i)));
  useEffect(() => {
    const suivreAncre = () => {
      const numero = Number(/^#etape-(\d+)$/.exec(window.location.hash)?.[1]);
      if (numero) setIndice(Math.min(total, numero) - 1);
    };
    suivreAncre();
    window.addEventListener('hashchange', suivreAncre);
    return () => window.removeEventListener('hashchange', suivreAncre);
  }, [total]);
  return (
    <div className={styles.guide}>
      <details>
        <summary>Avant de commencer</summary>
        <p>{guide.introduction}</p>
      </details>
      <Heading as="h2" id="les-etapes">
        Les étapes
      </Heading>
      <nav ref={haut} className={styles.navigation} aria-label="Étapes de montage">
        <button
          type="button"
          className="button button--secondary"
          aria-label="Étape précédente"
          disabled={indice <= 0}
          onClick={() => aller(indice - 1)}>
          ‹ Précédent
        </button>
        <span className={styles.position} aria-live="polite">
          Étape {s.numero} sur {total}
        </span>
        <button
          type="button"
          className="button button--primary"
          aria-label="Étape suivante"
          disabled={indice >= total - 1}
          onClick={() => aller(indice + 1)}>
          Suivant ›
        </button>
      </nav>
      <Etape key={s.numero} guide={guide} s={s} />

      <Heading as="h2" id="liste-des-pieces">
        Liste des pièces
      </Heading>
      <p>Le numéro d’une pièce est le même sur toutes les images.</p>
      <div className={styles.defile}>
        <table className={styles.liste}>
          <thead>
            <tr>
              <th>N°</th>
              <th>Pièce</th>
              <th>Quantité</th>
              <th>Dimensions</th>
              <th>Étapes</th>
            </tr>
          </thead>
          <tbody>
            {guide.pieces.map((p) => (
              <tr key={p.repere}>
                <td>
                  <span className={styles.repere}>{p.repere}</span>
                </td>
                <td>{p.designation}</td>
                <td>{p.quantite}</td>
                <td>{dimensions(p)}</td>
                <td>
                  {guide.sous_etapes
                    .filter((x) => x.pieces.some((y) => y.repere === p.repere))
                    .map((x) => (
                      <button
                        key={x.numero}
                        type="button"
                        className={styles.versEtape}
                        aria-label={`Aller à l’étape ${x.numero}`}
                        onClick={() => {
                          aller(x.numero - 1);
                          haut.current?.scrollIntoView({behavior: 'smooth'});
                        }}>
                        {x.numero}
                      </button>
                    ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
