// V2 - Fiche produit (ecrans.md). Options et variantes arrivent en N1.
import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { Price } from "@/components/ui/Price";
import { ApiError, getProduct } from "@/lib/api";

import { AddToCartForm } from "./AddToCartForm";

type Props = { params: Promise<{ slug: string }> };

async function load(slug: string) {
  try {
    return await getProduct(slug);
  } catch (error) {
    if (error instanceof ApiError && error.problem.status === 404) notFound();
    throw error;
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const product = await load((await params).slug);
  return { title: product.title };
}

export default async function ProductPage({ params }: Props) {
  const product = await load((await params).slug);
  return (
    <article className="grid gap-8 md:grid-cols-2">
      <div aria-hidden="true" className="aspect-square rounded-lg bg-surface-200" />
      <div className="flex flex-col gap-6">
        <h1 className="text-heading-1">{product.title}</h1>
        <p>
          <Price amount={product.price.amount} currency={product.price.currency} size="lg" />{" "}
          <span className="text-body-sm text-ink-muted">TTC</span>
        </p>
        <AddToCartForm productId={product.id} productTitle={product.title} />
      </div>
    </article>
  );
}
