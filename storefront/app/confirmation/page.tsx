// V5 - Confirmation (ecrans.md). Stripe y renvoie l'acheteur après le paiement, avec
// redirect_status. La commande passe à « payée » à la réception du webhook, pas ici.
import type { Metadata } from "next";

import { ButtonLink } from "@/components/ui/Button";

import { OrderSummary } from "./OrderSummary";

export const metadata: Metadata = { title: "Confirmation de commande" };

const STATUS = {
  succeeded: {
    tone: "bg-success-subtle text-success",
    text: "Votre paiement est accepté. La confirmation vous est envoyée par e-mail.",
  },
  processing: {
    tone: "bg-warning-subtle text-warning",
    text: "Votre paiement est en cours de confirmation. Vous recevrez un e-mail dès qu'il sera validé.",
  },
  failed: {
    tone: "bg-danger-subtle text-danger",
    text: "Le paiement n'a pas abouti. Aucun montant n'a été débité.",
  },
} as const;

export default async function ConfirmationPage({
  searchParams,
}: {
  searchParams: Promise<{ commande?: string; redirect_status?: string }>;
}) {
  const { commande, redirect_status } = await searchParams;
  const number = commande && /^CH-\d{6,}$/.test(commande) ? commande : undefined;
  const status =
    redirect_status === "succeeded" || redirect_status === "failed"
      ? STATUS[redirect_status]
      : STATUS.processing;
  return (
    <div className="flex max-w-[640px] flex-col gap-6">
      <h1 className="text-heading-1">
        {redirect_status === "failed" ? "Paiement non abouti" : "Merci pour votre commande"}
      </h1>
      {number && (
        <p>
          Commande <span className="text-mono">{number}</span>
        </p>
      )}
      <p role="status" className={`rounded-md p-3 ${status.tone}`}>
        {status.text}
      </p>
      <OrderSummary number={number} />
      <div>
        <ButtonLink href="/" variant="ghost">
          Continuer mes achats
        </ButtonLink>
      </div>
    </div>
  );
}
