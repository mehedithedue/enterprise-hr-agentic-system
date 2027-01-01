import { Check, ChevronDown, CircleDashed, Square, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";

import type { StepData } from "./chat";
import { factsOf, resultOf, timeOf, titleOf } from "./words";

const ICONS = { running: CircleDashed, done: Check, failed: TriangleAlert, stopped: Square };

/** Counted here, because the clocks of the browser and the server can differ. */
function Seconds() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setSeconds((before) => before + 1), 1000);
    return () => clearInterval(timer);
  }, []);
  return seconds > 2 ? `${seconds} s` : null;
}

function Step({ step }: { step: StepData }) {
  const Icon = ICONS[step.status];
  const result = resultOf(step);
  return (
    // The line between two icons joins the steps in the order they happened.
    <li className="group/step relative pb-5 transition-opacity duration-200 ease-out before:absolute before:top-7 before:bottom-1 before:left-3 before:w-px before:bg-ink/15 last:pb-0 last:before:hidden starting:opacity-0">
      <details open className="group">
        <summary className="flex cursor-pointer list-none gap-3 rounded-lg [&::-webkit-details-marker]:hidden">
          <span
            className={`grid size-6 shrink-0 place-items-center rounded-full shadow-hairline ${
              step.status === "running" ? "bg-card text-accent" : "bg-raised text-ink"
            }`}
          >
            <Icon size={14} strokeWidth={1.75} aria-hidden />
          </span>
          <span className="min-w-0 flex-1 pt-0.5">
            <span className="flex items-baseline gap-2">
              <span className="flex-1 font-medium">{titleOf(step)}</span>
              <span className="shrink-0 text-xs text-ink-muted tabular-nums">
                {step.status === "running" && <Seconds />}
                {step.duration_ms !== null && timeOf(step.duration_ms)}
              </span>
            </span>
            {result && <span className="mt-0.5 block text-ink-secondary">{result}</span>}
          </span>
          <ChevronDown
            size={14}
            strokeWidth={1.5}
            aria-hidden
            className="mt-1.5 shrink-0 text-ink-muted transition-transform duration-150 group-open:rotate-180"
          />
        </summary>
        <dl className="mt-2 ml-9 space-y-1.5 rounded-lg bg-raised px-3 py-2.5 text-xs">
          {factsOf(step).map(([label, value]) => (
            <div key={label} className="flex justify-between gap-4">
              <dt className="shrink-0 text-ink-muted">{label}</dt>
              <dd className="min-w-0 text-right break-words">{value}</dd>
            </div>
          ))}
        </dl>
      </details>
    </li>
  );
}

export function StepList({ steps }: { steps: { id: string; data: StepData }[] }) {
  return (
    <ul aria-labelledby="steps-heading" className="text-sm">
      {steps.map(({ id, data }) => (
        <Step key={id} step={data} />
      ))}
    </ul>
  );
}
