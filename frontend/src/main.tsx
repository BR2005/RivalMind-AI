import { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import { motion } from "motion/react";
import {
  LayoutDashboard,
  Search,
  Building2,
  ChartNoAxesCombined,
  Radar,
  Lightbulb,
  History,
  BrainCircuit,
  FlaskConical,
  Files,
  Settings,
  PanelLeft,
  ChevronRight,
  Sparkles,
  Sun,
  Moon,
  Play,
  Clock3,
  ChevronDown,
  Menu,
  X,
  Radio,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./styles.css";
import type { Data, Fact } from "./types";
import {
  get,
  Brand,
  Button,
  Context,
  Modal,
  Loading,
  ErrorBox,
  Evidence,
  Empty,
} from "./ui";
import { Overview } from "./pages/Overview";
import { Research, Competitors, Timeline, Reports } from "./pages/Research";
import {
  Forecasts,
  Advisor,
  Decisions,
  Chat,
  Preferences,
} from "./pages/Founder";
import { Explorer, ReplayPage } from "./pages/Replay";

const nav = [
  [
    "Workspace",
    [
      ["Overview", "/", LayoutDashboard],
      ["New Research", "/research", Search],
      ["Competitors", "/competitors", Building2],
      ["Intelligence Timeline", "/timeline", ChartNoAxesCombined],
    ],
  ],
  [
    "Intelligence",
    [
      ["Product Predictions", "/forecasts", Radar],
      ["Strategy Advisor", "/strategy", Lightbulb],
      ["Decision Memory", "/decisions", History],
      ["Memory Explorer", "/memory", BrainCircuit],
    ],
  ],
  [
    "Analysis",
    [
      ["Historical Replay", "/replay", Clock3],
      ["Evaluation Lab", "/evaluation", FlaskConical],
      ["Reports", "/reports", Files],
    ],
  ],
] as const;
const client = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } },
});
function App() {
  const {
    data: d,
    error,
    refetch,
  } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => get<Data>("/dashboard"),
  });
  const [company, choose] = useState("");
  const [dark, setDark] = useState(localStorage.getItem("theme") === "dark");
  const [collapsed, collapse] = useState(false);
  const [open, toggle] = useState(false);
  const [chat, ask] = useState(false);
  const [fact, inspect] = useState<Fact>();
  const [toast, show] = useState("");
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const title =
    nav
      .flatMap(([, links]) => links.map(([label, url]) => ({ label, url })))
      .find((x) =>
        x.url === "/" ? pathname === "/" : pathname.startsWith(x.url),
      )?.label || "Settings";
  if (!d)
    return error ? (
      <ErrorBox error={error} retry={() => refetch()} />
    ) : (
      <Loading />
    );
  const c = d.companies.find((x) => x.id === company) || d.companies[0];
  const close = () => toggle(false);
  const notify = (s: string) => {
    show(s);
    setTimeout(() => show(""), 3600);
  };
  return (
    <Context.Provider
      value={{
        d,
        c,
        choose,
        inspect,
        refresh: async () => {
          await client.invalidateQueries();
        },
        ask: () => ask(true),
        notify,
      }}
    >
      <div
        className={
          "app " +
          (dark ? "dark " : "") +
          (collapsed ? "collapsed " : "") +
          (open ? "open" : "")
        }
        data-theme={dark ? "dark" : "light"}
      >
        {open && (
          <button
            className="scrim"
            aria-label="Close navigation"
            onClick={close}
          />
        )}
        <aside>
          <div className="brandline">
            <Link to="/" onClick={close}>
              <Brand />
            </Link>
            <button className="mobile" onClick={close} aria-label="Close menu">
              <X />
            </button>
          </div>
          <nav>
            {nav.map(([group, links]) => (
              <div key={group}>
                <div className="navlabel">{group}</div>
                {links.map(([text, path, Icon]) => (
                  <NavLink
                    to={path}
                    key={path}
                    end={path === "/"}
                    onClick={close}
                  >
                    <Icon size={18} />
                    {text}
                  </NavLink>
                ))}
              </div>
            ))}
          </nav>
          <div className="side-bottom">
            {d.status.demo && (
              <button
                className="rundemo"
                onClick={() => {
                  close();
                  choose(d.companies[0].id);
                  navigate("/replay?run=" + Date.now());
                }}
              >
                <Play size={15} fill="currentColor" />
                Run Demo
                <ChevronRight size={15} />
              </button>
            )}
            <NavLink to="/settings" onClick={close}>
              <Settings size={18} />
              Settings
            </NavLink>
            <Link className="bank" to="/memory" onClick={close}>
              <BrainCircuit size={21} />
              <div>
                <strong>Hindsight</strong>
                <small>
                  <i
                    className={
                      d.status.hindsight === "Live Hindsight" ? "connected" : ""
                    }
                  />
                  {d.status.hindsight}
                </small>
              </div>
            </Link>
          </div>
        </aside>
        <main>
          <div className="topbar">
            <button
              className="desktop"
              onClick={() => collapse(!collapsed)}
              aria-label="Toggle sidebar"
            >
              <PanelLeft size={19} />
            </button>
            <button
              className="mobile"
              aria-label="Open navigation"
              onClick={() => toggle(true)}
            >
              <Menu size={21} />
            </button>
            <span className="crumb">
              <span>Workspace</span>
              <ChevronRight size={14} />
              {title}
            </span>
            <div className="topright">
              <span className="mode">
                <Radio size={14} />
                {d.status.mode}
              </span>
              <button
                aria-label="Toggle theme"
                onClick={() => {
                  setDark(!dark);
                  localStorage.setItem("theme", dark ? "light" : "dark");
                }}
              >
                {dark ? <Sun size={18} /> : <Moon size={18} />}
              </button>
              <Button
                variant="outline"
                className="ask"
                onClick={() => ask(true)}
                aria-label="Ask RivalMind"
              >
                <Sparkles size={16} />
                <span>Ask RivalMind</span>
              </Button>
              <Link
                className="profile"
                to="/settings/profile"
                aria-label="Founder profile"
              >
                <span>{d.profile.name?.slice(0, 2).toUpperCase() || "RM"}</span>
                <ChevronDown size={14} />
              </Link>
            </div>
          </div>
          <motion.div
            className="content"
            key={pathname}
            initial={{ opacity: 0, y: 3 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.16 }}
          >
            {error && <ErrorBox error={error} retry={() => refetch()} />}
            <Routes>
              <Route path="/" element={<Overview />} />
              <Route path="/research" element={<Research />} />
              <Route path="/competitors" element={<Competitors />} />
              <Route path="/reports/:id?" element={<Reports />} />
              <Route path="/settings/:tab?" element={<Preferences />} />
              <Route path="/decisions" element={<Decisions />} />
              {c ? (
                <>
                  <Route path="/timeline" element={<Timeline />} />
                  <Route path="/forecasts" element={<Forecasts />} />
                  <Route path="/strategy" element={<Advisor />} />
                  <Route path="/memory" element={<Explorer />} />
                  <Route path="/replay" element={<ReplayPage />} />
                  <Route path="/evaluation" element={<ReplayPage compare />} />
                </>
              ) : null}
              <Route path="*" element={<Empty />} />
            </Routes>
          </motion.div>
        </main>
        {chat && (
          <Modal title="Ask RivalMind" close={() => ask(false)}>
            {c ? <Chat /> : <Empty />}
          </Modal>
        )}
        {fact && (
          <Modal title="Supporting evidence" close={() => inspect(undefined)}>
            <Evidence item={fact} />
          </Modal>
        )}
        {toast && (
          <div role="status" className="toast">
            {toast}
          </div>
        )}
      </div>
    </Context.Provider>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
