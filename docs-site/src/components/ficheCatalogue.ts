/**
 * La fiche d’une référence du catalogue de quincaillerie, lue dans les
 * `extras` de son nœud de catalogue.glb (plans/alektor/catalogue.py), et
 * l’ancre d’URL qui l’ouvre : « #fiche-BOULON-M12x40 ». Le bouton « Voir en
 * 3D » du tableau Quincaillerie et le lien du panneau de la vue d’ensemble
 * posent cette ancre ; la vue du catalogue l’écoute. Sans three.js.
 */

export type Fiche = {
  reference: string;
  article: string;
  description: string;
  quantiteTotale: number;
  quantiteAchat: number | null;
  /** Au singulier, avec son conditionnement : « boîte de 500 », « pièce », « m ». */
  uniteAchat: string;
  prixUnitaire: number | null;
  montant: number | null;
  sousEnsembles: string[];
};

const PREFIXE = 'fiche-';

/** « BOULON-M12x40 » → « fiche-BOULON-M12x40 » (l’id, sans le « # »). */
export function ancreFiche(reference: string): string {
  return PREFIXE + reference;
}

/** La référence d’une ancre « #fiche-… » (ou « fiche-… »), sinon null. */
export function referenceDeAncre(ancre: string): string | null {
  const id = decodeURIComponent(ancre.replace(/^#/, ''));
  return id.startsWith(PREFIXE) && id.length > PREFIXE.length ? id.slice(PREFIXE.length) : null;
}

const nombreOuNul = (v: unknown) => (typeof v === 'number' ? v : null);

/** La fiche lue dans le `userData` d’un nœud, ou rien sans référence. */
export function ficheDuNoeud(userData: Record<string, unknown>): Fiche | null {
  const {reference, article, description, quantite_totale, quantite_achat, unite_achat,
    prix_unitaire_eur, montant_eur, sous_ensembles} = userData;
  if (typeof reference !== 'string' || !reference) return null;
  return {
    reference,
    article: typeof article === 'string' ? article : '',
    description: typeof description === 'string' ? description : '',
    quantiteTotale: typeof quantite_totale === 'number' ? quantite_totale : 0,
    quantiteAchat: nombreOuNul(quantite_achat),
    uniteAchat: typeof unite_achat === 'string' ? unite_achat : '',
    prixUnitaire: nombreOuNul(prix_unitaire_eur),
    montant: nombreOuNul(montant_eur),
    sousEnsembles: Array.isArray(sous_ensembles)
      ? sous_ensembles.filter((s): s is string => typeof s === 'string')
      : [],
  };
}

// Comme unite_accordee (plans/alektor/chiffrage.py) : un symbole ne s’accorde pas.
const SYMBOLES = ['m', 'm²'];

/** L’unité d’achat accordée à sa quantité : « 3 boîtes de 500 », « 8 m ». */
export function achat(quantite: number, unite: string): string {
  let accordee = unite;
  if (quantite > 1 && unite && !SYMBOLES.includes(unite)) {
    const [nom, ...suite] = unite.split(' ');
    const pluriel = /[sxz]$/.test(nom) ? nom : nom + (/(au|eu)$/.test(nom) ? 'x' : 's');
    accordee = [pluriel, ...suite].join(' ');
  }
  return `${nombre(quantite)} ${accordee}`.trim();
}

/** « 1 204 », à la française. */
export function nombre(n: number): string {
  return new Intl.NumberFormat('fr-FR').format(n);
}

/** « 35,00 € », ou « sans prix » quand la référence n’a pas de prix relevé. */
export function euros(montant: number | null): string {
  if (montant === null) return 'sans prix';
  return new Intl.NumberFormat('fr-FR', {style: 'currency', currency: 'EUR'}).format(montant);
}
