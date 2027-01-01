import { useChat } from "@ai-sdk/react";
import { useQueryClient } from "@tanstack/react-query";
import { DefaultChatTransport, type UIMessage, type UIMessageChunk } from "ai";
import { useRef, useState } from "react";

import { ApiError, api, asApiError, refusalFrom, unreachable } from "../../api/client";
import { noticeSignedOut } from "../../api/queries";
import type { TicketCategory } from "../../api/types";

export interface StepData {
  tool: string;
  status: "running" | "done" | "failed" | "stopped";
  duration_ms: number | null;
  facts: {
    model?: string | null;
    service?: string | null;
    answered?: boolean | null;
    mode?: string;
    embedding_model?: string | null;
    sections_found?: number | null;
    limited?: boolean;
    year?: number;
    period?: string | null;
    problem?: string;
    then?: string;
  };
}

interface Outcome {
  status: "done" | "stopped" | "failed" | "unavailable" | null; // Null for a question
  problem?: string; // Why it failed. Only known right after it happened
}

/** The library's message, with our own parts. See "Chat" in docs/API.md. */
export type ChatMessage = UIMessage<
  Outcome,
  { step: StepData; "ticket-offer": { category: TicketCategory } }
>;

export interface Source {
  id: string;
  title: string;
  marker: number;
  policy_id: string;
  code: string | null;
  version: string;
  number: string | null;
  heading: string;
  page: number;
}

export const textOf = (message: ChatMessage) =>
  message.parts.map((part) => (part.type === "text" ? part.text : "")).join("");

/** After Stop the connection is closed, so no last update can say that a step was stopped. */
export const stepsOf = (message: ChatMessage, isWriting: boolean) =>
  message.parts
    .filter((part) => part.type === "data-step")
    .map(({ id = "", data }) => ({
      id,
      data:
        data.status === "running" && !isWriting ? { ...data, status: "stopped" as const } : data,
    }));

/** Splits an answer at its markers: the odd pieces are source numbers. */
export const splitAtMarkers = (text: string) => text.split(/\[(\d+)\]/);

/** The sources that the answer points to, not every section the model was given. */
export function sourcesOf(message: ChatMessage): Source[] {
  const named = new Set(splitAtMarkers(textOf(message)).filter((_, index) => index % 2 === 1));
  return message.parts
    .filter((part) => part.type === "source-document")
    .map((part) => ({
      ...(part.providerMetadata?.hr as unknown as Omit<Source, "id" | "title">),
      id: part.sourceId,
      title: part.title,
    }))
    .filter((source) => named.has(String(source.marker)));
}

/** Sends one question and reads the answer. Every error becomes one that is safe to show. */
class AnswerTransport extends DefaultChatTransport<ChatMessage> {
  constructor(chatId: () => Promise<string>) {
    super({
      // Only the new question. The server knows the rest, so nobody can invent chat history.
      prepareSendMessagesRequest: async ({ messages }) => {
        const question = messages.at(-1);
        return {
          api: `/api/chats/${await chatId()}/messages`,
          body: { text: question ? textOf(question) : "" },
        };
      },
      fetch: async (url, options) => {
        let response: Response;
        try {
          response = await fetch(url, options);
        } catch (error) {
          throw options?.signal?.aborted ? error : unreachable();
        }
        if (!response.ok) throw await refusalFrom(response);
        return response;
      },
    });
  }

  protected override processResponseStream(stream: ReadableStream<Uint8Array>) {
    return super.processResponseStream(stream).pipeThrough(
      new TransformStream<UIMessageChunk, UIMessageChunk>({
        transform(chunk, controller) {
          // The server wrote this sentence for people. Any other error may hold internal details.
          if (chunk.type === "error") throw new ApiError(200, "answer_failed", chunk.errorText);
          controller.enqueue(chunk);
        },
      }),
    );
  }
}

export function useConversation(
  savedId: string | undefined,
  saved: ChatMessage[],
  onStarted: (chatId: string) => void,
) {
  const client = useQueryClient();
  const chatId = useRef(savedId);
  const problem = useRef("");
  const [news, setNews] = useState(""); // How the last answer ended, for a screen reader

  // Created with the first question, so opening the page leaves no empty chat behind.
  async function getChatId(): Promise<string> {
    if (!chatId.current) {
      chatId.current = (await api<{ id: string }>("/chats", { method: "POST" })).id;
      onStarted(chatId.current);
    }
    return chatId.current;
  }

  const { messages, sendMessage, setMessages, status, stop } = useChat<ChatMessage>({
    messages: saved,
    transport: new AnswerTransport(getChatId),
    onError: (error) => {
      noticeSignedOut(client, error);
      problem.current = asApiError(error).message;
    },
    onFinish: ({ isAbort, isError }) => {
      const metadata: Outcome = isError
        ? { status: "failed", problem: problem.current }
        : { status: isAbort ? "stopped" : "done" };
      setNews(metadata.problem ?? (isAbort ? "Stopped" : "Answer ready"));
      setMessages((all) => {
        const last = all.at(-1);
        return last?.role === "assistant"
          ? [...all.slice(0, -1), { ...last, metadata }]
          : [...all, { id: crypto.randomUUID(), role: "assistant", parts: [], metadata }];
      });
    },
  });

  return {
    messages,
    news,
    isAnswering: status === "submitted" || status === "streaming",
    ask: (text: string) => void sendMessage({ text }),
    stop: () => void stop(),
  };
}
