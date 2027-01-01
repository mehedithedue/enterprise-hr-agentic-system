import { type ChatMessage, textOf } from "./chat";

const RUNNING: Record<string, string> = {
  search_policies: "Searching policies",
  get_profile: "Looking up your profile",
  get_leave_balance: "Checking your leave balance",
  get_payroll_summary: "Looking up your payroll summary",
};

/** What is happening now, from what the server reported and never from a guess. */
export function nowDoing(messages: ChatMessage[]): string {
  const answer = messages.at(-1);
  if (answer?.role !== "assistant") return "Reading your question";
  if (textOf(answer)) return "Writing the answer";
  const steps = answer.parts.filter((part) => part.type === "data-step");
  const running = steps.find((step) => step.data.status === "running");
  if (running) return RUNNING[running.data.tool] ?? "Looking something up";
  return steps.length > 0 ? "Reading what was found" : "Reading your question";
}
