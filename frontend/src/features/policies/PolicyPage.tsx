import { lazy, Suspense, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router";

import { useChangeReaders, useMovePolicy, usePolicy } from "../../api/queries";
import type { Me, Policy, Readers } from "../../api/types";
import { AskFirst } from "../../components/AskFirst";
import { Button } from "../../components/Button";
import { SelectField } from "../../components/Field";
import { fullDate } from "../../components/format";
import { FormError, LoadError, Loading } from "../../components/Messages";
import { READERS, STATUSES, WHO } from "./words";

// Loaded only when a policy is opened, because the code that reads PDFs is large.
const PdfViewer = lazy(() => import("./PdfViewer"));

function ChangeReaders({ policy }: { policy: Policy }) {
  const change = useChangeReaders(policy.id);
  const [readers, setReaders] = useState(policy.readers);
  const [saved, setSaved] = useState("");
  return (
    <div>
      <SelectField
        label="Who can read it"
        value={readers}
        onChange={(event) => {
          setReaders(event.target.value as Readers);
          setSaved("");
        }}
      >
        {Object.entries(READERS).map(([value, name]) => (
          <option key={value} value={value}>
            {name}
          </option>
        ))}
      </SelectField>
      {readers !== policy.readers && (
        <div className="mt-3 rounded-lg bg-raised p-3">
          <p className="text-sm">
            {WHO[readers]} will be able to read it
            {policy.status === "draft" ? " once it is published." : ", starting now."}
          </p>
          <Button
            className="mt-3"
            disabled={change.isPending}
            onClick={() =>
              change.mutate(readers, {
                onSuccess: (policy) => setSaved(`Saved. Readers: ${READERS[policy.readers]}`),
              })
            }
          >
            Change readers
          </Button>
        </div>
      )}
      <p role="status" className="mt-2 text-sm text-ink-secondary empty:hidden">
        {saved}
      </p>
      <FormError error={change.error} />
    </div>
  );
}

function PublishAndRetire({ policy }: { policy: Policy }) {
  const move = useMovePolicy(policy.id);
  if (move.isPending) {
    return (
      <p role="status" className="text-sm text-ink-secondary">
        {move.variables === "publish" ? "Publishing and making it searchable" : "Retiring"}
      </p>
    );
  }
  return (
    <div className="space-y-2 empty:hidden">
      {policy.status === "draft" && (
        <AskFirst
          action="Publish"
          warning={`${READERS[policy.readers]} will be able to read it. It replaces any earlier version.`}
          yes="Yes, publish it"
          busy={move.isPending}
          onYes={() => move.mutate("publish")}
        />
      )}
      {policy.status !== "retired" && (
        <AskFirst
          action="Retire"
          warning="Nobody but HR can read it any more, and it can't be published again."
          yes="Yes, retire it"
          busy={move.isPending}
          onYes={() => move.mutate("retire")}
        />
      )}
      <FormError error={move.error} />
    </div>
  );
}

function Manage({ me, policy }: { me: Me; policy: Policy }) {
  return (
    <aside
      aria-label="Manage this policy"
      className="order-first w-full shrink-0 space-y-4 rounded-xl bg-card p-5 shadow-card xl:order-none xl:w-80"
    >
      <p className="font-medium">{STATUSES[policy.status]}</p>
      {policy.status !== "retired" && <ChangeReaders policy={policy} />}
      {me.permissions.includes("policy.manage") && <PublishAndRetire policy={policy} />}
    </aside>
  );
}

export function PolicyPage({ me }: { me: Me }) {
  const { id = "" } = useParams();
  const page = Number(useSearchParams()[0].get("page")) || 1;
  const { data: policy, error, refetch } = usePolicy(id);

  return (
    <>
      <title>{`${policy?.title ?? "Policy"} | HR Assistant`}</title>
      <Link to="/policies" className="text-sm text-accent underline underline-offset-4">
        All policies
      </Link>
      {policy ? (
        <>
          <h1 className="mt-4 text-3xl font-medium break-words">{policy.title}</h1>
          <p className="mt-2 text-ink-secondary">
            Version {policy.version}, in effect from {fullDate(policy.effective_date)}
          </p>
          <div className="mt-2 mb-8">
            {policy.can_open && (
              <a
                href={`/api/policies/${policy.id}/file${page > 1 ? `#page=${page}` : ""}`}
                target="_blank"
                rel="noreferrer"
                className="text-sm text-accent underline underline-offset-4"
              >
                Open {policy.file_name}
              </a>
            )}
          </div>
          <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
            <div className="min-w-0 flex-1">
              {policy.can_open ? (
                <Suspense fallback={<Loading what="the PDF" />}>
                  <PdfViewer url={`/api/policies/${policy.id}/file`} startPage={page} />
                </Suspense>
              ) : (
                <p className="text-ink-secondary">You aren't one of this policy's readers.</p>
              )}
            </div>
            {me.permissions.includes("policy.change_readers") && (
              <Manage me={me} policy={policy} />
            )}
          </div>
        </>
      ) : (
        <div className="mt-6">
          {error ? <LoadError error={error} onRetry={refetch} /> : <Loading what="the policy" />}
        </div>
      )}
    </>
  );
}
