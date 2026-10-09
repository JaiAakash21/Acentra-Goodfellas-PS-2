"use client";

/**
 * Evidence inspector.
 *
 * Shows the exact source quote, where it sits in the document, and whether it
 * was actually verified against the stored text. The verification status is
 * reported honestly — a quote that could not be found says so plainly rather
 * than being presented as supported.
 */

import { useEffect, useState } from "react";

import { Badge, Modal, Spinner, ErrorNotice } from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import type { EvidenceDetail } from "@/types/api";

const STATUS_TONE: Record<
  EvidenceDetail["validation_status"],
  { tone: "green" | "teal" | "red" | "amber"; label: string }
> = {
  VERIFIED_EXACT: { tone: "green", label: "Verified in the document" },
  VERIFIED_NORMALIZED: { tone: "teal", label: "Verified (spacing normalised)" },
  NOT_FOUND: { tone: "red", label: "Not found in the document" },
  NOT_CHECKED: { tone: "amber", label: "Not checked" },
};

export function EvidenceInspector({
  instructionId,
  open,
  onClose,
}: {
  instructionId: number | null;
  open: boolean;
  onClose: () => void;
}) {
  const [items, setItems] = useState<EvidenceDetail[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open || instructionId === null) {
      setItems(null);
      setError(null);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);

    api
      .evidenceForInstruction(instructionId)
      .then((result) => {
        if (active) setItems(result);
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiError
            ? err.message
            : "Could not load the source evidence.",
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [open, instructionId]);

  return (
    <Modal open={open} onClose={onClose} title="Where this came from" wide>
      {loading ? <Spinner label="Loading source evidence…" /> : null}
      {error ? <ErrorNotice message={error} /> : null}

      {items && items.length === 0 ? (
        <p className="text-sm text-ink-600">
          No source citation is recorded for this item.
        </p>
      ) : null}

      {items?.map((evidence) => {
        const status = STATUS_TONE[evidence.validation_status];
        return (
          <article key={evidence.id} className="space-y-3">
            <header className="flex flex-wrap items-center gap-2">
              <Badge tone={status.tone}>{status.label}</Badge>
              <span className="text-xs text-ink-500">
                {evidence.document_filename}
                {evidence.page_number ? ` · page ${evidence.page_number}` : ""}
                {evidence.section_label ? ` · ${evidence.section_label}` : ""}
              </span>
            </header>

            <p className="text-sm text-ink-600">
              {evidence.verification_explanation}
            </p>

            <div className="rounded-lg border border-ink-200 bg-ink-50 p-4">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-500">
                Exact wording from the discharge summary
              </p>
              <p className="whitespace-pre-wrap font-mono text-sm leading-relaxed text-ink-900">
                {evidence.context_before ? (
                  <span className="text-ink-400">
                    …{evidence.context_before.slice(-180)}
                  </span>
                ) : null}
                <mark className="bg-amber-200 px-0.5 font-semibold text-ink-950">
                  {evidence.quote}
                </mark>
                {evidence.context_after ? (
                  <span className="text-ink-400">
                    {evidence.context_after.slice(0, 180)}…
                  </span>
                ) : null}
              </p>
            </div>

            {evidence.validation_note ? (
              <p className="text-xs text-ink-500">{evidence.validation_note}</p>
            ) : null}

            <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-ink-600 sm:grid-cols-4">
              <div>
                <dt className="font-medium text-ink-500">Instruction</dt>
                <dd>{evidence.instruction_type}</dd>
              </div>
              <div>
                <dt className="font-medium text-ink-500">Document ID</dt>
                <dd>#{evidence.document_id}</dd>
              </div>
              <div>
                <dt className="font-medium text-ink-500">Citation ID</dt>
                <dd>#{evidence.id}</dd>
              </div>
              <div>
                <dt className="font-medium text-ink-500">Character range</dt>
                <dd>
                  {evidence.char_start !== null && evidence.char_end !== null
                    ? `${evidence.char_start}–${evidence.char_end}`
                    : "not located"}
                </dd>
              </div>
            </dl>
          </article>
        );
      })}
    </Modal>
  );
}
