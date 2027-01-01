import { useAuditHistory } from "../../api/queries";
import type { AuditRecord } from "../../api/types";
import { dateAndTime } from "../../components/format";
import { LoadError, Loading } from "../../components/Messages";

const RESULTS = { allowed: "Allowed", denied: "Denied", failed: "Failed" };

/** `leave_request.change_dates` as "Leave request: change dates" */
function actionName(action: string): string {
  const words = action.replaceAll("_", " ").replace(".", ": ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function Row({ record }: { record: AuditRecord }) {
  return (
    <tr className="border-b border-line align-top last:border-0">
      <td className="px-5 py-3 whitespace-nowrap text-ink-secondary tabular-nums">
        {dateAndTime(record.at)}
      </td>
      <td className="px-5 py-3">{record.actor?.name ?? "Nobody signed in"}</td>
      <td className="px-5 py-3">{actionName(record.action)}</td>
      <td className={`px-5 py-3 ${record.result === "allowed" ? "" : "text-rejected"}`}>
        {RESULTS[record.result]}
      </td>
      <td className="px-5 py-3 break-words text-ink-secondary">{record.reason}</td>
    </tr>
  );
}

export function AuditPage() {
  const { data, error, refetch } = useAuditHistory();

  return (
    <>
      <title>Audit history | HR Assistant</title>
      <div className="mb-8">
        <h1 className="text-3xl font-medium">Audit history</h1>
        <p className="mt-2 text-ink-secondary">
          The newest 200 records. Nobody can change or delete them here.
        </p>
      </div>
      {data ? (
        data.items.length > 0 ? (
          <div className="overflow-x-auto rounded-xl bg-card shadow-card">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead className="border-b border-line text-ink-muted">
                <tr>
                  {["When", "Who", "What", "Result", "Details"].map((name) => (
                    <th key={name} className="px-5 py-3 font-normal">
                      {name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.items.map((record) => (
                  <Row key={record.id} record={record} />
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-ink-secondary">Nothing has been recorded yet.</p>
        )
      ) : error ? (
        <LoadError error={error} onRetry={refetch} />
      ) : (
        <Loading what="the audit history" />
      )}
    </>
  );
}
