# Seed Status

## Materialization
- desktop_reader_session:directive.desktop_reader_session.architecture
  - state: materialized
  - packet: packet-modd7gof-h2lmm0
  - runtime_parent_dependency: none
  - graph_only_prereqs: none
  - missing_dependencies: none
- desktop_reader_session:manager.ui.desktop_reader_session
  - state: materialized
  - packet: packet-moddu684-gra11n
  - runtime_parent_dependency: directive.desktop_reader_session.architecture
  - graph_only_prereqs: none
  - missing_dependencies: none
- desktop_reader_session:builder.ui.desktop_reader_window
  - state: ready
  - packet: none
  - runtime_parent_dependency: manager.ui.desktop_reader_session
  - graph_only_prereqs: manager.backend.desktop_reader_session
  - missing_dependencies: none
- desktop_reader_session:manager.backend.desktop_reader_session
  - state: materialized
  - packet: packet-moddu6ca-apab7m
  - runtime_parent_dependency: directive.desktop_reader_session.architecture
  - graph_only_prereqs: none
  - missing_dependencies: none
- desktop_reader_session:builder.backend.session_persistence
  - state: ready
  - packet: none
  - runtime_parent_dependency: manager.backend.desktop_reader_session
  - graph_only_prereqs: none
  - missing_dependencies: none

## Seed Drift
- packet-moddu6ca-apab7m
  - template: desktop_reader_session
  - suggestion: manager.backend.desktop_reader_session
  - status: current
- packet-moddu684-gra11n
  - template: desktop_reader_session
  - suggestion: manager.ui.desktop_reader_session
  - status: current
- packet-modd7gof-h2lmm0
  - template: desktop_reader_session
  - suggestion: directive.desktop_reader_session.architecture
  - status: current

## Dependency Review
- packet-moddu6ca-apab7m
  - runtime_parent_suggestion: directive.desktop_reader_session.architecture
  - runtime_parent_packet: packet-modd7gof-h2lmm0
  - graph_only_suggestions: none
  - graph_only_packets: none
- packet-moddu684-gra11n
  - runtime_parent_suggestion: directive.desktop_reader_session.architecture
  - runtime_parent_packet: packet-modd7gof-h2lmm0
  - graph_only_suggestions: none
  - graph_only_packets: none

## Dependency Backlog
- none
