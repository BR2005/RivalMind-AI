import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  BrainCircuit,
  ArrowLeft,
  ArrowRight,
  Pause,
  Play,
  RotateCcw,
  FlaskConical,
} from "lucide-react";
import {
  Button,
  Intro,
  Panel,
  SelectCompany,
  Badge,
  References,
  Empty,
  ErrorBox,
  Loading,
  useApp,
  post,
  get,
  full,
  month,
  stamp,
} from "../ui";
import type { Replay, Metrics, Memory } from "../types";
import { Feed } from "./Overview";

export function Score({ m }: { m: Metrics }) {
  const labels = {
    total: "Total forecasts",
    resolved: "Resolved",
    confirmed: "Confirmed",
    incorrect: "Incorrect",
    partial: "Partial",
    pending: "Pending",
    unresolved: "Unresolved",
    review: "In review",
    precision: "Precision",
    resolution: "Resolution",
    missed: "Missed launches",
    lead: "Avg. lead",
  };
  return (
    <div className="metrics">
      {Object.entries(labels).map(([k, label]) => {
        const val = m[k as keyof Metrics];
        return (
          <div key={k}>
            <small>{label}</small>
            <strong>
              {val === null
                ? "—"
                : val +
                  (["precision", "resolution"].includes(k)
                    ? "%"
                    : k === "lead"
                      ? " d"
                      : "")}
            </strong>
          </div>
        );
      })}
    </div>
  );
}
function Assessment({ r }: { r: Replay }) {
  const a = r.analysis;
  return (
    <div className="stack">
      <div className="row">
        <Badge>{a.state}</Badge>
        <small>{r.mode}</small>
      </div>
      <h3>
        {a.state === "Forecast"
          ? a.product + " by " + full(a.deadline) + "?"
          : a.state === "Abstain"
            ? "Too early to call a launch"
            : a.state}
      </h3>
      <p>{a.reason}</p>
      {a.lesson && (
        <div className="inset">
          <strong className="row">
            <BrainCircuit size={17} />
            Retrieved lesson
          </strong>
          <p>{a.lesson}</p>
        </div>
      )}
      <div>
        <strong>Recommended action</strong>
        <p>{a.action}</p>
      </div>
      <details>
        <summary>Evidence used ({a.evidence_ids.length})</summary>
        <References ids={a.evidence_ids} items={r.items} />
      </details>
      <details>
        <summary>Contradictions ({a.contradictions.length})</summary>
        <References ids={a.contradictions} items={r.items} />
      </details>
      <details>
        <summary>Earlier context ({r.recalled.length})</summary>
        {r.recalled.map((x, i) => (
          <p key={i}>{x}</p>
        ))}
      </details>
      <small>
        {r.ms} ms · {r.tokens ?? "Unknown"} tokens ·{" "}
        {r.usd === null ? "Cost unknown" : "$" + r.usd + " API cost"}
      </small>
    </div>
  );
}
function Ledger({ r }: { r: Replay }) {
  return (
    <div className="list">
      {[...r.log].reverse().map((x) => (
        <div key={x.issued}>
          <div className="row justify-between">
            <strong>
              {month(x.issued)} → {month(x.deadline)} · {x.product}
            </strong>
            <Badge>{x.status}</Badge>
          </div>
          <p>{x.lesson || x.uncertainty}</p>
          <References ids={x.event_ids || []} items={r.items} />
        </div>
      ))}
      {!r.log.length && <Empty>No forecasts issued through this date.</Empty>}
    </div>
  );
}
export function ReplayPage({ compare = false }: { compare?: boolean }) {
  const { d, c } = useApp();
  const [params] = useSearchParams();
  const run = params.get("run");
  const periods = d.status.periods;
  const selected = Number(params.get("month"));
  const [index, set] = useState(
    run
      ? 1
      : Number.isInteger(selected) && selected > 0 && selected <= periods.length
        ? selected
        : 3,
  );
  const [memory, toggle] = useState(true);
  const [playing, play] = useState(!!run);
  const cid = c!.id;
  const key = [cid, index, memory, compare, run];
  const { data, error, refetch } = useQuery({
    queryKey: ["replay", ...key],
    queryFn: async () => {
      const spec = { company_id: cid, month: index, memory };
      if (compare)
        return post<{
          on: Replay;
          off: Replay;
          cases?: { name: string; on: Metrics; off: Metrics }[];
        }>("/evaluation/compare", spec);
      return {
        on: await post<Replay>("/replay/advance", spec),
        off: null,
        cases: undefined,
      };
    },
    retry: false,
    staleTime: 15000,
  });
  useEffect(() => {
    if (run) {
      set(1);
      toggle(true);
      play(true);
    }
  }, [run]);
  useEffect(() => {
    if (!playing || !data) return;
    if (index === periods.length) {
      play(false);
      return;
    }
    const timer = setTimeout(() => set((i) => i + 1), 3500);
    return () => clearTimeout(timer);
  }, [playing, data, index, periods.length]);
  const go = (value: number) => {
    play(false);
    set(value);
  };
  return (
    <>
      <Intro
        title={compare ? "Evaluation lab" : "Historical replay"}
        sub={
          compare
            ? "Same company, date and forecast policy. Only historical context changes."
            : "Step through the evidence available by each month end."
        }
      >
        <SelectCompany />
        {!compare && (
          <Button asChild variant="outline">
            <Link to={"/evaluation?month=" + index}>
              <FlaskConical size={16} />
              Compare memory
            </Link>
          </Button>
        )}
      </Intro>
      <Panel
        title={c!.name + " · " + full(periods[index - 1])}
        more={
          compare ? (
            <Badge>Matched comparison</Badge>
          ) : (
            <Button
              variant={memory ? "default" : "outline"}
              aria-pressed={memory}
              onClick={() => toggle(!memory)}
            >
              <BrainCircuit size={16} />
              Memory {memory ? "ON" : "OFF"}
            </Button>
          )
        }
      >
        <div className="stack">
          <div className="tabs justify-between">
            {periods.map((p, i) => (
              <button
                key={p}
                aria-pressed={index === i + 1}
                onClick={() => go(i + 1)}
              >
                {month(p)}
              </button>
            ))}
          </div>
          <input
            type="range"
            min="1"
            max={periods.length}
            value={index}
            aria-label="Historical month"
            onChange={(e) => go(+e.target.value)}
          />
          <div className="row">
            <Button
              size="sm"
              variant="outline"
              disabled={index === 1}
              onClick={() => go(index - 1)}
            >
              <ArrowLeft size={14} />
              Previous
            </Button>
            <Button
              size="sm"
              onClick={() => {
                if (index === periods.length) set(1);
                play(!playing);
              }}
            >
              {playing ? <Pause size={14} /> : <Play size={14} />}{" "}
              {playing ? "Pause" : "Play"}
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={index === periods.length}
              onClick={() => go(index + 1)}
            >
              Next
              <ArrowRight size={14} />
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                go(1);
                toggle(true);
              }}
            >
              <RotateCcw size={14} />
              Reset simulation
            </Button>
          </div>
          <small>
            {d.status.demo
              ? "Offline simulation · The forecast policy uses dated synthetic observations. No Hindsight calls."
              : "Uses isolated history banks when configured. Only evidence collected and published by the cutoff is eligible."}
          </small>
        </div>
      </Panel>
      {error ? (
        <ErrorBox error={error} retry={refetch} />
      ) : !data ? (
        <Loading />
      ) : compare && data.off ? (
        <>
          <Panel title="Current observations">
            <Feed items={data.on.current} />
          </Panel>
          <div className="split">
            {[data.off, data.on].map((r, i) => (
              <div className="stack" key={i}>
                <Panel title={(i ? "With" : "Without") + " Hindsight Memory"}>
                  <Assessment r={r} />
                </Panel>
                <Panel title="Results through this month">
                  <Score m={r.metrics} />
                </Panel>
                <Panel title="Forecast history">
                  <Ledger r={r} />
                </Panel>
              </div>
            ))}
          </div>
          {data.cases && (
            <Panel title="All demo cases through the selected month">
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Company",
                        "Memory",
                        "Forecasts",
                        "Confirmed",
                        "Incorrect",
                        "Unresolved",
                        "Precision",
                        "Resolution",
                      ].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {data.cases.flatMap((sample) =>
                      [sample.off, sample.on].map((score, i) => (
                        <tr key={sample.name + i}>
                          <td>{sample.name}</td>
                          <td>{i ? "On" : "Off"}</td>
                          <td>{score.total}</td>
                          <td>{score.confirmed}</td>
                          <td>{score.incorrect}</td>
                          <td>{score.unresolved}</td>
                          <td>
                            {score.precision == null
                              ? "—"
                              : score.precision + "%"}
                          </td>
                          <td>
                            {score.resolution == null
                              ? "—"
                              : score.resolution + "%"}
                          </td>
                        </tr>
                      )),
                    )}
                  </tbody>
                </table>
              </div>
            </Panel>
          )}
          <p>
            Only confirmed forecasts count toward precision among resolved
            cases. Missing outcome evidence remains unresolved. These small
            samples cannot establish general performance.
          </p>
        </>
      ) : (
        <div className="split">
          <Panel title="Launch assessment">
            <Assessment r={data.on} />
          </Panel>
          <div className="stack">
            <Panel title="New this month">
              <Feed items={data.on.current} />
            </Panel>
            <Panel title="Forecast history">
              <Ledger r={data.on} />
            </Panel>
          </div>
        </div>
      )}
    </>
  );
}

export function Explorer() {
  const { c, d } = useApp();
  const [query, set] = useState(
    "Which forecasts were incorrect, and what should change?",
  );
  const [operation, filter] = useState("All");
  const cid = c!.id;
  const history = useQuery({
    queryKey: ["memory", cid],
    queryFn: () => get<Memory[]>("/memory/history?company_id=" + cid),
  });
  const action = useMutation({
    mutationFn: (op: string) =>
      post<Memory>("/memory/" + op, { company_id: cid, query }),
    onSuccess: () => history.refetch(),
  });
  const entries = history.data || [];
  return (
    <>
      <Intro
        title="Memory explorer"
        sub="Inspect what was retained, recalled and reflected on for one competitor."
      >
        <SelectCompany />
      </Intro>
      <Panel
        title={c!.name + " memory bank"}
        more={<Badge>{entries.at(-1)?.status || d.status.hindsight}</Badge>}
      >
        <div className="stack">
          <small className="wrap">
            {entries[0]?.bank || "No operations yet"}
          </small>
          {d.status.demo && (
            <p>
              Offline simulation uses the local record history. Live Hindsight
              is disabled.
            </p>
          )}
          <label>
            Memory query
            <input value={query} onChange={(e) => set(e.target.value)} />
          </label>
          <div className="actions">
            {["Recall", "Reflect"].map((x) => (
              <Button
                key={x}
                disabled={!query || action.isPending}
                onClick={() => action.mutate(x.toLowerCase())}
              >
                {x}
              </Button>
            ))}
          </div>
          {action.error && <ErrorBox error={action.error} />}
        </div>
      </Panel>
      <Panel
        title="Operation history"
        more={
          <div className="tabs">
            {["All", "Retain", "Recall", "Reflect"].map((x) => (
              <button
                key={x}
                aria-label={"Filter by " + x}
                aria-pressed={x === operation}
                onClick={() => filter(x)}
              >
                {x}
              </button>
            ))}
          </div>
        }
      >
        {history.error && (
          <ErrorBox error={history.error} retry={history.refetch} />
        )}
        {!entries.length && <Empty>No memory operations recorded.</Empty>}
        {entries
          .filter(
            (x) =>
              operation === "All" || x.operation === operation.toLowerCase(),
          )
          .reverse()
          .map((x, i) => (
            <details key={x.id} open={i === 0}>
              <summary className="wrap">
                {x.operation.toUpperCase()} · {stamp(x.created)}{" "}
                <Badge>{x.status}</Badge>
              </summary>
              <div className="stack wrap">
                <small>
                  {x.bank} · {x.ms} ms
                </small>
                <p>{x.text}</p>
                {x.results.map((t, i) => (
                  <div className="inset" key={i}>
                    {t}
                  </div>
                ))}
                {x.operation !== "retain" && !x.results.length && (
                  <p>No results returned.</p>
                )}
                <References ids={x.event_ids} />
              </div>
            </details>
          ))}
      </Panel>
    </>
  );
}
