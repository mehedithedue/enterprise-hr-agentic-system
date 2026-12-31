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

const INK = { print: "#0e5a6b", approved: "#15803d", pending: "#a16207" };

interface Place {
  x: number;
  y: number;
}

/** 0 for Monday to 6 for Sunday */
const weekday = (date: Date) => (date.getDay() + 6) % 7;

const isoDay = (date: Date) =>
  [date.getFullYear(), date.getMonth() + 1, date.getDate()]
    .map((part) => String(part).padStart(2, "0"))
    .join("-");

function placeOf(date: Date): Place {
  const firstColumn = weekday(new Date(date.getFullYear(), date.getMonth(), 1));
  return {
    x: LEFT + (firstColumn + date.getDate() - 1) * CELL,
    y: TOP + date.getMonth() * ROW,
  };
}

function firstMonday(year: number, month: number): number {
  return ((7 - weekday(new Date(year, month, 1))) % 7) + 1;
}

/** A band drawn over the days of one leave, from Monday to Friday. */
function Band({ from, days, kind }: { from: Date; days: number; kind: "approved" | "pending" }) {
  const { x, y } = placeOf(from);
  return (
    <rect
      x={x + 1}
      y={y + 5}
      width={days * CELL - 2}
      height={ROW - 10}
      rx={6}
      fill={INK[kind]}
      fillOpacity={kind === "approved" ? 0.2 : 0.08}
      stroke={INK[kind]}
      strokeWidth={1.5}
      strokeDasharray={kind === "pending" ? "4 3" : undefined}
    />
  );
}

function Stamp({ x, y, date }: Place & { date: string }) {
  return (
    <g transform={`translate(${x} ${y}) rotate(-7)`}>
      <g className="stamp" fill={INK.approved} stroke="none">
        <rect
          width={196}
          height={72}
          rx={8}
          fill="#ffffff"
          fillOpacity={0.92}
          stroke={INK.approved}
          strokeWidth={3}
        />
        <rect
          x={5}
          y={5}
          width={186}
          height={62}
          rx={4}
          fill="none"
          stroke={INK.approved}
          strokeWidth={1}
        />
        <text x={98} y={38} textAnchor="middle" fontSize={28} fontWeight={600}>
          Approved
        </text>
        <text x={98} y={56} textAnchor="middle" fontSize={12} fontWeight={500}>
          by your manager, {date}
        </text>
      </g>
    </g>
  );
}

function Key({ x, kind, label }: { x: number; kind: "approved" | "pending"; label: string }) {
  return (
    <g transform={`translate(${x} ${HEIGHT - 32})`}>
      <rect
        width={22}
        height={14}
        rx={4}
        fill={INK[kind]}
        fillOpacity={kind === "approved" ? 0.2 : 0.08}
        stroke={INK[kind]}
        strokeWidth={1.5}
        strokeDasharray={kind === "pending" ? "4 3" : undefined}
      />
      <text x={30} y={11} fontSize={12} fill="#525252">
        {label}
      </text>
    </g>
  );
}

export function YearPlanner({ today, className }: { today: Date; className?: string }) {
  const year = today.getFullYear();
  const months = Array.from({ length: 12 }, (_, month) => new Date(year, month, 1));
  const now = placeOf(today);

  // Two made-up examples, so the page can show them before anyone signs in.
  const summer = new Date(year, 6, firstMonday(year, 6) + 7);
  const autumn = new Date(year, 9, firstMonday(year, 9) + 15);
  const stampAt = placeOf(summer);

  return (
    <svg
      role="img"
      aria-label={`Wall planner for ${year}. Two weeks of leave in July are stamped approved by your manager. Three days in October are waiting for a decision.`}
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

      <Band from={summer} days={5} kind="approved" />
      <Band
        from={new Date(year, 6, summer.getDate() + 7)}
        days={5}
        kind="approved"
      />
      <Band from={autumn} days={3} kind="pending" />
      <circle cx={now.x + CELL / 2} cy={now.y + ROW / 2} r={11} fill={INK.print} />

      <g fontSize={11} textAnchor="middle" style={{ fontVariantNumeric: "tabular-nums" }}>
        {months.flatMap((_, month) => {
          const length = new Date(year, month + 1, 0).getDate();
          return Array.from({ length }, (_day, index) => {
            const date = new Date(year, month, index + 1);
            const { x, y } = placeOf(date);
            const isToday = isoDay(date) === isoDay(today);
            return (
              <text
                key={isoDay(date)}
                data-day={isoDay(date)}
                x={x + CELL / 2}
                y={y + ROW / 2 + 4}
                fill={isToday ? "#ffffff" : weekday(date) > 4 ? "#6b6b6b" : "#171717"}
              >
                {index + 1}
              </text>
            );
          });
        })}
      </g>

      <Stamp x={stampAt.x + 40} y={stampAt.y + ROW + 14} date="12 May" />

      <Key x={24} kind="approved" label="Approved" />
      <Key x={136} kind="pending" label="Waiting for a decision" />
      <g transform={`translate(312 ${HEIGHT - 32})`}>
        <circle cx={8} cy={7} r={7} fill={INK.print} />
        <text x={24} y={11} fontSize={12} fill="#525252">
          Today
        </text>
      </g>
    </svg>
  );
}
