import {createContext, useContext, useState, type ReactNode} from 'react';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import {useCsv, type Ligne} from './csv';
import {ancreFiche} from './ficheCatalogue';
import VuePiece from './VuePiece';
import styles from './noticeMontage.module.css';

/**
 * La page d’un guide de montage, copiée de « Monter la porte » de Thyra
 * (NoticeMontage.tsx) : une sous-étape à la fois, ses cotes dans l’image, ses
 * pièces et sa visserie en cartes.
 */

// Les notices sont écrites par plans/generer.py (plans/alektor/guides.py), avec
// une image SVG par sous-étape, la notice à imprimer (PDF) et la liste d’achat
// (CSV) à côté d’elles sous static/plans/.
type Quincaillerie = {
  designation: string;
  article: string;
  reference: string;
  fournie_avec: string;
  quantite: number;
  mesure: string;
};
type SousEtape = {
  numero: number;
  image: string;
  titre: string;
  consignes: string[];
  /** La notice d’un autre, à suivre à cette sous-étape (une porte Thyra). */
  liens?: {texte: string; url: string}[];
  pieces: PieceEtape[];
  quincaillerie: Quincaillerie[];
};
type Etape = {numero: number; titre: string; sous_etapes: SousEtape[]};
export type Notice = {titre: string; pdf: string; liste: string; etapes: Etape[]};
type PieceEtape = {
  designation: string;
  section: string;
  quantite: number;
  references: string[];
};

const nombre = (x: number) => x.toLocaleString('fr-FR', {maximumFractionDigits: 3});

function Repere({reference}: {reference: string}): ReactNode {
  return <code>{reference}</code>;
}

function quantite(q: Quincaillerie): string {
  if (q.mesure === 'u') return `${q.quantite}`;
  const metres = q.quantite;
  return metres < 1 ? `${nombre(Math.round(metres * 1000))} mm` : `${nombre(metres)} m`;
}

/** La liste d’achat du bloc (les liens « Où l’acheter »), lue à côté de la notice. */
const ContexteAchats = createContext<Ligne[]>([]);

// La vue 3D de l’abri et du préau : une pièce par nœud.
const MODELE = '/plans/abri-preau.glb';

// Les modèles 3D des articles de visserie : un nœud par repère (extras « reference »).
const CATALOGUE_3D = '/plans/catalogue.glb';

/** La ligne de la liste d’achat d’un repère, avec son lien vers le vendeur :
 *  d’abord celle de la même pièce, sinon une autre ligne du même repère (une
 *  équerre est découpée dans la cornière : le lien de la cornière). */
function ligneAchat(lignes: Ligne[], reference: string, designation?: string): Ligne | undefined {
  const candidates = lignes.filter((l) => l.reference === reference && l.lien);
  return candidates.find((l) => l.designation === designation) ?? candidates[0];
}

/** Le nom d’une pièce ou d’un article : un lien vers sa page d’achat chez le
 *  vendeur (le même que « Où l’acheter » de la liste d’achat), sinon du texte. */
function NomAchat({nom, ligne}: {nom: string; ligne?: Ligne}): ReactNode {
  if (!ligne?.lien) return <strong>{nom}</strong>;
  return (
    <a
      className={styles.nom}
      href={ligne.lien}
      target="_blank"
      rel="noopener noreferrer"
      title={`L’acheter${ligne.type_fournisseur ? ` (${ligne.type_fournisseur})` : ''}`}>
      {nom}
    </a>
  );
}

function PiecesEtape({pieces}: {pieces: PieceEtape[]}): ReactNode {
  const lignes = useContext(ContexteAchats);
  if (!pieces.length) return null;
  return (
    <>
      <h4 className={styles.titreListe}>Pièces</h4>
      <ul className={styles.cartes}>
        {pieces.map((p) => {
          const [reference] = p.references;
          return (
            <li key={`${p.designation} ${p.section}`} className={styles.carte}>
              <VuePiece
                src={MODELE}
                titre={p.designation}
                garder={(d) =>
                  d.kit === p.designation || (d.designation === p.designation && d.section === p.section)
                }
              />
              <div className={styles.legende}>
                <NomAchat nom={p.designation} ligne={ligneAchat(lignes, reference, p.designation)} />{' '}
                <span className={styles.quantite}>× {p.quantite}</span>
                <div className={styles.section}>{p.section}</div>
                <div>
                  Repère <Repere reference={reference} />
                </div>
              </div>
            </li>
          );
        })}
      </ul>
    </>
  );
}

function QuincaillerieEtape({lignes: articles}: {lignes: Quincaillerie[]}): ReactNode {
  const lignes = useContext(ContexteAchats);
  if (!articles.length) return null;
  return (
    <>
      <h4 className={styles.titreListe}>Visserie et collage</h4>
      <ul className={styles.cartes}>
        {articles.map((q) => (
          <li key={q.designation} className={styles.carte}>
            {q.reference ? (
              <VuePiece src={CATALOGUE_3D} titre={q.article} garder={(d) => d.reference === q.reference} />
            ) : (
              <VuePiece src={MODELE} titre={q.fournie_avec} garder={(d) => d.designation === q.fournie_avec || d.kit === q.fournie_avec} />
            )}
            <div className={styles.legende}>
              <NomAchat nom={q.article} ligne={ligneAchat(lignes, q.reference)} />{' '}
              <span className={styles.quantite}>× {quantite(q)}</span>
              {q.designation !== q.article && <div className={styles.section}>{q.designation}</div>}
              <div>
                {q.reference ? (
                  <>
                    Repère{' '}
                    <Link
                      to={`/docs/features/plans-abri-preau#${ancreFiche(q.reference)}`}
                      title="Sa fiche dans le catalogue">
                      <Repere reference={q.reference} />
                    </Link>
                  </>
                ) : (
                  <>fourni avec « {q.fournie_avec} »</>
                )}
              </div>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}

/** Une sous-étape : son image, ses consignes, ses pièces et sa visserie. */
function EtapeNotice({etape, sous}: {etape: Etape; sous: SousEtape}): ReactNode {
  const src = useBaseUrl(`/plans/${sous.image}`);
  const total = etape.sous_etapes.length;
  return (
    <section className={styles.etape}>
      <h3 className={styles.titre}>
        <span className={styles.numero}>{etape.numero}</span> {etape.titre}
      </h3>
      <p className={styles.sousTitre}>
        {etape.numero}.{sous.numero} — sous-étape {sous.numero} sur {total}
      </p>
      <img
        className={styles.image}
        src={src}
        alt={`Étape ${etape.numero}.${sous.numero} : ${sous.titre}`}
      />
      <ol className={styles.consignes}>
        {sous.consignes.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ol>
      {sous.liens?.map((l) => (
        <p key={l.url}>
          <a href={l.url} target="_blank" rel="noopener noreferrer">
            {l.texte}
          </a>
        </p>
      ))}
      <PiecesEtape pieces={sous.pieces} />
      <QuincaillerieEtape lignes={sous.quincaillerie} />
    </section>
  );
}

/**
 * Les sous-étapes du guide, une à la fois : Suivant passe à la sous-étape
 * suivante, puis à l’étape suivante. Les boutons sont au-dessus de l’image :
 * ils restent à la même place d’une sous-étape à l’autre, et la page ne défile
 * pas.
 */
export function Etapes({notice}: {notice: Notice}): ReactNode {
  const csv = useCsv(`/plans/${notice.liste}`);
  const achats = Array.isArray(csv) ? csv : [];
  const pages = notice.etapes.flatMap((e) => e.sous_etapes.map((s) => ({etape: e, sous: s})));
  const [indice, setIndice] = useState(0);
  const derniere = pages.length - 1;
  const {etape, sous} = pages[indice];
  const aller = (pas: number) => setIndice((i) => Math.min(derniere, Math.max(0, i + pas)));
  return (
    <div className={styles.pasAPas}>
      <nav className={styles.navigation} aria-label={`Étapes de montage, ${notice.titre}`}>
        <button
          type="button"
          className="button button--secondary"
          aria-label="Étape précédente"
          disabled={indice <= 0}
          onClick={() => aller(-1)}>
          ‹ Précédent
        </button>
        <span className={styles.position} aria-live="polite">
          Étape {etape.numero} sur {notice.etapes.length} · {sous.numero}/{etape.sous_etapes.length}
        </span>
        <button
          type="button"
          className="button button--primary"
          aria-label="Étape suivante"
          disabled={indice >= derniere}
          onClick={() => aller(1)}>
          Suivant ›
        </button>
      </nav>
      <ContexteAchats.Provider value={achats}>
        <EtapeNotice etape={etape} sous={sous} />
      </ContexteAchats.Provider>
    </div>
  );
}

/** Un lien vers la notice PDF du guide, à imprimer. */
export function TelechargerNotice({notice}: {notice: Notice}): ReactNode {
  const base = useBaseUrl('/plans/');
  return (
    <ul>
      <li>
        <a href={`${base}${notice.pdf}`} target="_blank" rel="noopener">
          Notice de montage, {notice.titre} (PDF, A4)
        </a>{' '}
        : {notice.etapes.length} étapes, {notice.etapes.reduce((t, e) => t + e.sous_etapes.length, 0)}{' '}
        sous-étapes.
      </li>
    </ul>
  );
}
