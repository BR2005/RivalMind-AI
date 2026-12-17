import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  CheckCircle2,
  Download,
  FileText,
  Plus,
  RefreshCw,
  Search,
  CircleAlert,
  LoaderCircle,
} from "lucide-react";
import {
  Intro,
  Panel,
  Button,
  Logo,
  SelectCompany,
  Badge,
  ErrorBox,
  Loading,
  Empty,
  Modal,
  Coverage,
  useApp,
  api,
  get,
  post,
  full,
  stamp,
  month,
} from "../ui";
import type { Report, Job } from "../types";
import { Feed } from "./Overview";
const objectives = [
  "Complete competitive intelligence",
  "Upcoming product prediction",
  "Pricing intelligence",
  "Hiring intelligence",
  "Marketing strategy",
  "Technology intelligence",
  "Market expansion",
];
const channels = ["Official website", "News", "Social", "RSS"];
function Progress({
  id,
  select,
}: {
  id: string;
  select?: (url: string) => void;
}) {
  const { refresh, choose } = useApp();
  const {
    data: j,
    error,
    refetch,
  } = useQuery({
    queryKey: ["job", id],
    queryFn: () => get<Job>("/research/" + id + "/status"),
    refetchInterval: (q) =>
      ["Queued", "Running"].includes(q.state.data?.status || "Queued")
        ? 650
        : false,
  });
  const done = j?.status === "Completed";
  useEffect(() => {
    if (done) {
      choose(j!.company_id);
      void refresh();
    }
  }, [done, id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (error) return <ErrorBox error={error} retry={refetch} />;
  if (!j) return <Loading />;
  return (
    <div className="stack" aria-live="polite">
      <div className="row">
        <Badge>{j.status}</Badge>
        {!done && j.stage}
      </div>
      {j.steps?.map((x, i) => (
        <div key={i} className="row text-xs">
          {i === (j.steps?.length ?? 0) - 1 && !done ? (
            j.status === "Running" ? (
              <LoaderCircle className="spin" size={15} />
            ) : (
              <CircleAlert size={15} />
            )
          ) : (
            <CheckCircle2 size={15} color="var(--accent)" />
          )}
          {x.name}
          <small className="ml-auto">
            {new Date(x.at).toLocaleTimeString()}
          </small>
        </div>
      ))}
      {j.candidates?.map((x) => (
        <Button
          key={x.website}
          variant="outline"
          onClick={() => select?.(x.website)}
        >
          {x.website}
        </Button>
      ))}
      {j.warnings?.map((w) => (
        <p key={w}>{w}</p>
      ))}
      {j.error && <p role="alert">{j.error}</p>}
      {done && (
        <Button asChild>
          <Link to={"/reports/" + j.report_id}>
            Open report <ArrowRight size={16} />
          </Link>
        </Button>
      )}
    </div>
  );
}
export function Research() {
  const { d, c } = useApp();
  const [name, setName] = useState(c?.name || "");
  const [site, setSite] = useState(d.status.demo ? "" : c?.website || "");
  const [duration, setDuration] = useState("6m");
  const [sources, setSources] = useState(channels);
  const start = useMutation({
    mutationFn: (spec: object) => post<Job>("/research/start", spec),
  });
  const demo = d.status.demo;
  const j = start.data;
  return (
    <>
      <Intro
        title="New research"
        sub={
          demo
            ? "Explore the fictional companies from January to June 2026."
            : "Discover a company and research its public activity, month by month."
        }
      />
      <div className="overview-grid">
        <Panel title="Research brief">
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              start.mutate({
                ...Object.fromEntries(new FormData(e.currentTarget)),
                name,
                website: site,
                duration,
                sources,
              });
            }}
          >
            <label>
              Competitor company name
              <input
                required
                placeholder="Enter company name"
                list="names"
                value={name}
                onChange={(e) => {
                  setName(e.target.value);
                  setSite(
                    d.status.demo
                      ? ""
                      : d.companies.find((x) => x.name === e.target.value)
                          ?.website || "",
                  );
                }}
              />
              <datalist id="names">
                {d.companies.map((x) => (
                  <option key={x.id}>{x.name}</option>
                ))}
              </datalist>
            </label>
            {demo ? (
              <div className="tabs">
                {d.companies.map((x) => (
                  <button
                    type="button"
                    key={x.id}
                    aria-pressed={x.name === name}
                    onClick={() => setName(x.name)}
                  >
                    {x.name}
                  </button>
                ))}
              </div>
            ) : (
              <label>
                Official website (optional)
                <input
                  type="url"
                  placeholder="https://..."
                  value={site}
                  onChange={(e) => setSite(e.target.value)}
                />
              </label>
            )}
            <label>
              Research duration
              <select
                value={duration}
                onChange={(e) => setDuration(e.target.value)}
              >
                {Object.entries({
                  "30d": "Last 30 days",
                  "3m": "Last 3 months",
                  "6m": "Last 6 months",
                  "12m": "Last 12 months",
                  custom: "Custom date range",
                }).map(([v, t]) => (
                  <option value={v} key={v}>
                    {t}
                  </option>
                ))}
              </select>
            </label>
            {duration === "custom" && (
              <div className="fields">
                <label>
                  Start date
                  <input type="date" name="start" required />
                </label>
                <label>
                  End date
                  <input type="date" name="end" required />
                </label>
              </div>
            )}
            <label>
              Research objective
              <select name="objective">
                {objectives.map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
            <strong>Available sources</strong>
            <div className="fields">
              {channels.map((x) => (
                <label className="inline" key={x}>
                  <input
                    type="checkbox"
                    checked={sources.includes(x)}
                    onChange={() =>
                      setSources(
                        sources.includes(x)
                          ? sources.filter((v) => v !== x)
                          : [...sources, x],
                      )
                    }
                  />
                  {x}
                </label>
              ))}
            </div>
            <p>
              {demo
                ? "Synthetic fixtures only. No external requests."
                : "Social and news results depend on indexed public excerpts. Confirm the official domain before relying on findings."}
            </p>
            <Button disabled={!sources.length || start.isPending}>
              <Search size={16} />
              {start.isPending ? "Starting…" : "Start Research"}
            </Button>
            {start.error && <ErrorBox error={start.error} />}
          </form>
        </Panel>
        <div className="stack">
          <Panel title="Research progress">
            {j ? (
              <Progress
                id={j.id}
                select={(url) => {
                  setSite(url);
                  start.mutate({ ...start.variables, website: url });
                }}
              />
            ) : (
              <p>Each stage will appear here as the research runs.</p>
            )}
          </Panel>
          <Panel title="Providers">
            <div className="list">
              {["Tavily", "Groq", "Hindsight"].map((p) => (
                <div className="row justify-between" key={p}>
                  {p}
                  <Badge>
                    {
                      d.status[
                        p.toLowerCase() as "tavily" | "groq" | "hindsight"
                      ]
                    }
                  </Badge>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      </div>
    </>
  );
}
type Schedule = { company_id: string; cadence: string; next: string };
export function Competitors() {
  const { c, d, choose, refresh, inspect } = useApp();
  const navigate = useNavigate();
  const [form, show] = useState(false);
  const history = useQuery({
    queryKey: ["monitor"],
    queryFn: () =>
      get<{ runs: Job[]; schedules: Schedule[] }>("/monitor/history"),
  });
  const run = useMutation({
    mutationFn: (id: string) => post<Job>("/monitor/run", { company_id: id }),
  });
  const schedule = useMutation({
    mutationFn: (cadence: string) =>
      post("/monitor/schedule", { company_id: c?.id, cadence }),
    onSuccess: refresh,
  });
  const add = useMutation({
    mutationFn: (input: object) => post<{ id: string }>("/competitors", input),
    onSuccess: async (data) => {
      await refresh();
      choose(data.id);
      show(false);
    },
  });
  const active = history.data?.schedules.find((x) => x.company_id === c?.id);
  const past =
    history.data?.runs.filter((j) => j.company_id === c?.id).reverse() || [];
  return (
    <>
      <Intro
        title="Competitors"
        sub="Review company profiles, source coverage and market gaps."
      >
        {!d.status.demo && (
          <Button variant="outline" onClick={() => show(true)}>
            Register company
          </Button>
        )}
        <Button asChild>
          <Link to="/research">
            <Plus size={16} />
            New research
          </Link>
        </Button>
      </Intro>
      {form && (
        <Modal title="Register a competitor" close={() => show(false)}>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              add.mutate(Object.fromEntries(new FormData(e.currentTarget)));
            }}
          >
            <label>
              Company name
              <input name="name" required />
            </label>
            <label>
              Official website
              <input type="url" name="website" required />
            </label>
            <Button>Register</Button>
            {add.error && <ErrorBox error={add.error} />}
          </form>
        </Modal>
      )}
      <div className="grid3">
        {d.companies.map((x) => (
          <button
            key={x.id}
            className="panel stack text-left"
            style={{
              borderColor: x.id === c?.id ? "var(--accent)" : undefined,
            }}
            onClick={() => choose(x.id)}
          >
            <span className="row">
              <Logo name={x.name} />
              <strong>{x.name}</strong>
            </span>
            <span>{x.description || x.website}</span>
            <small>
              {
                d.events.filter((e) => e.company_id === x.id && e.verified)
                  .length
              }{" "}
              verified activities
            </small>
          </button>
        ))}
      </div>
      {c ? (
        <>
          <div className="split">
            <Panel
              title={c.name + " monitoring"}
              more={
                <Button
                  size="sm"
                  disabled={run.isPending}
                  onClick={() => run.mutate(c.id)}
                >
                  <RefreshCw size={14} />
                  Monitor Now
                </Button>
              }
            >
              <div className="stack">
                <small>
                  Last monitored {stamp(past[0]?.finished)} · Next{" "}
                  {stamp(active?.next || "")}
                </small>
                <div className="tabs">
                  {["Daily", "Weekly", "Paused"].map((x) => (
                    <button
                      key={x}
                      aria-pressed={(active?.cadence || "Paused") === x}
                      onClick={() => schedule.mutate(x)}
                    >
                      {x}
                    </button>
                  ))}
                </div>
                {run.data?.company_id === c.id && <Progress id={run.data.id} />}
                {(run.error || schedule.error || history.error) && (
                  <ErrorBox
                    error={run.error || schedule.error || history.error}
                  />
                )}
                <details>
                  <summary>Monitoring history ({past.length})</summary>
                  {past.map((j) => (
                    <div className="inset" key={j.id}>
                      {stamp(j.created)} · {j.status} {j.error}
                      {j.changes?.map((v, i) => (
                        <p key={i}>
                          {v.category} · {v.previous} → {v.current}{" "}
                          {v.percentage !== null && v.percentage + "%"}{" "}
                          {v.significance}{" "}
                          <a href={v.url} target="_blank" rel="noreferrer">
                            Source
                          </a>
                        </p>
                      ))}
                    </div>
                  ))}
                </details>
                <Button variant="outline" onClick={() => navigate("/timeline")}>
                  View evidence and add sources
                </Button>
              </div>
            </Panel>
            <Panel title="Source coverage">
              <small>
                {c.website} · {c.industry}
              </small>
              {Object.entries(c.socials || {}).map(([label, url]) => (
                <a
                  className="more"
                  href={url}
                  key={label}
                  target="_blank"
                  rel="noreferrer"
                >
                  {label}
                </a>
              ))}
              <Coverage
                sources={d.sources.filter(
                  (s) =>
                    s.company_id === c.id &&
                    s.job_id ===
                      d.sources.filter((x) => x.company_id === c.id).at(-1)
                        ?.job_id,
                )}
              />
            </Panel>
          </div>
          <Panel title="Market opportunity matrix">
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>Capability</th>
                    {d.companies.map((x) => (
                      <th key={x.id}>{x.name}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.keys(d.matrix[c.id]).map((k) => (
                    <tr key={k}>
                      <td>{k}</td>
                      {d.companies.map((x) => {
                        const value = d.matrix[x.id][k];
                        const fact = d.events.find((e) => e.id === value.id);
                        return (
                          <td key={x.id}>
                            <button
                              disabled={!fact}
                              onClick={() => fact && inspect(fact)}
                            >
                              <Badge>{value.state}</Badge>
                            </button>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3">
              Investigate{" "}
              {Object.keys(d.matrix[c.id])
                .find((k) =>
                  d.companies.every(
                    (x) => d.matrix[x.id][k].state === "Unknown",
                  ),
                )
                ?.toLowerCase() || "buyer priorities"}{" "}
              in customer interviews and current product documentation. Unknown
              coverage cannot establish a market gap.
            </p>
          </Panel>
        </>
      ) : (
        <Empty />
      )}
    </>
  );
}
export function Timeline() {
  const { d, c, refresh, notify } = useApp();
  const [open, show] = useState(false);
  const [period, pick] = useState("");
  const cid = c!.id;
  const items = d.events.filter((x) => x.company_id === cid);
  const save = useMutation({
    mutationFn: (data: object) => post("/events", data),
    onSuccess: async () => {
      await refresh();
      show(false);
      notify("Evidence recorded");
    },
  });
  const periods = Array.from(
    new Set([
      ...d.status.periods.map((x) => x.slice(0, 7)),
      ...items.map((x) => x.published.slice(0, 7)),
    ]),
  )
    .sort()
    .reverse();
  return (
    <>
      <Intro
        title="Intelligence timeline"
        sub="Open an observation to inspect its sources and verification status."
      >
        <SelectCompany />
        <Button onClick={() => show(true)}>
          <Plus size={15} />
          Add evidence
        </Button>
      </Intro>
      <div className="tabs">
        <button aria-pressed={!period} onClick={() => pick("")}>
          All months
        </button>
        {periods.map((p) => (
          <button aria-pressed={period === p} key={p} onClick={() => pick(p)}>
            {month(p + "-01")} {p.slice(2, 4)}
          </button>
        ))}
      </div>
      {periods
        .filter((p) => !period || period === p)
        .map((p) => {
          const list = items
            .filter((x) => x.published.startsWith(p))
            .sort((a, b) => b.published.localeCompare(a.published));
          return (
            <Panel
              key={p}
              title={month(p + "-01") + " " + p.slice(0, 4)}
              more={
                <Badge>{list.filter((e) => e.verified).length} verified</Badge>
              }
            >
              {!list.some((e) => e.verified) && (
                <p>No verified historical evidence available for this month.</p>
              )}
              {!!list.length && <Feed items={list} />}
            </Panel>
          );
        })}
      {open && (
        <Modal title="Add public evidence" close={() => show(false)}>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              const data = Object.fromEntries(new FormData(e.currentTarget));
              save.mutate({
                ...data,
                company_id: cid,
                verified: !!data.verified,
              });
            }}
          >
            <label>
              Source title
              <input name="title" required />
            </label>
            <label>
              Public URL
              <input type="url" name="url" required />
            </label>
            <label>
              Publication date
              <input
                name="published"
                type="date"
                required
                max={d.status.periods.at(-1)}
              />
            </label>
            <label>
              Original excerpt
              <textarea name="excerpt" required />
            </label>
            <label className="inline">
              <input name="verified" type="checkbox" />I verified this source,
              company and date.
            </label>
            <Button disabled={save.isPending}>Save evidence</Button>
            {save.error && <ErrorBox error={save.error} />}
          </form>
        </Modal>
      )}
    </>
  );
}
export function Reports() {
  const { d } = useApp();
  const { id } = useParams();
  const report = useQuery({
    queryKey: ["report", id],
    queryFn: () => get<Report>("/reports/" + id + "/json"),
    enabled: !!id,
  });
  const download = useMutation({
    mutationFn: async (format: string) => {
      const result = await api.get("/reports/" + id + "/" + format, {
        responseType: "blob",
      });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(result.data);
      a.download = "RivalMind-" + report.data?.company + "." + format;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    },
  });
  if (!id)
    return (
      <>
        <Intro
          title="Reports"
          sub="Saved research snapshots with their original evidence and coverage."
        />
        <Panel>
          <div className="list">
            {[...d.reports].reverse().map((x) => (
              <Link className="row" key={x.id} to={"/reports/" + x.id}>
                <FileText size={19} />
                <div className="grow">
                  <strong>{x.company}</strong>
                  <small>
                    {full(x.start)} – {full(x.end)} · {stamp(x.generated)}
                  </small>
                </div>
                <ArrowRight size={16} />
              </Link>
            ))}
            {!d.reports.length && <Empty />}
          </div>
        </Panel>
      </>
    );
  if (report.error)
    return <ErrorBox error={report.error} retry={report.refetch} />;
  if (!report.data) return <Loading />;
  const r = report.data;
  return (
    <>
      <Intro
        title={r.company + " intelligence report"}
        sub={full(r.start) + " – " + full(r.end) + " · " + r.mode}
      >
        <Button asChild variant="ghost">
          <Link to="/reports">All reports</Link>
        </Button>
        {["json", "pdf"].map((f) => (
          <Button
            key={f}
            variant={f === "pdf" ? "default" : "outline"}
            onClick={() => download.mutate(f)}
          >
            <Download size={15} />
            Download {f.toUpperCase()}
          </Button>
        ))}
      </Intro>
      {download.error && <ErrorBox error={download.error} />}
      <Panel
        title="Executive summary"
        more={<Badge>{r.analysis.engine}</Badge>}
      >
        <p>{r.sections["Executive summary"]}</p>
        <small className="mt-3">
          {stamp(r.generated)} · Memory {r.analysis.memory} · Estimated cost{" "}
          {r.usage.estimated_usd === null
            ? "unknown"
            : "$" + r.usage.estimated_usd}
        </small>
      </Panel>
      <div className="split">
        <Panel title="Monthly activity">
          <div className="list">
            {r.timeline.map((x) => (
              <details key={x.month}>
                <summary>
                  {x.month} · {x.count} verified
                </summary>
                <p>{x.summary}</p>
              </details>
            ))}
          </div>
        </Panel>
        <Panel title="Source coverage">
          <Coverage sources={r.sources} />
        </Panel>
      </div>
      <Panel title="Intelligence brief">
        {Object.entries(r.sections)
          .slice(1)
          .map(([k, v]) => (
            <details key={k}>
              <summary>{k}</summary>
              {v.map((t, i) => (
                <p key={i}>{t}</p>
              ))}
            </details>
          ))}
      </Panel>
      <Panel title="Supporting evidence and references">
        <Feed items={r.events} />
      </Panel>
    </>
  );
}
