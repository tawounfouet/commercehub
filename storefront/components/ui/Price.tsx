// Price du design system (design-system.md, section 9.5) : un montant entier en centimes,
// mis en forme sans calcul ni arrondi.
import { formatMoney } from "@/lib/money";

type Size = "sm" | "md" | "lg";
const SIZES: Record<Size, string> = {
  sm: "text-body-sm",
  md: "text-body font-medium",
  lg: "text-heading-2",
};

export function Price({
  amount,
  currency,
  compareAt,
  suffix,
  size = "md",
  className = "",
}: {
  amount: number;
  currency: string;
  /** Ancien prix, barré ; ignoré s'il n'est pas supérieur au prix. */
  compareAt?: number;
  /** Pour les abonnements : « / mois ». */
  suffix?: string;
  size?: Size;
  className?: string;
}) {
  const showCompare = compareAt !== undefined && compareAt > amount;
  return (
    <span className={`inline-flex items-baseline gap-2 tabular-nums ${className}`}>
      {showCompare && (
        <span className="text-body-sm text-ink-muted">
          <span className="sr-only">Prix d'origine : </span>
          <s>{formatMoney(compareAt, currency)}</s>
        </span>
      )}
      <span className={`${SIZES[size]} text-ink`}>
        {formatMoney(amount, currency)}
        {suffix && <span className="text-body-sm text-ink-muted"> {suffix}</span>}
      </span>
    </span>
  );
}
