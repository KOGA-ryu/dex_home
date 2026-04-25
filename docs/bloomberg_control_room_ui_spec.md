# Bloomberg-Derived Control Room UI Spec

Status: active local design spec  
Applies to: `python/dex_ui` in `dex_home`  
Source inputs:
- `../_archive/rudedude_legacy/rudedude_dirty_snapshot_2026-04-20/docs/90_archive/working/ui_teardown_drafts/ui_teardown_bloomberg_terminal_v1.md`
- `../_archive/rudedude_legacy/RD_UI_v1/docs/chart_instrument_legacy/terminal_design_system.md`

This is a repo-local implementation spec for the Dex control room. It uses the
Bloomberg teardown as a measurement-and-containment reference, not as a screen
copy brief.

## Locked Reading

The control room should feel like a dense workstation:

- terminal-inflected, not retro
- pane-based, not card-based
- stable under pressure
- keyboard-friendly
- low-decoration
- explicit about status, blockers, and ownership of space

The right borrowing is:

- rigid geometry
- hard panel seams
- dense tables and lists
- summary-to-detail drilldown
- in-context status
- semantic color with redundant labels

The wrong borrowing is:

- Bloomberg branding
- literal Bloomberg chrome
- rainbow finance accents
- “dark mode” as the whole design concept

## Pattern Mapping

### `bloomberg_terminal.rigid_measurement_lattice`

Use explicit shell tokens:

- flat panel surfaces
- 1px seams
- zero-radius controls and panes
- compact row rhythm
- monospace-first operator typography

For `dex_home`, this means the hierarchy tab should read as one measured shell,
not a pile of soft cards.

### `bloomberg_terminal.hard_panel_minima_and_tab_stack`

Panels keep hard jobs and hard minima. When space is tight:

- secondary surfaces should compress last
- they should tab, dock, or demote before they collapse into overlap

For `dex_home`, the lane board and inspector stay primary. Mission Control and
secondary status surfaces should give way first.

### `bloomberg_terminal.single_scroll_owner`

One region owns scroll for each axis.

For `dex_home`:

- the lane board owns its own vertical scroll
- each detail/preview console owns its own scroll
- the whole page should not become a nested-scroll trap

### `bloomberg_terminal.dense_filterable_result_grid`

Read-heavy work should use dense, scan-friendly rows rather than roomy cards.

For `dex_home`:

- lane entries
- roster rows
- session lists
- approvals and pack lists

should all prefer compact row rhythm and aligned scanning.

### `bloomberg_terminal.summary_to_detail_drilldown`

Summary and detail stay adjacent.

For `dex_home`:

- lane board stays on the left
- selected details and refs stay on the right
- actions stay directly under the selected detail

The user should not lose the active packet/seed frame just to inspect it.

### `bloomberg_terminal.in_context_status_and_blockers`

Blocked or unavailable actions must explain themselves in the same working
surface.

For `dex_home`:

- disabled action reasons stay directly below the action row
- status bar remains a narrow shell indicator, not the only error surface

### `bloomberg_terminal.semantic_color_with_redundancy`

Color helps, but words still carry meaning.

For `dex_home`:

- `ready`, `reported`, `accepted`, `blocked`, `stale` stay explicit as text
- color may reinforce state, but never replace the label
- accept/reject buttons may use semantic color because the text already carries
  the action

### `bloomberg_terminal.panel_local_render_isolation`

Background refresh should not freeze the whole workstation shell.

For `dex_home`:

- passive refresh updates state quietly
- explicit mutating actions may show busy state
- the hierarchy tab must not globally disable itself for ordinary polling

## Visual Direction

### Palette

- shell background: dark graphite, not pure black
- panel surfaces: slightly lighter graphite
- borders: cool gray seams
- text: warm light gray
- muted text: restrained gray-blue
- amber: focus / active command path
- cyan: secondary analytical context
- green / red: only for semantic accept / reject / positive / negative meaning

### Typography

- monospace-heavy and numeric
- short labels
- compact headers
- no oversized hero text

### Surfaces

- flat panes
- thin separators
- low shadow or none
- low radius / square controls
- hierarchy by contrast and spacing, not ornament

## Current `dex_home` Translation

The hierarchy-first control room should read as:

1. root overview strip
2. dense lane board
3. adjacent detail and refs inspector
4. explicit action row
5. mission-control launch surface

The session shell remains a lower-level tab and should inherit the same shell
language instead of looking like a separate product.

## Non-Goals

- no literal Bloomberg layout copy
- no fake CRT nostalgia
- no consumer dashboard cards
- no purple-accent product chrome
