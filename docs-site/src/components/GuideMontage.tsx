import {useEffect, useRef, useState, type ReactNode} from 'react';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Heading from '@theme/Heading';

import {ancreFiche, euros} from './ficheCatalogue';
import styles from './guideMontage.module.css';
import VuePiece from './VuePiece';

/** Le guide d’un bloc tel que l’écrit plans/alektor/guides.py (donnees). */
type Dimension = {section: string; longueur_mm: number; quantite: number};
/** Le produit réel (plans/produits.csv) : ce qu’on achète, sa fiche, ses cotes
 *  de montage et son prix, ou ce qu’il faut demander au devis. */
type Fiche = {
  nature: 'acheté' | 'débité' | 'sur devis';
  produit: string;
  vendeur: string;
  url: string;
  cotes: string[];
  a_mesurer: string[];
  fabrication: string;
  prix: {montant_eur: number; unite: string; date: string; sur_devis: boolean};
};
type PieceListe = {
  repere: number;
  designation: string;
  quantite: number;
  dimensions: Dimension[];
  reference: string;
  fiche: Fiche;
};
type PieceEtape = {repere: number; designation: string; quantite: number};
type Quincaillerie = {
  article: string;
  reference: string;
  /** Une lettre ; vide pour ce qui est fourni avec une pièce. */
  repere: string;
  /** La désignation de la pièce avec laquelle elle s’achète, sinon vide. */
  fournie_avec: string;
  quantite: number;
  fiche: Fiche | null;
};
type QuincaillerieListe = {
  repere: string;
  reference: string;
  article: string;
  quantite: number;
  fiche: Fiche;
};
/** Une ligne du tableau sous l’image : ce qu’on mesure, d’où, combien. */
type Cote = {objet: string; quoi: string; valeur: string};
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
  /** Les guides détaillés (ticket #50) : le chapitre, l’opération, les cotes. */
  partie?: string;
  operation?: string;
  cotes?: Cote[];
};
export type Guide = {
  bloc: string;
  titre: string;
  etape: {numero: number; nom: string};
  introduction: string;
  pieces: PieceListe[];
  quincaillerie: QuincaillerieListe[];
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

const ancreProduit = (repere: number | string) => `produit-${repere}`;

/** Le nom d’une pièce ou d’une quincaillerie, qui mène à sa fiche produit ; sans
 *  fiche (faite sur devis), à ce qu’il faut demander, dans la liste dessous. */
function NomProduit({nom, repere, fiche}: {nom: string; repere: number | string; fiche: Fiche}): ReactNode {
  return fiche.url ? (
    <a href={fiche.url} target="_blank" rel="noopener" title={`${fiche.produit}, chez ${fiche.vendeur}`}>
      {nom}
    </a>
  ) : (
    <a href={`#${ancreProduit(repere)}`} title="Ce qu’il faut demander au devis">
      {nom}
    </a>
  );
}

/** Ce qu’on achète : produit, vendeur, cotes de montage, prix, devis. */
function Produit({fiche}: {fiche: Fiche}): ReactNode {
  const {prix} = fiche;
  return (
    <>
      <div>
        {fiche.url ? (
          <a href={fiche.url} target="_blank" rel="noopener">
            {fiche.produit}
          </a>
        ) : (
          fiche.produit
        )}
        {fiche.vendeur && ` (${fiche.vendeur})`}
      </div>
      <div className={styles.section}>{[...fiche.cotes, ...fiche.a_mesurer].join(' ; ')}</div>
      {fiche.fabrication && (
        <div className={styles.section}>
          <strong>{fiche.nature === 'sur devis' ? 'À demander au devis' : 'À couper'} :</strong>{' '}
          {fiche.fabrication}
        </div>
      )}
      <div className={styles.section}>
        {euros(prix.montant_eur)} / {prix.unite}
        {prix.sur_devis && ' (estimation, à confirmer par devis)'}
      </div>
    </>
  );
}

/** Ce qu’on fait des pièces de l’étape, d’après son opération. */
const titrePieces = (s: SousEtape) => {
  if (s.pose) return 'Pièces';
  if (['tracer', 'couper', 'percer'].includes(s.operation ?? '')) return 'Pièces à préparer';
  if (s.operation === 'fixer') return 'Pièces à fixer';
  if (s.operation === 'vérifier') return 'Pièces à vérifier';
  if (s.operation === 'poser' || s.operation === 'présenter') return 'Pièces à mettre en place';
  return 'Pièces à régler';
};

/** Les cotes de l’image, une ligne chacune ; l’objet n’est nommé qu’une fois. */
function Cotes({cotes}: {cotes: Cote[]}): ReactNode {
  if (!cotes.length) return null;
  return (
    <div className={styles.defile}>
      <table className={styles.cotes}>
        <caption>Les cotes de l’image</caption>
        <tbody>
          {cotes.map((c, i) => (
            <tr key={`${c.objet}-${c.quoi}`}>
              <th scope="row">{cotes[i - 1]?.objet === c.objet ? '' : c.objet}</th>
              <td>{c.quoi}</td>
              <td className={styles.valeur}>{c.valeur}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Une carte par pièce : sa vue 3D à tourner, son repère sur l’image, son nom. */
function Pieces({guide, s}: {guide: Guide; s: SousEtape}): ReactNode {
  return (
    <>
      <h4 className={styles.titreListe}>{titrePieces(s)}</h4>
      <ul className={styles.cartes}>
        {s.pieces.map((p) => {
          const piece = guide.pieces.find((x) => x.repere === p.repere);
          return (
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
              <strong>
                {piece ? (
                  <NomProduit nom={p.designation} repere={p.repere} fiche={piece.fiche} />
                ) : (
                  p.designation
                )}
              </strong>
              {s.pose && <span className={styles.quantite}> × {p.quantite}</span>}
              <div className={styles.section}>
                {sections(piece)}
              </div>
            </div>
          </li>
          );
        })}
      </ul>
    </>
  );
}

/** La quincaillerie : en 3D quand elle est au catalogue ; fournie avec une
 *  pièce, elle nomme cette pièce et mène à sa fiche. */
function QuincaillerieEtape({guide, articles}: {guide: Guide; articles: Quincaillerie[]}): ReactNode {
  if (!articles.length) return null;
  return (
    <>
      <h4 className={styles.titreListe}>Quincaillerie</h4>
      <ul className={styles.cartes}>
        {articles.map((q) => {
          const avec = guide.pieces.find((p) => p.designation === q.fournie_avec);
          return (
          <li key={q.article} className={styles.carte}>
            {q.reference && (
              <VuePiece
                src={CATALOGUE}
                titre={q.article}
                garder={(d) => d.reference === q.reference}
              />
            )}
            <div className={styles.legende}>
              {q.repere && (
                <>
                  <span className={styles.repere} title="Son repère dans la liste de la quincaillerie">
                    {q.repere}
                  </span>{' '}
                </>
              )}
              <strong>
                {q.fiche ? (
                  <NomProduit nom={q.article} repere={q.repere} fiche={q.fiche} />
                ) : avec ? (
                  <NomProduit nom={q.article} repere={avec.repere} fiche={avec.fiche} />
                ) : (
                  q.article
                )}
              </strong>
              <span className={styles.quantite}> × {q.quantite}</span>
              {q.fournie_avec && (
                <div className={styles.section}>
                  Fournie avec : {q.fournie_avec}
                  {avec && ` (n° ${avec.repere})`}
                </div>
              )}
              {q.reference && (
                <div>
                  <Link to={`/docs/features/plans-abri-preau#${ancreFiche(q.reference)}`} title="Sa fiche du catalogue">
                    <code>{q.reference}</code>
                  </Link>
                </div>
              )}
            </div>
          </li>
          );
        })}
      </ul>
    </>
  );
}

function Etape({guide, s}: {guide: Guide; s: SousEtape}): ReactNode {
  const src = useBaseUrl(s.vue);
  return (
    <section className={styles.etape}>
      {s.partie && <p className={styles.partie}>{s.partie}</p>}
      <h3 className={styles.titre}>
        <span className={styles.numero}>{s.numero}</span> {s.titre}
      </h3>
      <a
        href={src}
        target="_blank"
        rel="noopener"
        className={s.cotes ? styles.imageCotee : styles.image}
        title="Ouvrir l’image en grand">
        <img
          src={src}
          alt={`Étape ${s.numero}, ${s.titre} : vue tirée du modèle 3D, repères ${s.reperes.join(', ')}`}
        />
      </a>
      {s.cotes && <Cotes cotes={s.cotes} />}
      <ol className={styles.consignes}>
        {s.consignes.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ol>
      <div className="alert alert--info">
        <strong>C’est bon quand :</strong> {s.reglage}
      </div>
      <Pieces guide={guide} s={s} />
      <QuincaillerieEtape guide={guide} articles={s.quincaillerie} />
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
 * carte 3D par pièce et par quincaillerie, dont le nom mène à la fiche du
 * produit réel. La liste des pièces du bloc et celle de sa quincaillerie sont
 * dessous ; les numéros d’étape y ramènent. « #etape-5 » ouvre l’étape 5.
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
              <th>Produit à acheter</th>
              <th>Étapes</th>
            </tr>
          </thead>
          <tbody>
            {guide.pieces.map((p) => (
              <tr key={p.repere} id={ancreProduit(p.repere)}>
                <td>
                  <span className={styles.repere}>{p.repere}</span>
                </td>
                <td>
                  <NomProduit nom={p.designation} repere={p.repere} fiche={p.fiche} />
                </td>
                <td>{p.quantite}</td>
                <td>{dimensions(p)}</td>
                <td>
                  <Produit fiche={p.fiche} />
                </td>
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

      {guide.quincaillerie.length > 0 && (
        <>
          <Heading as="h2" id="liste-de-la-quincaillerie">
            Liste de la quincaillerie
          </Heading>
          <p>Ce qui est fourni avec une pièce n’y est pas : sa carte dit avec laquelle.</p>
          <div className={styles.defile}>
            <table className={styles.liste}>
              <thead>
                <tr>
                  <th>Repère</th>
                  <th>Quincaillerie</th>
                  <th>Quantité</th>
                  <th>Produit à acheter</th>
                </tr>
              </thead>
              <tbody>
                {guide.quincaillerie.map((q) => (
                  <tr key={q.repere} id={ancreProduit(q.repere)}>
                    <td>
                      <span className={styles.repere}>{q.repere}</span>
                    </td>
                    <td>
                      <NomProduit nom={q.article} repere={q.repere} fiche={q.fiche} />
                    </td>
                    <td>{q.quantite}</td>
                    <td>
                      <Produit fiche={q.fiche} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
