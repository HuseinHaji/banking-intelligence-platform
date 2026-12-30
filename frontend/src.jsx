import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowUpRight,
  ArrowRight,
  RotateCcw,
  MoveHorizontal,
  Menu,
  X,
  Box,
  Search,
  Database,
  Layers,
  ChartColumn,
  Monitor,
  Download,
} from "lucide-react";
import "@fontsource-variable/dm-sans/index.css";
import "@fontsource/instrument-serif/latin-400.css";
import "@fontsource/instrument-serif/latin-400-italic.css";
import "./style.css";

const pages = [
  "Overview",
  "Sector",
  "Banks",
  "Landscape",
  "Research",
  "Architecture",
];
const populations = [
  "Insured candidates",
  "All reporters",
  "Uninsured",
  "Foreign branches",
];
const ratios = [
  "Return on assets",
  "Return on equity",
  "Net interest margin",
  "Noncurrent loan share",
  "Net loans / deposits",
  "CET1 ratio",
];
const bands = ["Under $1B", "$1B – <$10B", "$10B – <$100B", "$100B+"];
const repo = "https://github.com/HuseinHaji/banking-intelligence-platform";
const source = "https://banks.data.fdic.gov/bankfind-suite/";
const fmt = (x, n = 2) =>
  x == null
    ? "—"
    : Number(x).toLocaleString("en-US", {
        minimumFractionDigits: n,
        maximumFractionDigits: n,
      });
const pct = (x) => (x == null ? "—" : fmt(x) + "%");
const money = (x) =>
  x == null
    ? "—"
    : Math.abs(x) >= 1e9
      ? "$" + fmt(x / 1e9) + "T"
      : Math.abs(x) >= 1e6
        ? "$" + fmt(x / 1e6) + "B"
        : "$" + fmt(x / 1000) + "M";
const q = (t) => 2015 + Math.floor(t / 4) + " Q" + ((t % 4) + 1);
const ticks = Array.from({ length: 47 }, (_, i) => i);
function useFile(path) {
  const [result, set] = useState({});
  useEffect(() => {
    let active = true;
    fetch(import.meta.env.BASE_URL + "data/" + path + ".json")
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then((data) => active && set({ path, data }))
      .catch(() => active && set({ path, error: true }));
    return () => {
      active = false;
    };
  }, [path]);
  return result.path === path ? result : {};
}
function Select({ label, items, value, change }) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => change(+e.target.value)}>
        {items.map((v, i) => (
          <option key={i} value={i}>
            {v}
          </option>
        ))}
      </select>
    </label>
  );
}
function Table({ heads, rows }) {
  return (
    <div className="scroll" tabIndex={0}>
      <table>
        <thead>
          <tr>
            {heads.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function City({ rows, names, full = false }) {
  const [rotation, rotate] = useState(36),
    [selected, pick] = useState(0);
  const drag = useRef(null);
  const a = (rotation * Math.PI) / 180,
    c = Math.cos(a),
    s = Math.sin(a);
  const side = Math.ceil(Math.sqrt(rows.length));
  const cells = Array.from({ length: side * side }, (_, i) => {
    const x = (i % side) - (side - 1) / 2,
      y = Math.floor(i / side) - (side - 1) / 2;
    return { x, y, d: Math.hypot(x, y) + 0.95 * Math.sin(13 * x + 5 * y) };
  }).sort((a, b) => a.d - b.d);
  // Orthographic camera: sort back to front and scale height separately from the footprint.
  const towers = rows
    .map(([id, value], i) => {
      const { x, y } = cells[i],
        z = x * s + y * c;
      return {
        id,
        value,
        i,
        z,
        x: 340 + (x * c - y * s) * 28,
        y: 307 + z * 11,
        h: 235 * Math.sqrt(value / rows[0][1]),
      };
    })
    .sort((a, b) => a.z - b.z);
  const current = rows[selected] || rows[0];
  if (!current) return <p>No reported balances.</p>;
  const dx = 11 * c,
    dy = 11 * s;
  const edge = (x, y) => x + "," + y * 0.39;
  return (
    <div className="city">
      <svg
        viewBox="0 0 680 465"
        aria-label="Rotatable ranking of banks by assets"
        role="img"
        onPointerDown={(e) => {
          drag.current = [e.clientX, rotation];
        }}
        onPointerMove={(e) => {
          if (drag.current && e.buttons)
            rotate(
              Math.min(
                78,
                Math.max(
                  12,
                  Math.round(
                    drag.current[1] + (e.clientX - drag.current[0]) / 3,
                  ),
                ),
              ),
            );
        }}
        onPointerLeave={() => (drag.current = null)}
        onPointerUp={() => (drag.current = null)}
      >
        <defs>
          <pattern
            id="grid"
            width="48"
            height="19"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M0 0L48 19M0 19L48 0"
              stroke="#6980b2"
              strokeWidth=".55"
              fill="none"
            />
          </pattern>
          <radialGradient id="fade">
            <stop stopColor="white" />
            <stop offset="1" stopColor="white" stopOpacity="0" />
          </radialGradient>
          <mask id="f">
            <ellipse cx="340" cy="290" rx="340" ry="180" fill="url(#fade)" />
          </mask>
          <pattern
            id="stripes"
            width="5"
            height="5"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M0 0H5"
              stroke="white"
              strokeOpacity=".44"
              strokeWidth="1.1"
            />
          </pattern>
        </defs>
        <rect width="680" height="465" fill="url(#grid)" mask="url(#f)" />
        {towers.map(({ id, value, i, x, y, h }) => {
          const u = edge(dx + dy, dy - dx),
            v = edge(dx - dy, dy + dx),
            w = edge(-dx - dy, dx - dy),
            b = edge(-dx + dy, -dy - dx);
          const tint = i < 10 ? 0 : i < 50 ? 1 : i < 120 ? 2 : 3;
          const face = (start, end, color) => (
            <path
              d={
                "M" +
                start +
                "L" +
                end +
                "v-" +
                h +
                "L" +
                start.split(",")[0] +
                "," +
                (+start.split(",")[1] - h) +
                "Z"
              }
              fill={color}
            />
          );
          return (
            <g
              key={id}
              transform={"translate(" + x + " " + y + ")"}
              onClick={() => pick(i)}
              stroke="#f4f8ff"
              strokeWidth=".55"
            >
              {face(w, v, ["#225dff", "#397bfc", "#729ffe", "#acc8fa"][tint])}
              {face(v, u, ["#092fa2", "#174dca", "#3972d6", "#6b9bdf"][tint])}
              {face(w, v, "url(#stripes)")}
              {face(v, u, "url(#stripes)")}
              <polygon
                transform={"translate(0 " + -h + ")"}
                points={[u, v, w, b].join(" ")}
                fill={selected === i ? "#ff9b46" : "#d5e7ff"}
              />
            </g>
          );
        })}
      </svg>
      <div className="citybar">
        <MoveHorizontal size={17} />
        <input
          aria-valuetext={rotation + " degrees"}
          aria-label="Rotate landscape"
          type="range"
          min="12"
          max="78"
          value={rotation}
          onChange={(e) => rotate(+e.target.value)}
        />
        <button aria-label="Reset rotation" onClick={() => rotate(36)}>
          <RotateCcw size={15} />
        </button>
        <span>
          #{rows.indexOf(current) + 1} · {money(current[1])}
        </span>
      </div>
      <a className="banklink" href={"#Banks/" + current[0]}>
        {names[current[0]]} ↗
      </a>
      {full && (
        <label>
          Highlight asset rank
          <input
            aria-valuetext={names[current[0]] + " " + money(current[1])}
            aria-label="Asset rank"
            type="range"
            min="1"
            max={rows.length}
            value={selected + 1}
            onChange={(e) => pick(e.target.value - 1)}
          />
        </label>
      )}
    </div>
  );
}

function Trend({ title, values, compare, unit = pct, start = 0 }) {
  const [hover, set] = useState(null);
  const all = [...values, ...(compare || [])].filter((x) => x != null);
  if (!all.length) return <p>{title} · No observations</p>;
  const lo = Math.min(...all),
    hi = Math.max(...all);
  const x = (i) =>
    values.length === 1 ? 300 : 10 + (580 * i) / (values.length - 1);
  const y = (v) => 168 - (145 * (v - lo)) / (hi - lo || 1);
  const index =
    hover == null ? values.length - 1 : Math.min(hover, values.length - 1);
  function series(data, color) {
    return (
      <g stroke={color} fill={color}>
        <path
          d={data
            .map((v, i) =>
              v == null
                ? ""
                : (data[i - 1] == null ? "M" : "L") + x(i) + " " + y(v),
            )
            .join(" ")}
          strokeWidth="3"
          fill="none"
        />
        {data.map(
          (v, i) =>
            v != null && (
              <circle key={i} cx={x(i)} cy={y(v)} r={index === i ? 6 : 2} />
            ),
        )}
      </g>
    );
  }
  return (
    <article>
      <h3>{title}</h3>
      <div className="read">
        {q(start + index)} <strong>{unit(values[index])}</strong>{" "}
        {compare && <span>Peer median {unit(compare[index])}</span>}
      </div>
      <div className="limits">
        Range　{unit(lo)} – {unit(hi)}
      </div>
      <svg
        className="trend"
        viewBox="0 0 600 190"
        onPointerLeave={() => set(null)}
        onPointerMove={(e) => {
          const r = e.currentTarget.getBoundingClientRect();
          set(
            Math.max(
              0,
              Math.round(
                ((e.clientX - r.left) / r.width) * (values.length - 1),
              ),
            ),
          );
        }}
      >
        {[23, 95, 168].map((h) => (
          <path key={h} d={"M10 " + h + "H590"} stroke="#d7dbe3" />
        ))}
        <path
          d={"M" + x(index) + " 0V185"}
          stroke="#8995ae"
          strokeDasharray="4 5"
        />
        {compare && series(compare, "#a25520")}
        {series(values, "#2255ed")}
      </svg>
      <div className="axis">
        {q(start)}
        <input
          aria-valuetext={q(start + index) + " " + unit(values[index])}
          aria-label={"Inspect " + title}
          type="range"
          min="0"
          max={values.length - 1}
          value={index}
          onChange={(e) => set(+e.target.value)}
        />
        {q(start + values.length - 1)}
      </div>
    </article>
  );
}
function Banks({ names, id }) {
  const [query, search] = useState(""),
    [ratio, choose] = useState(0),
    [all, scope] = useState(0),
    [metric, metricSet] = useState(0);
  const { data, error } = useFile("banks-" + (id % 128));
  const bank = data?.[id];
  const hits = query.trim()
    ? Object.entries(names)
        .filter(([i, n]) =>
          (i + " " + n).toLowerCase().includes(query.trim().toLowerCase()),
        )
        .slice(0, 12)
    : [];
  const latest = bank && Math.max(...Object.keys(bank));
  const moneyNames = ["Assets", "Deposits", "Net loans", "Equity"];
  return (
    <>
      <h1>Bank explorer</h1>
      <label className="search">
        <Search size={20} />
        <input
          aria-label="Bank name or certificate"
          placeholder="Search bank name or certificate"
          value={query}
          onChange={(e) => search(e.target.value)}
        />
      </label>
      {query && (
        <div className="results">
          {hits.length
            ? hits.map(([k, n]) => (
                <a key={k} href={"#Banks/" + k} onClick={() => search("")}>
                  {n} · {k}
                </a>
              ))
            : "No matching certificate"}
        </div>
      )}
      {!bank ? (
        <p>{error || data ? "History unavailable" : "Loading history…"}</p>
      ) : (
        <>
          <h2>{names[id]}</h2>
          <p>
            FDIC {id} · {Object.keys(bank).length} reports · Latest {q(latest)}{" "}
            · {bands[bank[latest].b - 1]}. Directory names may differ
            historically.
          </p>
          <div className="controls">
            <Select
              label="Balance sheet"
              items={moneyNames}
              value={metric}
              change={metricSet}
            />
            <Select
              label="Ratio"
              items={ratios}
              value={ratio}
              change={choose}
            />
            <Select
              label="Peers"
              items={["Same population", "All reporters"]}
              value={all}
              change={scope}
            />
          </div>
          <div className="two">
            <Trend
              title={moneyNames[metric]}
              values={ticks.map((t) => bank[t]?.v[metric])}
              unit={money}
            />
            <Trend
              title={ratios[ratio]}
              values={ticks.map((t) => bank[t]?.v[4 + ratio])}
              compare={ticks.map((t) => bank[t]?.[all ? "all" : "own"][ratio])}
            />
          </div>
          <p>
            Peers exclude this certificate and use its asset band and population
            at each quarter. The all-reporters option keeps the size match.
            Brown shows the median of known peer values.
          </p>
          <Table
            heads={[
              "Quarter",
              "Population",
              ...moneyNames.map((m) => m + " ($000)"),
              ratios[ratio],
              "Peer median",
            ]}
            rows={ticks
              .map((t) => [
                q(t),
                populations[bank[t]?.p] || "—",
                ...moneyNames.map((_, j) => fmt(bank[t]?.v[j], 0)),
                pct(bank[t]?.v[ratio + 4]),
                pct(bank[t]?.[all ? "all" : "own"][ratio]),
              ])
              .reverse()}
          />
        </>
      )}
    </>
  );
}

function Research({ data }) {
  const [k, set] = useState(0.1);
  const rows = data.capacity.filter(
    (r) => r.period === "reserved" && +r.k === k,
  );
  const r = rows.find((x) => x.model === "boost_compact");
  const labels = {
    boost_compact: "Compact boosting",
    logit_compact: "Logistic regression",
    rule_compact: "Rule",
    prevalence_compact: "Prevalence",
  };
  return (
    <>
      <h1>Research evidence</h1>
      <p className="lead">
        Can quarterly reports help prioritize reviews before profitability and
        credit quality deteriorate together?
      </p>
      <p>
        <b>Retrospective research only.</b> Unsuitable for operational bank
        failure or default decisions. Frozen release 6.3.1 · dataset 6.2b.1.
      </p>
      <p>
        The event requires ROA to fall and noncurrent loan share to rise by at
        least 0.25 percentage points each, at the exact next quarter for the
        same certificate. Missing comparisons remain unknown.
      </p>
      <div className="controls">
        Quarterly review capacity{" "}
        {[0.01, 0.05, 0.1, 0.2].map((n) => (
          <button key={n} onClick={() => set(n)} aria-pressed={k === n}>
            {n * 100}%
          </button>
        ))}
      </div>
      <Stats
        items={[
          ["Allocated reviews", fmt(r.reviews, 0)],
          ["Known precision", pct(100 * r.precision)],
          ["Confirmed yield", pct(100 * r.confirmed_yield)],
          ["Lift", fmt(r.lift) + "×"],
        ]}
      />
      <p>
        {r.hits * 1} confirmed events · {r.false_alerts} known negatives ·{" "}
        {r.unknown} unknown in the queue. Precision excludes unknowns. Yield
        uses every review. Lift divides precision by observed prevalence.
      </p>
      <Table
        heads={["Reserved ranking", "Hits", "Precision", "Recall", "Lift"]}
        rows={rows.map((v) => [
          labels[v.model],
          +v.hits,
          pct(100 * v.precision),
          pct(100 * v.recall),
          fmt(v.lift) + "×",
        ])}
      />
      <h2>Out-of-sample coverage</h2>
      <Table
        heads={[
          "Period",
          "Known",
          "Events",
          "Prevalence",
          "ROC-AUC",
          "Avg. precision",
          "Brier",
        ]}
        rows={data.models.map((v) => [
          v.period,
          fmt(v.n, 0),
          +v.events,
          pct(100 * v.prevalence),
          fmt(v.auc, 3),
          fmt(v.ap, 3),
          fmt(v.brier, 4),
        ])}
      />
      <p>
        {fmt(r.observable, 0)} known outcomes out of {fmt(r.eligible, 0)}{" "}
        eligible insured candidates across six reserved origins (2025 Q1 – 2026
        Q2). Validation covers 2023 Q1 – 2024 Q3. Repeated banks, incomplete
        reporting, later revisions and few independent quarters limit
        generalization. No joint events were observed among the largest banks.
      </p>
      <a href={repo + "/tree/main/docs/phase64"}>
        Read the frozen evaluation ↗
      </a>
    </>
  );
}
function Stats({ items }) {
  return (
    <div className="stats">
      {items.map(([name, v, series]) => (
        <div key={name}>
          <small>{name}</small>
          <div className="stat">
            {v}
            {series && (
              <svg viewBox="0 0 96 42" aria-hidden="true">
                <polyline
                  fill="none"
                  stroke="#2557dc"
                  strokeWidth="1.8"
                  points={series
                    .map(
                      (v, i) =>
                        2 +
                        i * 2 +
                        "," +
                        (39 -
                          (35 * (v - Math.min(...series))) /
                            (Math.max(...series) - Math.min(...series) || 1)),
                    )
                    .join(" ")}
                />
              </svg>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
function Architecture() {
  return (
    <>
      <h1>Data architecture</h1>
      {[
        [
          Download,
          "FDIC BankFind",
          "Python fetches paginated public filings and directory records, reconciles counts and retains revisions.",
        ],
        [
          Database,
          "PostgreSQL",
          "Raw observations feed staging tables. Historical financial records remain distinct from current directory names.",
        ],
        [
          Layers,
          "dbt warehouse",
          "Latest successful revisions form one record per certificate and quarter. Tests check uniqueness, coverage and relationships.",
        ],
        [
          ChartColumn,
          "Analysis",
          "Financial ratios and historical populations feed sector aggregates, peer comparisons and frozen retrospective research.",
        ],
        [
          Monitor,
          "Public frontend",
          "A build step reads the published FDIC extract and evaluation tables. Static JSON files serve the browser without credentials or database connections.",
        ],
      ].map(([Icon, title, body], i) => (
        <article key={title}>
          <Icon color="#2054de" />
          <h3>
            0{i + 1}　{title}
          </h3>
          {body}
        </article>
      ))}
      <h2>Macroeconomic context</h2>
      <p>
        External FRED series from the Federal Reserve Bank of St. Louis. This
        edition contains FDIC observations only.
      </p>
      {["FEDFUNDS", "UNRATE", "CPIAUCSL", "GDPC1", "T10Y2Y"].map((v, i) => (
        <p key={v}>
          <a href={"https://fred.stlouisfed.org/series/" + v}>
            {
              [
                "Federal funds rate · Federal Reserve Board",
                "Unemployment · BLS",
                "Consumer prices · BLS",
                "Real GDP · BEA",
                "Treasury spread · St. Louis Fed",
              ][i]
            }{" "}
            ↗
          </a>
        </p>
      ))}
    </>
  );
}
function App() {
  const [path, route] = useState(location.hash),
    [menu, toggle] = useState(false),
    [still, motion] = useState(localStorage.still === "true");
  const [p, pop] = useState(0),
    [t, date] = useState(46),
    [ratio, choose] = useState(0),
    [table, show] = useState(false);
  useEffect(() => {
    window.onhashchange = () => {
      route(location.hash);
      toggle(false);
      window.scrollTo(0, 0);
    };
  }, []);
  const [page, id] = path.slice(1).split("/"),
    index = Math.max(0, pages.indexOf(page));
  const db = useFile("overview"),
    directory = useFile("names");
  const home = index === 0,
    scope = home ? 0 : p,
    time = home ? 46 : t;
  const city = useFile("city-" + scope + "-" + time);
  if (db.error || directory.error)
    return <p>Snapshot unavailable. Check the exported data directory.</p>;
  if (!db.data || !directory.data) return <p>Loading FDIC reports…</p>;
  const names = directory.data,
    history = db.data.sector.filter((r) => r.p === scope).slice(0, time + 1),
    last = history.at(-1);
  const series = (f) => history.map(f);
  const stats = (
    <Stats
      items={[
        ["Reporting banks", fmt(last.count, 0), series((r) => r.count)],
        ["Total assets", money(last.assets), series((r) => r.assets)],
        ["Median ROA", pct(last.ratios[0]), series((r) => r.ratios[0])],
        ["Top 10 asset share", pct(last.share), series((r) => r.share)],
      ].map(([k, v, s]) => [k, v, home ? s : null])}
    />
  );
  const controls = (
    <div className="controls">
      <Select
        label="Reporting population"
        items={populations}
        value={p}
        change={pop}
      />
      <Select
        label="Through quarter"
        items={ticks.map(q)}
        value={t}
        change={date}
      />
    </div>
  );
  const scene =
    typeof SVGSVGElement === "undefined" ? (
      <a href="#Landscape">View asset ranking</a>
    ) : city.data ? (
      <City
        key={scope + "-" + time}
        rows={city.data}
        names={names}
        full={!home}
      />
    ) : (
      <p>{city.error ? "Ranking unavailable" : "Loading landscape…"}</p>
    );
  return (
    <div className={still ? "still" : ""}>
      <header>
        <div className="wrap bar">
          <a href="#Overview" className="brand">
            <svg width="33" height="34" viewBox="0 0 33 34" fill="#204eea">
              <path d="M0 16L8 10V33H0ZM12 9L20 3V33H12ZM24 6L32 0V33H24Z" />
            </svg>
            Banking Intelligence
          </a>
          <nav aria-label="Sections" className={menu ? "open" : ""}>
            {pages.map((v, i) => (
              <a
                key={v}
                onClick={() => toggle(false)}
                aria-current={index === i ? "page" : undefined}
                href={"#" + v}
              >
                {v}
              </a>
            ))}
          </nav>
          <a className="code" href={repo}>
            GitHub <ArrowUpRight size={16} />
          </a>
          <button
            className="mobile"
            aria-label="Navigation"
            aria-expanded={menu}
            onClick={() => toggle(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
        </div>
      </header>
      <main className="wrap" key={index}>
        {home && (
          <>
            <section className="hero">
              <div>
                <div className="eyebrow">
                  <i /> FDIC quarterly research　/　2015–2026
                </div>
                <h1>
                  The shape of
                  <br />
                  <em>U.S. banking.</em>
                </h1>
                <p className="lead">
                  Explore American banks, compare their financial health and
                  examine a decade of quarterly filings.
                </p>
                <div className="actions">
                  <a href="#Sector" className="primary">
                    Explore sector <ArrowRight size={18} />
                  </a>
                  <a href="#Banks">
                    <Search size={17} /> Find a bank
                  </a>
                </div>
              </div>
              <div className="visual">
                {scene}
                <a className="figure" href="#Landscape">
                  <Box size={17} /> Asset landscape <ArrowUpRight size={16} />
                </a>
              </div>
            </section>
            <div className="snapshot">
              <b>Sector snapshot</b>
              <span>2026 Q3　/　Insured candidates</span>
            </div>
            {stats}
            <p className="note">
              Source: FDIC BankFind · 47 quarters · Sparklines use independent
              scales. The skyline shows the 225 largest insured candidates by
              assets, with square-root heights.
            </p>
            <div className="two">
              {[
                [
                  "Landscape",
                  "Explore the top 225",
                  "Rotate the skyline and identify individual institutions.",
                ],
                [
                  "Research",
                  "Inside the review queue",
                  "Examine frozen results across six reserved quarters.",
                ],
              ].map(([dest, title, desc]) => (
                <a key={dest} className="feature" href={"#" + dest}>
                  <ArrowUpRight />
                  <h2>{title}</h2>
                  {desc}
                </a>
              ))}
            </div>
          </>
        )}
        {index === 1 && (
          <>
            <h1>Sector explorer</h1>
            {controls}
            {stats}
            <div className="two">
              <Trend
                title="Total assets"
                values={series((r) => r.assets)}
                unit={money}
              />
              <Trend
                title="Top ten concentration"
                values={series((r) => r.share)}
              />
            </div>
            <div className="controls">
              <Select
                label="Median indicator"
                items={ratios}
                value={ratio}
                change={choose}
              />
            </div>
            <div className="two">
              <Trend
                title={ratios[ratio]}
                values={series((r) => r.ratios[ratio])}
              />
              <article>
                <h3>Institutions by size · {q(t)}</h3>
                {bands.map((b, i) => (
                  <p key={b}>
                    {b} · {fmt(last.bands[i], 0)}
                    <progress value={last.bands[i]} max={last.count || 1} />
                  </p>
                ))}
              </article>
            </div>
            <p>
              Ratios use equal-weight medians of reported values. ROA, ROE and
              net interest margin are reported annualized percentages.
              Noncurrent share uses adjusted gross loans. Concentration uses the
              ten largest certificates each quarter, without holding-company
              consolidation.
            </p>
            <Table
              heads={[
                "Quarter",
                "Banks",
                "Assets",
                "Top ten",
                ratios[ratio],
                "Known ratios",
              ]}
              rows={history
                .map((r) => [
                  q(r.t),
                  r.count,
                  money(r.assets),
                  pct(r.share),
                  pct(r.ratios[ratio]),
                  r.known[ratio],
                ])
                .reverse()}
            />
          </>
        )}
        {index === 2 && <Banks id={+id || 628} names={names} />}
        {index === 3 && (
          <>
            <h1>Asset landscape</h1>
            {controls}
            <p>
              Each tower is one reporting certificate. Height follows the square
              root of reported assets in USD, scaled to the largest bank in this
              quarter. Larger banks cluster near the center. Grid positions are
              illustrative, not geography. Click a tower or use the rank slider
              to select a bank. Orange marks the highlighted rank.
            </p>
            <button aria-pressed={table} onClick={() => show(!table)}>
              {table ? "Show 3D view" : "Table only"}
            </button>
            {!table && scene}
            <h2>Asset ranking · {q(t)}</h2>
            {city.data ? (
              <Table
                heads={["Rank", "Institution", "Certificate", "Assets ($000)"]}
                rows={city.data.map(([cert, v], i) => [
                  i + 1,
                  <a href={"#Banks/" + cert}>{names[cert]}</a>,
                  cert,
                  fmt(v, 0),
                ])}
              />
            ) : (
              <p>Ranking unavailable</p>
            )}
          </>
        )}
        {index === 4 && <Research data={db.data} />}
        {index === 5 && <Architecture />}
      </main>
      <footer className="wrap">
        <p>
          <a href={source}>FDIC BankFind ↗</a>　·　2015 Q1 – 2026
          Q3　·　USD　·　— means unavailable
        </p>
        Insured candidates were active and insured with class N, NM, SM, SB, SI
        or SL at reporting time. Later revisions may differ from original
        filings.
        <p>
          <a href={repo + "/tree/main/docs"}>Methodology ↗</a>　　{" "}
          <button
            aria-pressed={still}
            onClick={() => {
              localStorage.still = !still;
              motion(!still);
            }}
          >
            Reduce motion {still ? "✓" : ""}
          </button>
        </p>
      </footer>
    </div>
  );
}
createRoot(document.querySelector("#root")).render(<App />);
