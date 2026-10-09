"use client";

/** Authenticated layout: header, role-aware nav, notifications, language. */

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type ReactNode } from "react";

import { Badge, Button, cn, Spinner } from "@/components/ui";
import { useAuth, portalPathFor } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { LANGUAGES, t } from "@/lib/i18n";
import type { LanguageCode, NotificationRecord, Role } from "@/types/api";

interface NavItem {
  href: string;
  label: string;
}

const NAV: Record<Role, NavItem[]> = {
  PATIENT: [
    { href: "/patient", label: "My plan" },
    { href: "/patient/timeline", label: "Timeline" },
    { href: "/patient/assistant", label: "Assistant" },
    { href: "/patient/providers", label: "Find care" },
  ],
  HOSPITAL_AUTHORITY: [
    { href: "/hospital", label: "Dashboard" },
    { href: "/hospital/patients", label: "Patients" },
    { href: "/hospital/cases", label: "Cases" },
    { href: "/hospital/reviews", label: "Review queue" },
    { href: "/hospital/audit", label: "Audit trail" },
  ],
  ADMIN: [
    { href: "/admin", label: "Overview" },
    { href: "/admin/users", label: "Users" },
    { href: "/admin/directory", label: "Directory" },
    { href: "/admin/audit", label: "Audit & security" },
  ],
};

export function AppShell({
  children,
  allow,
}: {
  children: ReactNode;
  allow: Role[];
}) {
  const { user, loading, signOut, language, setLanguage } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [notifications, setNotifications] = useState<NotificationRecord[]>([]);
  const [showNotifications, setShowNotifications] = useState(false);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (user && !allow.includes(user.role)) {
      router.replace(portalPathFor(user));
    }
  }, [user, allow, router]);

  const loadNotifications = useCallback(async () => {
    try {
      setNotifications(await api.notifications());
    } catch {
      // Notifications are supplementary; a failure must not block the portal.
    }
  }, []);

  useEffect(() => {
    if (user) void loadNotifications();
  }, [user, loadNotifications]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner label="Checking your session…" />
      </div>
    );
  }

  if (!user || !allow.includes(user.role)) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner label="Redirecting…" />
      </div>
    );
  }

  const navItems = NAV[user.role];
  const unread = notifications.filter((n) => n.read_at === null).length;

  const markRead = async (id: number) => {
    try {
      await api.markNotificationRead(id);
      setNotifications((prev) =>
        prev.map((n) =>
          n.id === id ? { ...n, read_at: new Date().toISOString() } : n,
        ),
      );
    } catch {
      // ignore
    }
  };

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-ink-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3 sm:px-6">
          <Link href={portalPathFor(user)} className="flex items-center gap-2">
            <span
              aria-hidden
              className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-700 text-sm font-bold text-white"
            >
              CB
            </span>
            <span className="text-base font-semibold text-ink-900">
              CareBridge
            </span>
          </Link>

          <Badge tone="violet">Synthetic data</Badge>

          <nav className="order-last w-full sm:order-none sm:w-auto" aria-label="Main">
            <ul className="flex flex-wrap items-center gap-1">
              {navItems.map((item) => {
                const active =
                  pathname === item.href ||
                  (item.href !== portalPathFor(user) &&
                    pathname.startsWith(`${item.href}/`));
                return (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "rounded-lg px-3 py-1.5 text-sm font-medium transition",
                        active
                          ? "bg-teal-50 text-teal-800"
                          : "text-ink-600 hover:bg-ink-100 hover:text-ink-900",
                      )}
                    >
                      {item.label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>

          <div className="ml-auto flex items-center gap-2">
            {user.role === "PATIENT" ? (
              <label className="flex items-center gap-1.5 text-xs text-ink-600">
                <span className="sr-only">{t("language", language)}</span>
                <select
                  value={language}
                  onChange={(event) =>
                    setLanguage(event.target.value as LanguageCode)
                  }
                  className="rounded-lg border border-ink-300 bg-white px-2 py-1.5 text-sm text-ink-800 focus:border-teal-600 focus:outline-none"
                  aria-label="Choose language"
                >
                  {LANGUAGES.map((lang) => (
                    <option key={lang.code} value={lang.code}>
                      {lang.native}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}

            <div className="relative">
              <button
                type="button"
                onClick={() => setShowNotifications((open) => !open)}
                className="relative rounded-lg border border-ink-300 px-2.5 py-1.5 text-sm text-ink-700 hover:bg-ink-50"
                aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`}
                aria-expanded={showNotifications}
              >
                Alerts
                {unread > 0 ? (
                  <span className="absolute -right-1.5 -top-1.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-amber-500 px-1 text-xs font-semibold text-white">
                    {unread}
                  </span>
                ) : null}
              </button>

              {showNotifications ? (
                <div className="absolute right-0 z-40 mt-2 w-80 rounded-xl border border-ink-200 bg-white shadow-lg">
                  <div className="border-b border-ink-200 px-4 py-2.5">
                    <p className="text-sm font-semibold text-ink-900">
                      Notifications
                    </p>
                  </div>
                  <ul className="max-h-80 divide-y divide-ink-100 overflow-y-auto">
                    {notifications.length === 0 ? (
                      <li className="px-4 py-6 text-center text-sm text-ink-500">
                        Nothing yet.
                      </li>
                    ) : (
                      notifications.slice(0, 15).map((note) => (
                        <li
                          key={note.id}
                          className={cn(
                            "px-4 py-3",
                            note.read_at === null && "bg-teal-50/60",
                          )}
                        >
                          <p className="text-sm font-medium text-ink-900">
                            {note.title}
                          </p>
                          <p className="mt-0.5 text-xs text-ink-600">
                            {note.body}
                          </p>
                          {note.read_at === null ? (
                            <button
                              type="button"
                              onClick={() => void markRead(note.id)}
                              className="mt-1.5 text-xs font-medium text-teal-800 hover:underline"
                            >
                              Mark as read
                            </button>
                          ) : null}
                        </li>
                      ))
                    )}
                  </ul>
                </div>
              ) : null}
            </div>

            <div className="hidden text-right sm:block">
              <p className="text-sm font-medium text-ink-900">
                {user.full_name}
              </p>
              <p className="text-xs text-ink-500">
                {user.role.replace("_", " ").toLowerCase()}
              </p>
            </div>

            <Button variant="secondary" onClick={() => void signOut()}>
              {t("signOut", language)}
            </Button>
          </div>
        </div>
      </header>

      <main id="main" className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {children}
      </main>

      <footer className="mx-auto max-w-7xl px-4 pb-10 sm:px-6">
        <p className="border-t border-ink-200 pt-4 text-xs leading-relaxed text-ink-500">
          CareBridge organises and explains instructions that are already in a
          discharge summary. It does not diagnose a condition, change
          medication, recommend treatment, or guarantee a provider match.
          Anything unclear or clinically sensitive is sent to a human reviewer
          at the hospital before a patient sees it. All data shown is synthetic.
        </p>
      </footer>
    </div>
  );
}
