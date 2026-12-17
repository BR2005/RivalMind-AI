import { createContext, useContext, type ReactNode } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  ChevronRight,
  ExternalLink,
  LoaderCircle,
  RefreshCw,
  X,
} from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";
import axios from "axios";
import { Button } from "./components/ui/button";
import type { Data, Company, Fact, Source } from "./types";
export { Button };
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  timeout: 180000,
});
export const get = <T,>(url: string) => api.get<T>(url).then((r) => r.data);
export const post = <T,>(url: string, data: unknown) =>
  api.post<T>(url, data).then((r) => r.data);
export function message(e: unknown) {
  const detail = axios.isAxiosError(e) ? e.response?.data?.detail : null;
  return typeof detail === "string"
    ? detail
    : Array.isArray(detail)
      ? detail[0].msg
      : e instanceof Error
        ? e.message
        : "Request failed. Please retry.";
}
type Workspace = {
  d: Data;
  c?: Company;
  choose: (id: string) => void;
  refresh: () => Promise<void>;
  inspect: (f: Fact) => void;
  ask: () => void;
  notify: (s: string) => void;
};
export const Context = createContext<Workspace | null>(null);
export function useApp() {
  return useContext(Context)!;
}
export function date(
  v: string,
  format: Intl.DateTimeFormatOptions = { month: "short", day: "numeric" },
) {
  return v
    ? new Date(v).toLocaleDateString("en-US", { timeZone: "UTC", ...format })
    : "—";
}
export const full = (v: string) =>
  date(v, { month: "short", day: "numeric", year: "numeric" });
export const stamp = (v: string) => (v ? new Date(v).toLocaleString() : "—");
export const month = (v: string) => date(v, { month: "short" });
export function Logo({ name, size = 34 }: { name: string; size?: number }) {
  const n = ["CyberNova", "VelaGate", "QuillPeak"].indexOf(name);
  return (
    <span
      className={"logo logo" + n}
      style={{ width: size, height: size }}
      aria-hidden
    >
      {n < 0 ? (
        name.slice(0, 1)
      ) : (
        <svg width="72%" height="72%" viewBox="0 0 32 32" fill="none">
          {n === 0 ? (
            <>
              <path
                d="m26 10-10-6-11 6v12l11 6 10-6"
                stroke="currentColor"
                strokeWidth="4"
                strokeLinejoin="round"
              />
              <path d="m24 16-8-5-5 3v5l5 3 8-5" fill="currentColor" />
            </>
          ) : n === 1 ? (
            <path
              d="M2 5h8l7 12-4 8zm12 20L25 5h6L18 28h-2z"
              fill="currentColor"
            />
          ) : (
            <>
              <path d="M5 23 16 4l11 19h-6l-5-9-5 9z" fill="currentColor" />
              <path d="M12 26 16 19l5 8z" fill="currentColor" />
            </>
          )}
        </svg>
      )}
    </span>
  );
}
export function Brand() {
  return (
    <div className="brand">
      <svg width="33" height="34" viewBox="0 0 34 34">
        <path fill="#8c7aff" d="M1 30 13 5h8L9 30z" />
        <path
          fill="#c5baff"
          d="M15 5h10a8 8 0 0 1 3 15l5 10h-9l-7-16h7a1.6 1.6 0 0 0 0-3H12z"
        />
        <path fill="#7055f5" d="M12 30 17 19l5 11z" />
      </svg>
      RivalMind<span>AI</span>
    </div>
  );
}
export function Intro({
  title,
  sub,
  children,
}: {
  title: string;
  sub: string;
  children?: ReactNode;
}) {
  return (
    <div className="intro">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
      <div className="actions">{children}</div>
    </div>
  );
}
export function Panel({
  title,
  more,
  children,
  className = "",
}: {
  title?: ReactNode;
  more?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={"panel " + className}>
      {title && (
        <header>
          <h2>{title}</h2>
          {more}
        </header>
      )}
      {children}
    </section>
  );
}
export function More({
  to,
  children = "View all",
}: {
  to: string;
  children?: ReactNode;
}) {
  return (
    <Link className="more" to={to}>
      {children}
      <ChevronRight size={14} />
    </Link>
  );
}
export function Badge({
  children,
  tone,
}: {
  children: ReactNode;
  tone?: string;
}) {
  const label = String(children);
  return (
    <span
      className={
        "badge " +
        (tone ||
          (/^(Confirmed|Available|Accepted|Completed|Launch observed|Live Hindsight|Verified)$/.test(
            label,
          )
            ? "green"
            : /Incorrect|High|Rejected|Failed|Unavailable|Restricted/.test(
                  label,
                )
              ? "red"
              : /Pending|Unresolved|Abstain|Partial|review|Unknown|Offline/.test(
                    label,
                  )
                ? "amber"
                : "purple"))
      }
    >
      {children}
    </span>
  );
}
export function SelectCompany() {
  const { c, d, choose } = useApp();
  return (
    <select
      aria-label="Competitor"
      value={c?.id || ""}
      onChange={(e) => choose(e.target.value)}
    >
      {d.companies.map((x) => (
        <option key={x.id} value={x.id}>
          {x.name}
        </option>
      ))}
    </select>
  );
}
export function Modal({
  title,
  children,
  close,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
}) {
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!open) close();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="overlay" />
        <Dialog.Content aria-describedby={undefined} className="modal">
          <header>
            <Dialog.Title>{title}</Dialog.Title>
            <Dialog.Close aria-label="Close">
              <X size={19} />
            </Dialog.Close>
          </header>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function SourceLink({ source }: { source: Source }) {
  return source.synthetic ? (
    <small>{source.platform} · Synthetic fixture</small>
  ) : (
    <a className="more wrap" href={source.url} target="_blank" rel="noreferrer">
      {source.platform} · {source.url}
      <ExternalLink size={14} />
    </a>
  );
}
export function Evidence({ item }: { item: Fact }) {
  return (
    <div className="stack">
      <div className="row">
        <Badge>{item.category}</Badge>
        <small>{full(item.published)}</small>
      </div>
      <h3>{item.title}</h3>
      <p>
        {item.quality} · {item.verified ? "Verified" : "Needs verification"}
      </p>
      {item.sources.map((s, i) => (
        <div className="inset" key={i}>
          <SourceLink source={s} />
          <p>{s.excerpt}</p>
          <small>
            {full(s.published)} · Collected {stamp(s.created)}
          </small>
        </div>
      ))}
      <small className="wrap">
        Event {item.id}
        <br />
        SHA-256 {item.content_hash}
      </small>
    </div>
  );
}
export function References({ ids, items }: { ids: string[]; items?: Fact[] }) {
  const { d, inspect } = useApp();
  return (
    <div className="refs">
      {(items || d.events)
        .filter((e) => ids.includes(e.id))
        .map((e) => (
          <button type="button" key={e.id} onClick={() => inspect(e)}>
            <ArrowUpRight size={14} />
            {e.title}
          </button>
        ))}
    </div>
  );
}
export function Empty({ children }: { children?: ReactNode }) {
  return (
    <div className="empty">
      {children || (
        <>
          No evidence yet. <Link to="/research">Start research</Link>
        </>
      )}
    </div>
  );
}
export function Loading() {
  return (
    <div className="empty" role="status">
      <LoaderCircle className="spin" /> Loading…
    </div>
  );
}
export function ErrorBox({
  error,
  retry,
}: {
  error: unknown;
  retry?: () => void;
}) {
  return (
    <div role="alert" className="error">
      {message(error)}{" "}
      {retry && (
        <button onClick={retry}>
          <RefreshCw size={14} /> Retry
        </button>
      )}
    </div>
  );
}
export function Coverage({ sources }: { sources: Source[] }) {
  const groups = [...new Set(sources.map((x) => x.platform))];
  return (
    <div className="list">
      {groups.map((g) => {
        const items = sources.filter((x) => x.platform === g);
        return (
          <details key={g}>
            <summary>
              {g} · {items.length}{" "}
              <Badge>
                {[...new Set(items.map((x) => x.status))].join(" / ")}
              </Badge>
            </summary>
            {items.map((x, i) => (
              <p key={i}>
                {x.url &&
                  (x.url.includes(".example/") ? (
                    <small>{x.url}</small>
                  ) : (
                    <SourceLink source={x} />
                  ))}{" "}
                {x.detail}
              </p>
            ))}
          </details>
        );
      })}
      {!groups.length && <Empty />}
    </div>
  );
}
