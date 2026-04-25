# packet-moddu6ca-apab7m

- kind: manager_packet
- project: dex_home
- seed_template: desktop_reader_session
- seed_suggestion: manager.backend.desktop_reader_session
- seed_signature: seed_5c2d825abfff747c
- seed_dependency_suggestions: directive.desktop_reader_session.architecture
- materialized_seed_dependencies: packet-modd7gof-h2lmm0
- runtime_seed_parent_suggestion: directive.desktop_reader_session.architecture
- runtime_seed_parent_packet: packet-modd7gof-h2lmm0
- graph_only_seed_dependencies: none
- graph_only_materialized_seed_dependencies: none
- owner: manager-backend
- domain: backend
- objective: Translate the reader template into bounded backend packets for parsing, playback session state, and local progress persistence.
- parent: packet-modd7gof-h2lmm0
- status: ready

## Write Scope
- none

## Granted Refs
- .project_os/managers/backend.md
- /Users/kogaryu/dev/vox/app/main_window.py
- /Users/kogaryu/dev/vox/app/playback_session.py
- /Users/kogaryu/dev/vox/app/study_library.py
- /Users/kogaryu/dev/vox/tests/test_main_window.py
- /Users/kogaryu/dev/vox/tests/test_playback_session.py
- parser/pure_module
- session/state_machine
- progress/local_persistence

## Done Proof
- /Users/kogaryu/dev/vox/tests/test_playback_session.py
- /Users/kogaryu/dev/vox/tests/test_reading_progress.py

## Non Goals
- No Qt widget work
- No speech-engine UI coupling
