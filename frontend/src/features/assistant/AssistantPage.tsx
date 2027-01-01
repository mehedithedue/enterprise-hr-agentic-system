import { ArrowDown } from "lucide-react";
import { useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router";

import { useSavedChat } from "../../api/queries";
import { Button } from "../../components/Button";
import { LoadError, Loading } from "../../components/Messages";
import { Answer } from "./Answer";
import { type ChatMessage, sourcesOf, textOf, useConversation } from "./chat";
import { MessageBox } from "./MessageBox";
import { SourcesPanel } from "./SourcesPanel";
import { useFollow } from "./useFollow";
import { nowDoing } from "./words";

export function AssistantPage() {
  const { chatId } = useParams();
  const startedIn = (useLocation().state as { startedIn?: string } | null)?.startedIn;
  const [shown, setShown] = useState(() => ({ chatId, key: crypto.randomUUID() as string }));

  // A new chat gets its address with the first question. It must stay open then, in the middle of
  // its answer. Any other change of address opens another chat.
  if (shown.chatId !== chatId) {
    setShown({ chatId, key: startedIn === shown.key ? shown.key : crypto.randomUUID() });
  }

  return <OpenChat key={shown.key} id={shown.key} chatId={chatId} />;
}

function OpenChat({ id, chatId }: { id: string; chatId?: string }) {
  const [savedId] = useState(chatId);
  const { data, error, refetch } = useSavedChat(savedId);

  if (savedId && !data) {
    return (
      <div className="p-4 sm:p-8">
        <title>Assistant | HR Assistant</title>
        {error ? <LoadError error={error} onRetry={refetch} /> : <Loading what="chat" />}
      </div>
    );
  }
  return <Conversation id={id} savedId={savedId} saved={data?.messages ?? []} />;
}

function Conversation({
  id,
  savedId,
  saved,
}: {
  id: string;
  savedId?: string;
  saved: ChatMessage[];
}) {
  const navigate = useNavigate();
  const { messages, news, isAnswering, ask, stop } = useConversation(savedId, saved, (chatId) =>
    navigate(`/assistant/${chatId}`, { replace: true, state: { startedIn: id } }),
  );
  const { ref, onScroll, isFollowing, follow } = useFollow(messages);
  const [open, setOpen] = useState<{ messageId: string; marker?: number } | null>(null);
  const opener = useRef<HTMLElement>(null);

  const title = messages[0] ? textOf(messages[0]) : "New chat";
  const doing = isAnswering ? nowDoing(messages) : "";
  const openMessage = messages.find((message) => message.id === open?.messageId);

  return (
    <div className="relative flex h-full overflow-hidden">
      <title>Assistant | HR Assistant</title>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center border-b border-line px-4 sm:px-8">
          <h1 className="truncate font-medium">{title}</h1>
        </header>

        <section
          ref={ref}
          onScroll={onScroll}
          aria-label="Messages"
          tabIndex={0} // So that the arrow keys can scroll it
          className="min-h-0 flex-1 overflow-y-auto px-4 py-8 -outline-offset-2 [scrollbar-gutter:stable_both-edges] sm:px-8"
        >
          <div className="mx-auto max-w-[720px] space-y-8">
            {messages.length === 0 && (
              <div className="pt-[12vh]">
                <h2 className="text-xl font-medium">What would you like to know?</h2>
                <p className="mt-2 text-ink-secondary">
                  I answer from the company's policies and show you where it says so. I can only look
                  things up.
                </p>
              </div>
            )}
            {messages.map((message) =>
              message.role === "user" ? (
                <p
                  key={message.id}
                  className="ml-auto w-fit max-w-[85%] rounded-xl bg-raised px-4 py-3 break-words whitespace-pre-wrap"
                >
                  <span className="sr-only">You asked: </span>
                  <span>{textOf(message)}</span>
                </p>
              ) : (
                <Answer
                  key={message.id}
                  message={message}
                  isWriting={isAnswering && message === messages.at(-1)}
                  onOpenSources={(element, marker) => {
                    opener.current = element;
                    setOpen({ messageId: message.id, marker });
                  }}
                />
              ),
            )}
            {doing && (
              <p aria-hidden className="text-sm text-ink-muted">
                {doing}
              </p>
            )}
          </div>
        </section>

        <div className="relative shrink-0 px-4 pb-4 sm:px-8 sm:pb-6">
          {!isFollowing && (
            <Button
              look="secondary"
              onClick={follow}
              className="absolute -top-12 left-1/2 -translate-x-1/2"
            >
              <ArrowDown size={16} strokeWidth={1.5} aria-hidden />
              Jump to latest
            </Button>
          )}
          <div className="mx-auto max-w-[720px]">
            <MessageBox
              isAnswering={isAnswering}
              onStop={stop}
              onAsk={(text) => {
                follow();
                ask(text);
              }}
            />
          </div>
          {/* The only thing a screen reader hears by itself. Single words would be noise. */}
          <p role="status" className="sr-only">
            {doing || news}
          </p>
        </div>
      </div>

      {open && openMessage && (
        <SourcesPanel
          sources={sourcesOf(openMessage)}
          selected={open}
          onClose={() => {
            setOpen(null);
            opener.current?.focus();
          }}
        />
      )}
    </div>
  );
}
