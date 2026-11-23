# AutoPulse UI Design Specification (Progressive-Disclosure Architecture)

## 1. Visual Design Philosophy & Aesthetics

AutoPulse replaces crowded multi-column dashboards with a focused, **progressive-disclosure decision stage**. Instead of overwhelming an engineering manager or plant director with simultaneous sidebars, terminals, raw markdown, and scrolling tables, the interface presents **one focal decision card at a time**, guiding the user through the 4 critical phases of cross-system incident remediation:

1. **Trace Lot Exposure** (Cross-System Triage: `plant-mes` × `warranty-qms`)
2. **Approve Containment** (Synapse Custom Composed Workflow + Human Gate)
3. **Live Tool Discovery** (Capability Gap → `synapse build --discover`)
4. **Line Hot-Swap** (Zero-Downtime Remediation + Executive Audit Brief)

---

## 2. Color & Surface Tokens

```css
:root {
  --header-bg: #22201e;            /* Grounded matte espresso-charcoal top bar */
  --header-text: #f7f6f2;
  --header-pill-border: #45423d;

  --canvas: #e8e5dd;               /* Warm architectural stone page background */
  --card-bg: #ffffff;              /* Pure white centered focal stage card */
  --card-subtle: #faf9f6;          /* Subtle inner tile / nested row surface */

  --border-outer: #cfcbc0;         /* Crisp, clearly visible 1px outer card border */
  --border-inner: #e2dfd7;         /* Defined 1px inner tile & row border */

  --card-shadow: 0 12px 32px rgba(28, 25, 23, 0.08), 0 2px 6px rgba(28, 25, 23, 0.04);
  --tile-shadow: 0 1px 2px rgba(28, 25, 23, 0.04);

  --ink: #1c1b18;                  /* Crisp primary headings & big KPI numbers */
  --body: #57534e;                 /* Clean secondary text */
  --muted: #78716c;                /* Subtler labels & inactive stepper steps */

  --accent: #ea4c15;               /* Signal Vermilion-Orange — active step bar, fail badge, & primary CTA */
  --accent-hover: #cf3f0e;

  --status-pill-bg: #efede8;       /* Soft neutral status pill inside row cards */
  --status-pill-text: #292524;

  --success: #15803d;
  --success-bg: #dcfce7;
  --warning-bg: #fef3c7;
  --warning-text: #92400e;
  --danger-bg: #fee2e2;
  --danger-text: #b91c1c;

  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}
```

---

## 3. Typography & Formatting Rules

- **Display & Headings:** `Inter` (weight 500/600), negative tracking `-0.02em`.
- **KPI Figures:** `Inter` or `JetBrains Mono` (weight 600, tabular numerals, 28px).
- **Technical IDs & Code:** `JetBrains Mono` (weight 400/500, font-size 11px–12px).
- **Zero Raw Markdown:** The UI never renders raw Markdown syntax (`###`, `**`, `` ` ``, `>`). Structured cards are rendered directly from API JSON objects; free-form Copilot dialogs pass through a native sanitizing Markdown parser.
- **Text Wrapping:** Avoid `word-break: break-all` anywhere in the application. Use `overflow-wrap: anywhere;` and `white-space: pre-wrap; word-break: break-word;` to guarantee technical terms like `active`, `localhost`, and `LOT-2026-884` never split mid-word.

---

## 4. Layout Architecture

### 4.1 Sleek Fixed Top Bar (56px)
- **Background:** `--header-bg: #22201e`
- **Left:** Geometric orange SVG chevron/mark + bold `AutoPulse` title.
- **Right Action Pills (border-radius: 999px):**
  - `Ask Copilot` (opens slide-over Q&A and LLM config sheet).
  - `MCP Inspector (N Tools)` (opens slide-over multi-tab inspector: Live Wire, Silos & Governance, Claude/Cursor MCP configs).
  - `Reset Demo` (re-seeds SQLite backends and restores Step 1 baseline).

### 4.2 Centered Stage Card (Max Width 860px)
- **Container:** Pure white (`#ffffff`), `border-radius: 16px`, `border: 1px solid var(--border-outer)`, soft drop shadow.
- **Connected Stepper Bar:** 4 interactive steps connected by 1px horizontal lines (`#d6d3ca`). Active step has text color `--accent: #ea4c15` with a 3px rounded orange underline. Completed steps show a green check `✓`.

### 4.3 Slide-Over Drawers (Zero Initial Clutter)
- **MCP Inspector Drawer:** Right slide-over panel holding:
  1. *Live Wire (JSON-RPC 2.0):* Live stdio tool frames, latencies, server badges, and expandable JSON view.
  2. *Registered Silos & Governance:* Both SQLite silos (`:8201`, `:8202`), tool inventory, least-privilege withheld endpoints table, and shop-floor twin.
  3. *Claude / Cursor Configs:* Copyable stdio JSON configuration and Synapse Hosted snippets.
- **Ask Copilot Drawer:** Free-form cross-system inquiry modal/drawer with proper HTML rendering, active tool call logs, and Cloud LLM key configuration.
