# `dex_home` Workbench Spec

Status: build sheet for the next `python/dex_ui` shell refactor

This spec converges the current transitional UI into a **single-workbench
operator IDE**.

## Locked Shell Grammar

### Top Command Strip

Purpose:

- hold project context
- expose refresh
- expose a small set of quick actions
- provide a compact command/search entry

Rules:

- no hero header
- no large dead-space overview cards
- global controls only
- keep it one measured strip across the top of the workbench

Required content:

- current project id / phase / milestone
- refresh action
- compact quick action cluster
- command/search field placeholder

### Left Workbench Rail + Navigator

Purpose:

- act like an IDE navigation rail plus explorer
- select which tool-window/navigator family is active
- browse lane-grouped hierarchy items

Rules:

- rail selects containers; it does not fire business actions
- navigator tree groups by Root, UI Manager, Backend Manager, Builders
- state labels remain explicit: `ready`, `materialized`, `active`, `reported`,
  `accepted`, `blocked`, `stale`
- single click previews
- double click or Enter opens/focuses a workspace tab

Navigator data:

- template seeds
- packets
- decision backlog items
- readiness / drift / dependency cues

### Center Packet Workspace

Purpose:

- become the primary working surface
- replace the current “details plus buttons” model with true opened-item tabs

Rules:

- one tab per opened seed, packet, or decision identity
- active tab is the primary context for actions and status
- opening an already-open item focuses the existing tab
- tabs persist through passive refresh

Required workspace tab kinds:

1. `SeedWorkspace`
   - objective
   - readiness/materialization state
   - write scope vs context refs
   - dependency summary
   - materialize action

2. `PacketWorkspace`
   - packet identity / owner / status
   - assignment/session linkage
   - runtime parent vs graph-only prerequisites
   - start action when lawful
   - packet-local receipts summary

3. `DecisionWorkspace`
   - report identity
   - expected decider role
   - summarized proof/risk context
   - accept / reject actions

### Right Dock

Tabs:

- `Inspector`
- `Refs`
- `Mission Control`

Rules:

- right dock is supporting but persistent
- Mission Control lives here, not in the bottom dock
- inspector follows current preview or active tab context
- refs remain copyable and visible without leaving the active workspace

### Bottom Tool Dock

Tabs:

- `Events`
- `Output / Receipts`
- `Session Shell`
- `Launch Results`

Rules:

- this is supporting space, not primary workflow space
- default emphasis is `Events` and `Output / Receipts`
- `Session Shell` is retained but demoted into the workbench dock
- `Launch Results` is where Mission Control receipts accumulate

### Status Bar

Left side:

- project/global flow state
- active refresh/progress state when discreet
- decision backlog count or blocking state if warranted

Right side:

- active workspace item kind/id
- session context when relevant
- contextual mode indicators

Rules:

- blocking problems escalate only when needed
- no scrolling or verbose text
- no duplicate information already dominant in the workspace

## Surface Contracts

## `DexWorkbenchSurfaceSpec`

```yaml
top_command_strip:
  owns:
    - project context
    - refresh
    - quick actions
    - command/search entry
  excludes:
    - packet detail
    - verbose status
    - orchestration results

left_navigator:
  owns:
    - rail selection
    - hierarchy tree
    - preview selection
  excludes:
    - mutating workflow actions
    - output receipts

center_workspace:
  owns:
    - opened work tabs
    - primary actions
    - inline disabled reasons
    - tab-local summaries
  excludes:
    - global logs
    - terminal roster editing

right_dock:
  owns:
    - inspector
    - refs
    - mission control
  excludes:
    - durable receipts

bottom_dock:
  owns:
    - events
    - output receipts
    - session shell
    - launch results
  excludes:
    - primary packet editing

status_bar:
  owns:
    - compact global state
    - compact contextual state
  excludes:
    - detailed blockers
    - long-running logs
```

## State / Model Contracts

### `WorkbenchLayoutState`

```yaml
active_rail_container:
open_workspace_tabs:
active_workspace_tab:
active_right_dock_tab:
active_bottom_dock_tab:
split_ratios:
```

### `NavigatorState`

```yaml
lanes:
preview_selection:
filter_text:
expanded_groups:
```

### `WorkspaceTabState`

```yaml
tabs:
  - tab_id:
    entity_kind:
    entity_key:
    title:
    dirty_ui_state:
active_tab_id:
```

### `InspectorState`

```yaml
source_mode: preview_or_active_tab
entity_key:
detail_payload:
linked_refs:
```

### `BottomDockState`

```yaml
active_view:
events_feed:
output_receipts:
session_shell_state:
launch_results:
```

### `CommandRuntimeState`

```yaml
active_commands:
  - command_id:
    scope: local_pane_or_tab
    label:
last_receipts:
last_errors:
```

### `MissionControlState`

```yaml
available_profiles:
roster_rows:
launch_preview:
launch_results:
```

## Controller Rules

1. `project status` JSON remains the primary hierarchy truth.
2. UI derives grouping, preview models, and tab content from shared truth.
3. UI never invents packet legality.
4. Passive refresh never globally disables the shell.
5. Mutating actions only disable:
   - their local action strip
   - or their local tool pane
6. No optimistic packet-state mutation.
   - command succeeds
   - controller refreshes truth
   - surfaces reconcile from refreshed truth
7. All command outcomes emit durable receipts to:
   - `Output / Receipts`
   - and a shorter event entry to `Events`
8. Preview selection survives refresh if the entity still exists.
9. Open workspace tabs survive refresh independently from preview selection.

## Action Mappings

### Materialize Seed

- command:
  - `dex packet create --from-seed ...`
- enabled when:
  - current seed state is `ready`
- disabled reason lives:
  - inline in the active `SeedWorkspace`
- busy scope:
  - active seed tab only
- success render:
  - output receipt
  - events entry
  - refreshed tab state, now showing materialized packet linkage
- failure render:
  - inline tab notice
  - output receipt
  - events entry
- reselection:
  - keep the same workspace tab focused

### Start Packet

- command:
  - `dex packet start ...`
- enabled when:
  - current packet state is lawful to start
- disabled reason lives:
  - inline in `PacketWorkspace`
- busy scope:
  - active packet tab only
- success render:
  - output receipt
  - events entry
  - packet workspace updates with assignment/session linkage
- failure render:
  - inline tab notice
  - output receipt
  - events entry
- reselection:
  - keep packet tab focused

### Accept / Reject Decision

- command:
  - `dex packet decide ...`
- enabled when:
  - current decision item is in backlog
  - current decider role is known
- disabled reason lives:
  - inline in `DecisionWorkspace`
- busy scope:
  - active decision tab only
- success render:
  - output receipt
  - events entry
  - refreshed packet/decision state
- failure render:
  - inline tab notice
  - output receipt
  - events entry
- reselection:
  - keep the decision tab focused if the entity still exists
  - otherwise focus the related packet tab if open

### Launch Terminals

- command:
  - Mission Control launcher
- enabled when:
  - roster rows are valid
  - terminal automation backend is available
- disabled reason lives:
  - inline in `Mission Control`
- busy scope:
  - Mission Control pane only
- success render:
  - launch results appended to `Launch Results`
  - summary receipt appended to output/events
- failure render:
  - inline Mission Control notice
  - output receipt
  - events entry
- reselection:
  - keep Mission Control focused

## Mission Control Pattern

## `MissionControlPatternSpec`

Purpose:

- configure and launch a bounded operator roster without displacing the primary
  packet workspace

Roster rules:

- keep the roster editable as rows
- validate before launch
- preview exact startup brief before opening terminals
- never auto-run workflow commands inside launched terminals in this cut

Default `dex_home` hats:

- Root Dex
- UI Manager
- Backend Manager
- UI Builder
- Verifier

Required row fields:

- hat
- profile
- title
- repo root
- docs to read first
- assignment
- non-goals

Launch preview structure:

- window index
- hat
- profile
- custom title
- repo root
- printed startup brief

Launch result handling:

- one result row per launched terminal
- success/failure retained in `Launch Results`
- receipt summary emitted to `Output / Receipts`

Explicit non-goals:

- no automatic workflow command execution after launch
- no packet creation side effects from opening terminals
- no terminal orchestration logic hidden in the status bar

## Transitional Notes

The current top-level split:

- `Hierarchy Control Room`
- `Session Shell`

is transitional.

The target shell is:

- one workbench window
- one center workspace
- one right dock
- one bottom dock

with the current session shell preserved as a docked supporting tool instead of
a competing top-level mode.

## Acceptance Criteria

- navigator single-click previews without opening tabs
- navigator double-click or Enter opens/focuses workspace tabs
- center workspace is visually and behaviorally dominant
- inspector and refs move to the right dock
- Mission Control moves to the right dock
- events/output/session shell/launch results live in the bottom dock
- passive refresh never freezes the whole workbench
- all mutating actions emit durable receipts
- status bar stays compact and split into global vs contextual state
