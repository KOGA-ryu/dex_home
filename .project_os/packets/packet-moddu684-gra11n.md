# packet-moddu684-gra11n

- kind: manager_packet
- project: dex_home
- seed_template: desktop_reader_session
- seed_suggestion: manager.ui.desktop_reader_session
- seed_signature: seed_ab7dd4f0cb761d0c
- seed_dependency_suggestions: directive.desktop_reader_session.architecture
- materialized_seed_dependencies: packet-modd7gof-h2lmm0
- runtime_seed_parent_suggestion: directive.desktop_reader_session.architecture
- runtime_seed_parent_packet: packet-modd7gof-h2lmm0
- graph_only_seed_dependencies: none
- graph_only_materialized_seed_dependencies: none
- owner: manager-ui
- domain: ui
- objective: Translate the reader template into a bounded UI packet chain for the orchestration surface, transport controls, and active reading state presentation.
- parent: packet-modd7gof-h2lmm0
- status: ready

## Write Scope
- none

## Granted Refs
- .project_os/managers/ui.md
- /Users/kogaryu/dev/vox/app/main_window.py
- /Users/kogaryu/dev/vox/app/playback_session.py
- /Users/kogaryu/dev/vox/app/study_library.py
- /Users/kogaryu/dev/vox/tests/test_main_window.py
- /Users/kogaryu/dev/vox/tests/test_playback_session.py
- ui/orchestration_surface
- ui/transport_controls
- tests/window_integration

## Done Proof
- /Users/kogaryu/dev/vox/tests/test_main_window.py

## Non Goals
- No persistence or parser logic in UI packets
