import { useMarkRead, useNotifications } from "../../api/queries";
import { Button } from "../../components/Button";
import { companyDay, dayAndMonth } from "../../components/format";
import { FormError, LoadError, Loading } from "../../components/Messages";

export function NotificationsPage() {
  const { data, error, refetch } = useNotifications();
  const markRead = useMarkRead();

  return (
    <>
      <title>Notifications | HR Assistant</title>
      <h1 className="mb-8 text-3xl font-medium">Notifications</h1>
      <FormError error={markRead.error} />
      {data ? (
        data.items.length > 0 ? (
          <ul aria-label="Notifications" className="rounded-xl bg-card shadow-card">
            {data.items.map((item) => (
              <li
                key={item.id}
                className="flex flex-col items-start gap-3 border-b border-line px-6 py-4 last:border-0 sm:flex-row sm:items-center sm:justify-between sm:gap-6"
              >
                <div>
                  <p className={item.read ? "text-ink-secondary" : "font-medium"}>{item.text}</p>
                  <p className="text-sm text-ink-muted">
                    {dayAndMonth(companyDay(item.created_at))}
                  </p>
                </div>
                {!item.read && (
                  <Button
                    look="secondary"
                    disabled={markRead.isPending}
                    onClick={() => markRead.mutate(item.id)}
                  >
                    Mark as read
                  </Button>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-ink-secondary">
            Nothing yet. You'll hear here when something happens to a leave request.
          </p>
        )
      ) : error ? (
        <LoadError error={error} onRetry={refetch} />
      ) : (
        <Loading what="notifications" />
      )}
    </>
  );
}
