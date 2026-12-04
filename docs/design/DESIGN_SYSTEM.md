# OBD-X design system

**Version:** 2.0 (2026-12-03)  
**Surface:** React 19 / TypeScript local dashboard in `frontend/`  
**Direction:** graphite instrument workspace: quiet surfaces, measured values, explicit source state

**Source of truth:** `frontend/src/index.css` (tokens, base styles, focus, reduced motion) and `frontend/src/App.css` (layout, components, breakpoints). Values below were copied from those files on 2026-12-03. If this document and the CSS disagree, the CSS wins and this document needs updating. Differences found on that date are listed under [Known gaps](#known-gaps).

## Product context and data boundary

- Local vehicle telemetry and screening dashboard, used in a desktop or mobile browser and often glanced at while the vehicle is stationary. Safety and source status must stay visible.
- The telemetry WebSocket feed comes from the built-in simulator or from an OBD-II adapter. The source badge reads `SIMULATOR` or `OBD-II · port`. There is no sample-snapshot mode.
- Not implemented, so the UI must not imply them: DTC reading, freeze-frame data, maintenance recommendations, predictive models, CAN acquisition, and manufacturer-specific EV/BMS readers. Serial-port discovery for the OBD-II source exists; an adapter that has not been tested on hardware must not be described as validated.
- Never fill an empty or failed state with a plausible number. Each value must say whether it is measured, simulated, historical, stale, missing, unsupported or not evaluated.

## Principles

1. **Evidence before inference.** Separate measured, simulated, historical, missing, unsupported and unevaluated data.
2. **Priority before volume.** Current vehicle state, active alerts and the next useful action come before decorative cards.
3. **One accent, semantic status.** Pale cyan (`--color-accent`) marks focus, the active page and selected data. Green, amber, red and blue report system state only.
4. **Quiet surfaces.** Use graphite layers and thin borders. Reserve elevation, colour and motion for hierarchy.
5. **Responsive by task.** Reflow into a single-column reading order on narrow screens. Do not shrink a desktop grid.

## Colour tokens

Defined on `:root` in `frontend/src/index.css`.

| Token | Value | Use |
|---|---|---|
| `--color-canvas` | `#0e1215` | Application background |
| `--color-nav` | `#0e1215` | Sidebar and top bar, separated from content by borders |
| `--color-surface` | `#151a1f` | Primary panel surface |
| `--color-surface-subtle` | `#1a2026` | Secondary grouping |
| `--color-surface-raised` | `#20272e` | Raised controls and menus |
| `--color-surface-hover` | `#242c34` | Hovered row or control |
| `--color-input` | `#10151a` | Form field background |
| `--color-border` | `#262e36` | Standard separator |
| `--color-border-strong` | `#3a444e` | Stronger boundary |
| `--color-text` | `#e8ecef` | Primary text |
| `--color-text-secondary` | `#aeb7bf` | Supporting text |
| `--color-text-muted` | `#7f8a94` | Metadata and helper text |
| `--color-text-disabled` | `#5e6870` | Disabled control text |
| `--color-accent` | `#9fd0df` | Focus ring, active navigation, selected data |
| `--color-accent-action` | `#e8ecef` | Primary button fill (light neutral, not the accent) |
| `--color-positive` | `#7fc49b` | Valid or normal state |
| `--color-warning` | `#dcb271` | Warning state |
| `--color-critical` | `#e28a8b` | Critical state |
| `--color-info` | `#94bfe0` | Informational state |
| `--color-unavailable` | `#7f8a94` | Missing or unsupported state |

Rules:

- Pair every colour that signals state with a text label or icon. Colour alone is not enough.
- No gradients, glows, pure black, or accent colour used as decoration.
- Use the `--color-*` names in new code. `index.css` also defines short aliases (`--bg`, `--sidebar`, `--surface`, `--text`, `--muted`, `--cyan`, `--green`, `--amber`, `--red`). `--surface-2` and `--border` are not defined; do not use them.

## Typography

- **Family:** `"Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif` (`index.css`). System fonts only; nothing is loaded from a third-party host.
- **Body:** 14px, line-height 1.5 (`body` in `index.css`).
- **Supporting labels and metadata:** 11–13px.
- **Section headings:** 15–16px.
- **Metric values:** `clamp(22px, 2vw, 28px)`, weight 500 (`.metric-value__number` in `App.css`).
- **Telemetry numerals:** `font-variant-numeric: tabular-nums`, so values align in columns. No monospace font is used.

## Spacing, sizing and shape

| Token | Value | Token | Value |
|---|---:|---|---:|
| `--space-1` | 4px | `--radius-sm` | 6px |
| `--space-2` | 8px | `--radius-md` | 9px |
| `--space-3` | 12px | `--radius-lg` | 12px |
| `--space-4` | 16px | `--layout-sidebar` | 240px |
| `--space-5` | 20px | `--layout-content-max` | 1500px |
| `--space-6` | 24px | | |
| `--space-8` | 32px | | |
| `--space-10` | 40px | | |

- Breakpoints in `App.css`: 1120px, 900px (sidebar becomes a drawer), 600px and 360px.
- Use 16–20px panel padding and 16px page gutters on narrow screens.
- Metric groups use three or four columns on wide screens and reflow at the breakpoints.
- Minimum height of buttons, icon buttons and navigation rows is 36px. See [Known gaps](#known-gaps).

## Components

- **Navigation.** Five groups: Monitor, Vehicle, Analytics, Records, System. Visible pages depend on role (`frontend/src/data/roles.ts`: `owner`, `mechanic`, `fleet`). The current page has `aria-current="page"`. Below 900px the sidebar opens as a modal drawer: Escape closes it and returns focus to the menu button, and Tab wraps inside it.
- **Top bar.** Page identity, the ICE/EV switch (`aria-pressed`), the source badge, and icon buttons for alerts and hardware. Icon-only buttons have an `aria-label`.
- **Source badge.** Label from `sourceLabel()` in `frontend/src/utils/source.ts`; tone from `sourceTone()` in `AppShell.tsx`. `DISCONNECTED` and `ERROR` are critical; `CONNECTING` is warning; `SIMULATOR` is info; a connected `OBD-II · port` is positive. Positive means the adapter link is up, not that the vehicle is healthy. A connected simulator is never shown as positive.
- **Source card** (`.source-cards`, `.source-card`, `.source-card--active`, `.source-card__field`, `.source-card__controls`). Two cards on Connect, one per source, in a two-column grid. A card has a header with icon, name and state badge, a sentence of description, optional fields, and controls pinned to the bottom. The active card gets an accent border and an inset 1px accent ring. Errors from a failed switch appear inside the OBD-II card as `.inline-error`. Radius `--radius-md`, padding 20px, background `--color-surface-subtle`.
- **Report mode switch** (`.report-mode`). A `.segmented-control` with `aria-pressed` buttons plus one line saying what the mode scores.
- **Report summary** (`.report-summary`, `__score`, `__meta`, `__actions`). The overall score at 40px weight 500 with a muted `/100`, the window and sample count, a badge when the data is simulated, and the Download PDF and Download text buttons.
- **Score bar** (`.score-list`, `.score-list__bar`). One row per scored system: name (160px column), an 8px bar filled with `--color-accent` to the score's percentage, and the value right-aligned with tabular numerals. The bar has `role="img"` and an `aria-label` such as "Cooling 85 out of 100". The bar is not coloured by severity; findings carry severity.
- **Finding list** (`.finding-list`). Severity badge and title, a line with system and evidence, then the explanation. Rows are separated by a hairline.
- **Chart grid** (`.chart-grid`, `.chart-card`). One card per recorded signal with the signal name and unit.
- **Upload zone** (`.upload-zone`, `--active`, `__actions`). A dashed 1px `--color-border-strong` border, `--radius-lg`, 32px by 24px padding, centred icon, file name or prompt, size or limit text, and actions. Dragging a file over it sets `--active` (raised surface, accent border). It is operable by keyboard through its Choose file and Clear buttons; the hidden file input is skipped in the tab order. The page rejects non-`.csv` and files over 10 MB with an inline error before upload.
- **Page heading.** Title and one-line description from `pageCopy` in `AppShell.tsx`.
- **Metric row.** Label, value, unit, timestamp or age, and source. Tabular numerals.
- **Panel.** Groups related work only. No empty panel shells.
- **Alert row.** Severity label, parameter, measured value and threshold, time, source, evidence, recommended action, and acknowledgement state.
- **Telemetry table.** Parameter, value and unit, quality, source, timestamp. Stacks into rows on narrow screens; if it cannot stack, it scrolls inside a labelled region.
- **Chart.** Time axis, signal name and unit, source label, light grid, readable tooltip, and a data-specific empty state. Charts are a small in-house SVG component. Do not reuse a synthetic chart on a page whose data it does not represent.
- **Empty, loading and error states.** One sentence of explanation and a next step. A failure never reads as success.
- **Buttons and forms.** Native elements. The focus ring is a 2px `--color-accent` outline with a 3px offset (`index.css`). A disabled control should say why it is unavailable. Do not make a placeholder action look operational.

## Pages

Page IDs as used in navigation, with the heading each shows (`pageCopy` in `AppShell.tsx`).

| Page | Heading | Rule |
|---|---|---|
| Overview | Overview | Source and freshness first, then current condition and active alerts, then data-backed trends only. |
| Live Cockpit | Live monitoring | Current supported readings with source and time. A gauge needs a defined range and interpretation. |
| Diagnostics | Diagnostics | Supported measurements and their validity. DTC and freeze-frame data are shown as unavailable. |
| Safety Centre | Safety centre | Active alerts kept separate from acknowledged history. Keep evidence and recommended action. |
| Trip Analytics | Trip analytics | Stored trips and calculated metrics. Unavailable metrics stay labelled unavailable. |
| Fuel & Engine | Engine analytics | Only signals the source supplies. Otherwise state the missing capability. |
| Battery & Energy | Battery analytics | Only supplied EV measurements. State the BMS integration boundary. |
| Maintenance | Maintenance | No recommendation model exists. Show the capability boundary, not a completed schedule. |
| Vehicle History | Vehicle history | Stored telemetry records, kept distinct from diagnostic events. |
| Reports | Reports | Live and CSV modes share one report: score, system bars, findings with evidence, charts, text and PDF downloads. A report that cannot be built shows the reason, not a placeholder score. |
| Connect | Hardware & connections | Source cards, port list and simulator scenarios. Never show a connected device the app has not detected; show the failure reason when a connection fails. |
| Settings | Settings | Real preferences, kept separate from informational adapter status. |

## Charts and motion

- Use lines for timestamped samples and bars for measured comparisons. A gauge needs a documented range.
- Keep one highlighted series at a time. A signal keeps the same colour in every view.
- Give every axis a unit. Do not interpolate or draw missing values.
- Transitions: 140ms for colour changes and 180ms for the drawer, both `ease-out`. Do not animate telemetry values or flash alerts.
- With `prefers-reduced-motion: reduce`, transition and animation durations drop to 0.01ms and smooth scrolling is disabled (`index.css`).
- Do not add a motion library without a measured need.

## Accessibility

- Keyboard order follows visual order. Every interactive element has a visible focus ring.
- Headings are semantic. Icon-only controls have names. Status text never relies on colour alone.
- Charts need an adjacent text summary or an accessible label.
- Contrast of the text tokens on their surfaces has not been measured with a tool. Measure before adding new colour pairs.

## Verification

Run these before a release:

- `npm run build` in `frontend/` (TypeScript project check and Vite bundle). Recorded results are in [the consolidated audit](../audit/AUDIT.md).
- `npm run lint` cannot start on the audit machine: Windows Application Control blocks the Oxlint native binding. This is an environment block, not a code result.
- The frontend has no unit test runner. Browser checks cover the rest.
- Browser review at 1440px, 1024px, 768px and 375px: no page-level horizontal overflow; drawer open, close and focus return; every page visible to each role; simulator and OBD-II states; empty, loading and error states.
- Reduced motion: transitions resolve to near-zero duration.

## Known gaps

Found on 2026-12-03 while rewriting this document. None is changed by this document update.

1. **Control height.** `.button`, `.icon-button` and `.nav-item` use a 36px minimum height, set deliberately in the 2026-12-03 redesign. The earlier 40px rule is retired.
2. **Font-size scale.** `App.css` uses literal sizes from 10px to 28px. There is no tokenised type scale.
3. **Literal colours.** `frontend/src/App.css` lines 894–895 (`#d3dade`), 1052–1054 (`#f3babc`, `#2a1e22`, `#684247`) and 1250 (`rgba(5, 10, 14, 0.68)`). `frontend/src/index.css` lines 100–101 (`#286d78` selection background, `#fff` selection text).
4. **Radius literals.** `border-radius: 6px` at `App.css` lines 229 and 604, and `4px` at line 769, alongside the `--radius-*` tokens.
5. **Breakpoints.** The earlier audit cited a 760px breakpoint. `App.css` has no such breakpoint; the values are listed under Spacing.
6. **Contrast.** Not measured (see Accessibility).
