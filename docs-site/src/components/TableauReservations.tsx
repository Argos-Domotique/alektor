import type {ReactNode} from 'react';
import {useCsv} from './csv';

type Props = {
  /** Chemin du CSV sous static/, ex. « /plans/reservations.csv ». */
  src: string;
};

// Colonnes du CSV (plans/alektor/export.py, csv_reservations) et leur titre.
const COLONNES: [string, string][] = [
  ['nom', 'Réservation'],
  ['x_mm', 'x'],
  ['y_mm', 'y'],
  ['z_mm', 'z'],
  ['longueur_x_mm', 'Long. (x)'],
  ['largeur_y_mm', 'Larg. (y)'],
  ['hauteur_mm', 'Haut. (z)'],
];

/**
 * Le tableau des cotes des Réservations, lu dans le CSV que génère le modèle :
 * il suit toujours la vue 3D et la liste des pièces.
 */
export default function TableauReservations({src}: Props): ReactNode {
  const lignes = useCsv(src);
  if (lignes === 'erreur') return <p>Le tableau des réservations n’a pas pu être chargé.</p>;
  if (!lignes) return <p>Chargement du tableau des réservations…</p>;
  return (
    <table>
      <thead>
        <tr>
          {COLONNES.map(([cle, titre]) => (
            <th key={cle}>{titre}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {lignes.map((ligne) => (
          <tr key={ligne.nom}>
            {COLONNES.map(([cle]) => (
              <td key={cle}>{ligne[cle]}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
