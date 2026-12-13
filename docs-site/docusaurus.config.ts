import {createRequire} from 'node:module';
import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

const require = createRequire(import.meta.url);
// Relie les termes de docs/glossaire.md dans toute la doc (generer-glossaire).
const remarkGlossaire = require('./src/remark/glossaire.cjs');

// Placeholders remplacés par scaffold-docs-site.sh : Argos-Domotique alektor alektor Documentation du projet — produit, features et décisions
const OWNER = 'Argos-Domotique';
const REPO = 'alektor';
const TITLE = 'alektor';
const TAGLINE = 'Documentation du projet — produit, features et décisions';

const config: Config = {
  title: TITLE,
  tagline: TAGLINE,
  url: `https://${OWNER}.github.io`,
  baseUrl: `/${REPO}/`,
  // Un PNG d’abord : certains navigateurs ignorent un favicon SVG et gardent
  // alors celui d’un autre site servi à la même adresse (127.0.0.1).
  favicon: 'img/favicon-alektor.png',
  headTags: [
    {tagName: 'link', attributes: {rel: 'icon', type: 'image/svg+xml', href: `/${REPO}/img/alektor.svg`}},
    {tagName: 'link', attributes: {rel: 'apple-touch-icon', href: `/${REPO}/img/apple-touch-icon.png`}},
  ],

  organizationName: OWNER,
  projectName: REPO,

  onBrokenLinks: 'warn',
  markdown: {
    hooks: {
      onBrokenMarkdownLinks: 'warn',
    },
  },

  i18n: {
    defaultLocale: 'fr',
    locales: ['fr'],
  },

  presets: [
    [
      'classic',
      {
        docs: {
          path: '../docs',
          routeBasePath: 'docs',
          sidebarPath: './sidebars.ts',
          numberPrefixParser: false,
          beforeDefaultRemarkPlugins: [remarkGlossaire],
          exclude: [
            'suivi-avancement/**',
            'specs/**',
            'dev/**',
            'img/**',
            'changelog/README.md',
            'feuille-de-route/README.md',
            'bugs/README.md',
          ],
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    colorMode: {
      defaultMode: 'light',
      disableSwitch: true,
      respectPrefersColorScheme: false,
    },
    navbar: {
      title: TITLE,
      logo: {
        alt: 'Alektor',
        src: 'img/alektor.svg',
      },
      items: [
        {
          to: '/',
          label: 'Accueil',
          position: 'left',
        },
        {
          type: 'docSidebar',
          sidebarId: 'featuresSidebar',
          position: 'left',
          label: 'Features',
        },
        {
          type: 'doc',
          docId: 'glossaire',
          position: 'left',
          label: 'Glossaire',
        },
        {
          href: `https://github.com/${OWNER}/${REPO}`,
          label: 'GitHub',
          position: 'right',
        },
      ],
    },
    footer: {
      style: 'light',
      copyright: `${TITLE} — documentation.`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
