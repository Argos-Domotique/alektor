import type {ReactNode} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

import styles from './apercuPlanche.module.css';

type Props = {
  /** La planche PDF sous static/ (ex. /plans/01-vue-d-ensemble.pdf). */
  pdf: string;
  /** Son aperçu SVG, régénéré avec elle (ex. /plans/apercu-01-vue-d-ensemble.svg). */
  apercu: string;
  titre: string;
  children: ReactNode;
};

/** Une planche A3 : son aperçu, qui ouvre le PDF, puis son titre et son contenu. */
export default function ApercuPlanche({pdf, apercu, titre, children}: Props): ReactNode {
  const url = useBaseUrl(pdf);
  return (
    <figure className={styles.planche}>
      <a href={url} target="_blank" rel="noopener noreferrer" className={styles.lien}>
        <img
          className={styles.apercu}
          src={useBaseUrl(apercu)}
          alt={`Aperçu de la planche ${titre}`}
          loading="lazy"
        />
      </a>
      <figcaption>
        <a href={url} target="_blank" rel="noopener noreferrer" className={styles.titre}>
          {titre}
        </a>
        {children}
      </figcaption>
    </figure>
  );
}

/** La grille des aperçus. */
export function Planches({children}: {children: ReactNode}): ReactNode {
  return <div className={styles.grille}>{children}</div>;
}
