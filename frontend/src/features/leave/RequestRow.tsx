import type { LeaveRequest } from "../../api/types";
import { datesOf, STATUS_COLOURS, statusOf, summaryOf } from "./words";

const layout =
  "flex w-full flex-col gap-1 px-6 py-4 text-left sm:flex-row sm:items-center sm:justify-between sm:gap-6";

function Content({ request, showStatus }: { request: LeaveRequest; showStatus: boolean }) {
  return (
    <>
      <span>
        <span className="block font-medium">{request.requester.name}</span>
        <span className="block text-sm text-ink-secondary">{summaryOf(request)}</span>
      </span>
      <span className="text-sm sm:text-right">
        {/* The lists mix years, so the year is always shown. */}
        <span className="block">
          {datesOf(request)}, {request.start_date.slice(0, 4)}
        </span>
        {showStatus && (
          <span className={`block ${STATUS_COLOURS[request.status]}`}>{statusOf(request)}</span>
        )}
      </span>
    </>
  );
}

/** Someone else's request in a list. With `onSelect` it opens. */
export function RequestRow({
  request,
  showStatus = false,
  selected,
  onSelect,
}: {
  request: LeaveRequest;
  showStatus?: boolean;
  selected?: boolean;
  onSelect?: () => void;
}) {
  const content = <Content request={request} showStatus={showStatus} />;
  return (
    <li className="border-b border-line last:border-0">
      {onSelect ? (
        <button
          type="button"
          aria-pressed={selected}
          onClick={onSelect}
          className={`${layout} transition-colors duration-150 ${
            selected ? "bg-raised" : "hover:bg-page"
          }`}
        >
          {content}
        </button>
      ) : (
        <div className={layout}>{content}</div>
      )}
    </li>
  );
}
