// V1 - Liste des produits (ecrans.md). Recherche, filtres et pagination arrivent en N1 et N2.
import type { Metadata } from "next";
import Link from "next/link";

import { Price } from "@/components/ui/Price";
import { ApiError, listProducts, type Product } from "@/lib/api";
import { GENERIC_ERROR } from "@/lib/messages";
import { buttonClasses } from "@/components/ui/Button";

// Le gabarit de titre de la mise en page ne s'applique pas à la page de même niveau.
export const metadata: Metadata = { title: { absolute: "Produits | CommerceHub" } };

export default async function ProductsPage() {
  let products: Product[];
  try {
    products = (await listProducts()).items;
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return (
      <>
        <h1 className="text-display">Nos produits</h1>
        <p role="alert" className="mt-6 text-danger">
          {GENERIC_ERROR}
        </p>
        <Link href="/" className={buttonClasses({ className: "mt-4" })}>
          Réessayer
        </Link>
      </>
    );
  }

  return (
    <>
      <h1 className="text-display">Nos produits</h1>
      {products.length === 0 ? (
        <p className="mt-6 text-ink-muted">Aucun produit n'est en vente pour l'instant.</p>
      ) : (
        <ul className="mt-8 grid list-none grid-cols-1 gap-6 p-0 sm:grid-cols-2 lg:grid-cols-3">
          {products.map((product) => (
            <li
              key={product.id}
              className="flex flex-col gap-4 rounded-lg border border-border bg-surface-100 p-4"
            >
              <div aria-hidden="true" className="aspect-[4/3] rounded-md bg-surface-200" />
              <h2 className="text-heading-3">
                <Link href={`/produits/${product.slug}`}>{product.title}</Link>
              </h2>
              <Price amount={product.price.amount} currency={product.price.currency} />
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
