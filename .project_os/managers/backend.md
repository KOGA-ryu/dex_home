# backend Manager

- Owns local packet sequencing for this domain.
- Sends compressed reports upward instead of raw transcript history.
- Keeps work inside granted packet scope.

## Template Guidance
- [desktop_reader_session] Keep parsing, playback session state, and progress persistence pure and independently testable.
- [desktop_reader_session] Treat the platform speech adapter as a boundary, not as a place to hide session or UI state.

## Starter Packet Suggestions
- manager.backend.desktop_reader_session: Translate the reader template into bounded backend packets for parsing, playback session state, and local progress persistence.
  - kind: manager_packet
  - owner: manager-backend
  - runtime_parent_dependency: directive.desktop_reader_session.architecture
  - graph_only_prereqs: none
  - write_scope: none
  - context: parser/pure_module, session/state_machine, progress/local_persistence
- builder.backend.session_persistence: Implement or tighten the pure playback session and local progress persistence so resume/restore behavior stays outside the orchestration window.
  - kind: builder_packet
  - owner: builder:session-state
  - runtime_parent_dependency: manager.backend.desktop_reader_session
  - graph_only_prereqs: none
  - write_scope: none
  - context: session/state_machine, progress/local_persistence, tests/session_state_machine
