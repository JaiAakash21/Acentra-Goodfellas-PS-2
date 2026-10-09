"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Button, Field, SyntheticBanner, inputClass } from "@/components/ui";
import { portalPathFor, useAuth } from "@/hooks/useAuth";
import { ApiError } from "@/lib/api";

const DEMO_ACCOUNTS = [
  {
    role: "Patient",
    email: "patient.anandhi@carebridge.local",
    note: "Cardiology case, prefers Tamil",
  },
  {
    role: "Patient",
    email: "patient.karthik@carebridge.local",
    note: "Orthopaedic case, English",
  },
  {
    role: "Patient",
    email: "patient.meena@carebridge.local",
    note: "Deliberately ambiguous case, Hindi",
  },
  {
    role: "Hospital authority",
    email: "authority@carebridge.local",
    note: "Scoped to both demo hospitals",
  },
  { role: "Admin", email: "admin@carebridge.local", note: "Reference data & audit" },
];

const DEMO_PASSWORD = "CareBridge#2026";

export default function LoginPage() {
  const router = useRouter();
  const { user, loading, signIn } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loading && user) {
      router.replace(portalPathFor(user));
    }
  }, [loading, user, router]);

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const signedIn = await signIn(email.trim(), password);
      router.replace(portalPathFor(signedIn));
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Could not sign in. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const applyDemoAccount = (demoEmail: string) => {
    setEmail(demoEmail);
    setPassword(DEMO_PASSWORD);
    setError(null);
  };

  return (
    <div className="flex min-h-screen flex-col lg:flex-row">
      <section className="flex flex-1 items-center justify-center px-5 py-10 sm:px-8">
        <div className="w-full max-w-md">
          <div className="mb-7 flex items-center gap-2.5">
            <span
              aria-hidden
              className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-700 text-base font-bold text-white"
            >
              CB
            </span>
            <div>
              <h1 className="text-xl font-semibold text-ink-900">CareBridge</h1>
              <p className="text-sm text-ink-500">
                Discharge follow-up, organised and traceable
              </p>
            </div>
          </div>

          <SyntheticBanner className="mb-6" />

          <form onSubmit={onSubmit} className="space-y-4" noValidate>
            <Field label="Email" htmlFor="email">
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="username"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className={inputClass}
                placeholder="you@example.com"
              />
            </Field>

            <Field label="Password" htmlFor="password">
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className={inputClass}
                placeholder="••••••••"
              />
            </Field>

            {error ? (
              <p
                className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800"
                role="alert"
              >
                {error}
              </p>
            ) : null}

            <Button
              type="submit"
              disabled={submitting || !email || !password}
              className="w-full"
            >
              {submitting ? "Signing in…" : "Sign in"}
            </Button>
          </form>
        </div>
      </section>

      <aside className="border-t border-ink-200 bg-white px-5 py-8 sm:px-8 lg:w-[26rem] lg:border-l lg:border-t-0">
        <h2 className="text-sm font-semibold text-ink-900">
          Local demo accounts
        </h2>
        <p className="mt-1 text-xs text-ink-500">
          Seeded by <code className="font-mono">scripts/seed_demo_data.py</code>{" "}
          for local development only. They are refused outside a development
          environment. Do not reuse this password anywhere real.
        </p>
        <p className="mt-3 rounded-lg bg-ink-100 px-3 py-2 font-mono text-xs text-ink-800">
          {DEMO_PASSWORD}
        </p>

        <ul className="mt-4 space-y-2">
          {DEMO_ACCOUNTS.map((account) => (
            <li key={account.email}>
              <button
                type="button"
                onClick={() => applyDemoAccount(account.email)}
                className="w-full rounded-lg border border-ink-200 px-3 py-2.5 text-left transition hover:border-teal-300 hover:bg-teal-50"
              >
                <p className="text-xs font-semibold uppercase tracking-wide text-teal-800">
                  {account.role}
                </p>
                <p className="mt-0.5 break-all font-mono text-xs text-ink-700">
                  {account.email}
                </p>
                <p className="mt-0.5 text-xs text-ink-500">{account.note}</p>
              </button>
            </li>
          ))}
        </ul>
      </aside>
    </div>
  );
}
