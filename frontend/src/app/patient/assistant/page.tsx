"use client";

/**
 * CarePlan Assistant.
 *
 * The UI mirrors what the service actually did: each reply carries its
 * category, so a refusal looks like a refusal and an escalation says that a
 * review was opened. Citations are shown as real record references.
 */

import { useCallback, useEffect, useRef, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { EvidenceInspector } from "@/components/EvidenceInspector";
import {
  Badge,
  Button,
  Card,
  CardHeader,
  ErrorNotice,
  Spinner,
  cn,
  inputClass,
} from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { ApiError, api } from "@/lib/api";
import { t } from "@/lib/i18n";
import type { ChatMessage, ChatSession } from "@/types/api";

const CATEGORY_META: Record<
  string,
  { tone: "neutral" | "teal" | "amber" | "red" | "green"; label: string }
> = {
  PLAN_ANSWER: { tone: "teal", label: "From your plan" },
  NOT_IN_PLAN: { tone: "amber", label: "Not in your plan" },
  CLINICAL_ESCALATION: { tone: "red", label: "Sent to your care team" },
  EMERGENCY_GUIDANCE: { tone: "red", label: "Emergency guidance" },
  OFF_TOPIC_DECLINED: { tone: "neutral", label: "Out of scope" },
  INJECTION_BLOCKED: { tone: "red", label: "Blocked" },
  LANGUAGE_CLARIFICATION: { tone: "neutral", label: "Language" },
  GREETING: { tone: "neutral", label: "Hello" },
};

const SUGGESTIONS = [
  "When is my next appointment?",
  "What medicines should I take?",
  "What tests do I need?",
  "What is still pending?",
];

export default function AssistantPage() {
  return (
    <AppShell allow={["PATIENT"]}>
      <Assistant />
    </AppShell>
  );
}

function Assistant() {
  const { language } = useAuth();
  const [session, setSession] = useState<ChatSession | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [evidenceFor, setEvidenceFor] = useState<number | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  const start = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const created = await api.startChat(language);
      setSession(created);
      setMessages(created.messages);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not start the assistant.",
      );
    } finally {
      setLoading(false);
    }
  }, [language]);

  useEffect(() => {
    void start();
  }, [start]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const send = async (text: string) => {
    const question = text.trim();
    if (!question || !session || sending) return;

    setSending(true);
    setError(null);
    setInput("");

    const optimistic: ChatMessage = {
      id: -Date.now(),
      role: "USER",
      content: question,
      language,
      response_category: null,
      cited_record_ids: null,
      escalation_review_id: null,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimistic]);

    try {
      const answer = await api.ask(session.session_uid, question, language);
      setMessages((prev) => [...prev, answer.reply]);
    } catch (err) {
      // Remove the optimistic turn: it was never recorded on the server.
      setMessages((prev) => prev.filter((m) => m.id !== optimistic.id));
      setInput(question);
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not send your question.",
      );
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-4">
      <Card className="flex h-[calc(100vh-13rem)] min-h-[32rem] flex-col">
        <CardHeader
          title={t("assistant", language)}
          subtitle={t("assistantScope", language)}
          action={
            <Button variant="secondary" onClick={() => void start()}>
              New chat
            </Button>
          }
        />

        <div className="flex-1 space-y-4 overflow-y-auto px-5 py-5">
          {loading ? <Spinner label={t("loading", language)} /> : null}

          {messages.map((message) => (
            <MessageBubble
              key={message.id}
              message={message}
              onInspect={setEvidenceFor}
            />
          ))}

          {sending ? (
            <div className="flex justify-start">
              <div className="rounded-2xl rounded-bl-sm bg-ink-100 px-4 py-2.5">
                <Spinner label="Checking your plan…" />
              </div>
            </div>
          ) : null}

          <div ref={endRef} />
        </div>

        {error ? (
          <div className="px-5 pb-3">
            <ErrorNotice message={error} />
          </div>
        ) : null}

        <div className="border-t border-ink-200 px-5 py-4">
          <div className="mb-2.5 flex flex-wrap gap-1.5">
            {SUGGESTIONS.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                disabled={sending || !session}
                onClick={() => void send(suggestion)}
                className="rounded-full border border-ink-200 px-3 py-1 text-xs text-ink-600 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-800 disabled:opacity-50"
              >
                {suggestion}
              </button>
            ))}
          </div>

          <form
            onSubmit={(event) => {
              event.preventDefault();
              void send(input);
            }}
            className="flex gap-2"
          >
            <label htmlFor="assistant-input" className="sr-only">
              Ask about your plan
            </label>
            <input
              id="assistant-input"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder={t("askPlaceholder", language)}
              disabled={sending || !session}
              className={inputClass}
              maxLength={1000}
            />
            <Button type="submit" disabled={sending || !input.trim() || !session}>
              {t("send", language)}
            </Button>
          </form>

          <p className="mt-2 text-xs text-ink-500">
            For anything medical — symptoms, doses, whether to stop a medicine —
            contact your care team. This assistant will not answer those.
          </p>
        </div>
      </Card>

      <EvidenceInspector
        instructionId={evidenceFor}
        open={evidenceFor !== null}
        onClose={() => setEvidenceFor(null)}
      />
    </div>
  );
}

function MessageBubble({
  message,
  onInspect,
}: {
  message: ChatMessage;
  onInspect: (instructionId: number) => void;
}) {
  const isUser = message.role === "USER";
  const meta = message.response_category
    ? CATEGORY_META[message.response_category]
    : undefined;

  const citations = (message.cited_record_ids ?? []) as Array<{
    record_id?: number;
    instruction_type?: string;
    section?: string | null;
    page?: number | null;
  }>;

  return (
    <div className={cn("flex", isUser ? "justify-end" : "justify-start")}>
      <div className={cn("max-w-[85%] space-y-1.5", isUser && "items-end")}>
        {!isUser && meta ? (
          <Badge tone={meta.tone}>{meta.label}</Badge>
        ) : null}

        <div
          className={cn(
            "whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
            isUser
              ? "rounded-br-sm bg-teal-700 text-white"
              : message.response_category === "EMERGENCY_GUIDANCE" ||
                  message.response_category === "CLINICAL_ESCALATION"
                ? "rounded-bl-sm border border-red-200 bg-red-50 text-red-900"
                : "rounded-bl-sm bg-ink-100 text-ink-900",
          )}
        >
          {message.content}
        </div>

        {message.escalation_review_id ? (
          <p className="text-xs text-red-700">
            A review item (#{message.escalation_review_id}) was opened for your
            care team. No clinical advice was given.
          </p>
        ) : null}

        {citations.length > 0 ? (
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-xs text-ink-500">Based on:</span>
            {citations.map((citation, index) =>
              citation.record_id ? (
                <button
                  key={`${citation.record_id}-${index}`}
                  type="button"
                  onClick={() => onInspect(citation.record_id as number)}
                  className="rounded-full border border-ink-200 px-2 py-0.5 text-xs text-teal-800 hover:border-teal-300 hover:bg-teal-50"
                >
                  #{citation.record_id}
                  {citation.section ? ` · ${citation.section}` : ""}
                </button>
              ) : null,
            )}
          </div>
        ) : null}
      </div>
    </div>
  );
}
