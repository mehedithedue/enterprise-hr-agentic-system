import { ArrowRight } from "lucide-react";

import { useMe } from "../../api/queries";

const STARTERS = [
  { question: "How much annual leave do I have left?", needs: "leave_balance.read" },
  { question: "Can I carry unused leave into next year?", needs: "policy.read" },
  { question: "Show my latest payroll summary", needs: "payroll.read" },
];

export function Welcome({ onAsk }: { onAsk: (text: string) => void }) {
  const { data: me } = useMe();
  const starters = STARTERS.filter(({ needs }) => me?.permissions.includes(needs));
  return (
    <div className="pt-[8vh]">
      <h2 className="text-3xl font-medium">What would you like to know?</h2>
      <p className="mt-3 text-ink-secondary">
        I answer from the company's policies and your own records, and show you each step. I can only
        look things up.
      </p>
      <ul aria-label="Questions to start with" className="mt-8 rounded-xl bg-card shadow-card">
        {starters.map(({ question }) => (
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
