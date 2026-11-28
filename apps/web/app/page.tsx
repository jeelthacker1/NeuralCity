"use client";
import { useState, useEffect, useCallback } from "react";
import dynamic from "next/dynamic";
import {
  Activity,
  ArrowDownToLine,
  ArrowUpRight,
  Bell,
  Box,
  Camera,
  ChevronRight,
  CloudSun,
  Database,
  FlaskConical,
  Gauge,
  GitCompareArrows,
  History,
  Layers,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Play,
  Plus,
  Radio,
  Search,
  Settings,
  ShieldCheck,
  Sun,
  TrafficCone,
  TriangleAlert,
  X,
  Zap,
} from "lucide-react";
import { Button } from "@/components/ui/button";
const Chart = dynamic(() => import("@/components/chart"), {
  ssr: false,
  loading: () => <div className="skeleton" />,
});
const Twin = dynamic(() => import("@/components/twin"), {
  ssr: false,
  loading: () => <div className="skeleton tall" />,
});
type Sensor = {
  id: string;
  name: string;
  district: string;
  x: number;
  y: number;
  volume: number;
  speed: number;
  pm25: number;
  congestion: number;
  timestamp: number;
};
type EventRow = {
  timestamp: number;
  volume: number;
  speed: number;
  pm25: number;
};
type Model = { id: string; status: string; metrics: string; created: number };
type Overview = {
  sensors: Sensor[];
  events: number;
  incidents: Incident[];
  models: Model[];
  synthetic: boolean;
  last_timestamp: number;
};
type Incident = {
  id: number;
  title: string;
  severity: string;
  sensor_id: string;
  status: string;
  created: number;
};
type User = { username: string; role: string; csrf: string };
type Forecast = {
  model: string;
  drift_z: number | null;
  drift_alert: boolean;
  forecasts: {
    horizon: number;
    value: number;
    lower: number;
    upper: number;
    explanation: Record<string, number>;
  }[];
};
type Sim = {
  fixed: {
    mean_queue: number;
    throughput: number;
    history: { step: number; queue: number }[];
  };
  adaptive: {
    mean_queue: number;
    throughput: number;
    history: { step: number; queue: number }[];
  };
  improvement_pct: number;
  engine: string;
};
const pages = [
  ["City overview", LayoutDashboard],
  ["Live traffic", Radio],
  ["Cameras", Camera],
  ["Traffic prediction", Activity],
  ["Infrastructure", TrafficCone],
  ["Air quality", CloudSun],
  ["Incidents", TriangleAlert],
  ["Digital twin", Box],
  ["Scenarios", Layers],
  ["Training center", FlaskConical],
  ["Model comparison", GitCompareArrows],
  ["Model monitoring", Gauge],
  ["Historical analytics", History],
  ["Reports", ArrowDownToLine],
  ["Administration", Settings],
  ["Audit logs", ShieldCheck],
  ["System health", Database],
] as const;
const date = (t: number) =>
  new Date(t * 1000).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
export default function Home() {
  const [user, setUser] = useState<User | null>(null),
    [initialized, setInitialized] = useState(true),
    [boot, setBoot] = useState(true),
    [page, setPage] = useState("City overview"),
    [data, setData] = useState<Overview | null>(null),
    [history, setHistory] = useState<EventRow[]>([]),
    [sensor, setSensor] = useState("S000"),
    [query, setQuery] = useState(""),
    [district, setDistrict] = useState("All districts"),
    [error, setError] = useState(""),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false),
    [light, setLight] = useState(false),
    [mobile, setMobile] = useState(false),
    [prediction, setPrediction] = useState<Forecast | null>(null),
    [sim, setSim] = useState<Sim | null>(null),
    [threeD, setThreeD] = useState(true),
    [phase, setPhase] = useState(0),
    [records, setRecords] = useState<Record<string, unknown>[]>([]),
    [prefs, setPrefs] = useState({
      saved_views: [] as string[],
      notifications: true,
      congestion_threshold: 70,
    }),
    [notifications, setNotifications] = useState<{ message: string }[]>([]),
    [showNotifications, setShowNotifications] = useState(false);
  const api = useCallback(
    async (path: string, method = "GET", body?: unknown) => {
      const headers: Record<string, string> = {};
      if (body && !(body instanceof FormData))
        headers["Content-Type"] = "application/json";
      if (user) headers["x-csrf-token"] = user.csrf;
      const r = await fetch("/api" + path, {
        method,
        headers,
        body:
          body instanceof FormData
            ? body
            : body
              ? JSON.stringify(body)
              : undefined,
      });
      if (!r.ok) {
        const e = await r.json().catch(() => ({ detail: r.statusText }));
        throw Error(
          typeof e.detail === "string" ? e.detail : JSON.stringify(e.detail),
        );
      }
      return r.json();
    },
    [user],
  );
  const refresh = useCallback(async () => {
    const d = await api("/overview");
    setData(d);
  }, [api]);
  useEffect(() => {
    Promise.all([
      fetch("/api/auth/status").then((r) => r.json()),
      fetch("/api/auth/me").then((r) => (r.ok ? r.json() : null)),
    ])
      .then(([s, u]) => {
        setInitialized(s.initialized);
        setUser(u);
      })
      .catch(() =>
        setError(
          "Cannot reach the API. Start the application with python scripts/launch.py.",
        ),
      )
      .finally(() => setBoot(false));
  }, []);
  useEffect(() => {
    if (!user) return;
    refresh().catch((e) => setError(e.message));
    api("/preferences")
      .then(setPrefs)
      .catch((e) => setError(e.message));
    const timer = setInterval(
      () => refresh().catch((e) => setError(e.message)),
      15000,
    );
    return () => clearInterval(timer);
  }, [user, refresh, api]);
  useEffect(() => {
    if (!user) return;
    api("/history?sensor_id=" + sensor)
      .then(setHistory)
      .catch((e) => setError(e.message));
    api(
      "/forecast?sensor_id=" +
        sensor +
        "&target=" +
        (page === "Air quality" ? "pm25" : "volume"),
    )
      .then(setPrediction)
      .catch((e) => setError(e.message));
    const endpoint: Record<string, string> = {
      Cameras: "/cameras",
      Incidents: "/incidents",
      Infrastructure: "/incidents",
      "Audit logs": "/audit",
      Administration: "/admin/users",
      "System health": "/health",
    };
    setRecords([]);
    if (endpoint[page])
      api(endpoint[page])
        .then((d) => setRecords(Array.isArray(d) ? d : [d]))
        .catch((e) => setError(e.message));
  }, [user, page, sensor, api, data?.last_timestamp]);
  const action = async (
    fn: () => Promise<unknown>,
    success = "Saved successfully",
  ) => {
    setBusy(true);
    setError("");
    try {
      await fn();
      await refresh();
      setMessage(success);
      setTimeout(() => setMessage(""), 5000);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const [result, setResult] = useState<unknown>(null);
  const select = useCallback((id: string) => setSensor(id), []);
  const filtered =
    data?.sensors.filter(
      (s) =>
        (district === "All districts" || s.district === district) &&
        `${s.name} ${s.id}`.toLowerCase().includes(query.toLowerCase()),
    ) || [];
  const current = data?.sensors.find((s) => s.id === sensor);
  const mean = (key: "speed" | "volume" | "pm25" | "congestion") =>
    filtered.length
      ? filtered.reduce((a, s) => a + (s[key] || 0), 0) / filtered.length
      : 0;
  const lineLabels = history.map((r) => date(r.timestamp));
  const navigate = (name: string) => {
    setPage(name);
    setMobile(false);
    setError("");
  };
  async function auth(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    try {
      const body = {
        username: form.get("username"),
        password: form.get("password"),
      };
      if (!initialized) {
        await api("/auth/setup", "POST", {
          ...body,
          setup_token: form.get("setup_token"),
        });
        setInitialized(true);
      }
      const u = await api("/auth/login", "POST", body);
      setUser(u);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  if (boot)
    return (
      <main className="auth">
        <div className="skeleton tall" aria-label="Loading application" />
      </main>
    );
  if (!user)
    return (
      <main className="auth">
        <div className="auth-brand">
          <div className="brand-icon">
            <Zap size={28} />
          </div>
          <span>
            NeuralCity<span className="brand-dot">.</span>
          </span>
        </div>
        <div className="auth-card">
          <span className="eyebrow">URBAN INTELLIGENCE WORKSPACE</span>
          <h1>
            {initialized ? "Welcome back." : "A smarter city starts here."}
          </h1>
          <p>
            {initialized
              ? "Sign in to explore your city’s connected systems."
              : "Create your local administrator account. No default password is used."}
          </p>
          <form onSubmit={auth}>
            {!initialized && (
              <label>
                Setup token
                <input
                  name="setup_token"
                  required
                  minLength={20}
                  placeholder="Printed by your launch command"
                  autoComplete="off"
                />
              </label>
            )}
            <label>
              Username
              <input
                name="username"
                required
                pattern="[a-zA-Z0-9_.-]{3,40}"
                autoComplete="username"
                placeholder="Your username"
              />
            </label>
            <label>
              Password
              <input
                name="password"
                required
                minLength={12}
                type="password"
                autoComplete={initialized ? "current-password" : "new-password"}
                placeholder="At least 12 characters"
              />
            </label>
            <Button disabled={busy}>
              {busy
                ? "Connecting…"
                : initialized
                  ? "Sign in →"
                  : "Create account & enter →"}
            </Button>
          </form>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <div className="auth-foot">
            <ShieldCheck size={16} /> Local research environment · CPU ready
          </div>
        </div>
        <p className="muted">Understand the present. Model what comes next.</p>
      </main>
    );
  return (
    <div className={light ? "shell light" : "shell"}>
      <aside className={mobile ? "sidebar open" : "sidebar"}>
        <a className="brand" href="#" onClick={() => navigate("City overview")}>
          <span className="brand-icon">
            <Zap size={22} />
          </span>
          NeuralCity<span className="brand-dot">.</span>
        </a>
        <div className="workspace">
          <span className="workspace-icon">N</span>
          <div>
            NeuralCity Lab<small>Research workspace</small>
          </div>
          <span className="tag">LOCAL</span>
        </div>
        <div className="nav-caption">WORKSPACE</div>
        <nav aria-label="Main navigation">
          {pages.map(([name, Icon], i) => (
            <button
              key={name}
              className={page === name ? "nav-item active" : "nav-item"}
              onClick={() => navigate(name)}
            >
              <Icon size={17} />
              <span>{name}</span>
              {name === "Incidents" && !!data?.incidents.length && (
                <b>{data.incidents.length}</b>
              )}
              {i === 0 && page === name && <span className="active-dot" />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="connection">
            <span className="live-dot" /> CPU research runtime
          </div>
          <button
            onClick={() =>
              action(async () => {
                await api("/auth/logout", "POST");
                setUser(null);
              }, "Signed out")
            }
          >
            <span className="avatar">
              {user.username.slice(0, 2).toUpperCase()}
            </span>
            <span>
              {user.username}
              <small>{user.role}</small>
            </span>
            <LogOut size={16} />
          </button>
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <button
            className="icon mobile-toggle"
            onClick={() => setMobile(!mobile)}
            aria-label="Toggle navigation"
          >
            <Menu size={21} />
          </button>
          <div className="breadcrumb">
            Workspace <ChevronRight size={14} />
            <strong>{page}</strong>
          </div>
          <div className="top-actions">
            <span className="local-badge">
              <span className="live-dot" /> System connected
            </span>
            <button
              className="icon"
              onClick={() => setLight(!light)}
              aria-label="Toggle light theme"
            >
              <Sun size={18} />
            </button>
            <button
              className="icon"
              onClick={() =>
                action(async () => {
                  setNotifications(await api("/notifications"));
                  setShowNotifications(!showNotifications);
                }, "Alerts refreshed")
              }
              aria-label="Notifications"
            >
              <Bell size={18} />
            </button>
            <span className="avatar">
              {user.username.slice(0, 2).toUpperCase()}
            </span>
          </div>
        </header>
        <div className="content">
          {showNotifications && (
            <section className="panel notification">
              <h3>Configured alerts</h3>
              {notifications.length ? (
                notifications.map((n, i) => <p key={i}>{n.message}</p>)
              ) : (
                <p>No intersections exceed your alert threshold.</p>
              )}
            </section>
          )}
          <div className="page-heading">
            <div>
              <div className="eyebrow">NEURALCITY / INTELLIGENCE CONSOLE</div>
              <h1>
                {page}
                <span className="heading-dot">.</span>
              </h1>
              <p>
                {page === "City overview"
                  ? "Your city, connected. A clearer view of what’s happening and what comes next."
                  : "Explore, analyze and act on your urban research data."}
              </p>
            </div>
            <div className="heading-actions">
              <span className="tag synthetic">
                {data?.synthetic ? "SYNTHETIC DATA" : "MIXED / INGESTED DATA"}
              </span>
              <Button variant="outline" onClick={() => navigate("Reports")}>
                <ArrowDownToLine size={15} /> Export report
              </Button>
            </div>
          </div>
          {error && (
            <div className="error toast" role="alert">
              {error}
              <button
                className="icon"
                aria-label="Dismiss error"
                onClick={() => setError("")}
              >
                <X size={16} />
              </button>
            </div>
          )}
          {message && (
            <div className="success toast" role="status">
              {message}
            </div>
          )}
          <div className="filterbar">
            <div className="search">
              <Search size={16} />
              <input
                aria-label="Search intersections"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search intersections, sensors…"
              />
            </div>
            <select
              aria-label="Filter by district"
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
            >
              {["All districts", "Central", "North", "East"].map((d) => (
                <option key={d}>{d}</option>
              ))}
            </select>
            <select
              aria-label="Selected intersection"
              value={sensor}
              onChange={(e) => setSensor(e.target.value)}
            >
              {data?.sensors.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <Button
              variant="ghost"
              onClick={() =>
                action(async () => {
                  const p = {
                    ...prefs,
                    saved_views: [
                      ...prefs.saved_views,
                      JSON.stringify({ page, sensor, district, query }),
                    ].slice(-20),
                  };
                  await api("/preferences", "PUT", p);
                  setPrefs(p);
                }, "View saved")
              }
            >
              + Save view
            </Button>
            {prefs.saved_views.length > 0 && (
              <select
                aria-label="Restore saved view"
                value=""
                onChange={(e) => {
                  if (!e.target.value) return;
                  const v = JSON.parse(e.target.value);
                  setPage(v.page);
                  setSensor(v.sensor);
                  setDistrict(v.district);
                  setQuery(v.query);
                }}
              >
                <option value="">
                  Saved views ({prefs.saved_views.length})
                </option>
                {prefs.saved_views.map((v, i) => (
                  <option key={i} value={v}>
                    {JSON.parse(v).page} · {i + 1}
                  </option>
                ))}
              </select>
            )}
          </div>
          {!data ? (
            <div className="skeleton tall" />
          ) : (
            <>
              {[
                "City overview",
                "Live traffic",
                "Air quality",
                "Historical analytics",
              ].includes(page) && (
                <>
                  <div className="stats">
                    {[
                      [
                        Gauge,
                        "Average speed",
                        mean("speed").toFixed(1),
                        "km/h",
                        "Across selected intersections",
                      ],
                      [
                        Activity,
                        "Traffic volume",
                        Math.round(mean("volume")).toLocaleString(),
                        " / 5 min",
                        "Mean observed vehicle count",
                      ],
                      [
                        CloudSun,
                        "Particulate matter",
                        mean("pm25").toFixed(1),
                        "µg/m³",
                        "PM2.5 · synthetic observations",
                      ],
                      [
                        TriangleAlert,
                        "Open incidents",
                        String(data.incidents.length),
                        "",
                        "Awaiting operator review",
                      ],
                    ].map(([Icon, label, value, unit, note]) => {
                      const I = Icon as typeof Gauge;
                      return (
                        <div className="stat" key={String(label)}>
                          <div className="stat-label">
                            {String(label)}
                            <I size={18} />
                          </div>
                          <div className="stat-value">
                            {String(value)}
                            <small>{String(unit)}</small>
                          </div>
                          <div className="stat-note">
                            <span className="mini-dot" />
                            {String(note)}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                  <div className="overview-grid">
                    <section className="panel map-panel">
                      <div className="panel-heading">
                        <div>
                          <h2>City network</h2>
                          <p>
                            12 connected intersections · synthetic geography
                          </p>
                        </div>
                        <span className="tag">
                          <span className="live-dot" /> OBSERVATIONS
                        </span>
                      </div>
                      <div className="city-map">
                        <svg
                          viewBox="0 0 100 100"
                          preserveAspectRatio="none"
                          aria-hidden="true"
                        >
                          <defs>
                            <pattern
                              id="grid"
                              width="8"
                              height="8"
                              patternUnits="userSpaceOnUse"
                            >
                              <path
                                d="M 8 0 L 0 0 0 8"
                                fill="none"
                                stroke="#203348"
                                strokeWidth=".3"
                              />
                            </pattern>
                          </defs>
                          <rect width="100" height="100" fill="url(#grid)" />
                          <path
                            d="M88 -10 Q65 40 92 65 T80 110"
                            fill="none"
                            stroke="#163e53"
                            strokeWidth="12"
                          />
                          {[18, 48, 78].map((y) => (
                            <path
                              key={y}
                              d={`M0 ${y} H100`}
                              stroke="#304658"
                              strokeWidth="2"
                            />
                          ))}
                          {[15, 38, 61, 84].map((x) => (
                            <path
                              key={x}
                              d={`M${x} 0 V100`}
                              stroke="#304658"
                              strokeWidth="1.5"
                            />
                          ))}
                          {[18, 48, 78].map((y, i) => (
                            <path
                              key={y}
                              d={`M15 ${y} H84`}
                              stroke={i === 1 ? "#e6ac62" : "#4fcab3"}
                              strokeWidth=".65"
                              strokeDasharray={i === 1 ? "2 1" : undefined}
                            />
                          ))}
                          <path
                            d="M15 18 V78"
                            stroke="#4fcab3"
                            strokeWidth=".65"
                          />
                        </svg>
                        <span className="map-district d1">
                          CENTRAL DISTRICT
                        </span>
                        <span className="map-district d2">RIVERFRONT</span>
                        {filtered.map((s) => (
                          <button
                            key={s.id}
                            style={{ left: s.x + "%", top: s.y + "%" }}
                            className={`map-node ${s.id === sensor ? "selected" : ""} ${s.congestion > 60 ? "amber" : ""}`}
                            onClick={() => setSensor(s.id)}
                            aria-label={`Inspect ${s.name}`}
                            title={`${s.name}: ${s.congestion}% congestion`}
                          >
                            <span />
                            <small>{s.name}</small>
                          </button>
                        ))}
                        <div className="map-legend">
                          <span>
                            <i />
                            Free flow
                          </span>
                          <span>
                            <i className="amber" />
                            Moderate
                          </span>
                          <span>
                            <i className="red" />
                            Heavy
                          </span>
                        </div>
                        <span className="map-compass">N ↑</span>
                      </div>
                      <div className="map-footer">
                        <MapPin size={15} />
                        <strong>{current?.name}</strong>
                        <span>{current?.speed.toFixed(1)} km/h</span>
                        <span>{current?.congestion}% congestion</span>
                        <button onClick={() => navigate("Digital twin")}>
                          Open digital twin <ArrowUpRight size={14} />
                        </button>
                      </div>
                    </section>
                    <section className="panel insights">
                      <div className="panel-heading">
                        <div>
                          <h2>Intelligence feed</h2>
                          <p>Evidence behind the next action</p>
                        </div>
                        <Zap size={18} />
                      </div>
                      <article>
                        <span className="insight-icon">
                          <Activity size={18} />
                        </span>
                        <span className="eyebrow">TRAFFIC OUTLOOK</span>
                        <h3>
                          {prediction
                            ? `${Math.round(prediction.forecasts[0].value)} vehicles expected`
                            : "Forecast loading"}
                        </h3>
                        <p>
                          Next 15 minutes at {current?.name}. Model:{" "}
                          {prediction?.model}.
                        </p>
                        <button onClick={() => navigate("Traffic prediction")}>
                          Inspect forecast <ChevronRight size={14} />
                        </button>
                      </article>
                      <article>
                        <span className="insight-icon amber-text">
                          <Layers size={18} />
                        </span>
                        <span className="eyebrow">TEST BEFORE YOU ACT</span>
                        <h3>Explore an adaptive signal plan</h3>
                        <p>
                          Compare waiting time and throughput with a fixed-time
                          baseline. All changes stay in simulation.
                        </p>
                        <button onClick={() => navigate("Scenarios")}>
                          Run a scenario <ChevronRight size={14} />
                        </button>
                      </article>
                      <div className="feed-foot">
                        <ShieldCheck size={15} /> Recommendations require human
                        review
                      </div>
                    </section>
                  </div>
                  <div className="bottom-grid">
                    <section className="panel">
                      <div className="panel-heading">
                        <div>
                          <h2>
                            {page === "Air quality"
                              ? "Air quality trend"
                              : "Traffic pulse"}
                          </h2>
                          <p>{current?.name} · five-minute observations</p>
                        </div>
                        <span className="tag">LAST 24 HOURS</span>
                      </div>
                      <Chart
                        labels={lineLabels}
                        series={
                          page === "Air quality"
                            ? [
                                {
                                  name: "PM2.5 (µg/m³)",
                                  data: history.map((r) => r.pm25),
                                  color: "#9a9af9",
                                },
                              ]
                            : [
                                {
                                  name: "Volume / 5 min",
                                  data: history.map((r) => r.volume),
                                  color: "#56d6bf",
                                },
                                {
                                  name: "Speed (km/h)",
                                  data: history.map((r) => r.speed),
                                  color: "#8299ee",
                                },
                              ]
                        }
                      />
                    </section>
                    <section className="panel">
                      <div className="panel-heading">
                        <div>
                          <h2>Network watch</h2>
                          <p>Selected district intersections</p>
                        </div>
                        <span className="muted">{filtered.length} sensors</span>
                      </div>
                      <div className="watch-list">
                        {filtered.slice(0, 5).map((s) => (
                          <button key={s.id} onClick={() => setSensor(s.id)}>
                            <span className="sensor-icon">
                              <Radio size={16} />
                            </span>
                            <span>
                              <strong>{s.name}</strong>
                              <small>
                                {s.district} · {s.id}
                              </small>
                            </span>
                            <span
                              className={
                                s.congestion > 60 ? "pill amber-text" : "pill"
                              }
                            >
                              {s.congestion}%
                            </span>
                            <ChevronRight size={14} />
                          </button>
                        ))}
                      </div>
                    </section>
                  </div>
                  {page === "Live traffic" && (
                    <Button
                      disabled={busy}
                      onClick={() =>
                        action(
                          () => api("/synthetic/advance", "POST"),
                          "Advanced synthetic data by one hour",
                        )
                      }
                    >
                      <Play size={16} /> Advance synthetic stream
                    </Button>
                  )}
                  {page === "Historical analytics" && (
                    <Table
                      rows={history
                        .slice(-50)
                        .map((r) => ({
                          ...r,
                          time: new Date(r.timestamp * 1000).toLocaleString(),
                        }))}
                    />
                  )}
                </>
              )}
              {["Traffic prediction", "Model monitoring"].includes(page) && (
                <section className="panel padded">
                  <h2>{current?.name} · Forecast horizons</h2>
                  <p className="muted">
                    {prediction?.model} · Intervals are estimates, not
                    operational guarantees.
                  </p>
                  <div className="stats three">
                    {prediction?.forecasts.map((f) => (
                      <div className="stat" key={f.horizon}>
                        <span className="eyebrow">
                          NEXT {f.horizon} MINUTES
                        </span>
                        <div className="stat-value">
                          {f.value.toFixed(1)}
                          <small>vehicles</small>
                        </div>
                        <p>
                          Range {f.lower.toFixed(1)}–{f.upper.toFixed(1)}
                        </p>
                        <details>
                          <summary>Explain prediction</summary>
                          {Object.entries(f.explanation).map(([k, v]) => (
                            <p key={k}>
                              {k}: {v.toFixed(2)}
                            </p>
                          ))}
                        </details>
                      </div>
                    ))}
                  </div>
                  <p>
                    Drift score:{" "}
                    {prediction?.drift_z?.toFixed(2) ??
                      "Train and promote a model to establish a reference"}{" "}
                    {prediction?.drift_alert
                      ? "— drift alert: review recent data"
                      : ""}
                  </p>
                  <Chart
                    labels={lineLabels}
                    series={[
                      {
                        name: "Observed volume",
                        data: history.map((r) => r.volume),
                        color: "#56d6bf",
                      },
                    ]}
                  />
                </section>
              )}
              {page === "Digital twin" && (
                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h2>City digital twin</h2>
                      <p>Synthetic network · drag to orbit · scroll to zoom</p>
                    </div>
                    <Button
                      variant="outline"
                      onClick={() => setThreeD(!threeD)}
                    >
                      {threeD ? "Switch to 2D" : "Switch to 3D"}
                    </Button>
                  </div>
                  <Twin threeD={threeD} onSelect={select} phase={phase} />
                  <div className="padded">
                    <label>
                      Animation time offset (synthetic vehicles)
                      <input
                        type="range"
                        min="0"
                        max="120"
                        value={phase}
                        onChange={(e) => setPhase(Number(e.target.value))}
                      />
                    </label>
                    <p>
                      {current?.name}: {current?.speed.toFixed(1)} km/h ·{" "}
                      {current?.volume} vehicles. Animation is illustrative and
                      is not recorded trajectory playback.
                    </p>
                  </div>
                </section>
              )}
              {page === "Scenarios" && (
                <section className="panel padded">
                  <h2>Compare traffic strategies</h2>
                  <p className="muted">
                    Seeded queue-network simulation · fixed-time vs adaptive
                    signals
                  </p>
                  <form
                    className="inline-form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      action(
                        async () =>
                          setSim(
                            await api("/simulate", "POST", {
                              demand: Number(f.get("demand")),
                              seed: Number(f.get("seed")),
                              closure: f.has("closure"),
                              weather: f.has("weather"),
                              emergency: f.has("emergency"),
                            }),
                          ),
                        "Simulation completed",
                      );
                    }}
                  >
                    <label>
                      Demand multiplier
                      <input
                        name="demand"
                        type="number"
                        step=".1"
                        min=".1"
                        max="3"
                        defaultValue="1"
                      />
                    </label>
                    <label>
                      Random seed
                      <input name="seed" type="number" defaultValue="42" />
                    </label>
                    {["closure", "weather", "emergency"].map((k) => (
                      <label className="check" key={k}>
                        <input type="checkbox" name={k} />
                        {k}
                      </label>
                    ))}
                    <Button disabled={busy}>
                      <Play size={16} />
                      {busy ? "Computing…" : "Run comparison"}
                    </Button>
                  </form>
                  {sim && (
                    <>
                      <div className="stats three">
                        {(["fixed", "adaptive"] as const).map((k) => (
                          <div className="stat" key={k}>
                            <h3>
                              {k === "fixed"
                                ? "Fixed-time baseline"
                                : "Adaptive controller"}
                            </h3>
                            <div className="stat-value">
                              {sim[k].mean_queue}
                              <small>mean queue</small>
                            </div>
                            <p>{sim[k].throughput} vehicles discharged</p>
                          </div>
                        ))}
                        <div className="stat">
                          <h3>Waiting-time change</h3>
                          <div className="stat-value">
                            {sim.improvement_pct}%
                          </div>
                          <p>Reduction relative to fixed-time</p>
                        </div>
                      </div>
                      <Chart
                        labels={sim.fixed.history.map((r) => String(r.step))}
                        series={[
                          {
                            name: "Fixed-time queue",
                            data: sim.fixed.history.map((r) => r.queue),
                            color: "#eda967",
                          },
                          {
                            name: "Adaptive queue",
                            data: sim.adaptive.history.map((r) => r.queue),
                            color: "#56d6bf",
                          },
                        ]}
                      />
                    </>
                  )}
                  <Button
                    variant="outline"
                    onClick={() =>
                      action(async () => {
                        const r = await api("/route");
                        setResult(r);
                      }, "Route computed")
                    }
                  >
                    Calculate emergency route
                  </Button>
                </section>
              )}
              {["Training center", "Model comparison"].includes(page) && (
                <section className="panel padded">
                  <div className="panel-heading">
                    <div>
                      <h2>Model registry</h2>
                      <p>
                        Temporal splits · purged boundaries · held-out test
                        metrics
                      </p>
                    </div>
                    <Button
                      disabled={busy}
                      onClick={() =>
                        action(
                          () => api("/models/train", "POST"),
                          "Training complete. Candidate awaits administrator promotion.",
                        )
                      }
                    >
                      <FlaskConical size={16} />
                      {busy ? "Training…" : "Train traffic model"}
                    </Button>
                  </div>
                  <p className="muted">
                    CPU ridge regression is implemented. Deep learning models
                    are research extensions; no untrained accuracy is presented.
                  </p>
                  {!data.models.length && (
                    <div className="empty">
                      <FlaskConical size={32} />
                      <h3>Your first experiment starts here</h3>
                      <p>
                        Train on the seeded observations to compare 15, 30 and
                        60 minute forecasts.
                      </p>
                    </div>
                  )}
                  {data.models.map((m) => (
                    <article className="model-row" key={m.id}>
                      <div>
                        <h3>
                          {m.id} <span className="tag">{m.status}</span>
                        </h3>
                        <Table
                          rows={Object.entries(JSON.parse(m.metrics)).map(
                            ([h, v]) => ({
                              horizon: h + " min",
                              ...(v as object),
                            }),
                          )}
                        />
                      </div>
                      {m.status !== "production" && (
                        <Button
                          variant="outline"
                          disabled={busy || user.role !== "administrator"}
                          onClick={() =>
                            action(
                              () => api(`/models/${m.id}/promote`, "POST"),
                              "Model promoted",
                            )
                          }
                        >
                          {m.status === "archived"
                            ? "Roll back to this model"
                            : "Approve & promote"}
                        </Button>
                      )}
                    </article>
                  ))}
                  <Button
                    variant="outline"
                    disabled={busy}
                    onClick={() =>
                      action(
                        () => api("/models/train?target=pm25", "POST"),
                        "Air quality candidate trained",
                      )
                    }
                  >
                    Train air quality model
                  </Button>
                </section>
              )}
              {["Incidents", "Infrastructure"].includes(page) && (
                <section className="panel padded">
                  <h2>
                    {page === "Infrastructure"
                      ? "Infrastructure inspection register"
                      : "Incident operations"}
                  </h2>
                  <p className="muted">
                    Operator-reported observations. Automated road damage
                    classification requires a validated model.
                  </p>
                  <form
                    className="inline-form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      action(async () => {
                        await api("/incidents", "POST", {
                          title: f.get("title"),
                          severity: f.get("severity"),
                          sensor_id: sensor,
                        });
                        setRecords(await api("/incidents"));
                      }, "Incident recorded");
                    }}
                  >
                    <label>
                      Observation
                      <input
                        name="title"
                        required
                        minLength={3}
                        maxLength={200}
                        placeholder="Describe the issue"
                      />
                    </label>
                    <label>
                      Severity
                      <select name="severity">
                        <option>low</option>
                        <option>medium</option>
                        <option>high</option>
                      </select>
                    </label>
                    <Button disabled={busy}>
                      <Plus size={16} /> Report incident
                    </Button>
                  </form>
                  {records.length === 0 ? (
                    <div className="empty">
                      No incidents recorded. Add an observation above.
                    </div>
                  ) : (
                    records.map((r) => (
                      <div className="record" key={String(r.id)}>
                        <span>
                          <strong>{String(r.title)}</strong>
                          <small>
                            {String(r.sensor_id)} · {String(r.severity)} ·{" "}
                            {String(r.status)}
                          </small>
                        </span>
                        {r.status !== "resolved" && (
                          <Button
                            variant="outline"
                            onClick={() =>
                              action(async () => {
                                await api(`/incidents/${r.id}/resolve`, "POST");
                                setRecords(await api("/incidents"));
                              }, "Incident resolved")
                            }
                          >
                            Resolve
                          </Button>
                        )}
                      </div>
                    ))
                  )}
                </section>
              )}
              {page === "Cameras" && (
                <section className="panel padded">
                  <h2>Camera sources</h2>
                  <p className="muted">
                    Register synthetic sources or analyze a local recording. Raw
                    frames are discarded.
                  </p>
                  <form
                    className="inline-form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      action(async () => {
                        await api("/cameras", "POST", {
                          name: f.get("name"),
                          sensor_id: sensor,
                          source: "synthetic",
                        });
                        setRecords(await api("/cameras"));
                      }, "Camera registered");
                    }}
                  >
                    <label>
                      Camera name
                      <input
                        name="name"
                        required
                        minLength={3}
                        placeholder="Central approach"
                      />
                    </label>
                    <Button disabled={busy}>Register synthetic camera</Button>
                  </form>
                  {records.map((r) => (
                    <div className="record" key={String(r.id)}>
                      <span>
                        <strong>{String(r.name)}</strong>
                        <small>
                          {String(r.sensor_id)} ·{" "}
                          {r.enabled ? "Enabled" : "Paused"}
                        </small>
                      </span>
                      <Button
                        variant="outline"
                        onClick={() =>
                          action(async () => {
                            await api(`/cameras/${r.id}/toggle`, "POST");
                            setRecords(await api("/cameras"));
                          })
                        }
                      >
                        {r.enabled ? "Pause" : "Enable"}
                      </Button>
                    </div>
                  ))}
                  <form
                    className="upload"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      action(async () => {
                        const r = await api("/vision/analyze", "POST", f);
                        setResult(r);
                      }, "Video analyzed; aggregate results are shown below");
                    }}
                  >
                    <label>
                      Analyze video (20 MB maximum)
                      <input
                        name="file"
                        type="file"
                        accept="video/mp4,video/webm,video/quicktime,video/x-msvideo"
                        required
                      />
                    </label>
                    <Button disabled={busy}>Analyze motion</Button>
                    <p className="muted">
                      CPU background subtraction and centroid tracking. Motion
                      tracks are not semantic vehicle detections.
                    </p>
                  </form>
                </section>
              )}
              {page === "Reports" && (
                <section className="panel padded">
                  <h2>Export your research</h2>
                  <p>
                    Download up to 2,016 observations for {current?.name}.
                    Synthetic-data indicators are preserved.
                  </p>
                  <div className="report-options">
                    {["csv", "json", "pdf"].map((fmt) => (
                      <a
                        className="report-card"
                        key={fmt}
                        href={`/api/export/${fmt}?sensor_id=${sensor}`}
                      >
                        <ArrowDownToLine size={26} />
                        <h3>{fmt.toUpperCase()}</h3>
                        <p>
                          {fmt === "pdf"
                            ? "A readable observation report"
                            : fmt === "csv"
                              ? "Analysis-ready tabular data"
                              : "Structured event records"}
                        </p>
                        <span>
                          Download <ArrowUpRight size={15} />
                        </span>
                      </a>
                    ))}
                  </div>
                </section>
              )}
              {page === "Administration" && (
                <section className="panel padded">
                  <h2>Workspace administration</h2>
                  <form
                    className="inline-form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      action(async () => {
                        await api(
                          "/admin/users",
                          "POST",
                          Object.fromEntries(f),
                        );
                        setRecords(await api("/admin/users"));
                      }, "User created");
                    }}
                  >
                    <label>
                      Username
                      <input name="username" required minLength={3} />
                    </label>
                    <label>
                      Password
                      <input
                        name="password"
                        type="password"
                        required
                        minLength={12}
                      />
                    </label>
                    <label>
                      Role
                      <select name="role">
                        {["viewer", "operator", "analyst", "administrator"].map(
                          (r) => (
                            <option key={r}>{r}</option>
                          ),
                        )}
                      </select>
                    </label>
                    <Button disabled={busy}>Create user</Button>
                  </form>
                  <Table rows={records} />
                  <h3>Alert preferences</h3>
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={prefs.notifications}
                      onChange={(e) =>
                        setPrefs({ ...prefs, notifications: e.target.checked })
                      }
                    />{" "}
                    Enable congestion alerts
                  </label>
                  <label>
                    Congestion threshold (%)
                    <input
                      type="number"
                      min="0"
                      max="100"
                      value={prefs.congestion_threshold}
                      onChange={(e) =>
                        setPrefs({
                          ...prefs,
                          congestion_threshold: Number(e.target.value),
                        })
                      }
                    />
                  </label>
                  <Button
                    onClick={() =>
                      action(() => api("/preferences", "PUT", prefs))
                    }
                  >
                    Save preferences
                  </Button>
                </section>
              )}
              {page === "Audit logs" && (
                <section className="panel padded">
                  <h2>Audit trail</h2>
                  <p className="muted">
                    Most recent 500 actions · administrator and analyst access
                  </p>
                  <Table rows={records} />
                </section>
              )}
              {page === "System health" && (
                <section className="panel padded">
                  <h2>Runtime health</h2>
                  <Table rows={records} />
                  <div className="stats three">
                    <div className="stat">
                      <h3>Event store</h3>
                      <div className="stat-value">
                        {data.events.toLocaleString()}
                      </div>
                      <p>Persisted observations · SQLite WAL</p>
                    </div>
                    <div className="stat">
                      <h3>Model registry</h3>
                      <div className="stat-value">{data.models.length}</div>
                      <p>Versioned experiments</p>
                    </div>
                    <div className="stat">
                      <h3>Local mode</h3>
                      <div className="stat-value">CPU</div>
                      <p>Optional services are not running</p>
                    </div>
                  </div>
                  <Button
                    variant="outline"
                    onClick={() =>
                      action(
                        () => api("/admin/replay", "POST"),
                        "Dead-letter replay completed",
                      )
                    }
                  >
                    Replay dead-letter events
                  </Button>
                </section>
              )}
            </>
          )}
          {result !== null && (
            <section className="panel padded">
              <h2>Action result</h2>
              <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>
                {JSON.stringify(result, null, 2)}
              </pre>
            </section>
          )}
          <footer className="footer">
            <span>
              <span className="live-dot" /> NeuralCity Research Platform
            </span>
            <span>
              {data?.last_timestamp
                ? "Latest observation: " +
                  new Date(data.last_timestamp * 1000).toLocaleString()
                : "Connecting…"}{" "}
              · v0.1
            </span>
          </footer>
        </div>
      </main>
    </div>
  );
}
function Table({ rows }: { rows: Record<string, unknown>[] }) {
  if (!rows.length) return <p className="muted">No records yet.</p>;
  const keys = Object.keys(rows[0]);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {keys.map((k) => (
              <th key={k}>{k.replaceAll("_", " ")}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {keys.map((k) => (
                <td key={k}>
                  {typeof row[k] === "number" && !Number.isInteger(row[k])
                    ? (row[k] as number).toFixed(3)
                    : String(row[k] ?? "—")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
