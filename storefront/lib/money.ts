// Le front n'arrondit ni ne calcule jamais un prix (design-system.md, section 9.5) : il met en
// forme les montants entiers en unités mineures que renvoie l'API.
const EXPONENTS: Record<string, number> = { JPY: 0, XAF: 0, XOF: 0, KWD: 3 };

export function formatMoney(amount: number, currency: string): string {
  const exponent = EXPONENTS[currency] ?? 2;
  return new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency,
    minimumFractionDigits: exponent,
    maximumFractionDigits: exponent,
  }).format(amount / 10 ** exponent);
}
