# AutoPulse UI Design Specification (Enterprise Bento SaaS System)

## 1. Visual Design Architecture (Match `autopulse_dashboard_v2.png`)

AutoPulse features an **enterprise full-viewport Bento dashboard** designed for Tier-1 automotive plant managers and quality executives. It marries a high-density, grounded dark navigation rail with a warm architectural stone Bento canvas, inline SVG sparklines, cubic-bezier lot-genealogy connection curves, and a progressive **Guided Copilot Action** controller.

---

## 2. Exact Design Tokens

```css
:root {
  /* Left Navigation Rail */
  --sidebar-bg: #181816;
  --sidebar-active: #2b2a27;
  --sidebar-text: #a8a29e;
  --sidebar-text-active: #fafaf9;
  --sidebar-status-bg: rgba(16, 185, 129, 0.10);
  --sidebar-status-border: rgba(16, 185, 129, 0.40);
  --sidebar-status-text: #6ee7b7;

  /* Bento Workspace Canvas & Cards */
  --canvas-bg: #f2f0ea;
  --card-bg: #ffffff;
  --card-subtle: #f8f7f3;
  --node-alert-bg: #f5ede6;
  --border-card: #dbd8ce;
  --border-inner: #e7e5dc;
  --shadow-card: 0 2px 6px rgba(24, 24, 22, 0.04), 0 1px 2px rgba(24, 24, 22, 0.03);

  /* Typography */
  --ink: #181816;
  --body: #57534e;
  --muted: #78716c;

  /* Action & Semantic Accents */
  --accent: #ea4c15;
  --accent-hover: #d04110;
  --emerald: #15803d;
  --emerald-soft: #dcfce7;
  --crimson: #b91c1c;
  --crimson-soft: #fee2e2;
  --amber: #b45309;
  --amber-soft: #fef3c7;
  --blue: #1d4ed8;
  --blue-soft: #dbeafe;

  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}
```

---

## 3. Layout Breakdown

### 3.1 Left Matte Charcoal Sidebar (228px)
- **Background:** `--sidebar-bg: #181816`
- **Brand Header:** Orange rounded-square icon (`#ea4c15`) with pulse-wave glyph + `AutoPulse` (weight 600, 17px, `#fafaf9`).
- **5 Navigation Views:**
  1. `Incident Overview` (Flagship Bento Dashboard)
  2. `Lot Genealogy` (Deep-dive interactive lot trace & clean stock)
  3. `Containment Gate` (8D SCAR simulation & SLA ledger)
  4. `Synapse Discovery` (Live `--discover` Before/After studio & terminal)
  5. `MCP Wire Inspector` (Live JSON-RPC 2.0 frames & Least-Privilege governance)
- **Live Status Pill:** `border: 1px solid rgba(16, 185, 129, 0.40); background: rgba(16, 185, 129, 0.10);` with `✓ 2 Silos · 9 MCP Tools` (dynamically updates to `10 MCP Tools` once `--discover` executes).

### 3.2 Flagship Incident Overview (3-Row Bento Grid)
- **Top Row (4 KPI Cards):**
  - Exposed Units: `1,540 · 3 ASNs` + Amber Area Sparkline + `3 ASNs` pill
  - Clean Stock: `4,250 · 2.76x Ready` + Emerald Area Sparkline + `Ready` pill
  - SLA Penalty Risk: `$840,000 · $105k/hr` + Crimson Sparkline + `$105k/hr` pill (transitions to `$0 At Risk · Protected` post-containment)
  - Active Line Scrap: `4.8% · LINE-HYD-02` + Violet/Red Spike Sparkline + `LINE-HYD-02` pill (transitions to `0.4% · Nominal` post-hot-swap)
- **Middle Row (60% / 40% Split):**
  - **Left (Cross-System Blast Radius):** Source Node `Batch LOT-2026-884 (215.4°C Fail)` connected via smooth SVG cubic-bezier curves to 3 live OEM customer cards (`Great Lakes EV`, `Deccan Mobility`, `Bavaria AG`) with real-time claims and SLA penalties.
  - **Right (Guided Copilot Action):** Single progressive 4-step controller (`Step 1 of 4` through `Step 4 of 4`) with prominent `#ea4c15` primary CTA and interactive natural language prompt input.
- **Bottom Row (3 Live CNC Shop-Floor Line Cards):**
  - Real telemetry from `twin.lines`: `LINE-HYD-01` (Nominal), `LINE-HYD-02` (Excursion 4.8% scrap -> 0.4% nominal), `LINE-PUN-01` (Nominal) with smooth SVG area charts.

### 3.3 Zero Raw Markdown Rule
Raw symbols (`###`, `**`, `` ` ``, `>`) are strictly forbidden across all views. Guided actions render native HTML cards; free-form Copilot dialogs pass through a native sanitizing parser.
