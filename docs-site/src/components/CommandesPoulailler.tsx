import type {ReactNode} from 'react';

import {VITESSES} from './cycleNettoyage';
import type {Vie} from './viePoulailler';
import styles from './vue3D.module.css';

/** « Animer le poulailler » en cours : ses commandes, le jour et la phrase affichés. */
export type AnimationVie = {
  lecture: boolean;
  vitesse: number;
  confinement: boolean;
  indice: number;
  phrase: string;
};

export const departVie: AnimationVie = {
  lecture: true,
  vitesse: 1,
  confinement: false,
  indice: 0,
  phrase: '',
};

/** Sous la vue : lecture et pause, curseur par jour, Confinement, vitesse, arrêt ;
 *  puis la phrase de l’instant et l’avertissement du scénario. */
export default function CommandesPoulailler({
  vie,
  animation,
  allerAuJour,
  regler,
  arreter,
}: {
  vie: Vie;
  animation: AnimationVie;
  allerAuJour: (indice: number) => void;
  regler: (changement: Partial<AnimationVie>) => void;
  arreter: () => void;
}): ReactNode {
  const jour = vie.jours[animation.indice];
  return (
    <section className={styles.etapes} aria-label="Animation du poulailler">
      <div className={styles.curseur}>
        <button
          type="button"
          className={styles.lecture}
          aria-label={animation.lecture ? 'Pause' : 'Lecture'}
          onClick={() => regler({lecture: !animation.lecture})}>
          {animation.lecture ? '❚❚' : '▶'}
        </button>
        <input
          type="range"
          min={0}
          max={vie.jours.length - 1}
          step={1}
          value={animation.indice}
          aria-label="Jour"
          aria-valuetext={`Semaine ${jour.semaine}, ${jour.jour}`}
          onChange={(e) => allerAuJour(Number(e.target.value))}
        />
        <button
          type="button"
          className={styles.bascule}
          aria-pressed={animation.confinement}
          onClick={() => regler({confinement: !animation.confinement})}>
          Confinement
        </button>
        <select
          aria-label="Vitesse"
          value={animation.vitesse}
          onChange={(e) => regler({vitesse: Number(e.target.value)})}>
          {VITESSES.map((v) => (
            <option key={v} value={v}>
              × {String(v).replace('.', ',')}
            </option>
          ))}
        </select>
        <button type="button" className={styles.arreter} onClick={arreter}>
          Arrêter
        </button>
      </div>
      <p className={styles.instant}>{animation.phrase}</p>
      <p className={styles.remarque}>{vie.avertissement}</p>
    </section>
  );
}
