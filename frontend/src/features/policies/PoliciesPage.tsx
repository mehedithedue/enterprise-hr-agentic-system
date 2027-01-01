import { Plus } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router";

import { usePolicies, usePolicySearch } from "../../api/queries";
import type { Me, Policy, PolicyHit } from "../../api/types";
import { Button } from "../../components/Button";
import { TextField } from "../../components/Field";
import { LoadError, Loading } from "../../components/Messages";
import { PolicyForm } from "./PolicyForm";
import { CATEGORIES, READERS, STATUSES } from "./words";

const link = "font-medium break-words text-accent underline underline-offset-4";
const row = "border-b border-line px-6 py-4 last:border-0";

function Results({ words }: { words: string }) {
  const { data, error, refetch } = usePolicySearch(words);
  if (!data) {
    return error ? <LoadError error={error} onRetry={refetch} /> : <Loading what="results" />;
  }
  return (
    <>
      {data.limited && (
        <p role="status" className="mb-4 text-sm text-ink-secondary">
          Search is limited right now and only finds sections that use your words. Try other words,
          or search again later.
        </p>
      )}
      <Hits hits={data.items} />
    </>
  );
}

function Hits({ hits }: { hits: PolicyHit[] }) {
  if (hits.length === 0) {
    return (
      <p className="text-ink-secondary">We couldn't find that in the policies you can read.</p>
    );
  }
  return (
    <ul aria-label="Search results" className="rounded-xl bg-card shadow-card">
      {hits.map(({ policy, position, number, heading, page }) => (
        <li key={`${policy.id}-${position}`} className={row}>
          <Link to={`/policies/${policy.id}?page=${page}`} className={link}>
            {number && `${number}. `}
            {heading}
          </Link>
          <p className="mt-1 text-sm text-ink-secondary">
            {policy.title}, page {page}
          </p>
        </li>
      ))}
    </ul>
  );
}

function PolicyList({ policies, showReaders }: { policies: Policy[]; showReaders: boolean }) {
  if (policies.length === 0) {
    return <p className="text-ink-secondary">There are no policies yet.</p>;
  }
  return (
    <ul aria-label="Policies" className="rounded-xl bg-card shadow-card">
      {policies.map((policy) => (
        <li key={policy.id} className={row}>
          <Link to={`/policies/${policy.id}`} className={link}>
            {policy.title}
          </Link>
          <p className="mt-1 text-sm text-ink-secondary">
            {CATEGORIES[policy.category]}, version {policy.version}
            {showReaders && `. ${STATUSES[policy.status]}, readers: ${READERS[policy.readers]}`}
          </p>
        </li>
      ))}
    </ul>
  );
}

export function PoliciesPage({ me }: { me: Me }) {
  const { data, error, refetch } = usePolicies();
  const navigate = useNavigate();
  const [typed, setTyped] = useState("");
  const [words, setWords] = useState("");
  const [adding, setAdding] = useState(false);
  const manages = me.permissions.includes("policy.manage");

  function search(event: FormEvent) {
    event.preventDefault();
    setWords(typed.trim());
  }

  return (
    <>
      <title>Policies | HR Assistant</title>
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <h1 className="text-3xl font-medium">Policies</h1>
        {manages && (
          <Button onClick={() => setAdding(true)}>
            <Plus size={16} strokeWidth={1.5} aria-hidden />
            Add policy
          </Button>
        )}
      </div>
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <div className="min-w-0 flex-1">
          <form role="search" onSubmit={search} className="mb-6 flex items-end gap-2">
            <div className="flex-1">
              <TextField
                label="Search policies"
                type="search"
                maxLength={200}
                value={typed}
                onChange={(event) => {
                  setTyped(event.target.value);
                  if (!event.target.value) setWords(""); // Emptying the box brings the list back
                }}
              />
            </div>
            <Button type="submit" look="secondary" size="large">
              Search
            </Button>
          </form>
          {words ? (
            <Results words={words} />
          ) : data ? (
            <PolicyList
              policies={data.items}
              showReaders={me.permissions.includes("policy.change_readers")}
            />
          ) : error ? (
            <LoadError error={error} onRetry={refetch} />
          ) : (
            <Loading what="policies" />
          )}
        </div>
        {adding && (
          <PolicyForm
            onClose={() => setAdding(false)}
            onAdded={(policy) => navigate(`/policies/${policy.id}`)}
          />
        )}
      </div>
    </>
  );
}
