import { useState } from "react";
import { Link, NavLink, useParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { BrainCircuit, RefreshCw, Send, ArrowRight, Plus } from "lucide-react";
import {
  Intro,
  Panel,
  Button,
  Logo,
  SelectCompany,
  Badge,
  References,
  ErrorBox,
  Empty,
  Modal,
  useApp,
  get,
  post,
  full,
  stamp,
  Loading,
} from "../ui";
import type {
  Fact,
  Decision,
  Recommendation,
  Usage,
  Profile,
  Analysis,
} from "../types";
import { Score } from "./Replay";
import { Feed } from "./Overview";
const fields = {
  name: "Company name",
  website: "Website URL",
  industry: "Industry",
  description: "Company description",
  products: "Products and services",
  customers: "Target customers",
  pricing: "Current pricing",
  market: "Target geographical market",
  objectives: "Business objectives",
  budget: "Available budget",
  competitors: "Existing competitors",
};
function ProfileForm() {
  const { d, refresh, notify } = useApp();
  const save = useMutation({
    mutationFn: (data: object) => post<Profile>("/company", data),
    onSuccess: async () => {
      await refresh();
      notify("Company profile saved");
    },
  });
  return (
    <Panel
      title="Founder profile"
      more={d.profile.example ? <Badge>Editable example</Badge> : null}
    >
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate(Object.fromEntries(new FormData(e.currentTarget)));
        }}
      >
        <div className="fields">
          {Object.entries(fields).map(([k, label]) => (
            <label key={k}>
              {label}
              <input
                name={k}
                type={k === "website" ? "url" : "text"}
                required={k === "name"}
                defaultValue={d.profile[k as keyof typeof fields] || ""}
              />
            </label>
          ))}
        </div>
        <p>
          Save your profile, then refresh recommendations in Strategy Advisor to
          apply it. In live mode, configured AI providers receive this business
          context.
        </p>
        <div className="actions">
          <Button disabled={save.isPending}>Save profile</Button>
          <Button asChild variant="outline">
            <Link to="/research">
              New research
              <ArrowRight size={16} />
            </Link>
          </Button>
        </div>
        {save.error && <ErrorBox error={save.error} />}
      </form>
    </Panel>
  );
}
function Costs() {
  const query = useQuery({
    queryKey: ["usage"],
    queryFn: () =>
      get<{
        total: Usage;
        month: Usage;
        projection: Usage;
        jobs: (Usage & { name: string; seconds: number; status: string })[];
      }>("/usage"),
  });
  if (query.error)
    return <ErrorBox error={query.error} retry={query.refetch} />;
  if (!query.data) return <Loading />;
  const names = [
    "Search calls",
    "Credits",
    "Input tokens",
    "Output tokens",
    "Hindsight operations",
    "Hindsight tokens",
    "Cache hits",
    "Est. USD",
  ];
  return (
    <Panel title="API usage and costs">
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Scope</th>
              {names.map((n) => (
                <th key={n}>{n}</th>
              ))}
              <th>Duration</th>
            </tr>
          </thead>
          <tbody>
            {[
              query.data.total,
              query.data.month,
              query.data.projection,
              ...query.data.jobs,
            ].map((x, i) => (
              <tr key={i}>
                <td>
                  {i === 0
                    ? "All time"
                    : i === 1
                      ? "This month"
                      : i === 2
                        ? "Projected month"
                        : query.data.jobs[i - 3].name +
                          " · " +
                          query.data.jobs[i - 3].status}
                </td>
                {(
                  [
                    "searches",
                    "credits",
                    "input",
                    "output",
                    "memory",
                    "memory_tokens",
                    "hits",
                    "estimated_usd",
                  ] as const
                ).map((k) => (
                  <td key={k}>{x[k] ?? "Unknown"}</td>
                ))}
                <td>
                  {i >= 3 && query.data.jobs[i - 3].seconds != null
                    ? query.data.jobs[i - 3].seconds + "s"
                    : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        The monthly projection extends the daily average so far across the UTC
        calendar month. Estimates use configured rates and reported provider
        usage. Unknown values are excluded from claims of savings.
      </p>
    </Panel>
  );
}
export function Preferences() {
  const { d, refresh, choose, notify } = useApp();
  const { tab } = useParams();
  const reset = useMutation({
    mutationFn: () => post("/demo/reset", { confirm: true }),
    onSuccess: async () => {
      choose("");
      await refresh();
      notify("Demo restored");
    },
  });
  return (
    <>
      <Intro
        title="Settings"
        sub="Manage your business context and review provider usage."
      />
      <div className="tabs">
        {["profile", "integrations", "usage"].map((x, i) => (
          <NavLink
            key={x}
            className={(tab || "profile") === x ? "active" : ""}
            to={"/settings/" + x}
          >
            {["Company profile", "Integrations", "Usage & costs"][i]}
          </NavLink>
        ))}
      </div>
      {tab === "usage" ? (
        <Costs />
      ) : tab === "integrations" ? (
        <Panel title="Integration status">
          <div className="list">
            {Object.entries({
              Tavily: d.status.tavily,
              Groq: d.status.groq,
              Hindsight: d.status.hindsight,
            }).map(([k, v]) => (
              <div className="row justify-between" key={k}>
                {k}
                <Badge>{v}</Badge>
              </div>
            ))}
          </div>
          <p className="mt-4">
            Provider settings are read from the server environment. Restart the
            API after changing mode or credentials. Band AI Desktop usage is
            unverified.
          </p>
        </Panel>
      ) : (
        <ProfileForm />
      )}
      {d.status.demo && (
        <Panel title="Demo workspace">
          <div className="row justify-between">
            <p>
              Restore the original synthetic observations, profile and reports.
            </p>
            <Button
              variant="danger"
              disabled={reset.isPending}
              onClick={() => {
                if (
                  window.confirm(
                    "Delete all demo changes and restore the sample workspace? Live records are unaffected.",
                  )
                )
                  reset.mutate();
              }}
            >
              Reset Demo
            </Button>
          </div>
          {reset.error && <ErrorBox error={reset.error} />}
        </Panel>
      )}
    </>
  );
}
function Generate() {
  const { c, refresh, notify } = useApp();
  const generate = useMutation({
    mutationFn: () =>
      post<{ analysis: Analysis }>("/forecasts/generate", {
        company_id: c!.id,
      }),
    onSuccess: async (result) => {
      await refresh();
      notify("Assessment updated · " + result.analysis.state);
    },
  });
  return (
    <>
      <Button disabled={generate.isPending} onClick={() => generate.mutate()}>
        <RefreshCw size={15} />
        Refresh assessment
      </Button>
      {generate.error && <ErrorBox error={generate.error} />}
    </>
  );
}
export function Forecasts() {
  const { d, c, refresh, notify } = useApp();
  const [id, set] = useState("");
  const list = d.forecasts.filter((x) => x.company_id === c?.id).reverse();
  const save = useMutation({
    mutationFn: (data: object) => post("/forecasts/" + id + "/verify", data),
    onSuccess: async () => {
      set("");
      await refresh();
      notify("Verification saved");
    },
  });
  const f = list.find((x) => x.id === id);
  const a = c!.analysis;
  return (
    <>
      <Intro
        title="Product predictions"
        sub="Evidence-backed hypotheses and their subsequent outcomes."
      >
        <SelectCompany />
        <Generate />
      </Intro>
      <Panel title="Forecast accuracy · all competitors">
        <Score m={d.metrics} />
      </Panel>
      {a && (
        <Panel title="Current assessment" more={<Badge>{a.state}</Badge>}>
          <p>{a.reason}</p>
          <small>
            {a.engine} · {a.memory}
          </small>
          {!!a.recalled.length && (
            <details>
              <summary>Recalled context</summary>
              {a.recalled.map((x, i) => (
                <p key={i}>{x}</p>
              ))}
            </details>
          )}
        </Panel>
      )}
      {list.map((x) => (
        <Panel key={x.id} title={x.product} more={<Badge>{x.status}</Badge>}>
          <div className="stack">
            <div className="row">
              <Logo name={x.company} />
              <strong>{x.company}</strong>
              <small>
                {full(x.issued)} → {full(x.deadline)}
              </small>
              <Badge>{x.strength} evidence</Badge>
            </div>
            <p>
              {x.reason} {x.uncertainty}
            </p>
            <References ids={x.evidence_ids} />
            <details>
              <summary>Forecast criteria and alternatives</summary>
              <p>{x.criteria}</p>
              <p>
                {x.direction} · {x.customers} · {x.business_model}
              </p>
              <p>{x.alternative}</p>
              <p>Contradictory evidence ({x.contradictions.length})</p>
              <References ids={x.contradictions} />
              <small>Forecast {x.id}</small>
            </details>
            {x.history?.map((h, i) => (
              <div className="inset" key={i}>
                <strong>
                  {full(h.observed)} · {h.status}
                </strong>
                <p>{h.lesson}</p>
              </div>
            ))}
            <References ids={x.event_ids} />
            <div>
              <Button variant="outline" size="sm" onClick={() => set(x.id)}>
                Verify forecast
              </Button>
            </div>
          </div>
        </Panel>
      ))}
      {!list.length && (
        <Empty>
          Insufficient evidence to issue a forecast. Look for a beta and an
          independent signal.
        </Empty>
      )}
      {f && (
        <Modal title="Verify forecast" close={() => set("")}>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              const data = Object.fromEntries(new FormData(e.currentTarget));
              save.mutate({ ...data, event_ids: [data.event_ids] });
            }}
          >
            <p>{f.criteria}</p>
            <label>
              Evidence within the forecast window
              <select name="event_ids" required>
                <option value="">Select evidence</option>
                {d.events
                  .filter(
                    (e) =>
                      e.verified &&
                      e.company_id === c?.id &&
                      e.published > f.issued &&
                      e.published <= f.deadline,
                  )
                  .map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.title}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Outcome
              <select name="status">
                {[
                  "Confirmed",
                  "Partially confirmed",
                  "Incorrect",
                  "Unresolved",
                  "Requires human review",
                ].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
            <label>
              Justification
              <textarea required name="reason" />
            </label>
            <Button disabled={save.isPending}>Save verification</Button>
            {save.error && <ErrorBox error={save.error} />}
          </form>
        </Modal>
      )}
    </>
  );
}

export function Advisor() {
  const { d, c } = useApp();
  const [rec, edit] = useState<Recommendation>();
  const [simulation, simulate] = useState(false);
  const ideas = d.recommendations
    .filter((x) => x.company_id === c!.id)
    .slice(-2);
  return (
    <>
      <Intro
        title="Strategy advisor"
        sub={"Recommendations for " + (d.profile.name || "your business") + "."}
      >
        <SelectCompany />
        <Generate />
      </Intro>
      <div className="tabs">
        <button aria-pressed={!simulation} onClick={() => simulate(false)}>
          Recommendations
        </button>
        <button aria-pressed={simulation} onClick={() => simulate(true)}>
          What-if simulator
        </button>
      </div>
      {simulation ? (
        <Simulation />
      ) : ideas.length ? (
        ideas.map((x) => (
          <Panel
            key={x.id}
            title={x.title}
            more={
              <div className="row">
                <Badge tone={x.threat ? "red" : "purple"}>
                  {x.impact} impact
                </Badge>
                <Badge>{x.effort} effort</Badge>
              </div>
            }
          >
            <div className="stack">
              <p>{x.justification}</p>
              <References ids={x.evidence_ids} />
              <div className="inset">
                <strong>Suggested action</strong>
                <p>{x.action}</p>
              </div>
              {x.feedback && (
                <p className="row">
                  <BrainCircuit size={16} />
                  {x.feedback}
                </p>
              )}
              <div className="split">
                <div>
                  <strong>Risk</strong>
                  <p>{x.risk}</p>
                </div>
                <div>
                  <strong>Alternative</strong>
                  <p>{x.alternative}</p>
                </div>
              </div>
              <small>
                Measure {x.metric} · Review {full(x.review)}
              </small>
              <div className="row">
                <Button onClick={() => edit(x)}>Record decision</Button>
                {d.decisions
                  .filter((y) => y.recommendation_id === x.id)
                  .map((y) => (
                    <Link to="/decisions" key={y.id}>
                      <Badge>{y.decision}</Badge>
                    </Link>
                  ))}
              </div>
            </div>
          </Panel>
        ))
      ) : (
        <Empty />
      )}
      {rec && <DecisionForm rec={rec} close={() => edit(undefined)} />}
    </>
  );
}
function DecisionForm({
  rec,
  close,
}: {
  rec: Recommendation;
  close: () => void;
}) {
  const { refresh, notify } = useApp();
  const save = useMutation({
    mutationFn: (data: object) => post("/decisions", data),
    onSuccess: async () => {
      await refresh();
      close();
      notify("Decision recorded");
    },
  });
  return (
    <Modal title="Record decision" close={close}>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate({
            ...Object.fromEntries(new FormData(e.currentTarget)),
            recommendation_id: rec.id,
          });
        }}
      >
        <strong>{rec.title}</strong>
        <label>
          Founder decision
          <select name="decision">
            <option>Accepted</option>
            <option>Modified</option>
            <option>Rejected</option>
          </select>
        </label>
        <label>
          Reason or modified action
          <textarea required name="reason" />
        </label>
        <label>
          Implementation status
          <select name="implementation">
            <option>Planned</option>
            <option>In progress</option>
            <option>Implemented</option>
            <option>Not proceeding</option>
          </select>
        </label>
        <label>
          Founder feedback
          <input name="feedback" />
        </label>
        <Button disabled={save.isPending}>Save decision</Button>
        {save.error && <ErrorBox error={save.error} />}
      </form>
    </Modal>
  );
}
export function Decisions() {
  const { d, refresh, notify } = useApp();
  const [decision, set] = useState<Decision>();
  const save = useMutation({
    mutationFn: (data: object) => post("/outcomes", data),
    onSuccess: async () => {
      await refresh();
      set(undefined);
      notify("Outcome recorded");
    },
  });
  return (
    <>
      <Intro
        title="Decision memory"
        sub="Review founder actions and observed business outcomes."
      >
        <Button asChild>
          <Link to="/strategy">Review recommendations</Link>
        </Button>
      </Intro>
      {!d.decisions.length && (
        <Panel>
          <Empty>
            Record your first decision in{" "}
            <Link to="/strategy">Strategy Advisor</Link>.
          </Empty>
        </Panel>
      )}
      {[...d.decisions].reverse().map((x) => (
        <Panel key={x.id} title={x.title} more={<Badge>{x.decision}</Badge>}>
          <div className="stack">
            <small>
              {stamp(x.created)} · {x.implementation} ·{" "}
              {d.companies.find((c) => c.id === x.company_id)?.name}
            </small>
            <p>
              {x.reason} {x.feedback}
            </p>
            {d.outcomes
              .filter((o) => o.decision_id === x.id)
              .map((o) => (
                <div className="inset" key={o.id}>
                  <small>{full(o.date_observed)}</small>
                  <h3>
                    {o.metric} · {o.baseline} → {o.updated}{" "}
                    {o.change !== null && "(" + o.change + "%)"}
                  </h3>
                  <p>
                    {o.feedback} {o.factors}
                  </p>
                  <small>Observed change only. Causation is unverified.</small>
                </div>
              ))}
            <div>
              <Button size="sm" variant="outline" onClick={() => set(x)}>
                <Plus size={14} />
                Record outcome
              </Button>
            </div>
          </div>
        </Panel>
      ))}
      {decision && (
        <Modal title="Record business outcome" close={() => set(undefined)}>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              save.mutate({
                ...Object.fromEntries(new FormData(e.currentTarget)),
                decision_id: decision.id,
              });
            }}
          >
            <label>
              Metric
              <input name="metric" required defaultValue={decision.metric} />
            </label>
            <div className="fields">
              <label>
                Baseline
                <input required name="baseline" type="number" step="any" />
              </label>
              <label>
                Updated value
                <input required name="updated" type="number" step="any" />
              </label>
            </div>
            <label>
              Outcome date
              <input
                name="date_observed"
                type="date"
                defaultValue={new Date().toISOString().slice(0, 10)}
                required
              />
            </label>
            <label>
              Feedback
              <input name="feedback" />
            </label>
            <label>
              Other influencing factors
              <input name="factors" />
            </label>
            <Button disabled={save.isPending}>Save outcome</Button>
            {save.error && <ErrorBox error={save.error} />}
          </form>
        </Modal>
      )}
    </>
  );
}
export function Chat() {
  const { c } = useApp();
  const ask = useMutation({
    mutationFn: (data: object) =>
      post<{ answer: string; memory: string; events: Fact[]; engine: string }>(
        "/chat",
        data,
      ),
  });
  const a =
    (ask.variables as { company_id?: string } | undefined)?.company_id === c?.id
      ? ask.data
      : undefined;
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        ask.mutate({
          ...Object.fromEntries(
            [...new FormData(e.currentTarget)].filter(([, v]) => v),
          ),
          company_id: c!.id,
        });
      }}
    >
      <SelectCompany />
      <div className="fields">
        <label>
          From
          <input type="date" name="start" />
        </label>
        <label>
          Through
          <input type="date" name="end" />
        </label>
      </div>
      <label>
        Question
        <textarea
          name="query"
          required
          defaultValue="What previous predictions were incorrect?"
        />
      </label>
      <Button disabled={ask.isPending}>
        <Send size={16} />
        Ask RivalMind
      </Button>
      {ask.error && <ErrorBox error={ask.error} />}
      {a && (
        <>
          <small>
            {a.engine} · {a.memory}
          </small>
          <p>{a.answer}</p>
          {!!a.events.length && <Feed items={a.events} />}
        </>
      )}
    </form>
  );
}
function Simulation() {
  const sim = useMutation({
    mutationFn: (data: object) =>
      post<{
        cases: {
          label: string;
          churn: number;
          conversion: number;
          customers: number;
          revenue: number;
          net: number;
        }[];
        explanation: string;
      }>("/scenario", data),
  });
  const params = [
    ["customers", "Existing customers", 100],
    ["price", "Monthly price", 49],
    ["leads", "Prospective customers", 200],
    ["churn", "Churn (%)", 5],
    ["conversion", "Conversion (%)", 10],
    ["budget", "Marketing budget", 500],
    ["costs", "Operating costs", 2000],
  ] as const;
  return (
    <Panel title="Monthly business scenario">
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          sim.mutate(Object.fromEntries(new FormData(e.currentTarget)));
        }}
      >
        <label>
          What if…
          <input
            name="question"
            defaultValue="What if I provide a free trial?"
            required
          />
        </label>
        <p>
          Enter your assumed response to the scenario in one currency.
          Optimistic and pessimistic cases vary churn and conversion by 25% in
          opposite directions.
        </p>
        <div className="fields">
          {params.map(([k, label, v]) => (
            <label key={k}>
              {label}
              <input
                name={k}
                type="number"
                min="0"
                step="any"
                required
                defaultValue={v}
              />
            </label>
          ))}
        </div>
        <Button>Calculate scenarios</Button>
        {sim.error && <ErrorBox error={sim.error} />}
        {sim.data && (
          <>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {[
                      "Case",
                      "Churn %",
                      "Conversion %",
                      "Customers",
                      "Revenue",
                      "Net",
                    ].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {sim.data.cases.map((x) => (
                    <tr key={x.label}>
                      {Object.values(x).map((v, i) => (
                        <td key={i}>{v}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>{sim.data.explanation}</p>
          </>
        )}
      </form>
    </Panel>
  );
}
