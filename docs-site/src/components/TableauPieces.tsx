import type {ReactNode} from 'react';
import {achat, useCsv, type Ligne} from './csv';
import {ancreFiche} from './ficheCatalogue';
import styles from './tableauPieces.module.css';

type Props = {
  /** Chemin du CSV sous static/, ex. « /plans/pieces-chiffrees.csv ». */
  src: string;
};

// Valeur de montant_eur d’une ligne sans prix (plans/alektor/chiffrage.py).
const SANS_PRIX = 'sans prix';
// Type de fournisseur d’un prix venu d’un devis (chiffrage.SUR_DEVIS).
const SUR_DEVIS = 'sur devis';

type Colonne = {cle: string; titre: string; nombre?: boolean; rendu?: (l: Ligne) => ReactNode};

const euros = (valeur: string) => (valeur && valeur !== SANS_PRIX ? `${valeur} €` : valeur);
// Ouvre la vue du catalogue (CatalogueQuincaillerie, montée sur la page).
const voirEn3D = (l: Ligne) =>
  l.reference ? (
    <a className="button button--secondary button--sm" href={`#${ancreFiche(l.reference)}`}>
      Voir en 3D
    </a>
  ) : null;

// Le prix d’une pièce sur devis est une estimation : il est compté, et signalé.
const prixSignale = (l: Ligne) =>
  l.type_fournisseur === SUR_DEVIS ? (
    <>
      {euros(l.montant_eur)} <span className="badge badge--warning">{SUR_DEVIS}</span>
    </>
  ) : (
    euros(l.montant_eur)
  );
// Seule la quincaillerie (sans longueur de découpe) a sa fiche au catalogue.
const voirEn3DSiQuincaillerie = (l: Ligne) => (l.longueur_mm ? null : voirEn3D(l));

// Colonnes de chaque rubrique du CSV (csv_chiffrage, colonne categorie) et leur titre.
const CATEGORIES: [string, Colonne[]][] = [
  ['Débit', [
    {cle: 'groupe', titre: 'Sous-ensemble'},
    {cle: 'designation', titre: 'Pièce'},
    {cle: 'section', titre: 'Section'},
    {cle: 'longueur_mm', titre: 'Découpe (mm)', nombre: true},
    {cle: 'quantite', titre: 'Qté', nombre: true},
    {cle: 'achat', titre: 'Achat (chutes comprises)', nombre: true, rendu: achat},
    {cle: 'reference', titre: 'Référence'},
    {cle: 'prix', titre: 'P.U.', nombre: true, rendu: (l) => euros(l.prix_unitaire_eur)},
    {cle: 'montant', titre: 'Montant', nombre: true, rendu: (l) => euros(l.montant_eur)},
  ]],
  ['Quincaillerie', [
    {cle: 'groupe', titre: 'Sous-ensemble'},
    {cle: 'designation', titre: 'Usage'},
    {cle: 'article', titre: 'Article'},
    {cle: 'besoin', titre: 'Besoin', nombre: true},
    {cle: 'achat', titre: 'Achat', nombre: true, rendu: achat},
    {cle: 'prix', titre: 'P.U.', nombre: true, rendu: (l) => euros(l.prix_unitaire_eur)},
    {cle: 'montant', titre: 'Montant', nombre: true, rendu: (l) => euros(l.montant_eur)},
    {cle: 'catalogue', titre: 'Catalogue', rendu: voirEn3D},
  ]],
  ['Nettoyage', [
    {cle: 'groupe', titre: 'Sous-ensemble'},
    {cle: 'designation', titre: 'Pièce ou usage'},
    {cle: 'section', titre: 'Section'},
    {cle: 'longueur_mm', titre: 'Découpe (mm)', nombre: true},
    {cle: 'achat', titre: 'Achat', nombre: true, rendu: achat},
    {cle: 'reference', titre: 'Référence'},
    {cle: 'prix', titre: 'P.U.', nombre: true, rendu: (l) => euros(l.prix_unitaire_eur)},
    {cle: 'montant', titre: 'Montant', nombre: true, rendu: prixSignale},
    {cle: 'catalogue', titre: 'Catalogue', rendu: voirEn3DSiQuincaillerie},
  ]],
  ['Portes', [
    {cle: 'groupe', titre: 'Sous-ensemble'},
    {cle: 'designation', titre: 'Pièce ou usage', rendu: (l) => (
      <>
        {l.designation}
        {l.lien && (
          <>
            {' '}
            (<a href={l.lien}>liste d’achat de Thyra</a>)
          </>
        )}
      </>
    )},
    {cle: 'section', titre: 'Section'},
    {cle: 'article', titre: 'Article'},
    {cle: 'achat', titre: 'Achat', nombre: true, rendu: achat},
    {cle: 'prix', titre: 'P.U.', nombre: true, rendu: (l) => euros(l.prix_unitaire_eur)},
    {cle: 'montant', titre: 'Montant', nombre: true, rendu: (l) => euros(l.montant_eur)},
    {cle: 'releve', titre: 'Relevé', rendu: (l) => date(l.date_releve)},
  ]],
  ['Outils', [
    {cle: 'groupe', titre: 'Premier sous-ensemble'},
    {cle: 'designation', titre: 'Usage'},
    {cle: 'article', titre: 'Article'},
    {cle: 'achat', titre: 'Achat', nombre: true, rendu: achat},
    {cle: 'montant', titre: 'Montant', nombre: true, rendu: (l) => euros(l.montant_eur)},
  ]],
];

function date(iso: string): string {
  const [a, m, j] = iso.split('-');
  return a && m && j ? `${j}/${m}/${a}` : iso;
}

/**
 * La liste des pièces chiffrée, lue dans le CSV que génère le modèle : un
 * tableau par rubrique (débit, quincaillerie, nettoyage, portes, outils) et son
 * sous-total, puis le total daté du relevé de prix le plus ancien. Une ligne
 * sans prix est surlignée, et le total se dit partiel. Dans la rubrique
 * Nettoyage, une pièce sur devis porte la mention « sur devis » à côté de son
 * montant ; dans la rubrique Portes, une porte a le lien vers la liste d’achat
 * de Thyra. Chaque ligne de quincaillerie a son bouton « Voir en 3D », qui
 * ouvre sa fiche du catalogue.
 */
export default function TableauPieces({src}: Props): ReactNode {
  const lignes = useCsv(src);
  if (lignes === 'erreur') return <p>La liste des pièces n’a pas pu être chargée.</p>;
  if (!lignes) return <p>Chargement de la liste des pièces…</p>;
  const total = lignes.find((l) => l.categorie === 'Total');
  const sousTotal = (categorie: string) =>
    lignes.find((l) => l.categorie === 'Sous-total' && l.designation === categorie);
  return (
    <>
      {total && (
        <p className={styles.total}>
          {total.designation} : {euros(total.montant_eur)} TTC — prix relevés au plus tôt le{' '}
          {date(total.date_releve)}.
        </p>
      )}
      {CATEGORIES.map(([categorie, colonnes]) => (
        <details key={categorie}>
          <summary>
            {categorie} : {euros(sousTotal(categorie)?.montant_eur ?? '')}
          </summary>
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
                {lignes
                  .filter((l) => l.categorie === categorie)
                  .map((l, i) => (
                    <tr key={i} className={l.montant_eur === SANS_PRIX ? styles.sansPrix : undefined}>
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
        </details>
      ))}
    </>
  );
}
