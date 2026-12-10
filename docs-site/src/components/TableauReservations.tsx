import {useEffect, useState, type ReactNode} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

type Props = {
  /** Chemin du CSV sous static/, ex. « /plans/reservations.csv ». */
  src: string;
};

type Ligne = Record<string, string>;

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

function lire(texte: string): Ligne[] {
  const [entete, ...lignes] = texte.trim().split('\n');
  const noms = entete.split(';');
  return lignes.map((ligne) => {
    const valeurs = ligne.split(';');
    return Object.fromEntries(noms.map((nom, i) => [nom, valeurs[i] ?? '']));
  });
}

/**
 * Le tableau des cotes des Réservations, lu dans le CSV que génère le modèle :
 * il suit toujours la vue 3D et la liste des pièces.
 */
export default function TableauReservations({src}: Props): ReactNode {
  const url = useBaseUrl(src);
  const [lignes, setLignes] = useState<Ligne[] | null>(null);
  const [erreur, setErreur] = useState(false);

  useEffect(() => {
    let abandon = false;
    fetch(url)
      .then((reponse) => {
        if (!reponse.ok) throw new Error(String(reponse.status));
        return reponse.text();
      })
      .then((texte) => !abandon && setLignes(lire(texte)))
      .catch(() => !abandon && setErreur(true));
    return () => {
      abandon = true;
    };
  }, [url]);

  if (erreur) return <p>Le tableau des réservations n’a pas pu être chargé.</p>;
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
