import type {ReactNode} from 'react';
import Link from '@docusaurus/Link';
import Layout from '@theme/Layout';
import Heading from '@theme/Heading';

import {AnimationPoulailler, VuePoulailler} from '../components/AccueilPoulailler';
import styles from './accueil.module.css';

const MODELE = '/plans/abri-preau.glb';

export default function Home(): ReactNode {
  return (
    <Layout
      title="Accueil"
      description="Alektor, un poulailler surélevé à construire soi-même : plans, liste des pièces et guides de montage.">
      <main className={`container margin-vert--lg ${styles.page}`}>
        <AnimationPoulailler src={MODELE} />
        <div className={styles.titre}>
          <Heading as="h1">Alektor</Heading>
          <p className={styles.chapeau}>
            Un poulailler pour 30 poules, à construire soi-même : un abri isolé sur pieux, un préau
            grillagé, et un nettoyage par tapis et jets d’eau, dessinés pièce par pièce.
          </p>
        </div>

        <section className={styles.bloc}>
          <Heading as="h2">Faites-le tourner</Heading>
          <VuePoulailler src={MODELE} />
          <p className={styles.note}>
            Les pièces une à une, les étapes de montage et l’animation du nettoyage sont sur la page{' '}
            <Link to="/docs/features/plans-abri-preau">Plans</Link>.
          </p>
        </section>
      </main>
    </Layout>
  );
}
