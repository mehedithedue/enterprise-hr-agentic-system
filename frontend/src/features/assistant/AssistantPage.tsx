import { ArrowDown, History } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router";

import { useSavedChat } from "../../api/queries";
import { Button } from "../../components/Button";
import { LoadError, Loading } from "../../components/Messages";
import { Answer } from "./Answer";
import { type ChatMessage, stepsOf, textOf, useConversation } from "./chat";
import { ChatsPanel } from "./ChatsPanel";
import { MessageBox } from "./MessageBox";
import { type Shown, StepsPanel } from "./StepsPanel";
import { useFollow } from "./useFollow";
import { Welcome } from "./Welcome";
import { nowDoing } from "./words";

const WIDE = 1280; // From here the panel is a column beside the chat. The same as Tailwind's xl
const CLOSED = "assistant-panel-closed";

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
  const [shown, setShown] = useState<Shown | null>(null);
  const opener = useRef<HTMLElement>(null);
  const { chatId } = useParams();
  const [listsChats, setListsChats] = useState(false); // In the place of the steps
  const chatsButton = useRef<HTMLButtonElement>(null);

  const title = messages[0] ? textOf(messages[0]) : "New chat";
  const doing = isAnswering ? nowDoing(messages) : "";
  const newest = messages.at(-1);
  const shownMessage = shown?.messageId
    ? messages.find((message) => message.id === shown.messageId)
    : newest?.role === "assistant"
      ? newest
      : undefined;

  // Also when a fast answer has ended already. An old chat that was opened again has no news.
  const isLive = isAnswering || news !== "";
  const hasStarted = isLive && newest !== undefined && stepsOf(newest, true).length > 0;
  useEffect(() => {
    if (!hasStarted || window.innerWidth < WIDE || localStorage.getItem(CLOSED)) return;
    setShown((now) => now ?? { byPerson: false });
  }, [hasStarted]);

  function send(text: string) {
    follow();
    setListsChats(false);
    setShown((now) => now && { byPerson: false }); // Back to the newest answer
    ask(text);
  }

  function close() {
    setShown(null);
    if (window.innerWidth >= WIDE) localStorage.setItem(CLOSED, "yes");
    opener.current?.focus();
  }

  return (
    <div className="relative flex h-full overflow-hidden">
      <title>Assistant | HR Assistant</title>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center border-b border-line px-4 sm:px-8">
          <h1 className="min-w-0 flex-1 truncate font-medium">{title}</h1>
          <Button
            ref={chatsButton}
            look="quiet"
            aria-expanded={listsChats}
            onClick={() => setListsChats(!listsChats)}
            className="-mr-3"
          >
            <History size={16} strokeWidth={1.5} aria-hidden />
            Chats
          </Button>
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
              <Welcome onAsk={send} />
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
                  onOpen={(element, marker) => {
                    opener.current = element;
                    localStorage.removeItem(CLOSED);
                    setListsChats(false);
                    setShown({ messageId: message.id, marker, byPerson: true });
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
              onAsk={send}
            />
          </div>
          {/* The only thing a screen reader hears by itself. Single words would be noise. */}
          <p role="status" className="sr-only">
            {doing || news}
          </p>
        </div>
      </div>

      {listsChats && (
        <ChatsPanel
          openId={chatId}
          onClose={() => {
            setListsChats(false);
            chatsButton.current?.focus();
          }}
          onDeletedOpen={() => navigate("/assistant", { replace: true })}
        />
      )}
      {shown && !listsChats && (
        <StepsPanel
          message={shownMessage}
          isWriting={isAnswering && (!shownMessage || shownMessage === newest)}
          shown={shown}
          onClose={close}
        />
      )}
    </div>
  );
}
