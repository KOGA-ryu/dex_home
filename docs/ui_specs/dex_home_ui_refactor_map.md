# `dex_home` UI Refactor Map

Use this as the implementation bridge between the current Qt app and
[dex_home_codex_bloomberg_shell_spec.md](/Users/kogaryu/dev/dex_home/docs/ui_specs/dex_home_codex_bloomberg_shell_spec.md).

## Current -> Target

### Current

- top-level `Hierarchy Control Room` tab
- top-level `Session Shell` tab
- hierarchy panel reads as dashboard sections
- Mission Control is visible as a dedicated region inside the hierarchy surface
- details/actions are too inspector-first

### Target

- one workbench window
- one sidebar
- one thread surface
- one artifact workspace
- one composer/control surface
- one bottom dock
- one status bar

## Promotion / Demotion Rules

### Promote

- current thread-like command/result history into a true execution thread
- current file/diff/review surfaces into a proper artifact workspace
- current composer/runtime controls into the primary control surface

### Demote

- current standalone Session Shell tab into bottom-dock `Session Shell`
- current Mission Control region into artifact-workspace `Mission Control` tab
- current summary cards into inline thread summaries or status bar signals

### Remove as primary grammar

- equal-weight overview groups
- large dead-space cards
- detail-first action model

## Suggested Implementation Order

1. establish the new shell containers
   - sidebar
   - thread
   - artifact workspace
   - bottom dock
   - status bar
2. move existing hierarchy data into the thread/navigator model
3. move existing file/review/mission-control content into artifact tabs
4. move session shell into the dock
5. restyle all surfaces to the Bloomberg tokens
6. tighten collapse behavior and keyboard traversal
