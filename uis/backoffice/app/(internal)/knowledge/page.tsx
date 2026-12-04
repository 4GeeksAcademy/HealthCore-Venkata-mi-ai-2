"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ErrorActions } from "@/components/async/ErrorActions";
import { ApiError, authedFetch } from "@/lib/authed-fetch";
import { getAuthToken } from "@/lib/auth-storage";
import { complianceChatWebSocketUrl, nextBackoffMs } from "@/lib/compliance-chat";

type ChatMessage = {
  messageId: string;
  role: "user" | "assistant";
  text: string;
  status: "complete" | "interrupted" | "streaming";
  sequence: number;
};

type WireEvent = {
  event?: string;
  data?: {
    session_id?: string;
    thread_id?: string;
    message_id?: string;
    token?: string;
    sequence?: number;
    text?: string;
    status?: string;
    reason?: string;
    messages?: Array<{
      message_id?: string;
      role?: string;
      text?: string;
      status?: string;
      sequence?: number;
    }>;
  };
};

const EXAMPLE_QUESTIONS = [
  "What should staff follow under HIPAA?",
  "When does UK GDPR apply to the London clinic?",
  "Is there a charge for cancelling 12 hours in advance?",
];

const MAX_QUESTION_LENGTH = 1000;
const SESSION_KEY = "healthcore.compliance.session_id";

function rejectionCopy(reason: string | undefined): string {
  if (reason === "not_allowed") {
    return "That message was not sent. Do not include patient names, record numbers, member IDs, or clinical details.";
  }
  if (reason === "too_long") {
    return "That message is too long. Please shorten it and try again.";
  }
  if (reason === "empty") {
    return "Type a question before sending.";
  }
  return "The compliance assistant could not take that message. Please try again.";
}

function asMessages(payload: WireEvent["data"]): ChatMessage[] {
  return (payload?.messages ?? []).flatMap((item) => {
    const role = item.role === "assistant" ? "assistant" : item.role === "user" ? "user" : null;
    if (!role || !item.message_id) return [];
    const status =
      item.status === "interrupted" || item.status === "streaming" ? item.status : "complete";
    return [
      {
        messageId: item.message_id,
        role,
        text: item.text ?? "",
        status,
        sequence: item.sequence ?? 0,
      },
    ];
  });
}

export default function KnowledgeAssistantPage() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [phase, setPhase] = useState<"connecting" | "ready" | "error">("connecting");
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const socketRef = useRef<WebSocket | null>(null);
  const seenSnapshot = useRef(false);
  const bufferRef = useRef<WireEvent[]>([]);
  const sessionRef = useRef<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer = 0;
    let socket: WebSocket | null = null;

    function apply(event: WireEvent) {
      const name = event.event;
      const data = event.data;
      if (name === "session_snapshot") {
        seenSnapshot.current = true;
        setMessages(asMessages(data));
        setPhase("ready");
        setError(null);
        setAttempt(0);
        const pending = bufferRef.current;
        bufferRef.current = [];
        pending.forEach(apply);
        return;
      }
      if (!seenSnapshot.current) {
        bufferRef.current.push(event);
        return;
      }
      if (name === "user_message" && data?.message_id) {
        const messageId = data.message_id;
        setMessages((current) => {
          if (current.some((item) => item.messageId === messageId)) return current;
          return [
            ...current,
            {
              messageId,
              role: "user",
              text: data.text ?? "",
              status: "complete",
              sequence: 0,
            },
          ];
        });
        return;
      }
      if (name === "token_chunk" && data?.message_id && data.token) {
        const messageId = data.message_id;
        const sequence = data.sequence ?? 0;
        const token = data.token;
        setMessages((current) => {
          const index = current.findIndex((item) => item.messageId === messageId);
          if (index < 0) {
            return [
              ...current,
              { messageId, role: "assistant", text: token, status: "streaming", sequence },
            ];
          }
          const existing = current[index];
          if (sequence <= existing.sequence) return current;
          const next = current.slice();
          next[index] = {
            ...existing,
            text: existing.text + token,
            status: "streaming",
            sequence,
          };
          return next;
        });
        return;
      }
      if (name === "generation_interrupted" && data?.message_id) {
        const messageId = data.message_id;
        setMessages((current) =>
          current.map((item) =>
            item.messageId === messageId ? { ...item, status: "interrupted" } : item,
          ),
        );
        return;
      }
      if (name === "generation_completed" && data?.message_id) {
        const messageId = data.message_id;
        setMessages((current) =>
          current.map((item) =>
            item.messageId === messageId ? { ...item, status: "complete" } : item,
          ),
        );
        return;
      }
      if (name === "chat_rejected") {
        setError(rejectionCopy(data?.reason));
      }
    }

    async function connect(failures: number) {
      setPhase("connecting");
      const token = getAuthToken();
      if (!token) {
        setPhase("error");
        setError("Sign in again to use the compliance assistant.");
        return;
      }
      let sessionId = sessionRef.current ?? window.sessionStorage.getItem(SESSION_KEY);
      try {
        if (!sessionId) {
          const response = await authedFetch("/agent/chat/sessions", { method: "POST" });
          const body = (await response.json()) as { session_id?: string };
          if (!body?.session_id) throw new Error("empty");
          sessionId = body.session_id;
          window.sessionStorage.setItem(SESSION_KEY, sessionId);
        }
      } catch (caught) {
        if (cancelled) return;
        setPhase("error");
        setError(
          caught instanceof ApiError && caught.status === 401
            ? "Sign in again to use the compliance assistant."
            : "We couldn't open the compliance chat. Please try again.",
        );
        return;
      }
      if (cancelled || !sessionId) return;
      sessionRef.current = sessionId;
      seenSnapshot.current = false;
      bufferRef.current = [];
      socket = new WebSocket(
        complianceChatWebSocketUrl(sessionId, token, window.location),
      );
      socketRef.current = socket;
      socket.onmessage = (message) => {
        try {
          apply(JSON.parse(String(message.data)) as WireEvent);
        } catch {
          setError("The compliance assistant sent a reply we couldn't read. Please try again.");
          setPhase("error");
        }
      };
      socket.onerror = () => {
        if (!cancelled) {
          setError("The compliance chat connection failed. Please try again.");
          setPhase("error");
        }
      };
      socket.onclose = (close) => {
        if (cancelled || socketRef.current !== socket) return;
        if (close.code === 1008) {
          window.sessionStorage.removeItem(SESSION_KEY);
          sessionRef.current = null;
          setPhase("error");
          setError("Sign in again to use the compliance assistant.");
          return;
        }
        const next = failures + 1;
        setAttempt(next);
        setPhase("connecting");
        timer = window.setTimeout(() => {
          void connect(next);
        }, nextBackoffMs(failures));
      };
    }

    void connect(0);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      socketRef.current = null;
      socket?.close();
    };
  }, []);

  const streaming = messages.some((item) => item.status === "streaming");

  function send(text: string) {
    const trimmed = text.trim();
    const socket = socketRef.current;
    const sessionId = sessionRef.current;
    if (!trimmed || !socket || socket.readyState !== WebSocket.OPEN || !sessionId) {
      setError("The compliance chat is not connected. Please try again.");
      setPhase("error");
      return;
    }
    setError(null);
    const event = streaming ? "interrupt_requested" : "user_message";
    const data = streaming
      ? { session_id: sessionId, new_input: trimmed }
      : { session_id: sessionId, text: trimmed };
    try {
      socket.send(JSON.stringify({ event, data }));
      setQuestion("");
    } catch {
      setError("We couldn't send that message. Please try again.");
      setPhase("error");
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    send(question);
  }

  return (
    <main className="app-shell knowledge-page">
      <div className="page-frame">
        <section className="page-header">
          <p className="eyebrow">HealthCore Digital · Compliance</p>
          <h1>Compliance assistant</h1>
          <p>
            Staff questions about HIPAA and UK GDPR are answered here, token by
            token. Send another message while a reply is still arriving to
            stop it and redirect the assistant.
          </p>
          <p>Do not type patient names, record numbers, member IDs, or diagnoses.</p>
          <div className="inline-actions">
            <Link className="link-button secondary" href="/" prefetch={false}>
              Back to welcome
            </Link>
          </div>
        </section>

        <section className="section-card">
          <form className="stack" onSubmit={onSubmit}>
            <div className="field">
              <label htmlFor="knowledge-question">Question</label>
              <textarea
                id="knowledge-question"
                value={question}
                maxLength={MAX_QUESTION_LENGTH}
                placeholder={
                  streaming
                    ? "Redirect the assistant with a new question"
                    : "e.g. When does UK GDPR apply to the London clinic?"
                }
                onChange={(event) => setQuestion(event.target.value)}
              />
            </div>
            <div className="button-row">
              <button type="submit" className="button" disabled={!question.trim() || phase !== "ready"}>
                {streaming ? "Redirect" : "Send"}
              </button>
            </div>
          </form>
          <div className="knowledge-examples">
            <p className="muted-text">Common compliance questions:</p>
            <div className="inline-actions">
              {EXAMPLE_QUESTIONS.map((example) => (
                <button
                  key={example}
                  type="button"
                  className="button ghost"
                  disabled={phase !== "ready"}
                  onClick={() => send(example)}
                >
                  {example}
                </button>
              ))}
            </div>
          </div>
        </section>

        {phase === "connecting" ? (
          <section className="section-card">
            <p className="muted-text" role="status">
              {attempt > 0
                ? "Reconnecting to the same compliance chat…"
                : "Connecting to the compliance assistant…"}
            </p>
          </section>
        ) : null}

        {error ? (
          <section className="section-card" role="alert">
            <p>{error}</p>
            <ErrorActions onRetry={() => window.location.reload()} />
          </section>
        ) : null}

        {phase === "ready" ? (
          <section className="section-card" aria-live="polite">
            <h2>Conversation</h2>
            {messages.length === 0 ? (
              <p className="muted-text">Ask a compliance question to start this thread.</p>
            ) : (
              <div className="knowledge-transcript">
                {messages.map((message) => (
                  <article
                    key={message.messageId}
                    className={
                      message.role === "assistant"
                        ? `knowledge-answer knowledge-bubble ${message.status}`
                        : "knowledge-bubble user"
                    }
                  >
                    <p className="muted-text">
                      {message.role === "assistant" ? "Compliance assistant" : "You"}
                      {message.status === "interrupted" ? " · Interrupted" : ""}
                      {message.status === "streaming" ? " · Answering" : ""}
                    </p>
                    <div>{message.text}</div>
                  </article>
                ))}
              </div>
            )}
          </section>
        ) : null}
      </div>
    </main>
  );
}
