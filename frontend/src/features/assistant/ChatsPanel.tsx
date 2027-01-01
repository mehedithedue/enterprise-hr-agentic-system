import { Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";

import { useChats, useDeleteChat } from "../../api/queries";
import type { ChatSummary } from "../../api/types";
import { Confirm } from "../../components/AskFirst";
import { dateAndTime } from "../../components/format";
import { FormError, LoadError, Loading } from "../../components/Messages";
import { SidePanel, panelHeading } from "./SidePanel";

function Row({
  chat,
  isOpen,
  onChoose,
  onDeleted,
}: {
  chat: ChatSummary;
  isOpen: boolean;
  onChoose: () => void;
  onDeleted: () => void;
}) {
  const [asking, setAsking] = useState(false);
  const trash = useRef<HTMLButtonElement>(null);
  const remove = useDeleteChat(chat.id, onDeleted);
  return (
    <li className="border-b border-line py-1 last:border-0">
      <div className="flex items-center gap-1">
        <Link
          to={`/assistant/${chat.id}`}
          aria-current={isOpen ? "page" : undefined}
          onClick={onChoose}
          className="min-w-0 flex-1 rounded-lg px-3 py-2 transition-colors duration-150 hover:bg-raised aria-[current=page]:bg-raised"
        >
          <span className="line-clamp-2 text-sm font-medium break-words">{chat.title}</span>
          <span className="mt-0.5 block text-xs text-ink-muted">{dateAndTime(chat.updated_at)}</span>
        </Link>
        <button
          ref={trash}
          type="button"
          aria-label={`Delete ${chat.title}`}
          onClick={() => setAsking(true)}
          className="grid size-9 shrink-0 place-items-center rounded-lg text-ink-muted transition-colors duration-150 hover:bg-raised hover:text-ink"
        >
          <Trash2 size={16} strokeWidth={1.5} aria-hidden />
        </button>
      </div>
      {asking && (
        <div className="my-2">
          <Confirm
            warning="This deletes its questions and answers for good."
            yes="Yes, delete it"
            busy={remove.isPending}
            onYes={() => {
              remove.mutate();
              setAsking(false);
            }}
            onCancel={() => {
              setAsking(false);
              trash.current?.focus();
            }}
          />
        </div>
      )}
      <FormError error={remove.error} />
    </li>
  );
}

export function ChatsPanel({
  openId,
  onClose,
  onDeletedOpen,
}: {
  openId?: string;
  onClose: () => void;
  onDeletedOpen: () => void;
}) {
  const panel = useRef<HTMLElement>(null);
  const { data, error, refetch } = useChats();

  useEffect(() => panel.current?.focus(), []);

  return (
    <SidePanel label="Chats" ref={panel} onClose={onClose}>
      <h2 className={`mb-4 ${panelHeading}`}>Chats</h2>
      {!data && (error ? <LoadError error={error} onRetry={refetch} /> : <Loading what="chats" />)}
      {data?.items.length === 0 && <p className="text-sm text-ink-muted">No chats yet.</p>}
      <ul className="-mx-2">
        {data?.items.map((chat) => (
          <Row
            key={chat.id}
            chat={chat}
            isOpen={chat.id === openId}
            onChoose={onClose}
            onDeleted={() => {
              panel.current?.focus(); // The button that had it disappears
              if (chat.id === openId) onDeletedOpen();
            }}
          />
        ))}
      </ul>
    </SidePanel>
  );
}
