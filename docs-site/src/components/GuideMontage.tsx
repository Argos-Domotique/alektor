import type {ReactNode} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';
import useBrokenLinks from '@docusaurus/useBrokenLinks';
import Heading from '@theme/Heading';

import styles from './guideMontage.module.css';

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

export const ancreSousEtape = (numero: number) => `sous-etape-${numero}`;
const ancrePiece = (repere: number) => `piece-${repere}`;

function Repere({n}: {n: number}): ReactNode {
  return (
    <a className={styles.repere} href={`#${ancrePiece(n)}`} title="Voir dans la liste des pièces">
      {n}
    </a>
  );
}

const dimensions = (p: PieceListe) =>
  p.dimensions
    .map((d) => `${d.section}, ${d.longueur_mm} mm${p.dimensions.length > 1 ? ` (× ${d.quantite})` : ''}`)
    .join(' ; ');

function Vue({sousEtape}: {sousEtape: SousEtape}): ReactNode {
  const src = useBaseUrl(sousEtape.vue);
  return (
    <a href={src} target="_blank" rel="noopener" className={styles.vue}>
      <img
        src={src}
        alt={`Sous-étape ${sousEtape.numero}, ${sousEtape.titre} : vue tirée du modèle 3D, repères ${sousEtape.reperes.join(', ')}`}
        loading="lazy"
      />
    </a>
  );
}

function Etape({s}: {s: SousEtape}): ReactNode {
  return (
    <section className={styles.etape}>
      <Heading as="h3" id={ancreSousEtape(s.numero)} className={styles.titre}>
        <span className={styles.numero}>{s.numero}</span> {s.titre}
      </Heading>
      <div className={styles.corps}>
        <Vue sousEtape={s} />
        <div className={styles.texte}>
          <dl className={styles.besoins}>
            <dt>{s.pose ? 'Pièces' : 'Pièces réglées'}</dt>
            <dd>
              <ul>
                {s.pieces.map((p) => (
                  <li key={p.repere}>
                    <Repere n={p.repere} /> {p.designation}
                    {s.pose ? <> × {p.quantite}</> : null}
                  </li>
                ))}
              </ul>
            </dd>
            <dt>Quincaillerie</dt>
            <dd>
              {s.quincaillerie.length ? (
                <ul>
                  {s.quincaillerie.map((q) => (
                    <li key={q.article}>
                      {q.article} × {q.quantite}
                      {q.reference ? <code className={styles.reference}>{q.reference}</code> : null}
                    </li>
                  ))}
                </ul>
              ) : (
                <p>Aucune.</p>
              )}
            </dd>
            <dt>Outils</dt>
            <dd>{s.outils.join(', ')}.</dd>
          </dl>
          <ol className={styles.consignes}>
            {s.consignes.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ol>
          <div className="alert alert--info">
            <strong>Réglage.</strong> {s.reglage}
          </div>
        </div>
      </div>
    </section>
  );
}

type Props = {
  /** Le JSON du guide, importé par la page depuis static/plans/ : le guide est
   * ainsi dans le HTML construit (ancres, recherche). */
  guide: Guide;
};

/** Le guide de montage d’un bloc, à la manière d’une notice de meuble en kit :
 * la liste des pièces repérées, puis chaque sous-étape avec sa vue zoomée,
 * ses pièces, sa quincaillerie, ses outils, ses consignes et son réglage. */
export default function GuideMontage({guide}: Props): ReactNode {
  // Les repères des vues renvoient aux lignes de la liste des pièces.
  const liens = useBrokenLinks();
  guide.pieces.forEach((p) => liens.collectAnchor(ancrePiece(p.repere)));
  return (
    <div className={styles.guide}>
      <p>{guide.introduction}</p>
      <Heading as="h2" id="liste-des-pieces">
        Liste des pièces
      </Heading>
      <p>
        Le repère d’une pièce est le numéro qui la désigne sur les vues. Les quantités comptent
        toutes les bandes.
      </p>
      <table className={styles.liste}>
        <thead>
          <tr>
            <th>Repère</th>
            <th>Pièce</th>
            <th>Quantité</th>
            <th>Dimensions</th>
            <th>Sous-étapes</th>
          </tr>
        </thead>
        <tbody>
          {guide.pieces.map((p) => (
            <tr key={p.repere} id={ancrePiece(p.repere)}>
              <td>
                <span className={styles.repere}>{p.repere}</span>
              </td>
              <td>{p.designation}</td>
              <td>{p.quantite}</td>
              <td>{dimensions(p)}</td>
              <td>
                {guide.sous_etapes
                  .filter((s) => s.pieces.some((x) => x.repere === p.repere))
                  .map((s, i) => (
                    <span key={s.numero}>
                      {i ? ', ' : ''}
                      <a href={`#${ancreSousEtape(s.numero)}`}>{s.numero}</a>
                    </span>
                  ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <Heading as="h2" id="sous-etapes">
        Sous-étapes
      </Heading>
      {guide.sous_etapes.map((s) => (
        <Etape key={s.numero} s={s} />
      ))}
    </div>
  );
}
