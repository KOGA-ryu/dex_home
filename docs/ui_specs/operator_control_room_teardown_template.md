# Reusable Operator Control Room Teardown Template

Use this template when turning an existing product UI or a reference product
into an implementation-ready operator-workbench spec.

## Output Contract

Every teardown should produce:

- a source ledger
- a shell-pattern set
- a function registry
- a concrete app spec
- acceptance rules tied to visible behavior and controller logic

## ShellPatternSpec

Use this fixed schema for each extracted shell pattern:

```yaml
pattern_id:
source_family:
shell_role:
placement_rule:
interaction_rule:
state_logic_implication:
anti_patterns:
reuse_notes:
```

## Required Pattern Families

### 1. Workbench Shell

Define:

- what counts as the primary work surface
- what counts as navigation
- what counts as supporting/docked tools
- what belongs in status vs inspector vs output

Extract:

- center-of-gravity rule
- persistent layout rule
- restore/reopen behavior
- primary vs supporting surface precedence

### 2. Navigation Rail / Tool-Window Selector

Define:

- whether the rail opens containers or executes actions
- icon/label expectations
- relationship to the navigator pane

Anti-patterns:

- mixing global actions with view switching
- using the rail as a miscellaneous toolbar

### 3. Navigator Tree / Explorer

Define:

- tree/list structure
- grouping law
- preview vs open behavior
- selection persistence

State implications:

- selection must be cheap to recompute
- preview should not mutate open-workspace state

### 4. Center Workspace

Define:

- what opens as a tab
- what the tab identity key is
- focus/restore behavior
- when split views are allowed

State implications:

- open tabs persist independently of transient preview selection
- tab contents are the primary context for actions and status

### 5. Right Dock / Inspector Utilities

Define:

- what stays docked to the right
- what is contextual vs global
- when content is selection-driven vs independently persistent

State implications:

- inspector mirrors current workspace/preview context
- utility panes may hold their own local UI state

### 6. Bottom Tool Dock

Define:

- which views belong to bottom-dock supporting space
- which view is default-primary
- what emits logs, receipts, process output, or terminal-like interaction

State implications:

- tool-dock views should not own core workflow selection
- action results should flow here as durable receipts

### 7. Command Strip / Toolbar

Define:

- fast global actions
- local action groups
- search/command affordances
- what can be shown persistently vs overflowed

State implications:

- enable/disable must be fast
- real work must happen in controller/backend commands

### 8. Status Bar

Define:

- global state on the left
- contextual state on the right
- discreet progress vs escalated errors

State implications:

- no verbose chatter
- only persistent, high-value signals belong here

### 9. Orchestration Pattern

Define:

- multi-agent / launch / roster / queue control surfaces
- whether orchestration is a side tool or primary workspace
- how launch results and failures are surfaced

State implications:

- roster builder and launch receipts are separate concerns
- orchestration setup should not block the main workspace

## ControllerLogicSpec

Use this fixed schema for each action-bearing surface:

```yaml
controller_id:
surface:
read_truth:
derived_view_model:
availability_law:
busy_scope:
command_mapping:
success_render:
failure_render:
reselection_rule:
refresh_rule:
```

## WorkbenchFunctionSpec

Use this fixed schema for each implementation-ready UI function:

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

## Extraction Heuristics

- Prefer official product or platform docs for shell law.
- Use overlay/design notes for density and tone only.
- Preserve the distinction between:
  - navigation
  - workspace
  - supporting tool windows
  - transient notifications
- Tie every action to:
  - the truth it reads
  - the command it invokes
  - the place where success or failure is shown

## Anti-Patterns

- equal-weight dashboard cards replacing a workbench
- putting primary work into the inspector
- putting global orchestration into the status bar
- bottom docks holding core workflow selection
- global busy overlays for background refresh
- actions whose enablement is inferred by the widget instead of derived from
  shared state
- tabs that are really buttons or buttons that really open tools

## Reuse Notes

For future apps:

- start from the shell-pattern set before drawing screens
- define the function registry before building widgets
- write the concrete app spec only after layout grammar and action law are
  stable
