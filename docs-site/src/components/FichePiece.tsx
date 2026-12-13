import type {ReactNode} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

import styles from './fichePiece.module.css';

type Props = {
  /** Dessin SVG tiré du modèle, sous static/ (ex. /plans/nettoyage-palier.svg). */
  image: string;
  nom: string;
  children: ReactNode;
};

/** Une pièce du nettoyage (ou un terme du lexique) : son dessin tiré du modèle
 * 3D à gauche, son nom, ce qu’elle fait et sa fiche produit à droite. */
export default function FichePiece({image, nom, children}: Props): ReactNode {
  return (
    <figure className={styles.fiche}>
      <img
        className={styles.dessin}
        src={useBaseUrl(image)}
        alt={`${nom}, dessin tiré du modèle 3D`}
        loading="lazy"
      />
      <figcaption className={styles.texte}>
        <strong className={styles.nom}>{nom}</strong>
        {children}
      </figcaption>
    </figure>
  );
}
