// Génère styles/tokens.css à partir de styles/tokens.json (docs/design-system.md, section 11.1).
// Les valeurs ne sont jamais recopiées à la main : modifier tokens.json, puis `npm run tokens`.
// `--check` échoue si tokens.css n'est pas à jour (utilisé par la CI).
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const here = (path) => fileURLToPath(new URL(path, import.meta.url));
const source = here("../styles/tokens.json");
const target = here("../styles/tokens.css");
const tokens = JSON.parse(readFileSync(source, "utf8"));

// "{accent}" désigne un autre token : il devient var(--accent).
const value = (raw) => raw.replace(/^\{([a-z0-9-]+)\}$/, "var(--$1)");

function themeBlock(selector, theme) {
  const lines = [];
  for (const [name, values] of Object.entries(tokens.color)) {
    lines.push(`  --${name}: ${value(values[theme])};`);
  }
  for (const [name, values] of Object.entries(tokens.shadow)) {
    lines.push(`  --shadow-${name}: ${values[theme]};`);
  }
  return `${selector} {\n${lines.join("\n")}\n}`;
}

const fixed = [
  ...Object.entries(tokens.space).map(([k, v]) => `  --space-${k}: ${v};`),
  ...Object.entries(tokens.radius).map(([k, v]) => `  --radius-${k}: ${v};`),
  ...Object.entries(tokens.font).map(([k, v]) => `  --font-${k}: ${v};`),
];

const css = [
  "/* Généré par scripts/generate-tokens.mjs à partir de tokens.json : ne pas modifier. */",
  "",
  themeBlock(':root, [data-theme="light"]', "light"),
  "",
  themeBlock('[data-theme="dark"]', "dark"),
  "",
  `:root {\n${fixed.join("\n")}\n}`,
  "",
].join("\n");

if (process.argv.includes("--check")) {
  let current = "";
  try {
    current = readFileSync(target, "utf8");
  } catch {}
  if (current !== css) {
    console.error("styles/tokens.css n'est pas à jour : lancer `npm run tokens`.");
    process.exit(1);
  }
  console.log("styles/tokens.css est à jour.");
} else {
  writeFileSync(target, css);
  console.log("styles/tokens.css généré.");
}
