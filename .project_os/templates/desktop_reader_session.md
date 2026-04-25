# Desktop Reader Session

- template_id: desktop_reader_session
- project_type: desktop_app
- architecture_pattern: desktop_reader_session
- source_memory: vox

## Summary
Single-window PySide reader with pure parsing/session modules, local progress persistence, a platform speech adapter, and flow-first desktop tests.

## Module Roles
- main_window:ui_orchestration
- parser:pure_text_parser
- playback_session:sentence_state_machine
- reading_progress:local_persistence
- speech_engine:platform_adapter
- study_library:corpus_loader

## Flow Bundle
- auto_advance
- progress_resume
- sentence_playback
- startup_restore
- study_selection_load
- window_integration_smoke

## Testing Shape
- file_backed_progress
- session_state_machine
- study_selection_flows
- window_integration

## UI Traits
- active_highlight
- pyside_desktop
- selection_driven
- transport_controls

## Example Refs
- /Users/kogaryu/dev/vox/app/main_window.py
- /Users/kogaryu/dev/vox/app/playback_session.py
- /Users/kogaryu/dev/vox/app/study_library.py
- /Users/kogaryu/dev/vox/tests/test_main_window.py
- /Users/kogaryu/dev/vox/tests/test_playback_session.py

## Proof Refs
- /Users/kogaryu/dev/vox/tests/test_main_window.py
- /Users/kogaryu/dev/vox/tests/test_playback_session.py
- /Users/kogaryu/dev/vox/tests/test_reading_progress.py
- /Users/kogaryu/dev/vox/tests/test_study_library.py
- tests/new_seed_proof.py

## Seeded Guidance
- affected_domains: backend, ui

## Starter Packet Suggestions
- directive.desktop_reader_session.architecture: Lock the single-window desktop reader architecture and the split between orchestration, pure support modules, persistence, and platform adapters.
  - kind: directive_packet
  - owner: root
  - depends_on: none
  - runtime_parent_dependency: none
  - graph_only_prereqs: none
  - write_scope: .project_os/root/project-brief.md, .project_os/managers/backend.md, .project_os/managers/ui.md
  - context: none
  - proof: /Users/kogaryu/dev/vox/tests/test_main_window.py, /Users/kogaryu/dev/vox/tests/test_playback_session.py, /Users/kogaryu/dev/vox/tests/test_reading_progress.py, /Users/kogaryu/dev/vox/tests/test_study_library.py, tests/new_seed_proof.py
- manager.ui.desktop_reader_session: Translate the reader template into a bounded UI packet chain for the orchestration surface, transport controls, and active reading state presentation.
  - kind: manager_packet
  - owner: manager-ui
  - depends_on: directive.desktop_reader_session.architecture
  - runtime_parent_dependency: directive.desktop_reader_session.architecture
  - graph_only_prereqs: none
  - write_scope: none
  - context: ui/orchestration_surface, ui/transport_controls, tests/window_integration
  - proof: /Users/kogaryu/dev/vox/tests/test_main_window.py
- builder.ui.desktop_reader_window: Build the single orchestration window and keep active sentence highlighting, selection loading, and transport behavior inside the UI shell only.
  - kind: builder_packet
  - owner: builder:ui-window
  - depends_on: manager.ui.desktop_reader_session, manager.backend.desktop_reader_session
  - runtime_parent_dependency: manager.ui.desktop_reader_session
  - graph_only_prereqs: manager.backend.desktop_reader_session
  - write_scope: none
  - context: ui/orchestration_surface, ui/highlight_state, tests/window_integration
  - proof: /Users/kogaryu/dev/vox/tests/test_main_window.py
- manager.backend.desktop_reader_session: Translate the reader template into bounded backend packets for parsing, playback session state, and local progress persistence.
  - kind: manager_packet
  - owner: manager-backend
  - depends_on: directive.desktop_reader_session.architecture
  - runtime_parent_dependency: directive.desktop_reader_session.architecture
  - graph_only_prereqs: none
  - write_scope: none
  - context: parser/pure_module, session/state_machine, progress/local_persistence
  - proof: /Users/kogaryu/dev/vox/tests/test_playback_session.py, /Users/kogaryu/dev/vox/tests/test_reading_progress.py
- builder.backend.session_persistence: Implement or tighten the pure playback session and local progress persistence so resume/restore behavior stays outside the orchestration window.
  - kind: builder_packet
  - owner: builder:session-state
  - depends_on: manager.backend.desktop_reader_session
  - runtime_parent_dependency: manager.backend.desktop_reader_session
  - graph_only_prereqs: none
  - write_scope: none
  - context: session/state_machine, progress/local_persistence, tests/session_state_machine
  - proof: /Users/kogaryu/dev/vox/tests/test_playback_session.py, /Users/kogaryu/dev/vox/tests/test_reading_progress.py
