import { type ChatMessage, type StepData, stepsOf, textOf } from "./chat";

/** What the server reports about a step, in words. It sends facts and never sentences. */
const TOOLS: Record<string, { running: string; done: string; failed: string }> = {
  understand_request: {
    running: "Reading your question",
    done: "Understood your question",
    failed: "Couldn't read your question",
  },
  write_answer: {
    running: "Writing the answer",
    done: "Wrote the answer",
    failed: "Couldn't finish the answer",
  },
  search_policies: {
    running: "Searching policies",
    done: "Searched policies",
    failed: "Couldn't search policies",
  },
  get_profile: {
    running: "Looking up your profile",
    done: "Looked up your profile",
    failed: "Couldn't look up your profile",
  },
  get_leave_balance: {
    running: "Checking your leave balance",
    done: "Checked your leave balance",
    failed: "Couldn't check your leave balance",
  },
  get_payroll_summary: {
    running: "Looking up your payroll summary",
    done: "Looked up your payroll summary",
    failed: "Couldn't look up your payroll summary",
  },
};
const OTHER = {
  running: "Looking something up",
  done: "Looked something up",
  failed: "Couldn't look something up",
};

const PROBLEMS: Record<string, string> = {
  unavailable: "It stopped answering",
  timed_out: "It took too long",
};
const NEXT: Record<string, string> = {
  tried_again: "so I tried again",
  used_backup: "so I used the backup",
  went_on_without: "so I went on without it",
};

const SERVICES: Record<string, string> = {
  policies: "It's about company policies",
  profile: "It's about your own profile",
  leave_balance: "It's about your own leave",
  payroll: "It's about your own pay",
  none: "It needs no lookup",
  unrelated: "It isn't about the company",
};

const MODES: Record<string, string> = {
  hybrid: "Meaning, words, metadata",
  semantic: "Meaning",
  keyword: "Words",
  metadata: "Metadata",
};

export const timeOf = (ms: number) => (ms < 100 ? "<0.1 s" : `${(ms / 1000).toFixed(1)} s`);

export function titleOf({ tool, status, facts }: StepData): string {
  if (status === "done" && facts.answered === false) return "Read what was found";
  const words = TOOLS[tool] ?? OTHER;
  return status === "stopped" ? words.running : words[status];
}

export function resultOf({ status, facts }: StepData): string {
  if (status === "stopped") return "Stopped";
  if (status === "failed") {
    const next = NEXT[facts.then ?? ""];
    return `${PROBLEMS[facts.problem ?? ""] ?? "It didn't work"}${next ? `, ${next}` : ""}.`;
  }
  if (facts.service) return SERVICES[facts.service] ?? "";
  if (facts.answered === false) return "It doesn't answer the question";
  if (facts.sections_found == null) return "";
  const found = `${facts.sections_found} ${facts.sections_found === 1 ? "section" : "sections"} found`;
  return facts.limited ? `${found}. Search was limited, so something may be missing` : found;
}

export function factsOf({ tool, status, facts }: StepData): [label: string, value: string][] {
  const rows: [string, string][] = [["Tool", tool]];
  // After a failure or Stop, nobody knows how far it got. Then the row is left out.
  const unknown = { running: "Not known yet", done: "Not used", failed: "", stopped: "" }[status];
  const add = (label: string, value = unknown) => value && rows.push([label, value]);
  if (facts.model !== undefined) add("Model", facts.model ?? undefined);
  if (facts.mode) {
    add("Compares", MODES[facts.mode] ?? facts.mode);
    add("Embedding", facts.embedding_model ?? undefined);
  }
  if (facts.year) rows.push(["Leave year", String(facts.year)]);
  if (facts.period) rows.push(["Pay period", facts.period]);
  return rows;
}

/** What is happening now, from what the server reported and never from a guess. */
export function nowDoing(messages: ChatMessage[]): string {
  const answer = messages.at(-1);
  if (answer?.role !== "assistant") return "Reading your question";
  if (textOf(answer)) return "Writing the answer";
  const steps = stepsOf(answer, true);
  const running = steps.find(({ data }) => data.status === "running");
  if (running) return titleOf(running.data);
  return steps.length > 0 ? "Reading what was found" : "Reading your question";
}

const count = (number: number, thing: string) => `${number} ${thing}${number === 1 ? "" : "s"}`;

/** "1 step, 2 sources", or nothing when the answer has neither. */
export const countsOf = (steps: number, sources: number) =>
  [steps && count(steps, "step"), sources && count(sources, "source")].filter(Boolean).join(", ");
