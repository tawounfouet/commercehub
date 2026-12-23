"use client";
// Le détail de la commande vient du checkout (sessionStorage) : la lecture d'une commande par
// l'API (GET /store/v1/orders/{id}) n'arrive qu'en N2.
import { useEffect, useState } from "react";

import { Price } from "@/components/ui/Price";
import type { Money } from "@/lib/api";

type Summary = { number: string; lines: { title: string; quantity: number; total: Money }[]; total: Money };

export function OrderSummary({ number }: { number?: string }) {
  const [summary, setSummary] = useState<Summary | null>(null);
  useEffect(() => {
    try {
      const saved = JSON.parse(sessionStorage.getItem("commercehub:derniere-commande") ?? "null") as Summary | null;
      if (saved && saved.number === number) setSummary(saved);
    } catch {
      // résumé absent ou illisible : la page reste utile sans lui
    }
  }, [number]);
  if (!summary) return null;
  return (
    <section aria-labelledby="detail" className="rounded-lg border border-border bg-surface-100 p-4">
      <h2 id="detail" className="text-heading-2">
        Détail
      </h2>
      <ul className="mt-4 flex list-none flex-col gap-2 p-0">
        {summary.lines.map((line, index) => (
          <li key={index} className="flex justify-between gap-4">
            <span>
              {line.title} <span className="text-ink-muted">x {line.quantity}</span>
            </span>
            <Price amount={line.total.amount} currency={line.total.currency} />
          </li>
        ))}
      </ul>
      <p className="mt-2 flex justify-between border-t border-border pt-2">
        <span className="font-semibold">Total TTC</span>
        <Price amount={summary.total.amount} currency={summary.total.currency} size="lg" />
      </p>
    </section>
  );
}
