from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal


LaneId = Literal["root", "manager-ui", "manager-backend", "builders"]
SelectionKind = Literal["seed", "packet", "decision"]

ROOT_DOCS = [
    ".project_os/root/seed_status.md",
    ".project_os/root/packet_ledger.md",
    ".project_os/root/project_manifest.yaml",
]

HAT_ORDER = [
    "root",
    "manager-ui",
    "manager-backend",
    "builder-ui",
    "verifier",
    "builder-backend",
]


@dataclass(frozen=True)
class HierarchySelection:
    kind: SelectionKind
    key: str


@dataclass
class HierarchyLaneEntry:
    selection: HierarchySelection
    lane_id: str
    lane_label: str
    title: str
    subtitle: str
    state: str
    objective: str
    docs_to_read: list[str]
    linked_refs: list[str]
    kind: SelectionKind
    packet_id: str | None = None
    template_id: str | None = None
    suggestion_id: str | None = None
    report_id: str | None = None
    expected_decider_role: str | None = None
    owner_role: str | None = None
    domain: str | None = None
    payload: dict[str, Any] | None = None


@dataclass
class HierarchyLaneSection:
    lane_id: str
    label: str
    entries: list[HierarchyLaneEntry]


@dataclass
class HierarchyOverview:
    project_id: str
    phase: str
    milestone: str
    root_owner: str
    ready_seed_count: int
    blocked_seed_count: int
    materialized_seed_count: int
    decision_backlog_count: int
    active_session_count: int


@dataclass
class HierarchyActionState:
    materialize_enabled: bool
    materialize_reason: str
    materialize_seed_ref: str | None
    start_enabled: bool
    start_reason: str
    start_packet_id: str | None
    decide_enabled: bool
    decide_reason: str
    decision_packet_id: str | None
    decision_report_id: str | None
    decision_decider_role: str | None


@dataclass
class TerminalHatPreset:
    hat_id: str
    label: str
    default_profile: str
    default_docs: list[str]
    default_non_goals: list[str]


@dataclass
class TerminalLaunchSpec:
    index: int
    hat_id: str
    hat_label: str
    profile_name: str
    title: str
    repo_root: str
    docs_to_read: list[str]
    assignment: str
    non_goals: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TerminalLaunchResult:
    index: int
    title: str
    profile_name: str
    success: bool
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class HierarchyControlRoomState:
    project_status: dict[str, Any]
    overview: HierarchyOverview
    lanes: list[HierarchyLaneSection]
    lane_entries: list[HierarchyLaneEntry]
    available_terminal_profiles: list[str]


WorkspaceSurfaceKind = Literal["summary", "skills", "automations", "search", "seed", "packet", "decision"]
DockTabId = Literal["inspector", "refs", "mission", "events", "receipts", "session", "launch"]
ArtifactBucketId = Literal["docs", "write_scope", "proof", "changed"]


@dataclass
class ThreadReceipt:
    receipt_id: str
    entity_key: str | None
    kind: Literal["command", "launch", "error"]
    title: str
    body: str
    files_changed: list[str]


@dataclass(frozen=True)
class ArtifactChangeRecord:
    artifact_id: str
    relative_path: str
    before_text: str
    after_text: str
    before_exists_on_disk: bool
    after_exists_on_disk: bool
    before_modified_time_ns: int | None
    after_modified_time_ns: int | None
    created: bool
    diff_unavailable_reason: str | None


@dataclass(frozen=True)
class ArtifactRef:
    artifact_id: str
    relative_path: str
    label: str
    bucket_memberships: list[ArtifactBucketId]
    exists_on_disk: bool
    is_editable: bool
    edit_reason: str
    is_new_target: bool


@dataclass(frozen=True)
class ArtifactTreeNode:
    node_id: str
    label: str
    kind: Literal["bucket", "artifact"]
    artifact_id: str | None
    children: list["ArtifactTreeNode"]


@dataclass(frozen=True)
class ArtifactDocumentState:
    artifact_id: str | None
    relative_path: str | None
    title: str
    content: str
    is_placeholder: bool
    exists_on_disk: bool
    is_binary: bool
    is_truncated: bool
    size_bytes: int | None
    modified_time_ns: int | None
    can_edit: bool
    edit_reason: str
    is_new_target: bool
    message: str


@dataclass(frozen=True)
class ReviewDecisionState:
    packet_id: str | None
    report_id: str | None
    assignment_id: str | None
    attempt: int | None
    expected_decider_role: str | None
    latest_decision_summary: str | None
    can_accept: bool
    can_reject: bool
    disabled_reason: str
    draft_summary: str
    preferred_decision: Literal["accept", "reject"] | None


@dataclass(frozen=True)
class ReportDraftState:
    outcome: Literal["completed", "blocked", "escalated", "needs_followup"]
    summary: str
    proof_refs: list[str]
    risks: list[str]
    escalation: str
    include_bound_session_checked: bool


@dataclass(frozen=True)
class ReportWorkspaceState:
    entity_key: str | None
    packet_id: str | None
    assignment_id: str | None
    session_id: str | None
    is_reportable: bool
    disabled_reason: str
    status_text: str
    outcome: Literal["completed", "blocked", "escalated", "needs_followup"]
    summary: str
    proof_refs: list[str]
    risks: list[str]
    escalation: str
    changed_artifact_ids: list[str]
    include_bound_session_available: bool
    include_bound_session_checked: bool


@dataclass(frozen=True)
class PacketSessionState:
    entity_key: str | None
    packet_id: str | None
    assignment_id: str | None
    session_id: str | None
    session_mode: str | None
    session_status: str | None
    hierarchy_role: str | None
    is_bound_session_present: bool
    is_active_dex_session: bool
    scope_frozen: bool
    selected_files: list[str]
    selected_docs: list[str]
    status_text: str
    can_use_session: bool
    can_focus_terminal: bool
    can_mutate_scope: bool
    disabled_reason: str


@dataclass(frozen=True)
class ReviewContextState:
    report_outcome: str | None
    report_summary: str
    proof_refs: list[str]
    risks: list[str]
    escalation: str | None
    latest_receipt_title: str | None
    latest_receipt_body: str | None


@dataclass(frozen=True)
class ReviewWorkspaceState:
    entity_key: str | None
    packet_id: str | None
    report_id: str | None
    assignment_id: str | None
    attempt: int | None
    report_outcome: str | None
    report_summary: str
    expected_decider_role: str | None
    proof_refs: list[str]
    risks: list[str]
    escalation: str | None
    changed_artifact_ids: list[str]
    artifact_changes: dict[str, ArtifactChangeRecord]
    latest_decision_summary: str | None
    can_accept: bool
    can_reject: bool
    disabled_reason: str
    is_read_only: bool
    review_status_text: str
    decision: ReviewDecisionState
    context: ReviewContextState


@dataclass
class NavigatorState:
    lanes: list[HierarchyLaneSection]
    preview_selection: str | None
    filter_text: str
    expanded_groups: list[str]


@dataclass
class WorkspaceTabState:
    tab_id: str
    entity_key: str | None
    title: str
    workspace_kind: WorkspaceSurfaceKind
    summary_text: str
    file_refs: list[str]
    diff_text: str
    linked_refs: list[str]
    docs_to_read: list[str]
    artifacts: list[ArtifactRef]
    artifact_tree: list[ArtifactTreeNode]
    changed_artifact_ids: list[str]
    artifact_changes: dict[str, ArtifactChangeRecord]
    receipts: list[ThreadReceipt]
    action_state: HierarchyActionState
    session_state: PacketSessionState
    report_state: ReportWorkspaceState
    review_state: ReviewWorkspaceState


@dataclass
class InspectorState:
    source_mode: Literal["preview", "workspace"]
    entity_key: str | None
    detail_payload: str
    linked_refs: list[str]
    docs_to_read: list[str]
    action_state: HierarchyActionState


@dataclass
class BottomDockState:
    active_view: DockTabId
    events_feed: list[dict[str, Any]]
    output_receipts: list[str]
    launch_results: list[str]
    session_shell_title: str


@dataclass
class CommandRuntimeState:
    busy: bool
    active_label: str


@dataclass
class WorkbenchLayoutState:
    active_workspace_tab: str
    open_workspace_tabs: list[str]
    active_right_dock_tab: DockTabId
    active_bottom_dock_tab: DockTabId
    split_ratios: tuple[int, int]


@dataclass(frozen=True)
class SkillActionSpec:
    action_id: str
    label: str
    enabled: bool
    disabled_reason: str = ""


@dataclass(frozen=True)
class SkillsSectionState:
    section_id: str
    title: str
    authoritative_surface_label: str
    summary_lines: list[str]
    quick_actions: list[SkillActionSpec]


@dataclass(frozen=True)
class SkillsWorkspaceState:
    mission_control: SkillsSectionState
    sessions: SkillsSectionState
    builders: SkillsSectionState
    review_stage: SkillsSectionState


@dataclass(frozen=True)
class AutomationRunbookSpec:
    runbook_id: str
    title: str
    summary: str
    prerequisites: list[str]
    steps: list[str]
    result_surface: str
    enabled: bool
    disabled_reason: str
    action_id: str
    related_surface_action_id: str | None = None
    related_surface_label: str | None = None


@dataclass(frozen=True)
class AutomationWorkspaceState:
    runbooks: list[AutomationRunbookSpec]


@dataclass(frozen=True)
class RepoSearchHit:
    hit_id: str
    result_kind: Literal["file", "content"]
    relative_path: str
    line_number: int | None
    column: int | None
    line_text: str
    snippet: str
    owner_entity_keys: list[str] = field(default_factory=list)
    preferred_owner_entity_key: str | None = None


@dataclass(frozen=True)
class RepoSearchResultSet:
    query: str
    available: bool
    disabled_reason: str
    file_hits: list[RepoSearchHit]
    content_hits: list[RepoSearchHit]


@dataclass(frozen=True)
class SearchWorkspaceState:
    query: str
    available: bool
    disabled_reason: str
    is_busy: bool
    file_hits: list[RepoSearchHit]
    content_hits: list[RepoSearchHit]
    selected_result_id: str | None


def _role_defaults(manifest: dict[str, Any], owner_role: str | None) -> list[str]:
    if not owner_role:
        return []
    root = manifest.get("rootDex", {})
    if root.get("id") == owner_role:
        return [entry for entry in root.get("defaultRefs", []) if isinstance(entry, str)]
    for manager in manifest.get("managers", []):
        if manager.get("id") == owner_role:
            return [entry for entry in manager.get("defaultRefs", []) if isinstance(entry, str)]
    return []


def _clean_list(values: list[Any], limit: int | None = None) -> list[str]:
    result: list[str] = []
    for value in values:
        if not isinstance(value, str):
            continue
        text = value.strip()
        if not text or text in result:
            continue
        result.append(text)
        if limit is not None and len(result) >= limit:
            break
    return result


def _action_spec(action_id: str, label: str, enabled: bool, disabled_reason: str = "") -> SkillActionSpec:
    return SkillActionSpec(
        action_id=action_id,
        label=label,
        enabled=enabled,
        disabled_reason=disabled_reason,
    )


def _active_session_outputs(control_state: Any | None) -> dict[str, Any]:
    active = getattr(control_state, "active_session", None)
    if not isinstance(active, dict):
        return {}
    outputs = active.get("outputsByRole")
    return outputs if isinstance(outputs, dict) else {}


def _active_session_is_execute(control_state: Any | None) -> bool:
    active = getattr(control_state, "active_session", None)
    return isinstance(active, dict) and active.get("mode") == "execute"


def _active_session_label(control_state: Any | None) -> str:
    active = getattr(control_state, "active_session", None)
    if not isinstance(active, dict):
        return "No active Dex session."
    objective = str(active.get("objective") or "Untitled session")
    status = str(active.get("status") or "unknown")
    mode = str(active.get("mode") or "unknown")
    return f"{objective} | {mode} | {status}"


def build_skills_workspace_state(control_state: Any | None) -> SkillsWorkspaceState:
    hierarchy = getattr(control_state, "hierarchy", None)
    active = getattr(control_state, "active_session", None)
    sessions = getattr(control_state, "sessions", []) or []
    approvals = getattr(control_state, "approvals", []) or []
    snapshots = getattr(control_state, "snapshots", []) or []
    budget = getattr(control_state, "budget", None)
    is_execute = _active_session_is_execute(control_state)
    outputs = _active_session_outputs(control_state)
    builder_output = str(outputs.get("builder") or "").strip()

    if hierarchy is None:
        mission_summary = [
            "No hierarchy is loaded.",
            "Mission Control remains the authoritative launch surface in the right dock.",
        ]
    else:
        overview = hierarchy.overview
        mission_summary = [
            f"{overview.project_id} | {overview.phase}/{overview.milestone}",
            f"{overview.active_session_count} active sessions | {overview.decision_backlog_count} decisions waiting",
            "Mission Control remains the authoritative launch surface in the right dock.",
        ]

    if isinstance(active, dict):
        scope = active.get("scope") if isinstance(active.get("scope"), dict) else {}
        sessions_summary = [
            _active_session_label(control_state),
            f"{len(scope.get('selectedFiles', []))} focused files | {len(scope.get('selectedDocs', []))} docs in scope",
            "Session Controls remains the authoritative lower-level session surface.",
        ]
    else:
        sessions_summary = [
            "No active Dex session.",
            f"{len(sessions)} known sessions in the current runtime view.",
            "Session Controls remains the authoritative lower-level session surface.",
        ]

    builder_reason = "Builder runs require an active execute session."
    reviewer_reason = "Reviewer runs require builder output in the active execute session."
    stager_reason = "Stager runs require an active execute session."
    builders_summary = [
        _active_session_label(control_state),
        f"Active agent: {active.get('activeAgent') or 'none'}" if isinstance(active, dict) else "Active agent: none",
        (
            "Builder output is available for reviewer handoff."
            if builder_output
            else "No builder output is available yet."
        ),
    ]

    pending_approvals = [
        entry
        for entry in approvals
        if isinstance(entry, dict) and entry.get("resolutionStatus") == "pending"
    ]
    review_summary = [
        f"{len(pending_approvals)} pending approvals | {len(snapshots)} snapshots/checkpoints",
        (
            f"Budget loaded: ${budget.get('total', {}).get('estimatedCostUsd', '0.00')}"
            if isinstance(budget, dict)
            else "No active budget is loaded."
        ),
        "Session Controls remains the authoritative lower-level review surface.",
    ]

    return SkillsWorkspaceState(
        mission_control=SkillsSectionState(
            section_id="mission_control",
            title="Mission Control",
            authoritative_surface_label="Open authoritative surface: Mission Control",
            summary_lines=mission_summary,
            quick_actions=[
                _action_spec(
                    "open_mission_control",
                    "Open Mission Control",
                    hierarchy is not None,
                    "Mission Control is unavailable until hierarchy state loads.",
                )
            ],
        ),
        sessions=SkillsSectionState(
            section_id="sessions",
            title="Sessions",
            authoritative_surface_label="Open authoritative surface: Session Controls",
            summary_lines=sessions_summary,
            quick_actions=[
                _action_spec("new_explore", "New Explore Session", True),
                _action_spec("new_execute", "New Execute Session", True),
                _action_spec("open_session_controls", "Open Session Controls", True),
                _action_spec("focus_terminal", "Focus Terminal", True),
            ],
        ),
        builders=SkillsSectionState(
            section_id="builders",
            title="Builders",
            authoritative_surface_label="Open authoritative surface: Session Controls",
            summary_lines=builders_summary,
            quick_actions=[
                _action_spec("run_builder", "Run Builder", is_execute, builder_reason),
                _action_spec("run_reviewer", "Run Reviewer", bool(is_execute and builder_output), reviewer_reason),
                _action_spec("run_stager", "Run Stager", is_execute, stager_reason),
                _action_spec("open_session_controls", "Open Session Controls", True),
            ],
        ),
        review_stage=SkillsSectionState(
            section_id="review_stage",
            title="Review Stage",
            authoritative_surface_label="Open authoritative surface: Session Controls",
            summary_lines=review_summary,
            quick_actions=[
                _action_spec(
                    "compact_active_session",
                    "Compact Active Session",
                    isinstance(active, dict),
                    "Compaction requires an active session.",
                ),
                _action_spec("open_session_controls", "Open Session Controls", True),
            ],
        ),
    )


def build_automation_workspace_state(control_state: Any | None) -> AutomationWorkspaceState:
    hierarchy = getattr(control_state, "hierarchy", None)
    active = getattr(control_state, "active_session", None)
    is_execute = _active_session_is_execute(control_state)
    outputs = _active_session_outputs(control_state)
    builder_output = str(outputs.get("builder") or "").strip()

    active_session_present = isinstance(active, dict)
    common_session_reason = "An active execute session is required."
    runbooks = [
        AutomationRunbookSpec(
            runbook_id="launch_default_dex_roster",
            title="Launch Default Dex Roster",
            summary="Launch the default operator roster into external Dex terminals.",
            prerequisites=[
                "Hierarchy state must be loaded.",
                "Mission Control remains the authoritative launch surface.",
            ],
            steps=[
                "Build the default five-hat Dex roster from current hierarchy state.",
                "Launch each terminal with its assigned profile and startup brief.",
                "Route launch results into the bottom Launch Results dock.",
            ],
            result_surface="Launch Results",
            enabled=hierarchy is not None,
            disabled_reason="Launches require hierarchy state to build the roster." if hierarchy is None else "",
            action_id="launch_default_dex_roster",
            related_surface_action_id="open_mission_control",
            related_surface_label="Open Mission Control",
        ),
        AutomationRunbookSpec(
            runbook_id="run_builder",
            title="Run Builder",
            summary="Dispatch the builder against the active execute session.",
            prerequisites=[
                "An active execute session must be selected.",
            ],
            steps=[
                "Reuse the existing builder action path.",
                "Emit the resulting receipt into Output / Receipts.",
            ],
            result_surface="Output / Receipts",
            enabled=is_execute,
            disabled_reason=common_session_reason if not is_execute else "",
            action_id="run_builder",
            related_surface_action_id="open_session_controls",
            related_surface_label="Open Session Controls",
        ),
        AutomationRunbookSpec(
            runbook_id="run_reviewer",
            title="Run Reviewer",
            summary="Dispatch the reviewer once builder output exists in the active execute session.",
            prerequisites=[
                "An active execute session must be selected.",
                "Builder output must already exist for the active session.",
            ],
            steps=[
                "Reuse the existing reviewer action path.",
                "Emit the resulting receipt into Output / Receipts.",
            ],
            result_surface="Output / Receipts",
            enabled=bool(is_execute and builder_output),
            disabled_reason=(
                "Reviewer runs require builder output in the active execute session."
                if not (is_execute and builder_output)
                else ""
            ),
            action_id="run_reviewer",
            related_surface_action_id="open_session_controls",
            related_surface_label="Open Session Controls",
        ),
        AutomationRunbookSpec(
            runbook_id="run_stager",
            title="Run Stager",
            summary="Dispatch the stager against the active execute session.",
            prerequisites=[
                "An active execute session must be selected.",
            ],
            steps=[
                "Reuse the existing stager action path.",
                "Emit the resulting receipt into Output / Receipts.",
            ],
            result_surface="Output / Receipts",
            enabled=is_execute,
            disabled_reason=common_session_reason if not is_execute else "",
            action_id="run_stager",
            related_surface_action_id="open_session_controls",
            related_surface_label="Open Session Controls",
        ),
        AutomationRunbookSpec(
            runbook_id="compact_active_session",
            title="Compact Active Session",
            summary="Compact the active session without leaving the workbench.",
            prerequisites=[
                "An active session must be selected.",
            ],
            steps=[
                "Reuse the existing session compact action path.",
                "Emit the resulting receipt into Output / Receipts.",
            ],
            result_surface="Output / Receipts",
            enabled=active_session_present,
            disabled_reason="Compaction requires an active session." if not active_session_present else "",
            action_id="compact_active_session",
            related_surface_action_id="open_session_controls",
            related_surface_label="Open Session Controls",
        ),
    ]
    return AutomationWorkspaceState(runbooks=runbooks)


def build_search_workspace_state(
    state: HierarchyControlRoomState | None,
    results: RepoSearchResultSet | None,
    selected_result_id: str | None = None,
    open_entity_keys: list[str] | None = None,
    active_entity_key: str | None = None,
    is_busy: bool = False,
    receipts_by_entity: dict[str, list[ThreadReceipt]] | None = None,
) -> SearchWorkspaceState:
    if results is None:
        return SearchWorkspaceState(
            query="",
            available=True,
            disabled_reason="Type at least 2 characters to search the repo.",
            is_busy=is_busy,
            file_hits=[],
            content_hits=[],
            selected_result_id=None,
        )

    owner_map = build_repo_path_ownership_map(state, receipts_by_entity=receipts_by_entity)
    open_keys = [key for key in (open_entity_keys or []) if isinstance(key, str)]

    def hydrate_hits(items: list[RepoSearchHit]) -> list[RepoSearchHit]:
        hydrated: list[RepoSearchHit] = []
        for item in items:
            owners = owner_map.get(item.relative_path, [])
            hydrated.append(
                RepoSearchHit(
                    hit_id=item.hit_id,
                    result_kind=item.result_kind,
                    relative_path=item.relative_path,
                    line_number=item.line_number,
                    column=item.column,
                    line_text=item.line_text,
                    snippet=item.snippet,
                    owner_entity_keys=list(owners),
                    preferred_owner_entity_key=_preferred_search_owner(
                        state,
                        owners,
                        active_entity_key=active_entity_key,
                        open_entity_keys=open_keys,
                    ),
                )
            )
        return hydrated

    file_hits = hydrate_hits(list(results.file_hits))
    content_hits = hydrate_hits(list(results.content_hits))
    known_ids = {hit.hit_id for hit in file_hits + content_hits}
    selected = selected_result_id if selected_result_id in known_ids else None
    if selected is None:
        first_hit = (file_hits + content_hits)[0] if (file_hits or content_hits) else None
        selected = first_hit.hit_id if first_hit is not None else None

    disabled_reason = results.disabled_reason
    if results.available and len(results.query.strip()) < 2:
        disabled_reason = "Type at least 2 characters to search the repo."

    return SearchWorkspaceState(
        query=results.query,
        available=results.available,
        disabled_reason=disabled_reason,
        is_busy=is_busy,
        file_hits=file_hits,
        content_hits=content_hits,
        selected_result_id=selected,
    )


def build_repo_path_ownership_map(
    state: HierarchyControlRoomState | None,
    receipts_by_entity: dict[str, list[ThreadReceipt]] | None = None,
) -> dict[str, list[str]]:
    if state is None:
        return {}

    owners: dict[str, list[str]] = {}
    for entry in state.lane_entries:
        entry_receipts = (receipts_by_entity or {}).get(entry.selection.key, [])
        artifacts, _, _ = derive_workspace_artifacts(state, entry, entry_receipts)
        for artifact in artifacts:
            bucket = owners.setdefault(artifact.relative_path, [])
            if entry.selection.key not in bucket:
                bucket.append(entry.selection.key)
    return owners


def _preferred_search_owner(
    state: HierarchyControlRoomState | None,
    owner_keys: list[str],
    active_entity_key: str | None = None,
    open_entity_keys: list[str] | None = None,
) -> str | None:
    if state is None or not owner_keys:
        return None

    entry_by_key = {entry.selection.key: entry for entry in state.lane_entries}
    lane_order = {entry.selection.key: index for index, entry in enumerate(state.lane_entries)}
    open_order = {key: index for index, key in enumerate(open_entity_keys or [])}
    kind_priority = {"packet": 0, "seed": 1, "decision": 2}

    def sort_key(entity_key: str) -> tuple[int, int, int, int]:
        entry = entry_by_key.get(entity_key)
        kind = entry.kind if entry is not None else ""
        return (
            0 if entity_key == active_entity_key else 1,
            open_order.get(entity_key, 10_000),
            kind_priority.get(kind, 99),
            lane_order.get(entity_key, 10_000),
        )

    return sorted(owner_keys, key=sort_key)[0]


def _lane_for_entry(kind: str, domain: str | None) -> tuple[str, str]:
    if kind == "root":
        return ("root", "Root")
    if kind == "manager" and domain == "ui":
        return ("manager-ui", "UI Manager")
    if kind == "manager" and domain == "backend":
        return ("manager-backend", "Backend Manager")
    if kind in {"builder", "specialist_builder"}:
        return ("builders", "Builders")
    if kind == "manager":
        return (f"manager-{domain}", f"{str(domain).title()} Manager")
    return ("root", "Root")


def _lane_sort_key(lane_id: str) -> tuple[int, str]:
    order = {
        "root": 0,
        "manager-ui": 1,
        "manager-backend": 2,
        "builders": 3,
    }
    return (order.get(lane_id, 20), lane_id)


def _entry_state_priority(state: str) -> tuple[int, str]:
    order = {
        "reported": 0,
        "active": 1,
        "ready": 2,
        "blocked": 3,
        "rejected": 4,
        "materialized": 5,
        "accepted": 6,
        "superseded": 7,
        "current": 8,
        "stale": 9,
    }
    return (order.get(state, 50), state)


def _build_seed_entry(
    manifest: dict[str, Any],
    template_id: str,
    suggestion: dict[str, Any],
    materialization: dict[str, Any],
) -> HierarchyLaneEntry:
    lane_id, lane_label = _lane_for_entry(
        suggestion.get("recommendedOwnerRoleKind", "builder"),
        suggestion.get("domain"),
    )
    docs = _clean_list(
        _role_defaults(manifest, suggestion.get("recommendedOwnerRole")) + ROOT_DOCS,
        limit=6,
    )
    linked_refs = _clean_list(
        suggestion.get("suggestedContextRefs", [])
        + suggestion.get("suggestedWriteScopeRefs", [])
        + suggestion.get("doneProofRefs", []),
        limit=10,
    )
    state = materialization.get("state", "unknown")
    suggestion_id = str(suggestion["suggestionId"])
    title = suggestion_id
    subtitle = f"{suggestion.get('kind', 'packet')} | {suggestion.get('recommendedOwnerRole', 'unknown')}"
    return HierarchyLaneEntry(
        selection=HierarchySelection("seed", f"{template_id}:{suggestion_id}"),
        lane_id=lane_id,
        lane_label=lane_label,
        title=title,
        subtitle=subtitle,
        state=state,
        objective=str(suggestion.get("objective", "")),
        docs_to_read=docs,
        linked_refs=linked_refs,
        kind="seed",
        template_id=template_id,
        suggestion_id=suggestion_id,
        owner_role=suggestion.get("recommendedOwnerRole"),
        domain=suggestion.get("domain"),
        payload={
            "templateId": template_id,
            "suggestion": suggestion,
            "materialization": materialization,
        },
    )


def _build_packet_entry(
    manifest: dict[str, Any],
    packet: dict[str, Any],
    suggestion: dict[str, Any] | None,
    materialization: dict[str, Any] | None,
    report: dict[str, Any] | None,
    drift: dict[str, Any] | None,
    dependency_review: dict[str, Any] | None,
    decision_backlog: dict[str, Any] | None,
    assignments: list[dict[str, Any]],
) -> HierarchyLaneEntry:
    lane_id, lane_label = _lane_for_entry(packet.get("ownerRoleKind", "builder"), packet.get("domain"))
    docs = _clean_list(
        _role_defaults(manifest, packet.get("ownerRole")) + ROOT_DOCS + packet.get("writeScope", []),
        limit=8,
    )
    linked_refs = _clean_list(
        packet.get("grantedRefs", [])
        + packet.get("doneProof", [])
        + packet.get("writeScope", []),
        limit=12,
    )
    title = packet["id"]
    if suggestion:
        title = f"{packet['id']} | {suggestion['suggestionId']}"
    active_assignment = next((entry for entry in assignments if entry.get("status") == "active"), None)
    subtitle_parts = [packet.get("kind", "packet"), packet.get("ownerRole", "unknown")]
    if active_assignment:
        subtitle_parts.append(f"attempt {active_assignment.get('attempt')}")
    subtitle = " | ".join(str(part) for part in subtitle_parts)
    return HierarchyLaneEntry(
        selection=HierarchySelection("packet", str(packet["id"])),
        lane_id=lane_id,
        lane_label=lane_label,
        title=title,
        subtitle=subtitle,
        state=str(packet.get("status", "unknown")),
        objective=str(packet.get("objective", "")),
        docs_to_read=docs,
        linked_refs=linked_refs,
        kind="packet",
        packet_id=str(packet["id"]),
        template_id=packet.get("seedTemplateId"),
        suggestion_id=packet.get("seedSuggestionId"),
        owner_role=packet.get("ownerRole"),
        domain=packet.get("domain"),
        payload={
            "packet": packet,
            "suggestion": suggestion,
            "materialization": materialization,
            "report": report,
            "drift": drift,
            "dependencyReview": dependency_review,
            "decisionBacklog": decision_backlog,
            "assignments": assignments,
        },
    )


def _build_decision_entry(
    packet: dict[str, Any],
    backlog: dict[str, Any],
    report: dict[str, Any] | None,
    assignment: dict[str, Any] | None,
) -> HierarchyLaneEntry:
    return HierarchyLaneEntry(
        selection=HierarchySelection("decision", f"{backlog['packetId']}:{backlog['reportId']}"),
        lane_id="root",
        lane_label="Root",
        title=f"Decision | {packet['id']}",
        subtitle=f"reported | {backlog['expectedDeciderRole']}",
        state="reported",
        objective=str(packet.get("objective", "")),
        docs_to_read=ROOT_DOCS,
        linked_refs=_clean_list(packet.get("doneProof", []), limit=8),
        kind="decision",
        packet_id=str(packet["id"]),
        report_id=str(backlog["reportId"]),
        expected_decider_role=str(backlog["expectedDeciderRole"]),
        owner_role=packet.get("ownerRole"),
        domain=packet.get("domain"),
        payload={
            "packet": packet,
            "decisionBacklog": backlog,
            "report": report,
            "assignment": assignment,
        },
    )


def build_hierarchy_control_room_state(
    project_status: dict[str, Any],
    terminal_profiles: list[str],
) -> HierarchyControlRoomState:
    manifest = project_status.get("manifest", {})
    packets = [entry for entry in project_status.get("packets", []) if isinstance(entry, dict)]
    assignments = [entry for entry in project_status.get("assignments", []) if isinstance(entry, dict)]
    reports = [entry for entry in project_status.get("reports", []) if isinstance(entry, dict)]
    template_seeds = [entry for entry in project_status.get("templateSeeds", []) if isinstance(entry, dict)]
    materializations = [entry for entry in project_status.get("seedMaterialization", []) if isinstance(entry, dict)]
    decision_backlog = [entry for entry in project_status.get("decisionBacklog", []) if isinstance(entry, dict)]
    seed_drift = [entry for entry in project_status.get("seedDrift", []) if isinstance(entry, dict)]
    dependency_reviews = [
        entry for entry in project_status.get("seedDependencyReview", []) if isinstance(entry, dict)
    ]

    packet_by_id = {str(entry["id"]): entry for entry in packets}
    report_by_id = {
        str(entry["id"]): entry
        for entry in reports
        if isinstance(entry.get("id"), str)
    }
    assignments_by_packet: dict[str, list[dict[str, Any]]] = {}
    for assignment in assignments:
        assignments_by_packet.setdefault(str(assignment["packetId"]), []).append(assignment)
    reports_by_packet: dict[str, list[dict[str, Any]]] = {}
    for report in reports:
        reports_by_packet.setdefault(str(report["packetId"]), []).append(report)
    assignment_by_id = {
        str(entry["id"]): entry
        for entry in assignments
        if isinstance(entry.get("id"), str)
    }

    materialization_by_key = {
        f"{entry['templateId']}:{entry['suggestionId']}": entry for entry in materializations
    }
    suggestion_by_key: dict[str, dict[str, Any]] = {}
    for plan in template_seeds:
        for suggestion in plan.get("starterPacketSuggestions", []):
            suggestion_by_key[f"{plan['templateId']}:{suggestion['suggestionId']}"] = suggestion

    drift_by_packet = {str(entry["packetId"]): entry for entry in seed_drift}
    dependency_review_by_packet = {
        str(entry["packetId"]): entry for entry in dependency_reviews
    }
    backlog_by_packet = {str(entry["packetId"]): entry for entry in decision_backlog}

    entries: list[HierarchyLaneEntry] = []
    represented_packets: set[str] = set()

    for plan in template_seeds:
        template_id = str(plan["templateId"])
        for suggestion in plan.get("starterPacketSuggestions", []):
            key = f"{template_id}:{suggestion['suggestionId']}"
            materialization = materialization_by_key.get(key, {})
            packet_id = materialization.get("packetId")
            if packet_id and packet_id in packet_by_id:
                represented_packets.add(str(packet_id))
                entries.append(
                    _build_packet_entry(
                        manifest,
                        packet_by_id[str(packet_id)],
                        suggestion,
                        materialization,
                        (reports_by_packet.get(str(packet_id)) or [None])[-1],
                        drift_by_packet.get(str(packet_id)),
                        dependency_review_by_packet.get(str(packet_id)),
                        backlog_by_packet.get(str(packet_id)),
                        assignments_by_packet.get(str(packet_id), []),
                    )
                )
            else:
                entries.append(_build_seed_entry(manifest, template_id, suggestion, materialization))

    for packet in packets:
        packet_id = str(packet["id"])
        if packet_id in represented_packets:
            continue
        entries.append(
            _build_packet_entry(
                manifest,
                packet,
                None,
                None,
                (reports_by_packet.get(packet_id) or [None])[-1],
                drift_by_packet.get(packet_id),
                dependency_review_by_packet.get(packet_id),
                backlog_by_packet.get(packet_id),
                assignments_by_packet.get(packet_id, []),
            )
        )

    for backlog in decision_backlog:
        packet = packet_by_id.get(str(backlog["packetId"]))
        if not packet:
            continue
        entries.append(
            _build_decision_entry(
                packet,
                backlog,
                report_by_id.get(str(backlog["reportId"])),
                assignment_by_id.get(str(backlog["assignmentId"])),
            )
        )

    lane_map: dict[str, HierarchyLaneSection] = {
        "root": HierarchyLaneSection("root", "Root", []),
        "manager-ui": HierarchyLaneSection("manager-ui", "UI Manager", []),
        "manager-backend": HierarchyLaneSection("manager-backend", "Backend Manager", []),
        "builders": HierarchyLaneSection("builders", "Builders", []),
    }
    for entry in entries:
        lane_map.setdefault(entry.lane_id, HierarchyLaneSection(entry.lane_id, entry.lane_label, []))
        lane_map[entry.lane_id].entries.append(entry)

    lanes = sorted(lane_map.values(), key=lambda entry: _lane_sort_key(entry.lane_id))
    for lane in lanes:
        lane.entries.sort(key=lambda entry: (_entry_state_priority(entry.state), entry.title.lower()))

    ready_seed_count = sum(1 for entry in materializations if entry.get("state") == "ready")
    blocked_seed_count = sum(1 for entry in materializations if entry.get("state") == "blocked")
    materialized_seed_count = sum(1 for entry in materializations if entry.get("state") == "materialized")
    overview = HierarchyOverview(
        project_id=str(manifest.get("projectId", "unknown")),
        phase=str(manifest.get("phase", "unknown")),
        milestone=str(manifest.get("milestone", "unknown")),
        root_owner=str(manifest.get("rootDex", {}).get("owner", "unknown")),
        ready_seed_count=ready_seed_count,
        blocked_seed_count=blocked_seed_count,
        materialized_seed_count=materialized_seed_count,
        decision_backlog_count=len(decision_backlog),
        active_session_count=len(project_status.get("activeSessions", [])),
    )
    return HierarchyControlRoomState(
        project_status=project_status,
        overview=overview,
        lanes=lanes,
        lane_entries=entries,
        available_terminal_profiles=terminal_profiles,
    )


def describe_hierarchy_actions(
    state: HierarchyControlRoomState,
    entry: HierarchyLaneEntry | None,
) -> HierarchyActionState:
    if entry is None:
        return HierarchyActionState(
            materialize_enabled=False,
            materialize_reason="Select a seed or packet first.",
            materialize_seed_ref=None,
            start_enabled=False,
            start_reason="Select a materialized packet first.",
            start_packet_id=None,
            decide_enabled=False,
            decide_reason="Select a reported packet or backlog item first.",
            decision_packet_id=None,
            decision_report_id=None,
            decision_decider_role=None,
        )

    packet_ids_with_active_assignments = {
        str(assignment["packetId"])
        for assignment in state.project_status.get("assignments", [])
        if assignment.get("status") == "active"
    }
    backlog_by_packet = {
        str(entry_["packetId"]): entry_ for entry_ in state.project_status.get("decisionBacklog", [])
    }

    materialize_enabled = False
    materialize_reason = "Only ready seed suggestions can be materialized."
    materialize_seed_ref: str | None = None
    if entry.kind == "seed":
        materialize_seed_ref = entry.selection.key
        if entry.state == "ready":
            materialize_enabled = True
            materialize_reason = ""
        elif entry.state == "blocked":
            missing = entry.payload.get("materialization", {}).get("missingDependencies", [])
            materialize_reason = (
                "Blocked by missing dependencies: " + ", ".join(missing) if missing else "Blocked."
            )
        elif entry.state == "materialized":
            materialize_reason = "This seed has already been materialized."

    start_enabled = False
    start_reason = "Only ready, rejected, or blocked packets can be started."
    start_packet_id: str | None = None
    if entry.kind == "packet" and entry.packet_id:
        start_packet_id = entry.packet_id
        if entry.packet_id in packet_ids_with_active_assignments:
            start_reason = "This packet already has an active assignment."
        elif entry.state in {"ready", "rejected", "blocked"}:
            start_enabled = True
            start_reason = ""
        else:
            start_reason = f"Packet start is not allowed from status {entry.state}."

    decide_enabled = False
    decide_reason = "Only reported packets in the decision backlog can be decided."
    decision_packet_id: str | None = None
    decision_report_id: str | None = None
    decision_decider_role: str | None = None
    backlog_entry: dict[str, Any] | None = None
    if entry.kind == "decision" and entry.packet_id:
        backlog_entry = entry.payload.get("decisionBacklog")
    elif entry.kind == "packet" and entry.packet_id:
        backlog_entry = backlog_by_packet.get(entry.packet_id)

    if backlog_entry:
        decide_enabled = True
        decide_reason = ""
        decision_packet_id = str(backlog_entry["packetId"])
        decision_report_id = str(backlog_entry["reportId"])
        decision_decider_role = str(backlog_entry["expectedDeciderRole"])

    return HierarchyActionState(
        materialize_enabled=materialize_enabled,
        materialize_reason=materialize_reason,
        materialize_seed_ref=materialize_seed_ref,
        start_enabled=start_enabled,
        start_reason=start_reason,
        start_packet_id=start_packet_id,
        decide_enabled=decide_enabled,
        decide_reason=decide_reason,
        decision_packet_id=decision_packet_id,
        decision_report_id=decision_report_id,
        decision_decider_role=decision_decider_role,
    )


def render_entry_details(entry: HierarchyLaneEntry | None) -> str:
    if entry is None:
        return "Select a seed, packet, or decision entry to inspect its details."

    lines = [
        f"Title: {entry.title}",
        f"Type: {entry.kind}",
        f"State: {entry.state}",
    ]
    if entry.template_id:
        lines.append(f"Template: {entry.template_id}")
    if entry.suggestion_id:
        lines.append(f"Suggestion: {entry.suggestion_id}")
    if entry.packet_id:
        lines.append(f"Packet: {entry.packet_id}")
    if entry.report_id:
        lines.append(f"Report: {entry.report_id}")
    if entry.expected_decider_role:
        lines.append(f"Expected decider: {entry.expected_decider_role}")
    if entry.owner_role:
        lines.append(f"Owner role: {entry.owner_role}")
    if entry.domain:
        lines.append(f"Domain: {entry.domain}")
    if entry.objective:
        lines.extend(["", "Objective:", entry.objective])

    payload = entry.payload or {}
    if entry.kind == "seed":
        materialization = payload.get("materialization", {})
        runtime_parent = materialization.get("runtimeParentDependency") or "none"
        graph_only = materialization.get("graphOnlyPrereqs") or []
        missing = materialization.get("missingDependencies") or []
        lines.extend(
            [
                "",
                f"Runtime parent dependency: {runtime_parent}",
                f"Graph-only prerequisites: {', '.join(graph_only) if graph_only else 'none'}",
                f"Missing dependencies: {', '.join(missing) if missing else 'none'}",
            ]
        )
        suggestion = payload.get("suggestion", {})
        non_goals = suggestion.get("nonGoals", [])
        proof = suggestion.get("doneProofRefs", [])
    elif entry.kind == "packet":
        packet = payload.get("packet", {})
        report = payload.get("report", {})
        lines.extend(
            [
                "",
                f"Write scope: {', '.join(packet.get('writeScope', [])) or 'none'}",
                f"Granted refs: {len(packet.get('grantedRefs', []))}",
            ]
        )
        if report:
            lines.append(f"Report outcome: {report.get('outcome', 'unknown')}")
            lines.append(f"Report summary: {report.get('summary', 'none')}")
        drift = payload.get("drift")
        if drift:
            lines.append(f"Seed drift: {drift.get('status', 'unknown')}")
        dependency_review = payload.get("dependencyReview")
        if dependency_review:
            lines.append(
                "Graph prerequisites: "
                + (
                    ", ".join(dependency_review.get("graphOnlyDependencySuggestionIds", []))
                    or "none"
                )
            )
        non_goals = packet.get("nonGoals", [])
        proof = packet.get("doneProof", [])
    else:
        backlog = payload.get("decisionBacklog", {})
        report = payload.get("report", {})
        assignment = payload.get("assignment", {})
        lines.extend(
            [
                "",
                f"Decision packet: {backlog.get('packetId', 'unknown')}",
                f"Decision report: {backlog.get('reportId', 'unknown')}",
                f"Expected decider role: {backlog.get('expectedDeciderRole', 'unknown')}",
            ]
        )
        if assignment:
            lines.append(f"Assignment attempt: {assignment.get('attempt', 'unknown')}")
        if report:
            lines.append(f"Report outcome: {report.get('outcome', 'unknown')}")
            lines.append(f"Report summary: {report.get('summary', 'none')}")
        packet = payload.get("packet", {})
        non_goals = packet.get("nonGoals", [])
        proof = packet.get("doneProof", [])

    if proof:
        lines.extend(["", "Proof refs:"] + [f"- {entry_}" for entry_ in _clean_list(proof, limit=6)])
    if non_goals:
        lines.extend(["", "Non-goals:"] + [f"- {entry_}" for entry_ in _clean_list(non_goals, limit=6)])

    if entry.linked_refs:
        lines.extend(["", "Linked refs:"] + [f"- {ref}" for ref in entry.linked_refs[:8]])
    return "\n".join(lines)


ARTIFACT_BUCKET_LABELS: dict[ArtifactBucketId, str] = {
    "docs": "Docs",
    "write_scope": "Write Scope",
    "proof": "Proof / Linked Files",
    "changed": "Changed Files",
}


@dataclass(frozen=True)
class _ResolvedRepoArtifact:
    relative_path: str
    exists_on_disk: bool
    is_file: bool


def _repo_root_for_state(state: HierarchyControlRoomState) -> Path | None:
    raw_root = state.project_status.get("manifest", {}).get("repoRoot")
    if not isinstance(raw_root, str) or not raw_root.strip():
        return None
    return Path(raw_root).resolve(strict=False)


def _resolve_repo_artifact(repo_root: Path | None, ref: str) -> _ResolvedRepoArtifact | None:
    if repo_root is None or not isinstance(ref, str):
        return None
    text = ref.strip()
    if not text:
        return None
    raw_path = Path(text)
    candidate = raw_path.resolve(strict=False) if raw_path.is_absolute() else (repo_root / raw_path).resolve(strict=False)
    try:
        relative = candidate.relative_to(repo_root).as_posix()
    except ValueError:
        return None
    return _ResolvedRepoArtifact(
        relative_path=relative,
        exists_on_disk=candidate.exists(),
        is_file=candidate.is_file(),
    )


def _entry_write_scope_refs(entry: HierarchyLaneEntry | None) -> list[str]:
    if entry is None:
        return []
    payload = entry.payload or {}
    if entry.kind == "seed":
        return _clean_list(payload.get("suggestion", {}).get("suggestedWriteScopeRefs", []))
    if entry.kind in {"packet", "decision"}:
        return _clean_list(payload.get("packet", {}).get("writeScope", []))
    return []


def _entry_proof_refs(entry: HierarchyLaneEntry | None) -> list[str]:
    if entry is None:
        return []
    payload = entry.payload or {}
    if entry.kind == "seed":
        return _clean_list(payload.get("suggestion", {}).get("doneProofRefs", []))
    if entry.kind in {"packet", "decision"}:
        return _clean_list(payload.get("packet", {}).get("doneProof", []))
    return []


def derive_workspace_artifacts(
    state: HierarchyControlRoomState,
    entry: HierarchyLaneEntry | None,
    receipts: list[ThreadReceipt] | None = None,
) -> tuple[list[ArtifactRef], list[ArtifactTreeNode], list[str]]:
    if entry is None:
        return [], [], []

    repo_root = _repo_root_for_state(state)
    bucket_memberships: dict[str, set[ArtifactBucketId]] = {}
    artifact_metadata: dict[str, _ResolvedRepoArtifact] = {}
    write_targets: set[str] = set()

    def collect(bucket: ArtifactBucketId, refs: list[str], allow_missing: bool = False) -> None:
        for ref in refs:
            resolved = _resolve_repo_artifact(repo_root, ref)
            if resolved is None:
                continue
            if resolved.exists_on_disk and not resolved.is_file:
                continue
            if not allow_missing and (not resolved.exists_on_disk or not resolved.is_file):
                continue
            bucket_memberships.setdefault(resolved.relative_path, set()).add(bucket)
            existing = artifact_metadata.get(resolved.relative_path)
            if existing is None or (not existing.exists_on_disk and resolved.exists_on_disk):
                artifact_metadata[resolved.relative_path] = resolved
            if bucket == "write_scope":
                write_targets.add(resolved.relative_path)

    write_scope_refs = _entry_write_scope_refs(entry)
    proof_refs = _entry_proof_refs(entry)
    receipt_files = _clean_list(
        [path for receipt in receipts or [] for path in receipt.files_changed],
        limit=64,
    )
    changed_source_refs = receipt_files or write_scope_refs

    collect("docs", entry.docs_to_read)
    collect("write_scope", write_scope_refs, allow_missing=True)
    collect("proof", proof_refs + entry.linked_refs)
    collect("changed", changed_source_refs, allow_missing=True)

    artifacts: list[ArtifactRef] = []
    for relative_path in sorted(bucket_memberships):
        metadata = artifact_metadata[relative_path]
        buckets = [bucket for bucket in ARTIFACT_BUCKET_LABELS if bucket in bucket_memberships[relative_path]]
        is_write_target = relative_path in write_targets
        is_new_target = is_write_target and not metadata.exists_on_disk
        is_editable = entry.kind in {"seed", "packet"} and is_write_target
        if entry.kind == "decision":
            edit_reason = "Decision workspaces are read-only."
        elif is_editable:
            edit_reason = "Editable write-scope target."
        else:
            edit_reason = f"This artifact is outside the current write scope: {relative_path}"
        artifacts.append(
            ArtifactRef(
                artifact_id=relative_path,
                relative_path=relative_path,
                label=f"{relative_path} [new]" if is_new_target else relative_path,
                bucket_memberships=buckets,
                exists_on_disk=metadata.exists_on_disk,
                is_editable=is_editable,
                edit_reason=edit_reason,
                is_new_target=is_new_target,
            )
        )

    artifact_by_id = {artifact.artifact_id: artifact for artifact in artifacts}
    tree: list[ArtifactTreeNode] = []
    for bucket_id, label in ARTIFACT_BUCKET_LABELS.items():
        members = [
            ArtifactTreeNode(
                node_id=f"artifact:{artifact.relative_path}:{bucket_id}",
                label=artifact.label,
                kind="artifact",
                artifact_id=artifact.artifact_id,
                children=[],
            )
            for artifact in artifacts
            if bucket_id in artifact.bucket_memberships and artifact.artifact_id in artifact_by_id
        ]
        if not members:
            continue
        tree.append(
            ArtifactTreeNode(
                node_id=f"bucket:{bucket_id}",
                label=label,
                kind="bucket",
                artifact_id=None,
                children=members,
            )
        )

    changed_ids = sorted(
        {
            artifact.artifact_id
            for artifact in artifacts
            if "changed" in artifact.bucket_memberships
        }
    )
    return artifacts, tree, changed_ids


def render_entry_file_refs(
    state: HierarchyControlRoomState,
    entry: HierarchyLaneEntry | None,
    receipts: list[ThreadReceipt] | None = None,
) -> list[str]:
    artifacts, _, _ = derive_workspace_artifacts(state, entry, receipts)
    return [artifact.relative_path for artifact in artifacts]


def render_entry_diff(
    state: HierarchyControlRoomState,
    entry: HierarchyLaneEntry | None,
    receipts: list[ThreadReceipt] | None = None,
) -> str:
    if entry is None:
        return "Open a seed, packet, or decision item to inspect its diff and receipt surfaces."

    artifacts, _, changed_ids = derive_workspace_artifacts(state, entry, receipts)
    lines = ["Changed surfaces are inferred from write scope, proof refs, and recent receipts."]
    if changed_ids:
        lines.extend(["", "Changed files:"] + [f"- {ref}" for ref in changed_ids])
    elif artifacts:
        lines.extend(["", "No changed-file receipt is recorded. Showing current artifact surfaces only."])
    else:
        lines.extend(["", "No changed files or proof refs are currently recorded for this item."])

    proof_refs = [artifact.relative_path for artifact in artifacts if "proof" in artifact.bucket_memberships]
    if proof_refs:
        lines.extend(["", "Proof / linked files:"] + [f"- {ref}" for ref in proof_refs[:8]])

    if receipts:
        lines.extend(["", "Recent receipts:"] + [f"- {receipt.title}: {receipt.body}" for receipt in receipts[-8:]])

    return "\n".join(lines)


def _empty_review_state() -> ReviewWorkspaceState:
    decision = ReviewDecisionState(
        packet_id=None,
        report_id=None,
        assignment_id=None,
        attempt=None,
        expected_decider_role=None,
        latest_decision_summary=None,
        can_accept=False,
        can_reject=False,
        disabled_reason="Open a reported packet or decision item to review it.",
        draft_summary="",
        preferred_decision=None,
    )
    context = ReviewContextState(
        report_outcome=None,
        report_summary="No report is available for this item.",
        proof_refs=[],
        risks=[],
        escalation=None,
        latest_receipt_title=None,
        latest_receipt_body=None,
    )
    return ReviewWorkspaceState(
        entity_key=None,
        packet_id=None,
        report_id=None,
        assignment_id=None,
        attempt=None,
        report_outcome=None,
        report_summary=context.report_summary,
        expected_decider_role=None,
        proof_refs=[],
        risks=[],
        escalation=None,
        changed_artifact_ids=[],
        artifact_changes={},
        latest_decision_summary=None,
        can_accept=False,
        can_reject=False,
        disabled_reason=decision.disabled_reason,
        is_read_only=True,
        review_status_text="No review context is open.",
        decision=decision,
        context=context,
    )


def _empty_report_state() -> ReportWorkspaceState:
    return ReportWorkspaceState(
        entity_key=None,
        packet_id=None,
        assignment_id=None,
        session_id=None,
        is_reportable=False,
        disabled_reason="Open an active packet to submit a report.",
        status_text="No report context is open.",
        outcome="completed",
        summary="",
        proof_refs=[],
        risks=[],
        escalation="",
        changed_artifact_ids=[],
        include_bound_session_available=False,
        include_bound_session_checked=False,
    )


def _empty_packet_session_state(
    entity_key: str | None = None,
    packet_id: str | None = None,
) -> PacketSessionState:
    return PacketSessionState(
        entity_key=entity_key,
        packet_id=packet_id,
        assignment_id=None,
        session_id=None,
        session_mode=None,
        session_status=None,
        hierarchy_role=None,
        is_bound_session_present=False,
        is_active_dex_session=False,
        scope_frozen=False,
        selected_files=[],
        selected_docs=[],
        status_text="No packet session context is open.",
        can_use_session=False,
        can_focus_terminal=False,
        can_mutate_scope=False,
        disabled_reason="Open a packet workspace to inspect its bound session.",
    )


def build_packet_session_state(
    state: HierarchyControlRoomState | None,
    entry: HierarchyLaneEntry | None,
    bound_session_details: dict[str, dict[str, Any]] | None = None,
    active_session_id: str | None = None,
) -> PacketSessionState:
    if state is None or entry is None:
        return _empty_packet_session_state(
            entity_key=entry.selection.key if entry is not None else None,
            packet_id=entry.packet_id if entry is not None else None,
        )

    if entry.kind != "packet" or entry.packet_id is None:
        return PacketSessionState(
            entity_key=entry.selection.key,
            packet_id=entry.packet_id,
            assignment_id=None,
            session_id=None,
            session_mode=None,
            session_status=None,
            hierarchy_role=None,
            is_bound_session_present=False,
            is_active_dex_session=False,
            scope_frozen=False,
            selected_files=[],
            selected_docs=[],
            status_text="Sessions are available only for packet workspaces.",
            can_use_session=False,
            can_focus_terminal=False,
            can_mutate_scope=False,
            disabled_reason="Only packet workspaces expose a live session cockpit.",
        )

    payload = entry.payload or {}
    packet = payload.get("packet", {})
    assignments = payload.get("assignments", [])
    active_assignment = next(
        (
            candidate
            for candidate in assignments
            if isinstance(candidate, dict) and candidate.get("status") == "active"
        ),
        assignments[0] if assignments else None,
    )
    assignment_id = (
        str(active_assignment.get("id")).strip()
        if isinstance(active_assignment, dict) and isinstance(active_assignment.get("id"), str)
        else None
    )
    active_sessions = [
        candidate
        for candidate in state.project_status.get("activeSessions", [])
        if isinstance(candidate, dict) and candidate.get("packetId") == entry.packet_id
    ]
    bound_session = next(
        (
            candidate
            for candidate in active_sessions
            if assignment_id is not None and candidate.get("assignmentId") == assignment_id
        ),
        active_sessions[0] if active_sessions else None,
    )
    session_id = (
        str(bound_session.get("id")).strip()
        if isinstance(bound_session, dict) and isinstance(bound_session.get("id"), str)
        else None
    )
    detail = dict((bound_session_details or {}).get(session_id or "", {}))
    scope = detail.get("scope", {})
    if not isinstance(scope, dict):
        scope = {}

    selected_files = _clean_list(scope.get("selectedFiles", []), limit=64)
    selected_docs = _clean_list(scope.get("selectedDocs", []), limit=64)
    scope_frozen = bool(scope.get("scopeFrozen", False))
    session_mode = (
        str(detail.get("mode")).strip()
        if isinstance(detail.get("mode"), str) and str(detail.get("mode")).strip()
        else (
            str(bound_session.get("sessionMode")).strip()
            if isinstance(bound_session, dict) and isinstance(bound_session.get("sessionMode"), str)
            else None
        )
    )
    session_status = (
        str(detail.get("status")).strip()
        if isinstance(detail.get("status"), str) and str(detail.get("status")).strip()
        else (
            str(bound_session.get("sessionStatus")).strip()
            if isinstance(bound_session, dict) and isinstance(bound_session.get("sessionStatus"), str)
            else None
        )
    )
    hierarchy_role = (
        str(detail.get("hierarchyRole")).strip()
        if isinstance(detail.get("hierarchyRole"), str) and str(detail.get("hierarchyRole")).strip()
        else (
            str(bound_session.get("hierarchyRole")).strip()
            if isinstance(bound_session, dict) and isinstance(bound_session.get("hierarchyRole"), str)
            else (
                str(packet.get("ownerRole")).strip()
                if isinstance(packet.get("ownerRole"), str) and str(packet.get("ownerRole")).strip()
                else None
            )
        )
    )
    is_bound_session_present = session_id is not None
    is_active_dex_session = is_bound_session_present and active_session_id == session_id
    can_use_session = is_bound_session_present and not is_active_dex_session
    can_focus_terminal = is_bound_session_present
    can_mutate_scope = is_bound_session_present and is_active_dex_session and not scope_frozen

    if not is_bound_session_present:
        disabled_reason = "Start this packet to create its bound session."
        status_text = disabled_reason
    elif not is_active_dex_session:
        disabled_reason = "Use the bound session before mutating scope."
        status_text = disabled_reason
    elif scope_frozen:
        disabled_reason = "Scope is frozen for this bound session."
        status_text = "Bound session is active, but scope is frozen."
    else:
        disabled_reason = ""
        status_text = (
            f"Bound session active | mode={session_mode or 'unknown'} | "
            f"status={session_status or 'unknown'}"
        )

    return PacketSessionState(
        entity_key=entry.selection.key,
        packet_id=entry.packet_id,
        assignment_id=(
            assignment_id
            or (
                str(bound_session.get("assignmentId")).strip()
                if isinstance(bound_session, dict) and isinstance(bound_session.get("assignmentId"), str)
                else None
            )
        ),
        session_id=session_id,
        session_mode=session_mode,
        session_status=session_status,
        hierarchy_role=hierarchy_role,
        is_bound_session_present=is_bound_session_present,
        is_active_dex_session=is_active_dex_session,
        scope_frozen=scope_frozen,
        selected_files=selected_files,
        selected_docs=selected_docs,
        status_text=status_text,
        can_use_session=can_use_session,
        can_focus_terminal=can_focus_terminal,
        can_mutate_scope=can_mutate_scope,
        disabled_reason=disabled_reason,
    )


def build_report_workspace_state(
    state: HierarchyControlRoomState | None,
    entry: HierarchyLaneEntry | None,
    changed_artifact_ids: list[str] | None = None,
    draft: ReportDraftState | None = None,
) -> ReportWorkspaceState:
    if state is None or entry is None:
        return _empty_report_state()

    if entry.kind != "packet" or entry.packet_id is None:
        return ReportWorkspaceState(
            entity_key=entry.selection.key,
            packet_id=entry.packet_id,
            assignment_id=None,
            session_id=None,
            is_reportable=False,
            disabled_reason="Only packet workspaces can submit reports.",
            status_text="Reporting is available only for packet workspaces.",
            outcome=draft.outcome if draft is not None else "completed",
            summary=draft.summary if draft is not None else "",
            proof_refs=list(draft.proof_refs) if draft is not None else [],
            risks=list(draft.risks) if draft is not None else [],
            escalation=draft.escalation if draft is not None else "",
            changed_artifact_ids=list(changed_artifact_ids or []),
            include_bound_session_available=False,
            include_bound_session_checked=False,
        )

    payload = entry.payload or {}
    packet = payload.get("packet", {})
    report = payload.get("report", {})
    assignments = payload.get("assignments", [])
    active_assignment = next(
        (
            candidate
            for candidate in assignments
            if isinstance(candidate, dict) and candidate.get("status") == "active"
        ),
        None,
    )
    active_sessions = [
        candidate
        for candidate in state.project_status.get("activeSessions", [])
        if isinstance(candidate, dict) and candidate.get("packetId") == entry.packet_id
    ]
    active_session = next(
        (
            candidate
            for candidate in active_sessions
            if active_assignment is not None and candidate.get("assignmentId") == active_assignment.get("id")
        ),
        active_sessions[0] if active_sessions else None,
    )
    session_id = str(active_session["id"]) if isinstance(active_session, dict) and isinstance(active_session.get("id"), str) else None
    include_bound_session_available = session_id is not None

    reportable = bool(active_assignment) and str(packet.get("status", "")) == "active"
    if reportable:
        disabled_reason = ""
        status_text = "Ready to submit packet report."
    elif active_assignment is None:
        disabled_reason = "Packet report requires an active assignment."
        status_text = disabled_reason
    else:
        disabled_reason = f"Packet report is not allowed from status {packet.get('status', 'unknown')}."
        status_text = disabled_reason

    proof_defaults = _clean_list(
        (report.get("proofRefs", []) if isinstance(report, dict) else []) + packet.get("doneProof", []),
        limit=16,
    )
    risks_defaults = _clean_list(report.get("risks", []) if isinstance(report, dict) else [], limit=16)
    escalation_default = (
        str(report.get("escalation", "")).strip()
        if isinstance(report, dict) and isinstance(report.get("escalation"), str)
        else ""
    )
    summary_default = (
        str(report.get("summary", "")).strip()
        if isinstance(report, dict) and isinstance(report.get("summary"), str)
        else ""
    )

    return ReportWorkspaceState(
        entity_key=entry.selection.key,
        packet_id=entry.packet_id,
        assignment_id=(
            str(active_assignment["id"])
            if isinstance(active_assignment, dict) and isinstance(active_assignment.get("id"), str)
            else None
        ),
        session_id=session_id,
        is_reportable=reportable,
        disabled_reason=disabled_reason,
        status_text=status_text,
        outcome=draft.outcome if draft is not None else "completed",
        summary=draft.summary if draft is not None else summary_default,
        proof_refs=list(draft.proof_refs) if draft is not None else proof_defaults,
        risks=list(draft.risks) if draft is not None else risks_defaults,
        escalation=draft.escalation if draft is not None else escalation_default,
        changed_artifact_ids=list(changed_artifact_ids or []),
        include_bound_session_available=include_bound_session_available,
        include_bound_session_checked=(
            draft.include_bound_session_checked
            if draft is not None
            else include_bound_session_available
        ),
    )


def build_review_workspace_state(
    state: HierarchyControlRoomState | None,
    entry: HierarchyLaneEntry | None,
    receipts: list[ThreadReceipt] | None = None,
    changed_artifact_ids: list[str] | None = None,
    artifact_changes: dict[str, ArtifactChangeRecord] | None = None,
    draft_summary: str = "",
    preferred_decision: Literal["accept", "reject"] | None = None,
) -> ReviewWorkspaceState:
    if state is None or entry is None:
        return _empty_review_state()

    action_state = describe_hierarchy_actions(state, entry)
    payload = entry.payload or {}
    packet = payload.get("packet", {})
    report = payload.get("report", {})
    backlog = payload.get("decisionBacklog", {})
    assignment = payload.get("assignment", {})
    if not assignment and entry.kind == "packet":
        assignments = payload.get("assignments", [])
        report_assignment_id = report.get("assignmentId") if isinstance(report, dict) else None
        assignment = next(
            (
                candidate
                for candidate in assignments
                if isinstance(candidate, dict) and candidate.get("id") == report_assignment_id
            ),
            assignments[0] if assignments else {},
        )

    latest_receipt = (receipts or [])[-1] if receipts else None
    proof_refs = _clean_list((report.get("proofRefs", []) if isinstance(report, dict) else []) + packet.get("doneProof", []), limit=12)
    report_summary = str(report.get("summary", "")).strip() if isinstance(report, dict) else ""
    if isinstance(report, dict):
        report_outcome_text = str(report.get("outcome", "")).strip()
        report_outcome = report_outcome_text or None
    else:
        report_outcome = None
    risks = _clean_list(report.get("risks", []) if isinstance(report, dict) else [], limit=8)
    escalation_raw = report.get("escalation") if isinstance(report, dict) else None
    escalation = str(escalation_raw).strip() if isinstance(escalation_raw, str) and escalation_raw.strip() else None
    expected_decider_role = (
        str(backlog.get("expectedDeciderRole")).strip()
        if isinstance(backlog, dict) and isinstance(backlog.get("expectedDeciderRole"), str)
        else entry.expected_decider_role
    )
    packet_id = entry.packet_id
    report_id = (
        str(report.get("id")).strip()
        if isinstance(report, dict) and isinstance(report.get("id"), str)
        else entry.report_id
    )
    assignment_id = (
        str(assignment.get("id")).strip()
        if isinstance(assignment, dict) and isinstance(assignment.get("id"), str)
        else (
            str(report.get("assignmentId")).strip()
            if isinstance(report, dict) and isinstance(report.get("assignmentId"), str)
            else None
        )
    )
    attempt = (
        int(report.get("attempt"))
        if isinstance(report, dict) and isinstance(report.get("attempt"), int)
        else (
            int(assignment.get("attempt"))
            if isinstance(assignment, dict) and isinstance(assignment.get("attempt"), int)
            else None
        )
    )

    has_review = bool(report_id and packet_id)
    if not has_review:
        disabled_reason = "No completion report is available for this item yet."
        review_status_text = "This item has not been reported for approval yet."
        can_accept = False
        can_reject = False
        is_read_only = True
    else:
        can_accept = action_state.decide_enabled
        can_reject = action_state.decide_enabled
        disabled_reason = action_state.decide_reason or ""
        review_status_text = (
            "Decision is ready."
            if action_state.decide_enabled
            else (disabled_reason or "Review is read-only.")
        )
        is_read_only = not action_state.decide_enabled

    context = ReviewContextState(
        report_outcome=report_outcome,
        report_summary=report_summary or "No report summary was provided.",
        proof_refs=proof_refs,
        risks=risks,
        escalation=escalation,
        latest_receipt_title=latest_receipt.title if latest_receipt else None,
        latest_receipt_body=latest_receipt.body if latest_receipt else None,
    )
    decision = ReviewDecisionState(
        packet_id=packet_id,
        report_id=report_id,
        assignment_id=assignment_id,
        attempt=attempt,
        expected_decider_role=expected_decider_role,
        latest_decision_summary=None,
        can_accept=can_accept,
        can_reject=can_reject,
        disabled_reason=disabled_reason,
        draft_summary=draft_summary,
        preferred_decision=preferred_decision,
    )
    return ReviewWorkspaceState(
        entity_key=entry.selection.key,
        packet_id=packet_id,
        report_id=report_id,
        assignment_id=assignment_id,
        attempt=attempt,
        report_outcome=report_outcome,
        report_summary=context.report_summary,
        expected_decider_role=expected_decider_role,
        proof_refs=proof_refs,
        risks=risks,
        escalation=escalation,
        changed_artifact_ids=list(changed_artifact_ids or []),
        artifact_changes=dict(artifact_changes or {}),
        latest_decision_summary=None,
        can_accept=can_accept,
        can_reject=can_reject,
        disabled_reason=disabled_reason,
        is_read_only=is_read_only,
        review_status_text=review_status_text,
        decision=decision,
        context=context,
    )


def build_workspace_tab_state(
    state: HierarchyControlRoomState,
    entry: HierarchyLaneEntry | None,
    receipts: list[ThreadReceipt] | None = None,
    artifact_changes: dict[str, ArtifactChangeRecord] | None = None,
    bound_session_details: dict[str, dict[str, Any]] | None = None,
    active_session_id: str | None = None,
    report_draft: ReportDraftState | None = None,
    review_draft: str = "",
    preferred_review_decision: Literal["accept", "reject"] | None = None,
) -> WorkspaceTabState:
    if entry is None:
        return WorkspaceTabState(
            tab_id="summary",
            entity_key=None,
            title="Summary",
            workspace_kind="summary",
            summary_text="No entity is open in the workspace.",
            file_refs=[],
            diff_text="Open a seed, packet, or decision item to inspect it.",
            linked_refs=[],
            docs_to_read=[],
            artifacts=[],
            artifact_tree=[],
            changed_artifact_ids=[],
            artifact_changes={},
            receipts=[],
            action_state=describe_hierarchy_actions(state, None),
            session_state=_empty_packet_session_state(),
            report_state=_empty_report_state(),
            review_state=_empty_review_state(),
        )

    kind_map: dict[str, WorkspaceSurfaceKind] = {
        "seed": "seed",
        "packet": "packet",
        "decision": "decision",
    }
    artifact_refs, artifact_tree, changed_ids = derive_workspace_artifacts(state, entry, receipts)
    artifact_ids = {artifact.artifact_id for artifact in artifact_refs}
    artifact_changes_by_id = {
        artifact_id: change
        for artifact_id, change in (artifact_changes or {}).items()
        if artifact_id in artifact_ids
    }
    ordered_changed_ids: list[str] = []
    for artifact_id in artifact_changes_by_id:
        if artifact_id not in ordered_changed_ids:
            ordered_changed_ids.append(artifact_id)
    for artifact_id in changed_ids:
        if artifact_id not in ordered_changed_ids:
            ordered_changed_ids.append(artifact_id)
    report_state = build_report_workspace_state(
        state,
        entry,
        ordered_changed_ids,
        draft=report_draft,
    )
    review_state = build_review_workspace_state(
        state,
        entry,
        receipts or [],
        ordered_changed_ids,
        artifact_changes=artifact_changes_by_id,
        draft_summary=review_draft,
        preferred_decision=preferred_review_decision,
    )
    session_state = build_packet_session_state(
        state,
        entry,
        bound_session_details=bound_session_details,
        active_session_id=active_session_id,
    )
    return WorkspaceTabState(
        tab_id=entry.selection.key,
        entity_key=entry.selection.key,
        title=entry.title,
        workspace_kind=kind_map.get(entry.kind, "summary"),
        summary_text=render_entry_details(entry),
        file_refs=[artifact.relative_path for artifact in artifact_refs],
        diff_text=render_entry_diff(state, entry, receipts or []),
        linked_refs=_clean_list(entry.linked_refs, limit=12),
        docs_to_read=_clean_list(entry.docs_to_read, limit=12),
        artifacts=artifact_refs,
        artifact_tree=artifact_tree,
        changed_artifact_ids=ordered_changed_ids,
        artifact_changes=artifact_changes_by_id,
        receipts=list(receipts or []),
        action_state=describe_hierarchy_actions(state, entry),
        session_state=session_state,
        report_state=report_state,
        review_state=review_state,
    )


def build_inspector_state(
    state: HierarchyControlRoomState,
    entry: HierarchyLaneEntry | None,
    source_mode: Literal["preview", "workspace"],
) -> InspectorState:
    action_state = describe_hierarchy_actions(state, entry)
    return InspectorState(
        source_mode=source_mode,
        entity_key=entry.selection.key if entry else None,
        detail_payload=render_entry_details(entry),
        linked_refs=_clean_list(entry.linked_refs if entry else [], limit=12),
        docs_to_read=_clean_list(entry.docs_to_read if entry else [], limit=12),
        action_state=action_state,
    )


def build_navigator_state(
    state: HierarchyControlRoomState,
    preview_selection: str | None = None,
) -> NavigatorState:
    return NavigatorState(
        lanes=state.lanes,
        preview_selection=preview_selection,
        filter_text="",
        expanded_groups=[lane.lane_id for lane in state.lanes],
    )


def default_hat_presets() -> list[TerminalHatPreset]:
    return [
        TerminalHatPreset(
            hat_id="root",
            label="Root Dex",
            default_profile="Homebrew",
            default_docs=ROOT_DOCS,
            default_non_goals=["Do not implement code from the root window."],
        ),
        TerminalHatPreset(
            hat_id="manager-ui",
            label="UI Manager",
            default_profile="Ocean",
            default_docs=[".project_os/managers/ui.md", *ROOT_DOCS[:2]],
            default_non_goals=["Do not touch backend packets from the UI manager window."],
        ),
        TerminalHatPreset(
            hat_id="manager-backend",
            label="Backend Manager",
            default_profile="Grass",
            default_docs=[".project_os/managers/backend.md", *ROOT_DOCS[:2]],
            default_non_goals=["Do not touch UI packets from the backend manager window."],
        ),
        TerminalHatPreset(
            hat_id="builder-ui",
            label="UI Builder",
            default_profile="Red Sands",
            default_docs=[".project_os/managers/ui.md", *ROOT_DOCS[:2]],
            default_non_goals=["Do not invent packet semantics from the builder window."],
        ),
        TerminalHatPreset(
            hat_id="builder-backend",
            label="Backend Builder",
            default_profile="Red Sands",
            default_docs=[".project_os/managers/backend.md", *ROOT_DOCS[:2]],
            default_non_goals=["Do not touch Qt/UI files from the backend builder window."],
        ),
        TerminalHatPreset(
            hat_id="verifier",
            label="Verifier",
            default_profile="Pro",
            default_docs=ROOT_DOCS[:2],
            default_non_goals=["Do not implement new behavior from the verifier window."],
        ),
    ]


def _preset_map() -> dict[str, TerminalHatPreset]:
    return {entry.hat_id: entry for entry in default_hat_presets()}


def resolve_terminal_profile(
    requested_profile: str,
    available_profiles: list[str],
) -> str:
    if requested_profile in available_profiles:
        return requested_profile
    if "Basic" in available_profiles:
        return "Basic"
    return available_profiles[0] if available_profiles else requested_profile


def _first_entry(
    state: HierarchyControlRoomState,
    lane_id: str,
    predicate: callable | None = None,
) -> HierarchyLaneEntry | None:
    for lane in state.lanes:
        if lane.lane_id != lane_id:
            continue
        for entry in lane.entries:
            if predicate is None or predicate(entry):
                return entry
    return None


def _assignment_for_hat(state: HierarchyControlRoomState, hat_id: str) -> tuple[str, list[str], list[str], str]:
    presets = _preset_map()
    preset = presets[hat_id]

    if hat_id == "root":
        entry = _first_entry(state, "root", lambda item: item.kind == "decision") or _first_entry(state, "root")
        if entry:
            assignment = f"Monitor and authorize root work from {entry.title}."
            return assignment, entry.docs_to_read or preset.default_docs, entry.payload.get("packet", {}).get("nonGoals", []) or preset.default_non_goals, entry.title
        assignment = "Monitor ready seeds, packet ledger, and decision backlog."
        return assignment, preset.default_docs, preset.default_non_goals, "Root Dex"

    if hat_id == "manager-ui":
        entry = _first_entry(state, "manager-ui")
        if entry:
            assignment = (
                f"Own the next UI lane item: {entry.title} [{entry.state}]"
                if entry.kind == "packet"
                else f"Materialize the UI seed {entry.selection.key} [{entry.state}]"
            )
            return assignment, entry.docs_to_read or preset.default_docs, _non_goals_for_entry(entry, preset), f"UI Manager | {entry.title}"

    if hat_id == "manager-backend":
        entry = _first_entry(state, "manager-backend")
        if entry:
            assignment = (
                f"Own the next backend lane item: {entry.title} [{entry.state}]"
                if entry.kind == "packet"
                else f"Materialize the backend seed {entry.selection.key} [{entry.state}]"
            )
            return assignment, entry.docs_to_read or preset.default_docs, _non_goals_for_entry(entry, preset), f"Backend Manager | {entry.title}"

    if hat_id == "builder-ui":
        entry = _first_entry(
            state,
            "builders",
            lambda item: (item.domain == "ui" or (item.suggestion_id or "").startswith("builder.ui")),
        )
        if entry:
            assignment = _builder_assignment(entry)
            return assignment, entry.docs_to_read or preset.default_docs, _non_goals_for_entry(entry, preset), f"UI Builder | {entry.title}"

    if hat_id == "builder-backend":
        entry = _first_entry(
            state,
            "builders",
            lambda item: (item.domain == "backend" or (item.suggestion_id or "").startswith("builder.backend")),
        )
        if entry:
            assignment = _builder_assignment(entry)
            return assignment, entry.docs_to_read or preset.default_docs, _non_goals_for_entry(entry, preset), f"Backend Builder | {entry.title}"

    if hat_id == "verifier":
        backlog = state.overview.decision_backlog_count
        active = state.overview.active_session_count
        assignment = f"Audit root mirrors, decision backlog ({backlog}), and active sessions ({active})."
        return assignment, preset.default_docs, preset.default_non_goals, "Verifier"

    return "No assignment.", preset.default_docs, preset.default_non_goals, preset.label


def _builder_assignment(entry: HierarchyLaneEntry) -> str:
    if entry.kind == "packet" and entry.packet_id:
        return f"Start packet {entry.packet_id} [{entry.state}] and stay inside granted scope."
    if entry.kind == "seed":
        if entry.state == "ready":
            return f"Materialize builder seed {entry.selection.key} and prepare for execution."
        return f"Wait on {entry.selection.key}; current state is {entry.state}."
    return f"Inspect {entry.title}."


def _non_goals_for_entry(entry: HierarchyLaneEntry, preset: TerminalHatPreset) -> list[str]:
    payload = entry.payload or {}
    if entry.kind == "seed":
        return _clean_list(payload.get("suggestion", {}).get("nonGoals", []), limit=6) or preset.default_non_goals
    if entry.kind in {"packet", "decision"}:
        return _clean_list(payload.get("packet", {}).get("nonGoals", []), limit=6) or preset.default_non_goals
    return preset.default_non_goals


def build_terminal_launch_spec(
    state: HierarchyControlRoomState,
    hat_id: str,
    index: int,
    available_profiles: list[str] | None = None,
    override_profile: str | None = None,
) -> TerminalLaunchSpec:
    preset = _preset_map()[hat_id]
    profiles = available_profiles or state.available_terminal_profiles
    profile = resolve_terminal_profile(override_profile or preset.default_profile, profiles)
    assignment, docs, non_goals, title_suffix = _assignment_for_hat(state, hat_id)
    return TerminalLaunchSpec(
        index=index,
        hat_id=hat_id,
        hat_label=preset.label,
        profile_name=profile,
        title=title_suffix,
        repo_root=str(state.project_status.get("manifest", {}).get("repoRoot", ".")),
        docs_to_read=_clean_list(docs, limit=6),
        assignment=assignment,
        non_goals=_clean_list(non_goals, limit=6),
    )


def build_default_terminal_roster(
    state: HierarchyControlRoomState,
    count: int,
) -> list[TerminalLaunchSpec]:
    specs: list[TerminalLaunchSpec] = []
    for index in range(max(1, count)):
        hat_id = HAT_ORDER[index] if index < len(HAT_ORDER) else "verifier"
        specs.append(build_terminal_launch_spec(state, hat_id, index + 1))
    return specs


def render_terminal_startup_brief(spec: TerminalLaunchSpec) -> str:
    lines = [
        f"Dex Hat: {spec.hat_label}",
        f"Repo: {spec.repo_root}",
        "",
        "Read first:",
    ]
    lines.extend(f"- {entry}" for entry in spec.docs_to_read[:6])
    lines.extend(["", "Assignment:", spec.assignment, "", "Non-goals:"])
    if spec.non_goals:
        lines.extend(f"- {entry}" for entry in spec.non_goals[:6])
    else:
        lines.append("- none")
    return "\n".join(lines)
