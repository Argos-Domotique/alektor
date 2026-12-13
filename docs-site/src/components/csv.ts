import {useEffect, useState} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

export type Ligne = Record<string, string>;

/** Un CSV à séparateur « ; » sans guillemets, tel que l’écrit plans/alektor. */
export function lireCsv(texte: string): Ligne[] {
  const [entete, ...lignes] = texte.trim().split('\n');
  const noms = entete.split(';');
  return lignes.map((ligne) => {
    const valeurs = ligne.split(';');
    return Object.fromEntries(noms.map((nom, i) => [nom, valeurs[i] ?? '']));
  });
}

/** Charge un CSV sous static/ : null pendant le chargement, 'erreur' en échec. */
export function useCsv(src: string): Ligne[] | null | 'erreur' {
  const url = useBaseUrl(src);
  const [etat, setEtat] = useState<Ligne[] | null | 'erreur'>(null);
  useEffect(() => {
    let abandon = false;
    fetch(url)
      .then((reponse) => {
        if (!reponse.ok) throw new Error(String(reponse.status));
        return reponse.text();
      })
      .then((texte) => !abandon && setEtat(lireCsv(texte)))
      .catch(() => !abandon && setEtat('erreur'));
    return () => {
      abandon = true;
    };
  }, [url]);
  return etat;
}

/** L’achat d’une ligne : « 2 boîtes de 200 ». Zéro : un article vendu par lot,
 *  déjà acheté sur la ligne de même repère (_lots_entiers, plans/alektor/chiffrage.py). */
export function achat(l: Ligne): string {
  if (l.quantite_achat === '0') return 'déjà dans le lot';
  return l.quantite_achat ? `${l.quantite_achat} ${l.unite_achat}` : '';
}
