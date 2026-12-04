# OBD-X dashboard master brief

This is the product brief for the dashboard's visual system. Token values,
component rules and page rules live in [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md);
this file does not repeat them. The code in `frontend/src/index.css` and
`frontend/src/App.css` remains authoritative.

## Product and interface

- **Product:** local vehicle telemetry and screening dashboard.
- **Primary context:** desktop or mobile browser, often glanced at while
  stationary; essential safety and source status must remain explicit.
- **Visual direction:** dark instrument-panel surfaces, a restrained cyan
  accent, and clear severity colours. Avoid decorative motion that competes
  with telemetry.
- **Data truth:** distinguish measured, simulated, unavailable, stale and
  synthetic values. Do not invent a numeric sensor reading to fill an empty
  state.

## Maintaining the interface

- Keep component styles token-driven. Add colours as tokens in
  `frontend/src/index.css` rather than as literals in components. Remaining
  literals are listed under Known gaps in DESIGN_SYSTEM.md.
- Keep unavailable sections visibly unavailable. Do not make a disabled or
  placeholder action look operational.
- At narrow widths, stack card groups and let the page scroll vertically.
  Avoid horizontal page overflow.
- Focus indicators must stay visible. Hover states must not shift layout.
- Charts need an adjacent text summary or an accessible label.
- Never rely on colour alone for alert severity or source state.
- Keep keyboard focus order aligned with visual order. Give icon-only
  controls an accessible name.
- Respect `prefers-reduced-motion`. Remove non-essential transitions and
  animation for users who request reduced motion.

## Verification

Run the checks listed in [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md#verification).
Current audit evidence and remaining limitations are recorded in
[the consolidated audit](../audit/AUDIT.md).
