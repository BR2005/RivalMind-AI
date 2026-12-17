import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  ArrowRight,
  Building2,
  CalendarDays,
  ChevronDown,
  CircleCheckBig,
  Lightbulb,
  Plus,
  Radar,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";
import {
  Button,
  Intro,
  Panel,
  Logo,
  More,
  Empty,
  Badge,
  useApp,
  date,
  month,
} from "../ui";
import type { Fact } from "../types";

const colors = ["#7454ed", "#14b8a6", "#f3a33d", "#4c89ec", "#df627f"];
export function Feed({
  items,
  compact = false,
}: {
  items: Fact[];
  compact?: boolean;
}) {
  const { d, inspect } = useApp();
  return (
    <div className={"feed " + (compact ? "compact" : "")}>
      {items.map((e) => {
        const name = d.companies.find((c) => c.id === e.company_id)?.name || "";
        return (
          <button key={e.id} onClick={() => inspect(e)}>
            <Logo name={name} size={compact ? 33 : 39} />
            <span className="grow">
              <span className="row">
                <strong>{name}</strong>
                {!compact && <Badge>{e.category}</Badge>}
                {!e.verified && <Badge>Needs review</Badge>}
                <small className="ml-auto">{date(e.published)}</small>
              </span>
              <span className="desc">{e.title}</span>
            </span>
          </button>
        );
      })}
      {items.length === 0 && <Empty />}
    </div>
  );
}
export function Overview() {
  const { d, choose } = useApp();
  const [range, setRange] = useState(6);
  const [hidden, setHidden] = useState<string[]>([]);
  const periods = d.status.periods.slice(-range);
  const facts = d.events
    .filter(
      (e) => e.verified && e.published.slice(0, 7) >= periods[0].slice(0, 7),
    )
    .sort((a, b) => b.published.localeCompare(a.published));
  const chart = periods.map((p) => ({
    date: month(p),
    ...Object.fromEntries(
      d.companies.map((c) => [
        c.id,
        facts.filter(
          (e) => e.company_id === c.id && e.published.startsWith(p.slice(0, 7)),
        ).length,
      ]),
    ),
  }));
  const recommendations = d.companies.flatMap((c) =>
    d.recommendations.filter((r) => r.company_id === c.id).slice(-2),
  );
  const pending = d.forecasts.filter((p) => p.status === "Pending").length;
  const stats = [
    {
      name: "Competitors",
      value: d.companies.length,
      icon: Building2,
      tone: "purple",
      to: "/competitors",
      note: "Companies tracked",
    },
    {
      name: "Verified activities",
      value: facts.length,
      icon: Activity,
      tone: "green",
      to: "/timeline",
      note:
        new Set(facts.flatMap((e) => e.sources.map((s) => s.platform))).size +
        " source channels",
    },
    {
      name: "Emerging threats",
      value: recommendations.filter((r) => r.threat).length,
      icon: ShieldAlert,
      tone: "red",
      to: "/strategy",
      note: "High-impact signals",
    },
    {
      name: "Pending forecasts",
      value: pending,
      icon: Radar,
      tone: "blue",
      to: "/forecasts",
      note: d.metrics.confirmed + " confirmed forecasts",
    },
  ];
  const forecasts = [...d.forecasts]
    .sort(
      (a, b) =>
        Number(b.status === "Pending") - Number(a.status === "Pending") ||
        b.issued.localeCompare(a.issued),
    )
    .slice(0, 3);
  return (
    <>
      <Intro
        title="Intelligence overview"
        sub="Monitor competitor activity, emerging threats and product forecasts."
      >
        <label className="period">
          <CalendarDays size={16} />
          <select
            aria-label="Activity period"
            value={range}
            onChange={(e) => setRange(+e.target.value)}
          >
            {[1, 3, 6, 12]
              .filter((n) => n <= d.status.periods.length)
              .map((n) => (
                <option key={n} value={n}>
                  {n === 1 ? "Last month" : "Last " + n + " months"}
                </option>
              ))}
          </select>
          <ChevronDown size={14} />
        </label>
        <Button asChild>
          <Link to="/research">
            <Plus size={17} />
            New research
          </Link>
        </Button>
      </Intro>
      <div className="stats">
        {stats.map(({ name, value, icon: Icon, tone, to, note }) => (
          <Link className="stat panel" to={to} key={name}>
            <div className="row">
              <span className={"tile " + tone}>
                <Icon size={18} />
              </span>
              {name}
            </div>
            <div className="stat-value">{value}</div>
            <small>{note}</small>
          </Link>
        ))}
      </div>
      {!d.companies.length && (
        <Panel title="Welcome to RivalMind AI">
          <p>
            Save your <Link to="/settings/profile">founder profile</Link>, then
            research a competitor using a name or official website.
          </p>
        </Panel>
      )}
      <div className="overview-grid">
        <Panel
          className="chart-panel"
          title="Competitor activity"
          more={<More to="/timeline">Timeline</More>}
        >
          <div className="legend">
            {d.companies.map((c, i) => (
              <button
                className={hidden.includes(c.id) ? "muted" : ""}
                aria-pressed={!hidden.includes(c.id)}
                onClick={() =>
                  setHidden(
                    hidden.includes(c.id)
                      ? hidden.filter((id) => id !== c.id)
                      : [...hidden, c.id],
                  )
                }
                key={c.id}
              >
                <i style={{ background: colors[i % colors.length] }} />
                {c.name}
              </button>
            ))}
          </div>
          {facts.length ? (
            <div className="chart">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={chart}
                  margin={{ left: -25, right: 16, top: 14, bottom: 0 }}
                >
                  <defs>
                    {d.companies.map((c, i) => (
                      <linearGradient
                        id={"fill" + c.id}
                        key={c.id}
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor={colors[i % 5]}
                          stopOpacity=".14"
                        />
                        <stop
                          offset="100%"
                          stopColor={colors[i % 5]}
                          stopOpacity="0"
                        />
                      </linearGradient>
                    ))}
                  </defs>
                  <CartesianGrid
                    stroke="var(--line)"
                    strokeDasharray="4 4"
                    vertical={false}
                  />
                  <XAxis
                    dataKey="date"
                    axisLine={false}
                    tickLine={false}
                    dy={9}
                    tick={{ fontSize: 12, fill: "var(--muted)" }}
                  />
                  <YAxis
                    axisLine={false}
                    tickLine={false}
                    allowDecimals={false}
                    tick={{ fill: "var(--muted)", fontSize: 12 }}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "var(--surface)",
                      border: "1px solid var(--line)",
                      borderRadius: 10,
                    }}
                  />
                  {d.companies.map((c, i) => (
                    <Area
                      type="monotone"
                      key={c.id}
                      hide={hidden.includes(c.id)}
                      dataKey={c.id}
                      name={c.name}
                      stroke={colors[i % 5]}
                      strokeWidth={2.6}
                      dot={{ r: 3.6, strokeWidth: 2, fill: "var(--surface)" }}
                      fill={"url(#fill" + c.id + ")"}
                      isAnimationActive={false}
                    />
                  ))}
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <Empty />
          )}
        </Panel>
        <Panel title="Recent activity" more={<More to="/timeline" />}>
          <Feed items={facts.slice(0, 4)} compact />
        </Panel>
        <Panel
          title="Product forecasts"
          more={<More to="/forecasts" />}
          className="forecast-table"
        >
          {forecasts.map((f) => (
            <Link
              to="/forecasts"
              key={f.id}
              onClick={() => choose(f.company_id)}
              className="table-line"
            >
              <Logo name={f.company} />
              <div className="grow">
                <strong>{f.product}</strong>
                <small>
                  {f.company} · Due {date(f.deadline)}
                </small>
              </div>
              <Badge>{f.status}</Badge>
            </Link>
          ))}
          {!forecasts.length && <Empty>No forecasts issued yet.</Empty>}
        </Panel>
        <Panel title="Strategy advisor" more={<More to="/strategy" />}>
          {recommendations.length ? (
            <div className="stack brief">
              <div className="row">
                <span className="tile purple">
                  <Lightbulb size={18} />
                </span>
                <strong>{recommendations[0].title}</strong>
              </div>
              <p>{recommendations[0].action}</p>
              <Link
                className="more"
                to="/strategy"
                onClick={() => choose(recommendations[0].company_id)}
              >
                Review recommendation <ArrowRight size={15} />
              </Link>
            </div>
          ) : (
            <Empty />
          )}
        </Panel>
      </div>
      <div className="footline">
        <CircleCheckBig size={15} />{" "}
        {d.sources.filter((s) => s.status === "Available").length} available
        source records <TrendingUp size={15} /> {d.metrics.resolved} forecasts
        resolved
      </div>
    </>
  );
}
