# Codex App UI Teardown

Status: observed reference teardown  
Use for: borrowing shell functions and interaction patterns for future operator
workstations

## Source Inputs

### Direct observation

- Live Chronicle screen capture on 2026-04-24 of the current Codex/ChatGPT app
  shell in desktop use
- Recent Chronicle OCR history from the same session, used only to confirm
  additional visible states such as:
  - left navigation surfaces
  - Search / Explore / Plugins / Automations labels
  - thread-first conversation layout
  - bottom composer context controls

### Official OpenAI product sources

- [Introducing Codex](https://openai.com/index/introducing-codex/)
- [Codex product page](https://openai.com/codex)
- [Introducing the Codex app](https://openai.com/index/introducing-the-codex-app//)

These official sources do not define the UI layout in detail, but they do lock
the product primitives that the UI is organizing:

- task execution in isolated environments
- multi-agent / parallel workflows
- Skills
- Automations
- evidence via logs and test outputs

## Observation Scope

This teardown uses two directly observed UI states from the current app session:

1. **conversation-first state**
   - center thread dominant
   - lightweight mode chips visible
   - bottom composer pinned

2. **review/workspace state**
   - left project/chat sidebar visible
   - thread showing agent progress and changed files
   - right file workspace visible
   - integrated terminal visible at the bottom

Direct desktop control of the dedicated `Codex` app was safety-blocked, so this
document distinguishes:

- **Observed**
  - directly visible in the live screenshots
- **High-confidence inference**
  - strongly implied by layout and official product behavior
- **Unconfirmed**
  - visible but function not fully provable from the blocked control path

## Working Read

The Codex app UI is not a pure IDE and not a generic chat product.

It reads as a **conversation-first agent workbench**:

- chat is the primary interaction grammar
- the product still organizes real delegated work, not just conversation
- evidence, tools, modes, and task surfaces are embedded around the thread
- the shell feels lighter than JetBrains or VS Code, but it is not casual

The closest accurate description is:

- **desktop chat shell**
- with **agent-control primitives**
- and **workbench-style supporting surfaces**

## What the Shell Is Doing

### 1. It keeps one dominant center of gravity

The conversation/thread is the main surface.

That means:

- reading and prompting stay central
- all other surfaces are supporting
- the user never loses the main narrative of the task

This is different from our current `dex_home` UI, where the hierarchy panel and
adjacent boxes still compete too evenly for attention.

### 2. It hides workbench complexity behind conversational framing

The app clearly contains more than a basic thread:

- task/mode switching
- search/explore surfaces
- plugin/skills surfaces
- source/evidence groups
- runtime/model context near the composer

But it avoids presenting itself as a dense IDE by default.

This is an important lesson:

- the shell can still be functionally rich
- while exposing only one primary action path at a time

### 3. It treats evidence as attached to the work, not as a separate admin page

Observed thread states show:

- inline `Sources`
- grouped supporting references
- runtime hints and task context near the active work surface

This matches the official Codex model where results are supposed to be
traceable through logs and outputs.

### 4. It uses lightweight mode switches instead of big context jumps

Observed top-level mode affordances include:

- `Chat`
- `Search`
- `Images`
- `Videos`

These behave like lightweight workspace modes rather than separate products.

For Codex specifically, the bigger product idea is:

- stay in one shell
- switch task grammar without losing context

### 5. It keeps the composer as the real command center

The bottom composer is not just an input box.

It also carries:

- model/reasoning/runtime context
- local-vs-cloud or execution context hints
- attachments / add-context affordances
- the actual commit point for starting work

This is the most important control-surface lesson in the UI.

## Detailed Surface Inventory

## Window-Level Shell

### Top Browser/Desktop Chrome

Observed controls:

- macOS traffic-light window controls
- browser-style back / forward / reload controls
- tab title
- account/profile surface

Function:

- this confirms the current shell is effectively a desktop-wrapped web workbench
- global chrome is deliberately thin; product-specific control is pushed inward

Borrowing lesson:

- keep operating-system chrome generic
- put product meaning inside the work surface, not in decorative app chrome

## Left Sidebar

### Primary sidebar actions

Observed:

- `New chat`
- `Search`
- `Plugins`
- `Automations`

Detailed read:

- `New chat`
  - Function:
    start a new thread/task container
  - Confidence:
    **Observed**

- `Search`
  - Function:
    switch to a retrieval/search workflow surface rather than a normal chat/task
  - Confidence:
    **Observed**, function is **High-confidence inference**

- `Plugins`
  - Function:
    open the tool/skill/plugin management or invocation surface
  - Confidence:
    **Observed**, function is **High-confidence inference**

- `Automations`
  - Function:
    open scheduled/background workflow surfaces
  - Confidence:
    **Observed**, function is **High-confidence inference**

Why this matters:

- these are not random navigation items
- they are the product’s adjacent capability surfaces
- they sit above project/thread lists because they are shell-level modes

### Project/thread list

Observed:

- project entries like `bluebench`, `createbench`, `dex_home`, `rudedude`, etc.
- muted per-project substate like `No chats`
- one project showing a count badge (`need you to reorientate... 4b`)

Function:

- project-scoped thread organization
- fast switching across repos/work contexts
- likely badge/count for unread work or pending thread state

Confidence:

- project list = **Observed**
- exact badge semantics = **Unconfirmed**

### Sidebar footer

Observed:

- `Settings`
- a lower `Chats` grouping area with empty-state text

Function:

- settings is global shell configuration
- lower chats area likely surfaces thread history for the selected scope

Confidence:

- `Settings` = **Observed**
- exact `Chats` behavior = **High-confidence inference**

## Center Thread / Review Surface

This is the real heart of the app.

### Header row

Observed:

- task/thread title area
- repo/user context (`kogaryu`)
- overflow menu (`...`)

Function:

- identify the active task
- expose task-level actions

Confidence:

- header identity = **Observed**
- overflow contents = **Unconfirmed**

### Artifact chip

Observed:

- `codex_app_ui_teardown.md`
- `Document · MD`
- `Open` dropdown

Function:

- identify the currently surfaced artifact
- allow opening the artifact outside the thread or in another workspace target

Confidence:

- artifact identity = **Observed**
- exact `Open` destinations = **High-confidence inference**

### Change summary block

Observed:

- `3 files changed`
- per-file rows:
  - `dev/dex_home/README.md`
  - `dev/dex_home/docs/ui_specs/README.md`
  - `dev/dex_home/docs/ui_specs/codex_app_ui_teardown.md`
- addition/deletion counts
- `Undo`

Function:

- summarize the agent’s edit set inline in the thread
- let the user review changed files without leaving the conversation
- provide rollback or revert affordance via `Undo`

Confidence:

- review summary and per-file rows = **Observed**
- `Undo` as revert of the current change batch = **High-confidence inference**

### Per-file rows

Observed:

- each file row has expansion affordance / disclosure chevron
- line-count deltas visible inline

Function:

- open or expand file-level diff/review detail
- keep code review attached to the task thread

Confidence:

- expansion/open intent = **High-confidence inference**

### Thread action row under responses

Observed icon row under a thread item:

- copy-like icon
- thumbs up
- thumbs down
- branching/share-looking icon
- more/overflow

Function:

- copy response
- rate/help train response quality
- branch/share/escalate or related secondary actions
- open more actions

Confidence:

- thumbs up/down = **High-confidence inference**
- exact branch/share icon purpose = **Unconfirmed**

### Progress / execution markers

Observed:

- `Working for 5s`
- `Ran 3 commands`
- image/screenshot artifact card
- `Thinking`

Function:

- show run lifecycle inline in the same narrative surface
- summarize executed steps
- attach execution artifacts directly to the thread

Confidence:

- progress and artifact attachment = **Observed**

This is a major shell lesson:

- execution is not hidden in a separate console first
- it is narrated inside the main work surface

## Right File Workspace

This is where the shell starts to reveal its IDE side.

### Workspace tabs

Observed:

- `Summary`
- `README.md`
- `+`

Function:

- tabbed supporting workspace
- open summary view plus concrete file tabs
- `+` likely opens another file/view tab

Confidence:

- tab strip = **Observed**
- exact `+` behavior = **High-confidence inference**

### Breadcrumbs

Observed:

- `kogaryu > dev > dex_home > README.md`

Function:

- quick orientation within the active artifact path
- supports “where am I?” without leaving the workspace

Confidence:

- **Observed**

### File content pane

Observed:

- full README content rendered in a document/code reading pane

Function:

- inspect the artifact without leaving the active task thread
- likely target for file review and contextual manual inspection

Confidence:

- **Observed**

### Project tree

Observed:

- `All files`
- visible repo/workspace tree including sibling folders like `Arc`,
  `bluebench`, `build-protocol`, `codex-skills`, `dex_home`, etc.

Function:

- open and inspect files directly from the task shell
- give the agent/user shared workspace context while staying in one app

Confidence:

- **Observed**

Shell lesson:

- the file tree is present, but it is not the primary surface
- Codex keeps the IDE affordance visible without letting it overpower the task

## Composer / Control Surface

This is the most function-dense part of the shell.

### Attached context strip above composer

Observed:

- attached `@Computer Use` item
- prompt fragment preview
- `Steer`
- delete/trash
- overflow

Function:

- show active tools/context attached to the next follow-up task
- `Steer` likely means redirect or guide the current running work
- delete removes the attached context/tool from the follow-up

Confidence:

- attached context = **Observed**
- exact `Steer` semantics = **High-confidence inference**

### Main input field

Observed:

- `Ask for follow-up changes`

Function:

- continue the current task rather than start from zero
- the wording frames the app as iterative supervision, not isolated prompting

Confidence:

- **Observed**

### Composer controls

Observed:

- leading `+`
- orange permission/runtime dropdown (`Full access` visible in this state)
- spinner/progress glyph
- model/reasoning selector (`5.4 Extra High`)
- microphone icon
- black circular send/stop button

Detailed read:

- `+`
  - add context/tool/file/input
  - **High-confidence inference**

- `Full access`
  - choose approval/sandbox level for the next run
  - strongly corroborated by official Codex product descriptions of approval
    modes and configurable permissions
  - **Observed + official-source-backed inference**

- spinner/progress glyph
  - indicate live task state or pending command state
  - **High-confidence inference**

- `5.4 Extra High`
  - model or reasoning-effort selector
  - **Observed**

- microphone
  - voice input
  - **High-confidence inference**

- black circular button
  - send when idle, stop/intervene when active
  - **High-confidence inference**

### Under-composer context row

Observed:

- `Work locally`

Function:

- choose local execution/worktree mode rather than cloud-only mode
- this is a major product primitive, not a cosmetic setting

Confidence:

- **Observed**, exact scope is **High-confidence inference**

## Integrated Terminal

Observed:

- terminal tab/title `kogaryu`
- `+` tab control
- shell prompt visible

Function:

- embedded terminal access inside the same task shell
- lets the user inspect or intervene directly without leaving the app

Confidence:

- **Observed**

This confirms the app is not only “chat plus files.”
It is:

- thread
- review
- file workspace
- execution control
- terminal

inside one shell.

## Surface Map

## `ShellPatternSpec`

### `codex_app.thread_primary_workspace`

```yaml
pattern_id: codex_app.thread_primary_workspace
source_family: observed shell + official Codex workflow model
shell_role: primary work surface
placement_rule: thread owns the center and most of the height
interaction_rule: reading, prompting, and reviewing stay in one continuous surface
state_logic_implication: all supporting panels should derive from the active thread/task context
anti_patterns:
  - splitting primary work across multiple equal-weight panes
  - forcing the user out of the thread to inspect evidence
reuse_notes:
  - good pattern when the product is delegation-first and explanation-heavy
```

### `codex_app.lightweight_mode_switcher`

```yaml
pattern_id: codex_app.lightweight_mode_switcher
source_family: observed shell
shell_role: fast mode grammar switch
placement_rule: mode chips stay near the top of the primary surface
interaction_rule: mode changes should feel like changing lenses, not opening a new product
state_logic_implication: mode state should persist per workspace/thread context
anti_patterns:
  - burying mode choice in settings
  - turning each mode into a fully separate screen tree
reuse_notes:
  - useful when one shell supports multiple task grammars
```

### `codex_app.inline_evidence_groups`

```yaml
pattern_id: codex_app.inline_evidence_groups
source_family: observed shell + official Codex evidence model
shell_role: keep verification attached to the active task
placement_rule: sources and evidence groups stay in or adjacent to the thread
interaction_rule: evidence should expand inline without forcing a mode jump
state_logic_implication: evidence is scoped to the task/run/message it came from
anti_patterns:
  - separating evidence into a disconnected admin page
  - hiding evidence behind global settings or history menus
reuse_notes:
  - strong fit for agent systems that need receipts and citations
```

### `codex_app.composer_as_control_surface`

```yaml
pattern_id: codex_app.composer_as_control_surface
source_family: observed shell
shell_role: main action commit surface
placement_rule: composer stays pinned to the bottom of the primary shell
interaction_rule: prompt entry, context attachment, runtime selection, and task launch converge here
state_logic_implication: composer state is part of the active workspace, not a global singleton
anti_patterns:
  - treating the composer as text only
  - moving runtime context into distant menus
reuse_notes:
  - especially valuable for agent products with multiple execution modes
```

### `codex_app.side_tooling_navigation`

```yaml
pattern_id: codex_app.side_tooling_navigation
source_family: observed shell + official Codex app product framing
shell_role: expose adjacent capabilities without stealing the main workflow
placement_rule: search, explore, plugins, and automations live in a side navigation family
interaction_rule: these tools should be reachable quickly but remain secondary to the active task thread
state_logic_implication: side-tool state should restore without disturbing the primary thread workspace
anti_patterns:
  - mixing primary task actions into navigation
  - promoting tool surfaces above the active task
reuse_notes:
  - good template for skills, automations, and repo utilities in future operator shells
```

## Function Registry Overlay

These are the concrete UI functions worth borrowing from the Codex app shell.

### `thread_workspace`

```yaml
function_id: thread_workspace
surface: center thread
purpose: hold the narrative, prompts, responses, evidence groups, and task progress
primary_entity: active_thread_or_task
read_sources:
  - active thread state
  - task/run state
  - evidence/source groups
write_commands:
  - submit prompt or task
availability_law: always present when a thread/task exists
busy_scope: thread-local pending state only
selection_open_behavior: selecting an item inside the thread should expand detail, not leave the workspace
failure_receipt_behavior: task failures should appear inline and remain inspectable through evidence groups
keyboard_expectations:
  - scroll thread
  - focus composer
  - quick jump to latest response
acceptance_checks:
  - thread remains the dominant surface
  - evidence stays attached to the relevant message/task
```

### `mode_chip_switcher`

```yaml
function_id: mode_chip_switcher
surface: top of primary surface
purpose: switch between lightweight task grammars such as chat and search
primary_entity: active_mode
read_sources:
  - current workspace mode
write_commands:
  - change mode
availability_law: always available in the shell header of the active workspace
busy_scope: none
selection_open_behavior: mode switch changes interpretation of the workspace without leaving it
failure_receipt_behavior: invalid mode transitions should fail inline, not with modal interruption
keyboard_expectations:
  - focusable and traversable
acceptance_checks:
  - mode changes feel local and reversible
  - no full page reset for ordinary mode switches
```

### `evidence_source_group`

```yaml
function_id: evidence_source_group
surface: inline thread support section
purpose: show where the answer or task result came from
primary_entity: source_group
read_sources:
  - task evidence
  - source metadata
write_commands: []
availability_law: visible when the current message/task has attached evidence
busy_scope: none
selection_open_behavior: expand/collapse inline; do not navigate away
failure_receipt_behavior: missing evidence should render as explicit absence, not silently disappear
keyboard_expectations:
  - expandable
  - copyable
acceptance_checks:
  - evidence remains tied to the specific task/message
```

### `composer_runtime_bar`

```yaml
function_id: composer_runtime_bar
surface: bottom composer
purpose: combine prompt entry with execution context selection
primary_entity: pending_prompt_or_task
read_sources:
  - composer draft
  - selected runtime/model/effort context
write_commands:
  - submit prompt
  - attach context
  - adjust runtime context
availability_law: always available in the active thread workspace
busy_scope: composer only
selection_open_behavior: changing runtime context should not clear the draft
failure_receipt_behavior: submission errors should remain visible adjacent to the composer
keyboard_expectations:
  - focus shortcut
  - send shortcut
acceptance_checks:
  - runtime context is visible at the point of send
  - composer remains the main commit surface
```

### `side_tooling_nav`

```yaml
function_id: side_tooling_nav
surface: side navigation
purpose: expose search, explore, plugins, and automations
primary_entity: tooling_section
read_sources:
  - available sections
  - current section selection
write_commands:
  - switch tooling section
availability_law: available when the app shell is loaded
busy_scope: local navigation only
selection_open_behavior: changes adjacent capability context without breaking the active task shell
failure_receipt_behavior: empty or unavailable sections render inline
keyboard_expectations:
  - keyboard focusable section list
acceptance_checks:
  - side tools remain clearly secondary to the active task
```

## Controller Logic Implications

The Codex app UI implies these controller decisions:

1. **Primary context is thread-scoped**
   - most UI state hangs off the active task/thread
   - supporting surfaces should resolve from that context

2. **Mode changes are cheap**
   - switching modes is closer to changing tool grammar than opening a new app

3. **Evidence is per-task, not global**
   - logs, sources, and proof should be attached to the artifact that produced them

4. **Composer owns task submission**
   - runtime choices must be near the send/launch point

5. **Side tools are capability surfaces, not the product center**
   - plugins, skills, automations, and search are supporting systems

## What To Borrow For `dex_home`

### Borrow directly

- one dominant center workspace
- evidence and receipts attached to the active work
- pinned bottom commit/control surface logic
- lightweight mode switching inside one shell
- supporting tool navigation that stays secondary

### Borrow carefully

- conversation-first framing
  - good for prompts and task launch
  - weak if it hides structured operator state

- consumer-light visual polish
  - good for reducing intimidation
  - bad if it makes blockers or ownership too soft

### Do not copy directly

- generic consumer-media mode chips like `Images` / `Videos`
- soft product language when the system is actually operator-heavy
- hiding structured control state that operators need to see constantly

## Translation For Future Operator Workstations

The reusable lesson is not:

- “make it look like ChatGPT”

The reusable lesson is:

- **keep one dominant work surface**
- **make evidence local to the work**
- **treat the composer as a real control surface**
- **demote adjacent capabilities into side tooling**
- **avoid splitting operator attention across too many equal panes**

For `dex_home`, that translates to:

- center packet workspace remains primary
- right dock holds inspector/refs/mission control
- bottom dock holds events/output/session shell/launch results
- receipts should feel more like Codex evidence groups and less like a detached
  event console
- packet actions should stay close to the active workspace, the way Codex keeps
  runtime/task commitment close to the composer

## Most Important UI Lessons

1. **One primary surface**
   - Codex keeps the thread/task as the dominant surface even when file review
     and terminal tooling are visible.

2. **Review is inline**
   - changed files and artifacts are attached directly to the task, not hidden
     in a separate review module first.

3. **Composer is control, not just input**
   - permissions, model/reasoning, attached tools, and execution submission all
     converge at the composer.

4. **IDE affordances are subordinate**
   - file tree, tabs, and terminal exist, but they support the task rather than
     becoming the whole grammar.

5. **Side navigation is capability navigation**
   - New chat, Search, Plugins, Automations, and project switching are shell
     capabilities, not loose miscellaneous buttons.
