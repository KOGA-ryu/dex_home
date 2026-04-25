# Operator-IDE Function Registry

This registry seeds the reusable UI-function set for operator control rooms.

## Registry Schema

Each function uses this fixed structure:

```yaml
function_id:
surface:
purpose:
primary_entity:
read_sources:
write_commands:
availability_law:
busy_scope:
selection_open_behavior:
failure_receipt_behavior:
keyboard_expectations:
acceptance_checks:
```

## Seeded Function Set

### `navigation_rail`

```yaml
function_id: navigation_rail
surface: left rail
purpose: switch the active navigator/tool-window container
primary_entity: view_container
read_sources:
  - workbench layout state
  - available lane/tool definitions
write_commands: []
availability_law: always available; selection changes container focus only
busy_scope: none for passive navigation
selection_open_behavior: single click changes active container; no workspace tab opens
failure_receipt_behavior: no receipt; invalid state falls back to default container
keyboard_expectations:
  - focusable from keyboard
  - next/previous container shortcuts
acceptance_checks:
  - switching rail entries never mutates packet/session truth
  - rail selection survives passive refresh
```

### `navigator_tree`

```yaml
function_id: navigator_tree
surface: left navigator pane
purpose: browse lane-grouped seeds, packets, and decisions
primary_entity: hierarchy_entry
read_sources:
  - project status JSON
  - derived lane view model
write_commands: []
availability_law: always available when hierarchy project is loaded
busy_scope: local pane refresh only
selection_open_behavior:
  - single click updates preview/inspector context
  - double click or Enter opens/focuses a workspace tab
failure_receipt_behavior: empty/error states render inline in the navigator
keyboard_expectations:
  - arrow navigation
  - Enter opens tab
  - type-to-search is preferred
acceptance_checks:
  - selecting an item does not create a tab
  - opening an item creates or focuses exactly one workspace tab per identity key
```

### `workspace_tabs`

```yaml
function_id: workspace_tabs
surface: center workspace
purpose: hold the currently opened seed, packet, and decision work surfaces
primary_entity: opened_workspace_item
read_sources:
  - workspace tab state
  - selected hierarchy entity
  - project status JSON
write_commands:
  - materialize seed
  - start packet
  - decide packet
availability_law: tab content actions derive from selected entity and command runtime state
busy_scope: active tab action group only
selection_open_behavior:
  - open item becomes a tab
  - tab persists independently from preview selection
failure_receipt_behavior:
  - failures render inline in the tab and emit receipts to output/events
keyboard_expectations:
  - next/previous tab
  - close tab
  - reopen/focus existing tab by identity
acceptance_checks:
  - passive refresh preserves open tabs
  - action success refreshes truth and keeps/focuses the relevant tab
```

### `context_inspector`

```yaml
function_id: context_inspector
surface: right dock / inspector tab
purpose: show current entity details, refs, prerequisites, and status explanation
primary_entity: active_workspace_or_preview_item
read_sources:
  - selected/opened entity
  - project status JSON
write_commands: []
availability_law: content depends on current selection or active workspace tab
busy_scope: none; mirrors current truth
selection_open_behavior: follows current preview or active tab context
failure_receipt_behavior: missing detail renders as inline empty state
keyboard_expectations:
  - focusable panel
  - copy/select refs
acceptance_checks:
  - inspector never becomes the primary work surface
  - refs and prerequisites stay visible without leaving the active workspace
```

### `bottom_tool_dock`

```yaml
function_id: bottom_tool_dock
surface: bottom dock
purpose: host supporting output-oriented tools
primary_entity: dock_view
read_sources:
  - events feed
  - command results
  - session state
  - launch results
write_commands: []
availability_law: always available; view tabs may show empty states
busy_scope: per-dock-view only
selection_open_behavior: switching dock tabs never changes primary workspace selection
failure_receipt_behavior:
  - command failures append to output/events
  - dock remains usable after failure
keyboard_expectations:
  - next/previous dock tab
  - focus output console
acceptance_checks:
  - events/output are default-primary dock views
  - session shell and launch results remain secondary supporting tools
```

### `action_toolbar`

```yaml
function_id: action_toolbar
surface: workspace-local action strip
purpose: expose lawful actions for the active seed, packet, or decision
primary_entity: actionable_workspace_item
read_sources:
  - active workspace item
  - derived action state
write_commands:
  - packet create from seed
  - packet start
  - packet decide
availability_law: derived quickly from current context; no command execution in availability checks
busy_scope: local action group or active tab only
selection_open_behavior: action execution does not change tab identity by itself
failure_receipt_behavior:
  - disabled reasons appear adjacent to the action strip
  - command failures append to output/events and inline tab feedback
keyboard_expectations:
  - toolbar actions are keyboard-triggerable
  - disabled reason remains discoverable
acceptance_checks:
  - passive refresh never globally disables the workbench
  - only mutating action groups show busy state
```

### `status_bar`

```yaml
function_id: status_bar
surface: bottom status bar
purpose: show compact global and contextual state
primary_entity: workspace_status
read_sources:
  - project manifest/status
  - active workspace item
  - command runtime state
write_commands: []
availability_law: always visible with compact high-value signals only
busy_scope: none
selection_open_behavior: reflects current workbench focus
failure_receipt_behavior:
  - discreet progress in status bar
  - severe blocking failures may elevate beyond status bar
keyboard_expectations:
  - focusable widgets only if actionable
acceptance_checks:
  - left side is global
  - right side is contextual
  - no verbose log text in the status bar
```

### `command_strip`

```yaml
function_id: command_strip
surface: top command strip
purpose: expose global project context, refresh, quick actions, and command/search entry
primary_entity: workspace_command_context
read_sources:
  - project manifest
  - refresh/runtime state
write_commands:
  - refresh hierarchy/session state
  - future command palette actions
availability_law: always visible; specific quick actions derive from current context
busy_scope: command strip controls only
selection_open_behavior: no workspace mutation from passive focus changes
failure_receipt_behavior: refresh and command errors emit to output/events and may surface brief inline notices
keyboard_expectations:
  - command/search focus shortcut
  - refresh shortcut
acceptance_checks:
  - no oversized page header
  - project context and quick actions remain compact
```

### `orchestration_launcher`

```yaml
function_id: orchestration_launcher
surface: right dock / Mission Control
purpose: configure and launch bounded operator terminal rosters
primary_entity: terminal_roster
read_sources:
  - project status
  - hat presets
  - available terminal profiles
write_commands:
  - terminal roster launch
availability_law: enabled when launch specs are valid and a terminal backend is available
busy_scope: Mission Control pane only
selection_open_behavior: roster editing is independent from workspace tab focus
failure_receipt_behavior:
  - launch validation renders inline
  - launch results append to launch-results dock and events/output
keyboard_expectations:
  - editable roster rows
  - launch shortcut after validation
acceptance_checks:
  - launcher does not auto-run workflow commands after opening terminals
  - roster preview shows repo, assignment, docs, and non-goals per row
```

### `receipts_output_console`

```yaml
function_id: receipts_output_console
surface: bottom dock / output
purpose: retain durable receipts for command success, failure, and process output
primary_entity: command_receipt
read_sources:
  - controller command-finished events
  - backend error events
write_commands: []
availability_law: always available
busy_scope: none
selection_open_behavior: console selection does not affect primary workspace state
failure_receipt_behavior: this is the primary receipt surface
keyboard_expectations:
  - copy output
  - clear/filter in future
acceptance_checks:
  - all mutating commands emit receipts here
  - failures are visible even if the initiating tab loses focus
```

## Reuse Rule

When applying this registry to another app:

- keep the schema unchanged
- swap entity names and command mappings
- preserve the distinction between:
  - navigator
  - workspace
  - right dock
  - bottom dock
  - status bar
  - orchestration
