# Operator-IDE UI Specs

This folder is the reusable UI teardown/spec packet for `dex_home` and future
operator workstations.

It combines three source families:

- **VS Code** for workbench layout grammar and movable containers
- **JetBrains** for tool-window, action, and status-widget logic
- **Bloomberg-derived local notes** for density, containment, and workstation tone

Start here:

1. [source_ledger.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/source_ledger.md)
   Source-backed ledger of the official references used and what each one
   contributes.
2. [operator_control_room_teardown_template.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/operator_control_room_teardown_template.md)
   Reusable shell-pattern template for future operator/control-room UIs.
3. [workbench_function_registry.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/workbench_function_registry.md)
   Reusable function registry schema plus the seeded operator-IDE functions.
4. [dex_home_workbench_spec.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/dex_home_workbench_spec.md)
   Decision-complete concrete spec for converging `python/dex_ui` into a
   single-workbench IDE shell.
5. [codex_app_ui_teardown.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/codex_app_ui_teardown.md)
   Reference teardown of the current Codex app shell, focused on the parts worth
   borrowing for future operator workstations.
6. [dex_home_codex_bloomberg_shell_spec.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/dex_home_codex_bloomberg_shell_spec.md)
   The combined preferred `dex_home` shell design using Codex behavior, IDE
   container law, and Bloomberg styling.
7. [dex_home_ui_refactor_map.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/dex_home_ui_refactor_map.md)
   The current-to-target mapping for the upcoming UI refactor.

Intended use:

- reuse the template and function registry when starting a new workstation UI
- use the `dex_home` spec as the direct build sheet for the next UI refactor
- use the Codex teardown as a reference overlay for conversation-first agent
  shells
- use the combined Codex-Bloomberg shell spec as the preferred `dex_home`
  design target
- keep visual taste secondary to shell grammar, action law, and state ownership
