import Link from "next/link";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 px-6 text-center">
      <p className="text-sm font-semibold uppercase tracking-wide text-teal-800">
        404
      </p>
      <h1 className="text-xl font-semibold text-ink-900">Page not found</h1>
      <p className="max-w-sm text-sm text-ink-600">
        That page does not exist. If you followed a link to a patient or case,
        you may not have access to it.
      </p>
      <Link
        href="/"
        className="mt-2 rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white hover:bg-teal-800"
      >
        Back to CareBridge
      </Link>
    </div>
  );
}
