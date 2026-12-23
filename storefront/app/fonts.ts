// Polices hébergées par l'application avec next/font (design-system.md, sections 5 et 14) :
// le navigateur du client ne contacte pas Google. Les fichiers viennent des paquets
// @fontsource, ce qui rend la construction indépendante du réseau.
import localFont from "next/font/local";

export const sans = localFont({
  src: [
    {
      path: "../node_modules/@fontsource-variable/instrument-sans/files/instrument-sans-latin-wght-normal.woff2",
      weight: "400 600",
      style: "normal",
    },
    {
      path: "../node_modules/@fontsource-variable/instrument-sans/files/instrument-sans-latin-ext-wght-normal.woff2",
      weight: "400 600",
      style: "normal",
    },
  ],
  variable: "--font-face-sans",
  display: "swap",
});

export const mono = localFont({
  src: [
    {
      path: "../node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff2",
      weight: "400",
      style: "normal",
    },
    {
      path: "../node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-ext-400-normal.woff2",
      weight: "400",
      style: "normal",
    },
  ],
  variable: "--font-face-mono",
  display: "swap",
});
