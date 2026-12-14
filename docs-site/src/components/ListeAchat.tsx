import {useState, type ReactNode} from 'react';
import Link from '@docusaurus/Link';
import Apercu3D, {type Donnees} from './Apercu3D';
import {achat, useCsv, type Ligne} from './csv';
import {ancreFiche} from './ficheCatalogue';
import styles from './tableauPieces.module.css';
import stylesApercu from './apercu3D.module.css';

type Props = {
  /** Chemin du CSV sous static/, ex. « /plans/guide-lavage-pieces.csv ». */
  src: string;
  /** La vue 3D où chaque pièce se voit seule, ex. « /plans/abri-preau.glb ». */
  modele: string;
};

// Valeurs du CSV (liste_achat, plans/alektor/guides.py).
const SANS_PRIX = 'sans prix';
const PIECES = 'Pièces';
const QUINCAILLERIE = 'Quincaillerie';
const OUTILLAGE = 'Outillage';
const CATEGORIES = [PIECES, QUINCAILLERIE, OUTILLAGE];
const SOUS_TOTAL = 'Sous-total';
const TOTAL = 'Total';

type Colonne = {cle: string; titre: string; nombre?: boolean; rendu?: (l: Ligne) => ReactNode};

const euros = (valeur: string) => (valeur && valeur !== SANS_PRIX ? `${valeur} €` : valeur);

function vendeur(l: Ligne): ReactNode {
  if (!l.lien) return l.signalement || '';
  return (
    <a href={l.lien} target="_blank" rel="noopener noreferrer">
      {l.type_fournisseur || 'Acheter'}
    </a>
  );
}

const ARTICLE: Colonne = {cle: 'article', titre: 'Article'};
// Le repère d’une ligne : sa référence, que citent les guides de montage.
const REPERE: Colonne = {cle: 'reference', titre: 'Repère', rendu: (l) => <code>{l.reference}</code>};
// En quincaillerie, le repère mène à la fiche de l’article dans le catalogue.
const REPERE_FICHE: Colonne = {
  ...REPERE,
  rendu: (l) => (
    <Link to={`/docs/features/plans-abri-preau#${ancreFiche(l.reference)}`} title="Sa fiche dans le catalogue">
      <code>{l.reference}</code>
    </Link>
  ),
};
const ACHAT: Colonne = {cle: 'achat', titre: 'Achat', nombre: true, rendu: achat};
const PU: Colonne = {cle: 'prix', titre: 'P.U.', nombre: true, rendu: (l) => euros(l.prix_unitaire_eur)};
const MONTANT: Colonne = {cle: 'montant', titre: 'Montant', nombre: true, rendu: (l) => euros(l.montant_eur)};
const LIEN: Colonne = {cle: 'lien', titre: 'Où l’acheter', rendu: vendeur};

// Les colonnes de chaque partie de la liste (liste_achat).
const COLONNES: Record<string, Colonne[]> = {
  [PIECES]: [
    REPERE,
    {cle: 'groupe', titre: 'Groupe'},
    {cle: 'designation', titre: 'Pièce'},
    ARTICLE,
    {cle: 'longueur_mm', titre: 'Longueur (mm)', nombre: true},
    {cle: 'quantite', titre: 'Qté', nombre: true},
    {...ACHAT, titre: 'Achat (chutes comprises)'},
    PU,
    MONTANT,
    LIEN,
  ],
  [QUINCAILLERIE]: [
    REPERE_FICHE,
    {cle: 'groupe', titre: 'Assemblages'},
    {cle: 'designation', titre: 'Usage'},
    ARTICLE,
    {cle: 'besoin', titre: 'Besoin', nombre: true, rendu: (l) => `${l.besoin} ${l.mesure}`},
    ACHAT,
    PU,
    MONTANT,
    LIEN,
  ],
  [OUTILLAGE]: [
    {cle: 'designation', titre: 'Usage'},
    ARTICLE,
  ],
};

const TITRES: Record<string, string> = {
  [PIECES]: 'Pièces',
  [QUINCAILLERIE]: 'Quincaillerie',
  [OUTILLAGE]: 'Outillage, à part (hors du total)',
};

/** La colonne qui ouvre la pièce d’une ligne, seule, dans la vue 3D. */
const voirEn3D = (ouvrir: (l: Ligne) => void): Colonne => ({
  cle: 'vue',
  titre: '3D',
  rendu: (l) => (
    <button type="button" className={stylesApercu.bouton} onClick={() => ouvrir(l)}>
      Voir en 3D
    </button>
  ),
});

function date(iso: string): string {
  const [a, m, j] = iso.split('-');
  return a && m && j ? `${j}/${m}/${a}` : iso;
}

function Tableau({lignes, colonnes}: {lignes: Ligne[]; colonnes: Colonne[]}): ReactNode {
  return (
    <div className={styles.defilement}>
      <table>
        <thead>
          <tr>
            {colonnes.map((c) => (
              <th key={c.cle}>{c.titre}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {lignes.map((l, i) => (
            <tr key={i} className={l.signalement ? styles.sansPrix : undefined}>
              {colonnes.map((c) => (
                <td key={c.cle} className={c.nombre ? styles.nombre : undefined}>
                  {c.rendu ? c.rendu(l) : l[c.cle]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Les nœuds de la vue 3D qui sont la pièce d’une ligne : même désignation,
 *  section, matériau et longueur (les extras de plans/alektor/export.py) ; pour
 *  une porte Thyra, achetée entière, une de ses pièces, qui amène les autres. */
const estLaPiece = (l: Ligne) => (d: Donnees) =>
  d.kit === l.designation ||
  (d.designation === l.designation &&
    d.section === l.section &&
    d.materiau === l.materiau &&
    String(d.longueur_mm) === l.longueur_mm);

function FicheAchat({l}: {l: Ligne}): ReactNode {
  return (
    <dl className={stylesApercu.fiche}>
      <dt>Groupe</dt>
      <dd>{l.groupe}</dd>
      <dt>Section</dt>
      <dd>{l.section}</dd>
      <dt>Matériau</dt>
      <dd>{l.materiau}</dd>
      <dt>Longueur</dt>
      <dd>{l.longueur_mm} mm</dd>
      <dt>Quantité</dt>
      <dd>{l.quantite}</dd>
      {l.cotes && (
        <>
          <dt>Cotes du produit</dt>
          <dd>{l.cotes}</dd>
        </>
      )}
      {l.a_mesurer && (
        <>
          <dt>À mesurer à réception</dt>
          <dd>{l.a_mesurer}</dd>
        </>
      )}
      {l.fabrication && (
        <>
          <dt>À faire faire ou à couper</dt>
          <dd>{l.fabrication}</dd>
        </>
      )}
    </dl>
  );
}

/**
 * La liste d’achat d’un bloc, copiée de Thyra (TableauPieces.tsx) : le total
 * daté du relevé de prix le plus ancien, puis une partie repliée par catégorie,
 * chaque ligne avec le lien vers son vendeur. Une ligne sans prix, sur devis ou
 * sans lien est surlignée ; l’outillage, sans prix, dit les sous-étapes qui s’en
 * servent.
 */
export default function ListeAchat({src, modele}: Props): ReactNode {
  const lignes = useCsv(src);
  const [piece, setPiece] = useState<Ligne | null>(null);
  if (lignes === 'erreur') return <p>La liste d’achat n’a pas pu être chargée.</p>;
  if (!lignes) return <p>Chargement de la liste d’achat…</p>;
  const total = lignes.find((l) => l.categorie === TOTAL);
  const sousTotal = (categorie: string) =>
    lignes.find((l) => l.categorie === SOUS_TOTAL && l.designation.startsWith(categorie));
  return (
    <>
      {total && (
        <p className={styles.total}>
          {total.designation} : {euros(total.montant_eur)} TTC pour le bloc, pièces et
          quincaillerie — prix relevés au plus tôt le {date(total.date_releve)}.
        </p>
      )}
      {CATEGORIES.map((categorie) => {
        const partie = lignes.filter((l) => l.categorie === categorie);
        if (!partie.length) return null;
        const somme = sousTotal(categorie);
        return (
          <details key={categorie}>
            <summary>
              {TITRES[categorie]} : {partie.length} ligne{partie.length > 1 ? 's' : ''}
              {somme && <>, {euros(somme.montant_eur)}</>}
            </summary>
            <Tableau
              lignes={partie}
              colonnes={categorie === PIECES ? [...COLONNES[PIECES], voirEn3D(setPiece)] : COLONNES[categorie]}
            />
          </details>
        );
      })}
      {piece && (
        <Apercu3D src={modele} titre={piece.designation} garder={estLaPiece(piece)} onFermer={() => setPiece(null)}>
          <FicheAchat l={piece} />
        </Apercu3D>
      )}
    </>
  );
}
