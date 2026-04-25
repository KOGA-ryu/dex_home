# `dex_home` Codex-Bloomberg Shell Spec

Status: preferred next-shell design for `python/dex_ui`  
Use for: the next real UI refactor after the current transitional control-room tab

This is the combined design sheet for `dex_home`, using exactly three source
families:

- **Codex app teardown**
  for shell behavior, thread-first supervision, inline review, and composer-as-control-surface
- **IDE/operator teardown**
  for workbench container law, tabs, docks, status bar, and action enablement
- **Bloomberg-derived local spec**
  for density, seams, panel containment, scroll ownership, and workstation tone

## Locked Read

The next `dex_home` UI should feel like:

- a **Codex-style agent workbench**
- rendered with **Bloomberg discipline**
- and structured with **IDE container law**

The correct synthesis is:

- **Codex** for what gets attention first
- **IDE grammar** for how panes, tabs, docks, and actions are organized
- **Bloomberg** for how the shell is measured and rendered

The wrong synthesis is:

- copying ChatGPT softness
- copying Bloomberg literally
- building a panel dashboard with equal-weight boxes
- hiding operator state behind overly conversational framing

## The Shell In One Sentence

`dex_home` should become a **thread-first operator IDE**:

- left sidebar for shell capabilities and project/task switching
- center-left execution thread as the dominant work surface
- center-right artifact workspace for files, diffs, inspector, refs, and mission control
- bottom dock for terminal, output, events, and launch results
- pinned composer/control surface above the bottom dock
- thin status line for global and contextual state

## Canonical Layout

```text
+----------------------------------------------------------------------------------+
| TOP COMMAND STRIP                                                                |
| project | phase | milestone | refresh | quick actions | command/search           |
+-----------+-----------------------------------+----------------------------------+
| SHELL NAV  | EXECUTION THREAD                 | ARTIFACT WORKSPACE               |
|            |                                   | tabs: Summary | Packet | Files  |
| New chat   | narrative, progress, review,      |      Diff | Inspector | Refs    |
| Search     | changed files, evidence groups,   |      Mission Control            |
| Plugins    | inline receipts, comments         |                                  |
| Automations|                                   | file tree / editor / inspector  |
|------------|-------------------------------+---+----------------------------------|
| projects   | COMPOSER / CONTROL SURFACE    |                                      |
| task list  | + context | access | model | send/stop                               |
+------------+---------------------------------------------------------------------+
| BOTTOM DOCK: Events | Output/Receipts | Terminal | Launch Results | Session Shell |
+----------------------------------------------------------------------------------+
| STATUS BAR: global left                                                context right|
+----------------------------------------------------------------------------------+
```

## Panel Roles

### 1. Shell Navigation Sidebar

Purpose:

- shell-level navigation, not task-level mutation
- project/task switching
- access to adjacent capability surfaces

Sections:

- top capability actions:
  - `New Task`
  - `Search`
  - `Skills`
  - `Automations`
- project list
- task/thread list for the selected project
- settings/footer controls

Design treatment:

- Codex grammar:
  capability-first, project-scoped switching
- Bloomberg styling:
  narrow, flat, dense rows, muted by default
- IDE law:
  this is a navigator surface, not a toolbar

Behavior:

- selecting a project updates the thread list
- selecting a thread previews/focuses that execution context
- shell-nav actions never directly mutate packet truth

### 2. Execution Thread

Purpose:

- primary work surface
- supervision narrative for seeds, packets, assignments, decisions, and receipts

This replaces the current “detail panel plus buttons” feel with a true task
thread.

Thread content types:

- root/manager/builder updates
- packet status cards
- assignment start/finish markers
- changed-file summaries
- proof/evidence groups
- action outcomes
- inline comments/follow-up prompts

Required rules:

- this is the most visually dominant panel
- review stays inline with the task narrative
- the user should be able to understand “what happened” without opening another
  pane first

Borrowed from Codex:

- task thread remains primary even when files and terminal are visible
- changed files and progress appear inline
- evidence is attached to the work

### 3. Artifact Workspace

Purpose:

- structured artifact inspection and editing without displacing the thread

This is an IDE-style tabbed pane, but subordinate to the thread.

Primary workspace tabs:

- `Summary`
- `Seed`
- `Packet`
- `Decision`
- `Files`
- `Diff`
- `Inspector`
- `Refs`
- `Mission Control`

Rules:

- tabs are opened from thread items, project tree entries, or navigator actions
- opening an already-open artifact focuses its tab
- only one workspace tab is primary at a time
- file tree is supporting context inside this pane, not a separate left rail

Internal structure:

- top tab strip
- optional internal split:
  - file tree / resource tree on the far right or left edge of this pane
  - active content view in the main area

Workspace content roles:

- `Summary`
  - task/packet overview
- `Seed` / `Packet` / `Decision`
  - structured workspaces for their respective entities
- `Files`
  - concrete file reading/editing
- `Diff`
  - changed-file review
- `Inspector`
  - structured metadata, dependencies, refs
- `Refs`
  - copyable supporting references
- `Mission Control`
  - terminal roster and launch planning

### 4. Composer / Control Surface

Purpose:

- the actual command center for follow-up work

This sits at the bottom of the thread area, above the dock.

Required controls:

- `+` context attachment
- attached tool/context chips
- access/approval mode selector
- model or reasoning selector
- send/stop control
- follow-up prompt field

Rules:

- composer is not just text entry
- execution configuration is visible at the point of commitment
- follow-up prompting remains local to the active thread
- local busy state is shown here when a task is sending or being steered

Borrowed from Codex:

- runtime choice stays near the send point
- attached context is visible inline
- follow-up prompting is framed as steering ongoing work

### 5. Bottom Dock

Purpose:

- supporting execution surfaces that should not compete with the thread

Dock tabs:

- `Events`
- `Output / Receipts`
- `Terminal`
- `Launch Results`
- `Session Shell`

Rules:

- default-visible tab is `Output / Receipts` during action-heavy work
- `Events` remains compact and high-signal
- `Terminal` is a first-class tab, not a floating afterthought
- `Session Shell` survives as a lower-level surface but is no longer a separate
  top-level mode

Borrowed from IDE law:

- bottom dock is for supporting execution tools
- it can be minimized without destroying the primary workspace

### 6. Status Bar

Purpose:

- compact global and contextual readout

Left side:

- project id
- phase / milestone
- active refresh/progress signal
- decision backlog or blocking state when meaningful

Right side:

- active thread/task id
- focused workspace tab kind
- active access mode / model context if useful

Rules:

- discreet progress only
- no verbose logs
- no duplicate full messages

## Collapse and Demotion Law

This is the most important behavioral section.

Panels do not collapse arbitrarily. They demote in a fixed order.

### Principle

- the **thread** is the last major surface to lose space
- supporting tools tab or collapse before the main narrative does
- no panel should collapse into visual overlap

## Width States

### `wide` state

Condition:

- window width >= 1600 px

Behavior:

- full shell sidebar
- full thread width
- full artifact workspace
- bottom dock visible at working height
- internal file tree in artifact workspace may remain open

Suggested widths:

- sidebar: 248 px
- thread: 46% of remaining width
- artifact workspace: 54% of remaining width

### `standard` state

Condition:

- window width 1280 px to 1599 px

Behavior:

- sidebar remains expanded
- artifact workspace internal file tree collapses first
- bottom dock reduces to compact height

Suggested widths:

- sidebar: 220 px
- thread: 50%
- artifact workspace: 50%

### `compressed` state

Condition:

- window width 1080 px to 1279 px

Behavior:

- sidebar moves to compact icon+label mode
- workspace tabs remain, but only one supporting subpane inside artifact
  workspace is visible at once
- bottom dock defaults to collapsed tab strip until activated

Suggested widths:

- sidebar: 72 px compact mode
- thread: min 520 px
- artifact workspace: remaining width

### `minimum-usable` state

Condition:

- window width < 1080 px

Behavior:

- sidebar becomes icon-only
- artifact workspace may tab behind thread or switch to single-visible-pane mode
- bottom dock remains collapsed by default
- thread stays primary and readable

Hard rule:

- thread may not shrink below 480 px

## Height / Dock States

### Bottom dock expanded

- height: 240 px default
- used when terminal/output/launch review is active

### Bottom dock compact

- height: 136 px
- used when output should stay visible but secondary

### Bottom dock collapsed

- height: 32 px tab strip only
- content hidden until the user expands or an active task surfaces new output

## Panel-Specific Collapse Rules

### Sidebar

States:

1. expanded
   - full labels, project list, task list
2. compact
   - icons plus narrow labels
3. icon-only
   - only shell-level icons and selected project marker

What disappears first:

- muted empty-state text
- secondary project metadata
- then labels

What never disappears:

- active selection cue
- settings access
- shell-level navigation affordances

### Artifact Workspace

Demotion order:

1. internal file tree collapses
2. inactive utility tabs are hidden behind overflow
3. only active artifact tab remains visible in the strip
4. workspace may switch to stacked single-pane mode under severe compression

What never disappears before the thread:

- active artifact tab content

### Bottom Dock

Demotion order:

1. launch results hides behind tab
2. session shell hides behind tab
3. events/output stay primary
4. full dock collapses to tab strip if width or height is constrained

### Mission Control

Mission Control is not a permanent panel.

Rules:

- it lives as a workspace tab inside the artifact workspace
- it is closed or backgrounded when not active
- its results survive in the bottom dock even after the tab is closed

## Scroll Ownership

Borrowed directly from Bloomberg law.

One region owns scroll for each axis:

- sidebar owns its own vertical scroll
- thread owns its own vertical scroll
- artifact workspace content owns its own vertical scroll
- internal file tree owns its own vertical scroll
- bottom dock tabs own their own scroll
- the outer window should not become a nested-scroll trap

## Visual System

### Typography

- monospace-leaning UI
- compact headers
- short labels
- numeric state styled like operator data

### Surface hierarchy

1. thread surface
2. artifact workspace
3. sidebar
4. dock
5. status bar

### Palette

Use Bloomberg palette law, not Codex softness:

- shell background: graphite
- panel surfaces: slightly lighter graphite
- seams: cool gray 1px
- text: warm light gray
- muted text: gray-blue
- amber: focus and active command path
- cyan: secondary analytical context
- green/red: semantic action or state only

### Shape language

- no soft cards
- square controls
- flat panels
- low or zero radius
- no decorative shadows

## Action Placement

### Global actions

Live in the top command strip:

- refresh
- global search / command entry
- shell-level quick actions

### Thread-local actions

Live inline in thread cards:

- open in workspace
- materialize
- start
- decide
- comment / follow-up

### Workspace-local actions

Live in the active artifact tab:

- file/diff review actions
- mission control actions
- packet-specific actions

### Composer actions

Live only at the composer:

- attach context
- set access mode
- set model/reasoning
- send / stop

## What Each Source Contributes

### From Codex

- one dominant task/thread surface
- review attached inline to the task
- composer as control surface
- shell-level capability sidebar
- file workspace as supporting pane, not the center of gravity

### From IDE teardown

- tabs as opened-work surfaces
- bottom dock as supporting execution area
- status bar law
- action enablement must be fast and context-derived
- primary vs supporting pane discipline

### From Bloomberg

- 1px seams
- dense rows
- hard panel minima
- explicit collapse order
- panel-local busy states
- semantic color with text redundancy

## Non-Goals

- not a chat app with prettier cards
- not a literal VS Code clone
- not a literal Bloomberg clone
- not a dashboard with equal-weight panes
- not a file editor where the thread becomes secondary

## Acceptance Criteria

- the thread is visibly the primary work surface
- changed files, proof, and action receipts are understandable inline from the thread
- artifact workspace supports files/diffs/mission control without stealing attention
- sidebar behaves like shell navigation, not a miscellaneous toolbar
- bottom dock can collapse without harming the main workflow
- composer clearly owns task commitment and runtime context
- all major panel collapses follow the locked demotion order above
- the whole shell reads as one measured workstation, not stacked products
