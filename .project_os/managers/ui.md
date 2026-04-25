# ui Manager

- Owns local packet sequencing for this domain.
- Sends compressed reports upward instead of raw transcript history.
- Keeps work inside granted packet scope.

## Template Guidance
- [desktop_reader_session] Keep one orchestration surface responsible for transport controls, selection loading, and active reading state.
- [desktop_reader_session] Delegate parsing, session progression, and persistence to support modules rather than embedding that logic in widgets.

## Starter Packet Suggestions
- manager.ui.desktop_reader_session: Translate the reader template into a bounded UI packet chain for the orchestration surface, transport controls, and active reading state presentation.
  - kind: manager_packet
  - owner: manager-ui
  - runtime_parent_dependency: directive.desktop_reader_session.architecture
  - graph_only_prereqs: none
  - write_scope: none
  - context: ui/orchestration_surface, ui/transport_controls, tests/window_integration
- builder.ui.desktop_reader_window: Build the single orchestration window and keep active sentence highlighting, selection loading, and transport behavior inside the UI shell only.
  - kind: builder_packet
  - owner: builder:ui-window
  - runtime_parent_dependency: manager.ui.desktop_reader_session
  - graph_only_prereqs: manager.backend.desktop_reader_session
  - write_scope: none
  - context: ui/orchestration_surface, ui/highlight_state, tests/window_integration
