// Button du design system (design-system.md, section 9.2), réécrit avec Tailwind.
import { Loader2 } from "lucide-react";
import Link from "next/link";
import type { ButtonHTMLAttributes, ReactNode } from "react";

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "md" | "sm";

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-md border text-label no-underline " +
  "transition-colors duration-150 select-none";
const SIZES: Record<Size, string> = { md: "h-10 px-4", sm: "h-8 px-3" };
const VARIANTS: Record<Variant, string> = {
  primary: "border-transparent bg-accent text-on-accent hover:bg-accent-hover",
  secondary: "border-border-strong bg-surface-100 text-ink hover:bg-surface-200",
  ghost: "border-transparent bg-transparent text-accent hover:bg-surface-200",
  danger: "border-danger bg-surface-100 text-danger hover:bg-danger-subtle",
};
const UNAVAILABLE = "cursor-not-allowed opacity-50";

export function buttonClasses({
  variant = "secondary",
  size = "md",
  className = "",
}: { variant?: Variant; size?: Size; className?: string } = {}): string {
  return `${BASE} ${SIZES[size]} ${VARIANTS[variant]} ${className}`.trim();
}

type ButtonProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "disabled"> & {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  disabled?: boolean;
  /** Raison métier de l'indisponibilité : le bouton reste atteignable et l'annonce. */
  disabledReason?: string;
  children: ReactNode;
};

export function Button({
  variant = "secondary",
  size = "md",
  loading = false,
  disabled = false,
  disabledReason,
  className,
  children,
  type = "button",
  onClick,
  id,
  ...rest
}: ButtonProps) {
  const unavailable = loading || disabled;
  const reasonId = disabledReason && id ? `${id}-raison` : undefined;
  return (
    <>
      <button
        {...rest}
        id={id}
        type={type}
        // Avec une raison, le bouton reste atteignable au clavier (aria-disabled) ;
        // sans raison, il est vraiment désactivé.
        disabled={unavailable && !disabledReason}
        aria-disabled={unavailable || undefined}
        aria-busy={loading || undefined}
        aria-describedby={reasonId}
        onClick={unavailable ? (event) => event.preventDefault() : onClick}
        className={`${buttonClasses({ variant, size, className })} ${unavailable ? UNAVAILABLE : ""}`}
      >
        {loading && <Loader2 aria-hidden="true" className="size-4 animate-spin" />}
        {children}
      </button>
      {disabledReason && (
        <span id={reasonId} className="text-body-sm text-ink-muted">
          {disabledReason}
        </span>
      )}
    </>
  );
}

/** Lien qui a l'allure d'un bouton (navigation, pas action). */
export function ButtonLink({
  href,
  variant = "secondary",
  size = "md",
  className,
  children,
}: {
  href: string;
  variant?: Variant;
  size?: Size;
  className?: string;
  children: ReactNode;
}) {
  return (
    <Link href={href} className={buttonClasses({ variant, size, className })}>
      {children}
    </Link>
  );
}
