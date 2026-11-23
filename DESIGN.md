# AutoPulse Design System (`DESIGN.md`)

> Adapted directly from the **Cursor (`cursor.com`)** design system on [OpenDesignMD](https://opendesignmd.com/designs/cursor/) / [GetDesign.md](https://getdesign.md/cursor/design-md) paired with **Utilitarian Industrial Editorial** principles ([UX Planet #38](https://uxplanet.org/50-design-styles-every-designer-should-know-for-better-prompting-56c09d55db62)).
> Every new screen, modal, or component added by a coding agent MUST strictly adhere to these tokens and rules.

---

## 1. Visual Philosophy

AutoPulse rejects generic "dark-navy + glowing-cyan AI dashboard slop" in favor of **quiet, editorial engineering precision**:
- **Warm Drafting-Paper Canvas (`#f7f7f4`)** paired with **Warm Carbon Ink (`#26251e`)** — never pure `#ffffff` page floors and never cold `#000000` ink.
- **Hairline-Only Depth (Zero Drop Shadows)**: Cards (`#ffffff`) and IDE/inspector panes (`#fafaf7`) separate from the `#f7f7f4` floor solely via `1px solid #e6e5e0` hairlines.
- **Single Scarce Brand Voltage (`#f54e00` Signal Orange)**: Reserved strictly for the brand mark accent and primary execution CTAs. Never introduce secondary neon accents.
- **Editorial Weight-400 Display Type + `JetBrains Mono` Everywhere Else**: Display headings stay at **weight `400`** with negative tracking (`-0.3px` to `-1.4px`). Every technical surface (lot IDs, ASN codes, temperatures, latencies, JSON-RPC wire frames, SQLite telemetry, and CLI logs) renders in **`JetBrains Mono`**.
- **Signature 5-Token Agent Timeline Pill Palette**: Pastel pills (`#dfa88f`, `#9fc9a2`, `#9fbbe0`, `#c0a8dd`, `#c08532`) mark in-product MCP agent stages (`Plan`, `QMS`, `MES`, `Discover`, `Committed`) without competing with `#f54e00` action buttons.

---

## 2. Color Tokens (Exact Hex Values)

| CSS Variable | Hex | Role |
| :--- | :--- | :--- |
| `--primary` | `#f54e00` | Primary CTA fill & brand pulse mark (used scarcely) |
| `--primary-active` | `#d04200` | Primary CTA hover / active state |
| `--on-primary` | `#ffffff` | Text on `--primary` and `--timeline-done` |
| `--canvas` | `#f7f7f4` | Warm cream page floor & top navigation background |
| `--canvas-soft` | `#fafaf7` | Inset inspector panes, wire rail, table headers |
| `--surface-card` | `#ffffff` | Primary card & workspace surface |
| `--surface-strong` | `#e6e5e0` | Neutral pill badges & subtle fills |
| `--ink` | `#26251e` | Display headings, primary numerals, featured inverted card fill |
| `--body` | `#5a5852` | Running editorial and analytical copy |
| `--muted` | `#807d72` | Secondary labels, timestamps, captions |
| `--muted-soft` | `#a09c92` | Disabled states & placeholders |
| `--hairline` | `#e6e5e0` | Default `1px` card & pane divider |
| `--hairline-soft` | `#efeee8` | Subtle internal row divider |
| `--hairline-strong` | `#cfcdc4` | Secondary button & input outline |
| `--timeline-thinking` | `#dfa88f` | Peach — Dry-Run / Guarded Plan stage |
| `--timeline-grep` | `#9fc9a2` | Mint — `warranty-qms` MCP read stage |
| `--timeline-read` | `#9fbbe0` | Pastel Blue — `plant-mes` MCP read stage |
| `--timeline-edit` | `#c0a8dd` | Lavender — `synapse build --discover` / Custom tool stage |
| `--timeline-done` | `#c08532` | Warm Gold (`#ffffff` text) — Committed / Verified stage |
| `--semantic-error` | `#cf2d56` | Thermal QA excursion, AT RISK cell, NHTSA TREAD flag |
| `--semantic-success` | `#1f8a65` | Certified clean batch, RUNNING_NOMINAL, sub-10ms RPC |

---

## 3. Typography Scale

- **Sans Family (`--font-sans`)**: `'Inter', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif` (open-source editorial substitute for `CursorGothic`).
- **Mono Family (`--font-mono`)**: `'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace` with `font-variant-numeric: tabular-nums`.

| Token | Family | Size | Weight | Line Height | Tracking | Usage |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `display-lg` | Sans | `28px–34px` | `400` | `1.18` | `-0.68px` | Page & console hero headline (never bold) |
| `display-sm` | Sans | `20px–22px` | `400` | `1.28` | `-0.22px` | Card group & report headlines |
| `title-sm` | Sans | `15px–16px` | `600` | `1.40` | `0` | Card & section titles |
| `body-sm` | Sans | `14px` | `400` | `1.55` | `0` | Analytical prose & descriptions |
| `caption-upper` | Sans | `11px` | `600` | `1.40` | `0.88px` | Uppercase eyebrows & timeline stage pills |
| `code` | Mono | `12.5px–13px` | `400` | `1.50` | `0` | MCP wire log, lot/ASN IDs, KPIs, CLI output |
| `button` | Sans | `13.5px–14px` | `500` | `1.00` | `0` | Interactive buttons (`8px` radius) |

---

## 4. Shape, Spacing & Component Rules

- **Border Radius Scale**:
  - `4px` (`--r-xs`): Inline code tags
  - `6px` (`--r-sm`): Compact trace rows
  - `8px` (`--r-md`): All buttons & text inputs (`height: 38px–40px`)
  - `12px` (`--r-lg`): Workspace containers, cards, IDE mockup frames
  - `9999px` (`--r-pill`): Agent timeline stage pills & status badges
- **Featured Dark Inversion (`--ink` `#26251e` Surface)**:
  - Used *only* for two high-emphasis moments:
    1. **Operator Confirmation Gate (`execute_containment_workflow` `confirm=False` preview)** — `#26251e` background, `#f7f7f4` text, single `#f54e00` primary CTA button.
    2. **Live `@2ndbrainlabs-ai/synapse-cli` Terminal OutputPane** — `#26251e` background with `#f7f7f4` `JetBrains Mono` text.
- **Strict Don'ts**:
  - Zero emojis anywhere in UI chrome, tabs, buttons, or agent markdown.
  - Zero `box-shadow` on cards (only subtle modal backdrop dimming when a dialog is open).
  - Never bold (`700`) display headlines — keep display typography at `400`.
