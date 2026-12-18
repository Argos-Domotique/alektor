import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  featuresSidebar: [
    {
      type: 'doc',
      id: 'features/index',
      label: 'Sommaire',
    },
    'features/plans-abri-preau',
    'features/plans-a3',
    'features/materiel-nettoyage',
    'features/guide-tapis-et-bacs-de-retention',
    'features/guide-bacs-a-fientes-et-filtre',
    'features/guide-lavage',
    'features/guide-portes',
    'features/liste-des-pieces',
  ],
};

export default sidebars;
