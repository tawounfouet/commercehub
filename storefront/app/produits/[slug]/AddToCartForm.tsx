"use client";
import { useActionState } from "react";

import { addToCart, type AddToCartState } from "@/app/actions";
import { Button } from "@/components/ui/Button";

export function AddToCartForm({
  productId,
  productTitle,
}: {
  productId: string;
  productTitle: string;
}) {
  const [state, action, pending] = useActionState<AddToCartState, FormData>(addToCart, {});
  return (
    <form action={action} className="flex flex-col gap-4">
      <input type="hidden" name="product_id" value={productId} />
      <div className="flex flex-wrap items-end gap-4">
        <div className="flex flex-col gap-1">
          <label htmlFor="quantite" className="text-label">
            Quantité
          </label>
          <input
            id="quantite"
            name="quantity"
            type="number"
            inputMode="numeric"
            min={1}
            max={999}
            defaultValue={1}
            required
            className="h-10 w-24 rounded-md border border-border-strong bg-surface-100 px-3 tabular-nums text-ink"
          />
        </div>
        <Button type="submit" variant="primary" loading={pending}>
          Ajouter {productTitle} au panier
        </Button>
      </div>
      <p aria-live="polite" className="min-h-[18px] text-body-sm text-danger">
        {state.error}
      </p>
    </form>
  );
}
