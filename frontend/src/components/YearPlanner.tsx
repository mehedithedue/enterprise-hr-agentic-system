import type { Holiday, LeaveRequest } from "../api/types";
import { dayRange, isoDay, localDate } from "./format";

/** A printed wall planner for one year. Months are rows, and each weekday keeps its own column. */

const WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"];
const COLUMNS = 37; // A 31-day month that starts on a Sunday needs 6 + 31.

const CELL = 22;
const ROW = 36;
const LEFT = 60; // Where the first day column starts
const HEADER = 92;
const TOP = HEADER + 32; // Where January starts
const WIDTH = LEFT + COLUMNS * CELL + 20;
const HEIGHT = TOP + 12 * ROW + 60;

const INK = { print: "#0e5a6b", approved: "#15803d", waiting: "#a16207" };

type Kind = "approved" | "waiting";

/** Leave with any other status isn't drawn: nobody is away because of it. */
const KIND: Partial<Record<LeaveRequest["status"], Kind>> = {
  submitted: "waiting",
  pending_approval: "waiting",
  approved: "approved",
};

interface Place {
  x: number;
  y: number;
}

/** 0 for Monday to 6 for Sunday */
const weekday = (date: Date) => (date.getDay() + 6) % 7;

function placeOf(date: Date): Place {
  const firstColumn = weekday(new Date(date.getFullYear(), date.getMonth(), 1));
  return {
    x: LEFT + (firstColumn + date.getDate() - 1) * CELL,
    y: TOP + date.getMonth() * ROW,
  };
}

interface Stretch {
  from: Date;
  days: number;
}

/** Working days in a row, which a band can cover. Weekends, holidays and month ends split them. */
function stretches({ start_date, end_date }: LeaveRequest, holidays: Set<string>): Stretch[] {
  const found: Stretch[] = [];
  const last = localDate(end_date);
  let open: Stretch | undefined;
  for (const day = localDate(start_date); day <= last; day.setDate(day.getDate() + 1)) {
    if (day.getDate() === 1) open = undefined;
    if (weekday(day) > 4 || holidays.has(isoDay(day))) {
      open = undefined;
    } else if (open) {
      open.days += 1;
    } else {
      open = { from: new Date(day), days: 1 };
      found.push(open);
    }
  }
  return found;
}

const look = (kind: Kind) => ({
  rx: 6,
  fill: INK[kind],
  fillOpacity: kind === "approved" ? 0.2 : 0.08,
  stroke: INK[kind],
  strokeWidth: 1.5,
  strokeDasharray: kind === "waiting" ? "4 3" : undefined,
});

function Band({ from, days, kind }: Stretch & { kind: Kind }) {
  const { x, y } = placeOf(from);
  return (
    <rect
      data-band={`${kind} ${isoDay(from)} ${days}`}
      x={x + 1}
      y={y + 5}
      width={days * CELL - 2}
      height={ROW - 10}
      {...look(kind)}
    />
  );
}

function Key({ x, kind, label }: { x: number; kind: Kind; label: string }) {
  return (
    <g transform={`translate(${x} ${HEIGHT - 32})`}>
      <rect width={22} height={14} {...look(kind)} rx={4} />
      <text x={30} y={11} fontSize={12} fill="#525252">
        {label}
      </text>
    </g>
  );
}

function inWords(year: number, requests: LeaveRequest[]): string {
  const listed = (kind: Kind) =>
    requests
      .filter((request) => KIND[request.status] === kind)
      .map((request) => dayRange(request.start_date, request.end_date))
      .join(", ");
  const [approved, waiting] = [listed("approved"), listed("waiting")];
  const leave = [
    approved && `Approved: ${approved}.`,
    waiting && `Waiting for a decision: ${waiting}.`,
  ].filter(Boolean);
  return `Wall planner for ${year}. ${leave.join(" ") || "No leave yet."}`;
}

export function YearPlanner({
  year,
  today,
  requests,
  holidays,
  className,
}: {
  year: number;
  /** Marked when it falls in this year */
  today: string;
  requests: LeaveRequest[];
  holidays: Holiday[];
  className?: string;
}) {
  const months = Array.from({ length: 12 }, (_, month) => new Date(year, month, 1));
  const free = new Set(holidays.map((holiday) => holiday.day));
  const now = today.startsWith(String(year)) ? placeOf(localDate(today)) : null;

  return (
    <svg
      role="img"
      aria-label={inWords(year, requests)}
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      className={className}
      fontFamily="inherit"
    >
      <rect width={WIDTH} height={HEIGHT} rx={6} fill="#ffffff" />
      <path d={`M0 6a6 6 0 0 1 6-6h${WIDTH - 12}a6 6 0 0 1 6 6v${HEADER - 6}H0z`} fill={INK.print} />
      <text x={24} y={66} fontSize={60} fontWeight={500} letterSpacing={-1.5} fill="#ffffff">
        {year}
      </text>
      <text x={WIDTH - 24} y={64} textAnchor="end" fontSize={20} fill="#ffffff">
        Leave planner
      </text>

      {Array.from({ length: COLUMNS }, (_, column) => {
        const weekend = column % 7 > 4;
        return (
          <g key={column}>
            {weekend && (
              <rect
                x={LEFT + column * CELL}
                y={HEADER}
                width={CELL}
                height={TOP - HEADER + 12 * ROW}
                fill="#f4f4f5"
              />
            )}
            <text
              x={LEFT + column * CELL + CELL / 2}
              y={HEADER + 21}
              textAnchor="middle"
              fontSize={11}
              fill="#6b6b6b"
            >
              {WEEKDAYS[column % 7]}
            </text>
          </g>
        );
      })}

      {months.map((first, month) => (
        <g key={month}>
          <line
            x1={0}
            x2={WIDTH}
            y1={TOP + month * ROW}
            y2={TOP + month * ROW}
            stroke="#171717"
            strokeOpacity={0.1}
          />
          <text x={24} y={TOP + month * ROW + 23} fontSize={13} fontWeight={500} fill={INK.print}>
            {first.toLocaleString("en-CA", { month: "short" }).replace(".", "")}
          </text>
        </g>
      ))}
      <line
        x1={0}
        x2={WIDTH}
        y1={TOP + 12 * ROW}
        y2={TOP + 12 * ROW}
        stroke="#171717"
        strokeOpacity={0.1}
      />

      {holidays.map(({ day }) => {
        const { x, y } = placeOf(localDate(day));
        return <rect key={day} x={x} y={y + 1} width={CELL} height={ROW - 1} fill="#f4f4f5" />;
      })}
      {requests.flatMap((request) => {
        const kind = KIND[request.status];
        if (!kind) return [];
        return stretches(request, free).map((stretch) => (
          <Band key={`${request.id} ${isoDay(stretch.from)}`} kind={kind} {...stretch} />
        ));
      })}
      {now && <circle cx={now.x + CELL / 2} cy={now.y + ROW / 2} r={11} fill={INK.print} />}

      <g fontSize={11} textAnchor="middle" style={{ fontVariantNumeric: "tabular-nums" }}>
        {months.flatMap((_, month) => {
          const length = new Date(year, month + 1, 0).getDate();
          return Array.from({ length }, (_day, index) => {
            const date = new Date(year, month, index + 1);
            const { x, y } = placeOf(date);
            const day = isoDay(date);
            const faded = weekday(date) > 4 || free.has(day);
            return (
              <text
                key={day}
                data-day={day}
                x={x + CELL / 2}
                y={y + ROW / 2 + 4}
                fill={day === today ? "#ffffff" : faded ? "#6b6b6b" : "#171717"}
              >
                {index + 1}
              </text>
            );
          });
        })}
      </g>

      <Key x={24} kind="approved" label="Approved" />
      <Key x={136} kind="waiting" label="Waiting for a decision" />
      {now && (
        <g transform={`translate(312 ${HEIGHT - 32})`}>
          <circle cx={8} cy={7} r={7} fill={INK.print} />
          <text x={24} y={11} fontSize={12} fill="#525252">
            Today
          </text>
        </g>
      )}
    </svg>
  );
}
