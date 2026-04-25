# Source Ledger

This ledger distinguishes:

- **shell grammar sources**
  layout, docking, panels, tabs, action/status placement, and controller rules
- **density overlay sources**
  containment, row rhythm, seam treatment, and workstation tone

## Shell Grammar Sources

### VS Code

1. [VS Code User Interface](https://code.visualstudio.com/docs/getstarted/userinterface)
   - Main extraction:
     - workbench is divided into editor, primary sidebar, secondary sidebar,
       panel, activity bar, and status bar
     - layout persists across restarts
     - editor tabs are the main opened-work surface
   - Reuse value:
     - overall shell grammar for navigator, center workspace, right dock, bottom
       dock, and status bar

2. [VS Code Views UX Guidelines](https://code.visualstudio.com/api/ux-guidelines/views)
   - Main extraction:
     - views are containers that live in sidebar or panel
     - keep the number of views low
     - use tree views for structured data
     - views can move across containers
   - Reuse value:
     - navigator tree and dock view model

3. [VS Code Panel UX Guidelines](https://code.visualstudio.com/api/ux-guidelines/panel)
   - Main extraction:
     - panel is supporting space, not always-visible primary space
     - panel toolbar actions are scoped to the selected view
     - panel content should benefit from extra horizontal space
   - Reuse value:
     - bottom dock behavior for events, output, session shell, and launch results

4. [VS Code Status Bar UX Guidelines](https://code.visualstudio.com/api/ux-guidelines/status-bar)
   - Main extraction:
     - left side is for global/workspace state
     - right side is for contextual state
     - progress should usually be discreet
     - warning/error prominence is a last resort
   - Reuse value:
     - status bar contract for global vs contextual state

5. [VS Code Activity Bar UX Guidelines](https://code.visualstudio.com/api/ux-guidelines/activity-bar)
   - Main extraction:
     - activity bar is a core navigation surface
     - it opens containers, not arbitrary content
   - Reuse value:
     - left workbench rail as a tool-window selector, not a random action strip

### JetBrains

1. [IntelliJ UI Overview](https://plugins.jetbrains.com/docs/intellij/ui-overview.html)
   - Main extraction:
     - main window has toolbar, stripes, tool windows, editor area, status bar
     - tool windows surround the editor
     - status widgets are contextual and always visible
   - Reuse value:
     - IDE grammar for a center-first workspace with docked side/bottom tools

2. [IntelliJ Tool Windows](https://plugins.jetbrains.com/docs/intellij/tool-windows.html)
   - Main extraction:
     - tool windows are child panes around the main editor
     - one tool window per group may be active at a time
     - tool windows can be declarative or programmatic
     - tabs inside a tool window represent contents of that tool
   - Reuse value:
     - right dock and bottom dock should behave like focused tool windows, not
       permanent dashboard cards

3. [IntelliJ Action System](https://plugins.jetbrains.com/docs/intellij/action-system.html)
   - Main extraction:
     - `update()` decides enabled/visible state from current context
     - `update()` must be fast and must not perform real work
     - real work belongs in `actionPerformed()`
     - action presentation is place-specific
   - Reuse value:
     - UI action buttons in `dex_home` must derive enablement quickly from
       current selection/state and delegate real work to backend commands

4. [IntelliJ Status Bar Widgets](https://plugins.jetbrains.com/docs/intellij/status-bar-widgets.html)
   - Main extraction:
     - widgets are for always-relevant project/editor state
     - space is limited, so only persistent high-value information belongs here
   - Reuse value:
     - keep the `dex_home` status bar tight and meaningful

## Density Overlay Sources

### Local Bloomberg-Derived Notes

1. [bloomberg_control_room_ui_spec.md](/Users/kogaryu/dev/dex_home/docs/bloomberg_control_room_ui_spec.md)
   - Main extraction:
     - rigid measurement lattice
     - hard panel minima and tab stack
     - single scroll owner
     - dense filterable result grids
     - summary-to-detail drilldown
     - in-context status and blockers
     - semantic color with redundancy
     - panel-local render isolation
   - Reuse value:
     - visual density and containment rules for the IDE shell

2. Archived Bloomberg teardown draft
   - Path:
     `/Users/kogaryu/dev/_archive/rudedude_legacy/rudedude_dirty_snapshot_2026-04-20/docs/90_archive/working/ui_teardown_drafts/ui_teardown_bloomberg_terminal_v1.md`
   - Reuse value:
     - workstation density and hard-surface treatment

3. Archived workstation design note
   - Path:
     `/Users/kogaryu/dev/_archive/rudedude_legacy/RD_UI_v1/docs/chart_instrument_legacy/terminal_design_system.md`
   - Reuse value:
     - legacy workstation seam/color/containment guidance

## Extraction Rules

- VS Code and JetBrains define shell structure and action logic.
- Bloomberg-derived notes define density, containment, and workstation tone.
- The reusable spec must never treat Bloomberg as a literal layout copy source.
- Future UIs should cite which shell rules came from official IDE references and
  which density rules came from the overlay notes.
