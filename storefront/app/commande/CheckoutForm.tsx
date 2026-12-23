"use client";
// Checkout en deux étapes : 1. l'e-mail, qui valide le panier (commande et intention de
// paiement) ; 2. la carte, dans le Payment Element de Stripe. La commande ne passe à « payée »
// qu'à la réception du webhook de Stripe, jamais sur la réponse du navigateur.
import { Elements, PaymentElement, useElements, useStripe } from "@stripe/react-stripe-js";
import { loadStripe, type Appearance, type Stripe } from "@stripe/stripe-js";
import { useActionState, useEffect, useMemo, useState, type FormEvent } from "react";

import { startCheckout, type CheckoutState } from "@/app/actions";
import { Button } from "@/components/ui/Button";
import type { Money } from "@/lib/api";
import { messageFor } from "@/lib/messages";
import { formatMoney } from "@/lib/money";

const LAST_ORDER = "commercehub:derniere-commande";

/** La clé d'idempotence de la validation de ce panier, gardée pour la session. */
function useIdempotencyKey(cartId: string): string {
  const [key, setKey] = useState("");
  useEffect(() => {
    const name = `commercehub:cle-validation:${cartId}`;
    const saved = sessionStorage.getItem(name) ?? crypto.randomUUID();
    sessionStorage.setItem(name, saved);
    setKey(saved);
  }, [cartId]);
  return key;
}

export function CheckoutForm({
  cartId,
  initialEmail,
  total,
  publishableKey,
}: {
  cartId: string;
  initialEmail: string;
  total: Money;
  publishableKey: string;
}) {
  const [state, action, pending] = useActionState<CheckoutState, FormData>(startCheckout, {
    email: initialEmail,
  });
  const key = useIdempotencyKey(cartId);

  if (state.payment) {
    return <PaymentStep payment={state.payment} email={state.email ?? ""} publishableKey={publishableKey} />;
  }

  const errorId = "email-erreur";
  return (
    <form action={action} noValidate className="flex flex-col gap-6">
      <input type="hidden" name="idempotency_key" value={key} />
      <h2 className="text-heading-2">1. Vos coordonnées</h2>
      {state.formError && (
        <p role="alert" className="rounded-md bg-danger-subtle p-3 text-danger">
          {state.formError}
        </p>
      )}
      <div className="flex flex-col gap-1">
        <label htmlFor="email" className="text-label">
          Adresse e-mail <span aria-hidden="true">*</span>
        </label>
        <input
          id="email"
          name="email"
          type="email"
          autoComplete="email"
          required
          defaultValue={state.email}
          aria-invalid={state.fieldError ? true : undefined}
          aria-describedby={`email-aide ${errorId}`}
          className={`h-10 rounded-md border bg-surface-100 px-3 text-ink ${
            state.fieldError ? "border-danger" : "border-border-strong"
          }`}
        />
        <p id="email-aide" className="text-body-sm text-ink-muted">
          La confirmation de commande y sera envoyée.
        </p>
        <p id={errorId} aria-live="polite" className="min-h-[18px] text-body-sm text-danger">
          {state.fieldError}
        </p>
      </div>
      <div>
        <Button type="submit" variant="primary" loading={pending || !key}>
          Continuer vers le paiement
        </Button>
      </div>
      <p className="text-body-sm text-ink-muted">
        Le total à payer est de {formatMoney(total.amount, total.currency)}.
      </p>
    </form>
  );
}

function readAppearance(): Appearance {
  const style = getComputedStyle(document.documentElement);
  const token = (name: string) => style.getPropertyValue(`--${name}`).trim();
  const dark = document.documentElement.getAttribute("data-theme") === "dark";
  // Correspondance des variables Stripe et des tokens : design-system.md, section 15.6.
  return {
    theme: dark ? "night" : "stripe",
    variables: {
      colorPrimary: token("accent"),
      colorBackground: token("surface-100"),
      colorText: token("ink"),
      colorTextSecondary: token("ink-muted"),
      colorDanger: token("danger"),
      fontFamily: '"Instrument Sans", system-ui, sans-serif',
      borderRadius: token("radius-md"),
    },
  };
}

let stripePromise: Promise<Stripe | null> | null = null;
function getStripe(key: string): Promise<Stripe | null> {
  stripePromise ??= loadStripe(key);
  return stripePromise;
}

function PaymentStep({
  payment,
  email,
  publishableKey,
}: {
  payment: NonNullable<CheckoutState["payment"]>;
  email: string;
  publishableKey: string;
}) {
  const [stripe, setStripe] = useState<Stripe | null | "erreur">(null);
  const [appearance, setAppearance] = useState<Appearance | null>(null);

  useEffect(() => {
    // La confirmation (V5) relit ce résumé : GET /store/v1/orders/{id} n'arrive qu'en N2.
    sessionStorage.setItem(
      LAST_ORDER,
      JSON.stringify({ number: payment.orderNumber, lines: payment.lines, total: payment.total }),
    );
    if (!publishableKey) return;
    let active = true;
    getStripe(publishableKey).then(
      (loaded) => active && setStripe(loaded ?? "erreur"),
      () => active && setStripe("erreur"),
    );
    setAppearance(readAppearance());
    const observer = new MutationObserver(() => setAppearance(readAppearance()));
    observer.observe(document.documentElement, { attributeFilter: ["data-theme"] });
    return () => {
      active = false;
      observer.disconnect();
    };
  }, [payment, publishableKey]);

  return (
    <section aria-labelledby="paiement" className="flex flex-col gap-6">
      <h2 id="paiement" className="text-heading-2">
        2. Paiement
      </h2>
      <p className="text-body-sm text-ink-muted">
        Commande <span className="text-mono text-ink">{payment.orderNumber}</span>, confirmation
        envoyée à {email}.
      </p>
      {!publishableKey ? (
        <p role="alert" className="rounded-md bg-warning-subtle p-3 text-warning">
          Le paiement n'est pas configuré sur cette vitrine (clé STRIPE_PUBLISHABLE_KEY absente).
        </p>
      ) : stripe === "erreur" ? (
        <p role="alert" className="rounded-md bg-danger-subtle p-3 text-danger">
          {messageFor("PAYMENT_PROVIDER_UNAVAILABLE")}
        </p>
      ) : stripe && appearance ? (
        <Elements
          stripe={stripe}
          options={{ clientSecret: payment.clientSecret, appearance, locale: "fr" }}
        >
          <CardForm payment={payment} appearance={appearance} />
        </Elements>
      ) : (
        <div aria-busy="true" className="h-40 rounded-md bg-surface-200">
          <span className="sr-only">Chargement du formulaire de paiement</span>
        </div>
      )}
    </section>
  );
}

function CardForm({
  payment,
  appearance,
}: {
  payment: NonNullable<CheckoutState["payment"]>;
  appearance: Appearance;
}) {
  const stripe = useStripe();
  const elements = useElements();
  const [error, setError] = useState<string>();
  const [paying, setPaying] = useState(false);
  const amount = useMemo(
    () => formatMoney(payment.total.amount, payment.total.currency),
    [payment.total],
  );

  // Le Payment Element suit le thème de la page (design-system.md, section 15.6).
  useEffect(() => {
    elements?.update({ appearance });
  }, [elements, appearance]);

  async function pay(event: FormEvent) {
    event.preventDefault();
    if (!stripe || !elements) return;
    setPaying(true);
    setError(undefined);
    const returnUrl = new URL("/confirmation", window.location.origin);
    returnUrl.searchParams.set("commande", payment.orderNumber);
    const result = await stripe.confirmPayment({
      elements,
      confirmParams: { return_url: returnUrl.toString() },
    });
    // Sans erreur, Stripe redirige vers la confirmation ; sinon on reste sur l'écran.
    setError(result.error?.message ?? undefined);
    setPaying(false);
  }

  return (
    <form onSubmit={pay} className="flex flex-col gap-6">
      <PaymentElement options={{ layout: "tabs" }} />
      <p aria-live="polite" className="min-h-[18px] text-body-sm text-danger">
        {error}
      </p>
      <div>
        <Button type="submit" variant="primary" loading={paying} disabled={!stripe || !elements}>
          Payer {amount}
        </Button>
      </div>
    </form>
  );
}
