import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import { getCart } from "@/lib/api";
import { readCartId } from "@/lib/cart-cookie";

import { mono, sans } from "./fonts";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "CommerceHub", template: "%s | CommerceHub" },
  description: "Boutique de démonstration de CommerceHub.",
};

// Le thème suit le réglage du système (design-system.md, section 11.2), posé avant le premier
// affichage pour éviter un flash, puis suivi s'il change pendant la visite.
const THEME_SCRIPT = `(function(){var q=window.matchMedia("(prefers-color-scheme: dark)");function a(){document.documentElement.setAttribute("data-theme",q.matches?"dark":"light")}a();q.addEventListener("change",a)})();`;

async function cartCount(): Promise<number> {
  const cartId = await readCartId();
  if (!cartId) return 0;
  try {
    const cart = await getCart(cartId);
    return cart.status === "active" ? cart.lines.reduce((n, line) => n + line.quantity, 0) : 0;
  } catch {
    return 0;
  }
}

export default async function RootLayout({ children }: { children: ReactNode }) {
  const count = await cartCount();
  return (
    <html lang="fr" className={`${sans.variable} ${mono.variable}`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="min-h-dvh bg-surface-50 text-ink">
        <a
          href="#contenu"
          // Hors de l'écran tant qu'il n'a pas le focus clavier, puis visible en haut à gauche.
          className="absolute left-4 -top-24 z-10 rounded-md border border-border-strong bg-surface-100 px-4 py-2 focus:top-4"
        >
          Aller au contenu
        </a>
        <header className="border-b border-border bg-surface-100">
          <div className="mx-auto flex h-16 max-w-[1200px] items-center justify-between px-4">
            <Link href="/" className="inline-flex min-h-10 items-center text-heading-3 text-ink no-underline">
              CommerceHub
            </Link>
            <nav aria-label="Principale">
              <Link
                href="/panier"
                className="inline-flex min-h-10 items-center text-label text-ink no-underline hover:underline"
                aria-label={`Panier, ${count} article${count > 1 ? "s" : ""}`}
              >
                Panier{" "}
                <span className="ml-1 inline-flex min-w-6 justify-center rounded-full bg-accent px-2 py-0.5 text-on-accent">
                  {count}
                </span>
              </Link>
            </nav>
          </div>
        </header>
        <main id="contenu" className="mx-auto max-w-[1200px] px-4 py-12">
          {children}
        </main>
        <footer className="border-t border-border">
          <p className="mx-auto max-w-[1200px] px-4 py-6 text-body-sm text-ink-muted">
            CommerceHub, boutique de démonstration. Paiements en mode test : aucune carte n'est
            débitée.
          </p>
        </footer>
      </body>
    </html>
  );
}
