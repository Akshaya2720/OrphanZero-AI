import React, { useState as state, useEffect as effect } from "react";
import { createRoot } from "react-dom/client";
import {
  Fingerprint,
  ArrowUpRight,
  ArrowRight,
  Layers,
  ScanLine,
  FlaskConical,
  Network,
  LayoutDashboard,
  LogOut,
  Users,
  SunMoon,
} from "lucide-react";
import Brain from "./Brain";
import "./style.css";
async function api(path: string, method = "GET", data?: any) {
  const form = data instanceof FormData;
  const r = await fetch("/api/" + path, {
    method,
    headers: form
      ? { "X-OZ": "1" }
      : { "Content-Type": "application/json", "X-OZ": "1" },
    body: form ? data : JSON.stringify(data),
  });
  const out = await r.json();
  if (!r.ok)
    throw Error(
      typeof out.detail === "string"
        ? out.detail
        : "Check the supplied values or file format.",
    );
  return out;
}
const brand = (
  <strong>
    <Fingerprint size={32} />
    OrphanZero <small>AI</small>
  </strong>
);
const pages = [
  "Overview",
  "Image archive",
  "ZeroLabel",
  "PhenoTwin",
  "Discovery lab",
  "Blind experiment",
  "Administration",
];
const icons = [
  LayoutDashboard,
  Layers,
  ScanLine,
  Users,
  Network,
  FlaskConical,
  Users,
];
function Plot({ data, choose }: { data: any[]; choose?: (p: any) => void }) {
  const [zoom, Z] = state(1),
    [rot, R] = state(0),
    [filter, F] = state("All"),
    [p, P] = state<any>();
  const scale =
    (125 * zoom) / Math.max(0.001, ...data.map((d) => Math.hypot(...d.xy)));
  return (
    <section>
      <div className="bar">
        <h3>Patient map</h3>
        <select
          aria-label="Group"
          value={filter}
          onChange={(e) => F(e.target.value)}
        >
          <option>All</option>
          {Array.from(new Set(data.map((d) => d.group))).map((g) => (
            <option key={g} value={g}>
              {g < 0 ? "Noise" : "Group " + g}
            </option>
          ))}
        </select>
      </div>
      <svg viewBox="0 0 500 300" className="plot">
        <path d="M0 150H500M250 0V300" stroke="#9daea6" strokeDasharray="4 4" />
        {data.map((d) => (
          <circle
            key={d.patient}
            tabIndex={0}
            role="button"
            aria-label={d.patient}
            transform={"rotate(" + rot + " 250 150)"}
            cx={250 + d.xy[0] * scale}
            cy={150 - d.xy[1] * scale}
            r={p === d ? 8 : 5}
            fill={
              d.group < 0
                ? "#bd7120"
                : ["#156257", "#5778ae", "#963977", "#71843a"][d.group % 4]
            }
            stroke={d.flag ? "#e59c31" : "white"}
            strokeWidth={d.flag ? 3 : 1}
            opacity={filter === "All" || +filter === d.group ? 1 : 0.09}
            onClick={() => P(d)}
            onKeyDown={(e) => e.key === "Enter" && P(d)}
          >
            <title>{d.patient}</title>
          </circle>
        ))}
      </svg>
      <div className="bar">
        <label>
          Zoom{" "}
          <input
            type="range"
            min=".3"
            max="8"
            step=".1"
            value={zoom}
            onChange={(e) => Z(+e.target.value)}
          />
        </label>
        <label>
          Rotate{" "}
          <input
            type="range"
            max="360"
            value={rot}
            onChange={(e) => R(+e.target.value)}
          />
        </label>
      </div>
      <p>
        One point per subject · PCA · Amber rim indicates distance above cutoff.
        Group −1 is noise.
      </p>
      {p && (
        <p>
          {p.patient} · {p.scanner} · {p.category || "Unlabelled"} · Group{" "}
          {p.group}{" "}
          {choose && <button onClick={() => choose(p)}>Inspect</button>}
        </p>
      )}
    </section>
  );
}
function Viewer({ id }) {
  const [z, Z] = state(1),
    [c, C] = state(1),
    [b, B] = state(0.5),
    [pos, M] = state([0, 0]);
  return (
    <div className="viewer">
      <div
        className="frame"
        onPointerMove={(e) => {
          if (e.buttons) M([pos[0] + e.movementX, pos[1] + e.movementY]);
        }}
      >
        <img
          draggable={false}
          src={
            c === 1 && b === 0.5
              ? "/api/image/" + id
              : "/api/window/" + id + "?width=" + c + "&level=" + b
          }
          style={{
            transform:
              "translate(" + pos[0] + "px," + pos[1] + "px) scale(" + z + ")",
          }}
          alt="Research slice"
        />
      </div>
      {[
        [z, Z, "Zoom"],
        [c, C, "Window width"],
        [b, B, "Level"],
      ].map(([v, f, t]: any) => (
        <label key={t}>
          {t}
          <input
            type="range"
            value={v}
            min={t === "Level" ? -0.5 : 0.2}
            max={t === "Level" ? 1.5 : 4}
            step=".05"
            onChange={(e) => f(+e.target.value)}
          />
        </label>
      ))}
      <button
        onClick={() => {
          M([0, 0]);
          Z(1);
          B(0.5);
          C(1);
        }}
      >
        Reset
      </button>{" "}
      Drag to pan · Relative intensity scale
    </div>
  );
}
function App() {
  const [page, G] = state(-2),
    [setup, S] = state<any>({}),
    [reg, T] = state(false),
    [db, D] = state<any>(),
    [src, L] = state("Synthetic"),
    [id, I] = state(0),
    [map, A] = state<any>(),
    [run, E] = state<any>(),
    [msg, N] = state(""),
    [q, Q] = state(""),
    [reviews, V] = state([]),
    [users, U] = state([]),
    [other, O] = state(0),
    [dark, H] = state(false),
    [busy, W] = state(false);
  const rows = db?.rows || [],
    item = rows.find((x) => x.id === id) || rows[0],
    role = db?.user.role,
    admin = role === "Administrator",
    edit = admin || role === "Radiologist",
    priv = role !== "Pharmaceutical",
    patients = new Set(rows.map((x) => x.patient)).size;
  function go(n) {
    N("");
    G(n);
    window.scrollTo(0, 0);
  }
  async function task(fn) {
    W(true);
    N("");
    try {
      await fn();
    } catch (e) {
      N(e.message);
      if (e.message === "Sign in again.") G(-1);
    } finally {
      W(false);
    }
  }
  async function load(source = src, sel = id) {
    const data = await api("archive?source=" + source);
    const current = data.rows.find((x) => x.id === sel) || data.rows[0];
    D(data);
    I(current?.id || 0);
    L(source);
    A(null);
    V([]);
    O(0);
    if (new Set(data.rows.map((x) => x.patient)).size >= 4)
      A(await api("map?source=" + source + "&selected=" + current.id));
    if (current) V(await api("reviews/" + current.id));
    if (data.user.role === "Administrator") U(await api("users"));
  }
  effect(() => {
    task(async () => {
      let s = await api("setup");
      S(s);
      T(s.empty);
    });
  }, []);
  function select(p, n = 1) {
    go(n);
    task(() => load(src, p.id));
  }
  const score = map?.points.find((p) => p.patient === item?.patient);
  const alert = msg && (
    <div className="notice" role="status">
      {msg}
    </div>
  );
  const stats = [
    ["Studies", new Set(rows.map((r) => r.study)).size],
    ["Indexed images", rows.length],
    ["Distance flags", map ? map.points.filter((p) => p.flag).length : "—"],
    [
      "Candidate groups",
      map
        ? new Set(map.points.filter((p) => p.group >= 0).map((p) => p.group))
            .size
        : "—",
    ],
    ["Pending reviews", rows.filter((x) => x.status === "Pending").length],
  ];
  const activity = (
    <section>
      <h3>Recent activity</h3>
      {db?.activity.map((a, i) => (
        <div className="line" key={i}>
          {a.event}
          <small>{a.created} UTC</small>
        </div>
      ))}
    </section>
  );
  const upload = edit && (
    <details>
      <summary>Import DICOM</summary>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          task(async () => {
            const j = await api("upload", "POST", f);
            let status = "Processing";
            while (status === "Processing") {
              await new Promise((r) => setTimeout(r, 400));
              status = await api("jobs/" + j);
            }
            await load("Imported");
            E(null);
            N(status);
          });
        }}
      >
        <p>
          Brain MR only · Uncompressed single-frame DICOM · 100 files / 64 MB
          per batch. Import from one ID namespace only. Keep synthetic files out
          of imported studies.
        </p>
        <input type="file" multiple name="files" required />
        <button
          type="button"
          onClick={(e) => {
            let input = e.currentTarget
              .previousElementSibling as HTMLInputElement;
            input.toggleAttribute("webkitdirectory");
            input.value = "";
            e.currentTarget.textContent = input.hasAttribute("webkitdirectory")
              ? "Use files"
              : "Use folder";
          }}
        >
          Use folder
        </button>
        <input
          name="category"
          placeholder="Optional category code"
          pattern="[A-Za-z0-9_-]{0,32}"
        />
        <label>
          <input type="checkbox" name="approved" required /> I have permission,
          confirmed de-identification, and checked every slice for identifying
          text and facial information.
        </label>
        <button>Index files</button>
      </form>
    </details>
  );
  return (
    <div className={dark ? "app dark" : "app"} aria-busy={busy}>
      <header>
        {brand}
        <div className="bar">
          {page >= 0 && (
            <>
              <select
                value={src}
                onChange={(e) => {
                  const s = e.target.value;
                  E(null);
                  Q("");
                  task(() => load(s));
                }}
              >
                <option>Synthetic</option>
                <option>Imported</option>
              </select>
              <small>
                {db.user.name} · {role}
              </small>
            </>
          )}
          <button
            className="ghost"
            aria-label="Toggle theme"
            onClick={() => H(!dark)}
          >
            <SunMoon size={18} />
          </button>
          {page < 0 ? (
            <button onClick={() => go(page === -2 ? -1 : -2)}>
              {page === -2 ? "Sign in" : "Home"} <ArrowUpRight size={16} />
            </button>
          ) : (
            <button
              aria-label="Sign out"
              onClick={() =>
                task(async () => {
                  await api("logout", "POST");
                  location.reload();
                })
              }
            >
              <LogOut size={16} />
            </button>
          )}
        </div>
      </header>
      {busy && <div className="progress" />}
      {page === -2 ? (
        <main>
          <article>
            <div>
              <small>01 / NEUROIMAGING RESEARCH</small>
              <h1>
                What if the next medical discovery is already hidden inside a
                hospital’s <em>imaging archive?</em>
              </h1>
              <p>
                OrphanZero transforms historical medical images into scientific
                discovery opportunities through artificial intelligence, rare
                disease intelligence and biomedical research.
              </p>
              <button onClick={() => go(-1)}>
                Launch workspace <ArrowRight size={17} />
              </button>
            </div>
            <div>
              <Brain />
              <center>
                <small>FIG 01 · CONCEPTUAL MODEL / DRAG TO ROTATE</small>
              </center>
            </div>
          </article>
          <h2>Discover what medicine has missed.</h2>
          <div className="cards">
            {[
              "Index brain MRI",
              "Find similar subjects",
              "Test a hidden category",
            ].map((x, i) => (
              <section key={x}>
                <small>0{i + 1} / RESEARCH</small>
                <h3>{x}</h3>
                <p>
                  {
                    [
                      "Inspect approved, de-identified slices in a local archive with optional Orthanc transfer.",
                      "Compare visual features and investigate whether scanner differences explain a group.",
                      "Withhold a labelled group and evaluate the distance method against a simple baseline.",
                    ][i]
                  }
                </p>
              </section>
            ))}
          </div>
          <p>
            Research only. No diagnosis or treatment decisions. Disease and drug
            evidence modules are planned.
          </p>
          {alert}
        </main>
      ) : page === -1 ? (
        <main className="login">
          <small>{setup.institution}</small>
          <h2>
            {setup.empty
              ? "Create local administrator"
              : reg
                ? "Request access"
                : "Research sign in"}
          </h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              let body = Object.fromEntries(new FormData(e.currentTarget));
              task(async () => {
                if (reg) {
                  const result = await api("register", "POST", body);
                  T(false);
                  S(await api("setup"));
                  if (result === "Pending") {
                    N("Account created. Administrator approval required.");
                    return;
                  }
                }
                await api("login", "POST", body);
                await load();
                go(0);
              });
            }}
          >
            <label>
              Username
              <input
                required
                name="name"
                pattern="[A-Za-z0-9_-]{3,35}"
                placeholder="Letters, digits, _ or -"
              />
            </label>
            <label>
              Password
              <input
                type="password"
                name="password"
                minLength={12}
                required
                placeholder="12 characters minimum"
              />
            </label>
            <button disabled={busy}>
              {reg ? "Create account" : "Sign in"} <ArrowRight size={17} />
            </button>
          </form>
          {!setup.empty && (
            <button className="ghost" onClick={() => T(!reg)}>
              {reg ? "Back to sign in" : "Request an account"}
            </button>
          )}
          {alert}
        </main>
      ) : (
        <div className="shell">
          <nav>
            {pages.map((p, i) => {
              const Icon = icons[i];
              return (
                (i === 0 || (i === 6 && admin) || (i > 0 && i < 6 && priv)) && (
                  <button
                    key={p}
                    className={i === page ? "active" : "ghost"}
                    onClick={() => go(i)}
                  >
                    <Icon size={17} />
                    {p}
                  </button>
                )
              );
            })}
          </nav>
          <main key={page}>
            <small>{src.toUpperCase()} / BRAIN MR · RESEARCH ONLY</small>
            <h2>{pages[page]}</h2>
            {alert}
            {page === 0 && (
              <>
                {!priv ? (
                  <p>
                    Aggregate access · {db.count} indexed images. Pharmaceutical
                    research features are unavailable.
                  </p>
                ) : (
                  <>
                    <div className="cards">
                      {stats.map(([k, v]) => (
                        <section key={k}>
                          <small>{k}</small>
                          <h2>{v}</h2>
                        </section>
                      ))}
                    </div>
                    {admin && src === "Synthetic" && !rows.length && (
                      <section>
                        <h3>Start with synthetic data</h3>
                        <p>
                          36 generated grayscale phantoms in three pattern
                          groups. No human scans or actual disease labels.
                        </p>
                        <button
                          disabled={busy}
                          onClick={() =>
                            task(async () => {
                              await api("demo", "POST");
                              await load();
                            })
                          }
                        >
                          Load synthetic set
                        </button>
                      </section>
                    )}
                    {map && (
                      <Plot key={src} data={map.points} choose={selectPoint} />
                    )}
                    <p>
                      Distance flags require review. Scientific publications and
                      therapeutic hypotheses are unavailable in Phase 1.
                    </p>
                  </>
                )}
                {activity}
              </>
            )}
            {page === 1 && upload}
            {page > 0 && page < 5 && !item && (
              <p>
                No studies in this dataset. Load the synthetic set from Overview
                or import approved files in Image archive.
              </p>
            )}
            {page === 1 && item && (
              <>
                <input
                  placeholder="Search subject ID"
                  value={q}
                  onChange={(e) => Q(e.target.value)}
                />
                <div className="strip">
                  {rows
                    .filter((x) =>
                      x.patient.toLowerCase().includes(q.toLowerCase()),
                    )
                    .map((x) => (
                      <button
                        className={item.id === x.id ? "active" : "ghost"}
                        key={x.id}
                        onClick={() => select(x)}
                      >
                        {x.patient} / #{x.idx}
                      </button>
                    ))}
                </div>
              </>
            )}
            {page >= 1 && page <= 3 && item && (
              <>
                <div className="bar">
                  <h3>
                    {item.patient} · {item.scanner}
                  </h3>
                  <select
                    aria-label="Compare"
                    value={other}
                    onChange={(e) => O(+e.target.value)}
                  >
                    <option value="0">Compare with…</option>
                    {rows
                      .filter((x) => x.id !== item.id)
                      .map((x) => (
                        <option key={x.id} value={x.id}>
                          {x.patient} / #{x.idx}
                        </option>
                      ))}
                  </select>
                </div>
                <div className="cards">
                  <Viewer key={item.id} id={item.id} />
                  {!!other && <Viewer key={other} id={other} />}
                </div>
                {page === 1 && (
                  <details>
                    <summary>Series metadata & export</summary>
                    <p>
                      Study {item.study}
                      <br />
                      Series {item.series}
                      <br />
                      Instance {item.idx} · {item.model}
                    </p>
                    <a href={"/api/image/" + id + "?dicom=true"}>
                      Download research DICOM
                    </a>{" "}
                    {admin && (
                      <button
                        onClick={() =>
                          task(async () => N(await api("pacs/" + id, "POST")))
                        }
                      >
                        Send slice to Orthanc
                      </button>
                    )}
                  </details>
                )}
                {page !== 1 &&
                  (!map ? (
                    <p>Four distinct subjects required for comparison.</p>
                  ) : page === 2 ? (
                    <section>
                      <small>
                        {score.flag
                          ? "FLAGGED FOR REVIEW"
                          : "WITHIN SAMPLE CUTOFF"}
                      </small>
                      <h2>{score.score.toFixed(4)}</h2>
                      <p>
                        Nearest subject RMS distance · Sample 95th percentile{" "}
                        {map.cutoff.toFixed(4)}. This is a relative score, never
                        a disease probability. No calibrated uncertainty or
                        localisation. Scanner, pose and slice selection can
                        dominate.
                      </p>
                    </section>
                  ) : (
                    <section>
                      <h3>Nearest subjects</h3>
                      {map.matches.map((m) => (
                        <div className="line" key={m.patient}>
                          {m.patient} · {m.similarity.toFixed(4)}
                          <button
                            onClick={() => {
                              O(m.id);
                              window.scrollTo(0, 0);
                            }}
                          >
                            Compare
                          </button>
                        </div>
                      ))}
                      <p>
                        Similarity = 1 − RMS distance to subject mean.
                        Comparison displays its first indexed slice.
                      </p>
                    </section>
                  ))}
                {edit && (
                  <form
                    key={id}
                    onSubmit={(e) => {
                      e.preventDefault();
                      const data = Object.fromEntries(
                        new FormData(e.currentTarget),
                      );
                      task(async () => {
                        await api("reviews/" + id, "POST", data);
                        await load();
                        N("Review saved");
                      });
                    }}
                  >
                    <h3>Specialist review</h3>
                    <select name="status">
                      <option>Further review</option>
                      <option>Accept</option>
                      <option>Reject</option>
                    </select>
                    <input
                      name="note"
                      placeholder="Slice note · no identifying information"
                      maxLength={600}
                      required
                    />
                    <button>Save review</button>
                  </form>
                )}
                {reviews.map((r, i) => (
                  <p key={i}>
                    {r.status} · {r.note} · {r.created}
                  </p>
                ))}
              </>
            )}
            {page === 4 &&
              item &&
              (map ? (
                <>
                  <Plot key={src} data={map.points} choose={selectPoint} />
                  <p>
                    DBSCAN stability (ARI) at +15% radius ·{" "}
                    {map.stability.toFixed(3)}. Check scanner mix, acquisition
                    and slice position before interpreting groups.
                  </p>
                  {table(map.points)}
                </>
              ) : (
                <p>Four distinct subjects required.</p>
              ))}
            {page === 5 && (
              <>
                <p>
                  Withhold one category. Fit on 67% (rounded down) of each
                  remaining class. Test on all withheld subjects and the
                  remaining known subjects. Requires three or more categories
                  with at least six subjects each.
                </p>
                {(admin || role === "Researcher") && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const h = new FormData(e.currentTarget).get("hidden");
                      task(async () => {
                        E(null);
                        E(
                          await api(
                            "run?source=" +
                              src +
                              "&hidden=" +
                              encodeURIComponent(String(h)),
                            "POST",
                          ),
                        );
                        await load();
                      });
                    }}
                  >
                    <label>
                      Withheld category{" "}
                      <select name="hidden" required>
                        {Array.from(
                          new Set<string>(
                            rows.map((x) => x.category).filter(Boolean),
                          ),
                        )
                          .sort()
                          .reverse()
                          .map((g) => (
                            <option key={g}>{g}</option>
                          ))}
                      </select>
                    </label>
                    <button disabled={busy || !patients}>
                      Run blind experiment
                    </button>
                  </form>
                )}
                <div className="strip">
                  {db.runs.map((r) => (
                    <button
                      key={r.id}
                      onClick={() =>
                        task(async () => E(await api("run/" + r.id)))
                      }
                    >
                      Run {r.id} · {r.created}
                    </button>
                  ))}
                </div>
                {!run ? (
                  <p>
                    Metrics unavailable until a run is completed or selected.
                  </p>
                ) : (
                  <>
                    <h3>Revealed category · {run.hidden}</h3>
                    <p>
                      {run.source} · {run.training.length} training /{" "}
                      {run.points.length} test · seed {run.seed} · {run.model} ·
                      threshold {run.cutoff.toFixed(5)}
                    </p>
                    <div className="cards">
                      {Object.entries(run.metrics).map(([k, v]: any) => (
                        <section key={k}>
                          <small>{k.replaceAll("_", " ")}</small>
                          <h3>{v == null ? "Unavailable" : v.toFixed(3)}</h3>
                        </section>
                      ))}
                    </div>
                    <section>
                      <h3>Split by category</h3>
                      {Object.entries(run.composition || {}).map(
                        ([k, v]: any) => (
                          <div key={k} className="line">
                            {k}
                            <span>
                              {v.train} training / {v.test} test
                            </span>
                          </div>
                        ),
                      )}
                      <h3>Scanner mix in the test set</h3>
                      {run.strata?.map((d) => (
                        <div className="line" key={d.device}>
                          {d.device}
                          <span>
                            {d.total} total · {d.withheld} withheld ·{" "}
                            {d.flagged} flagged
                          </span>
                        </div>
                      ))}
                      <p>
                        Uneven scanner representation may explain apparent
                        separation. Check acquisition protocols independently.
                      </p>
                    </section>
                    <Plot key={JSON.stringify(run.points)} data={run.points} />
                    {table(run.points)}
                    <button
                      onClick={() => {
                        const a = document.createElement("a");
                        a.href = URL.createObjectURL(
                          new Blob([JSON.stringify(run, null, 2)]),
                        );
                        a.download = "experiment.json";
                        a.click();
                        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
                      }}
                    >
                      Export run JSON
                    </button>
                  </>
                )}
              </>
            )}
            {page === 6 && (
              <>
                <section>
                  <h3>Access · {setup.institution}</h3>
                  {users.map((x) => (
                    <div className="line" key={x.id}>
                      {x.name}
                      <select
                        disabled={db.user.id === x.id}
                        value={x.role}
                        onChange={(e) => {
                          const role = e.target.value;
                          task(async () => {
                            await api("users/" + x.id + "?role=" + role, "PUT");
                            await load();
                          });
                        }}
                      >
                        {[
                          "Pending",
                          "Administrator",
                          "Radiologist",
                          "Researcher",
                          "Pharmaceutical",
                        ].map((k) => (
                          <option key={k}>{k}</option>
                        ))}
                      </select>
                    </div>
                  ))}
                </section>
                <div className="bar">
                  <button
                    onClick={() =>
                      task(async () => N("Orthanc " + (await api("pacs"))))
                    }
                  >
                    Check Orthanc
                  </button>
                  <button
                    className="danger"
                    onClick={() => {
                      if (
                        confirm(
                          "Permanently delete all " +
                            src +
                            " local images, reviews and runs? Orthanc copies remain.",
                        )
                      )
                        task(async () => {
                          await api("source/" + src, "DELETE");
                          E(null);
                          await load();
                        });
                    }}
                  >
                    Delete {src} dataset
                  </button>
                </div>
                {activity}
              </>
            )}
          </main>
        </div>
      )}
    </div>
  );
  function selectPoint(p) {
    select(p);
  }
  function table(pts) {
    return (
      <details>
        <summary>Inspect categories and scanner distribution</summary>
        {pts.map((p) => (
          <div key={p.patient} className="line">
            {p.patient} · {p.category || "Unlabelled"} · {p.scanner}
            <span>
              Group {p.group} / {p.score.toFixed(4)}
            </span>
          </div>
        ))}
      </details>
    );
  }
}
createRoot(document.getElementById("root")).render(<App />);
