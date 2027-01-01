import { ArrowRight } from "lucide-react";

// Ones it can answer today. Task 7.6 adds the person's own leave and payroll.
const STARTERS = [
  "Can I carry unused leave into next year?",
  "Do I need a doctor's note if I'm off for two days?",
  "Will the company pay for a desk at home?",
];

export function Welcome({ onAsk }: { onAsk: (text: string) => void }) {
  return (
    <div className="pt-[8vh]">
      <h2 className="text-3xl font-medium">What would you like to know?</h2>
      <p className="mt-3 text-ink-secondary">
        I answer from the company's policies, and show you each step and where it says so. I can only
        look things up.
      </p>
      <ul aria-label="Questions to start with" className="mt-8 rounded-xl bg-card shadow-card">
        {STARTERS.map((question) => (
          <li key={question} className="border-b border-line last:border-0">
            <button
              type="button"
              onClick={() => onAsk(question)}
              className="group flex min-h-14 w-full items-center justify-between gap-4 rounded-xl px-5 py-3 text-left transition-colors duration-150 hover:bg-raised"
            >
              {question}
              <ArrowRight
                size={16}
                strokeWidth={1.5}
                aria-hidden
                className="shrink-0 text-ink-muted transition-transform duration-150 ease-out group-hover:translate-x-0.5 motion-reduce:transition-none"
              />
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
