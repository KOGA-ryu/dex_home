from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from .hierarchy import (
    HierarchyLaneEntry,
    HierarchyControlRoomState,
    RepoSearchResultSet,
    ThreadReceipt,
    build_report_workspace_state,
    describe_hierarchy_actions,
    derive_workspace_artifacts,
)
from .state import ControlRoomState


PaletteItemKind = Literal["command", "work_item", "artifact", "repo_file", "content_match", "open_tab", "receipt"]

GROUP_ORDER = ["Commands", "Work Items", "Artifacts", "Repo Files", "Content Matches", "Open Tabs", "Recent Receipts"]
GROUP_SORT_ORDER = {label: index for index, label in enumerate(GROUP_ORDER)}


@dataclass(frozen=True)
class OpenWorkspaceDescriptor:
    tab_id: str
    title: str
    entity_key: str | None


@dataclass(frozen=True)
class CommandPaletteItem:
    item_id: str
    kind: PaletteItemKind
    group_label: str
    primary_text: str
    secondary_text: str
    search_text: str
    entity_key: str | None = None
    artifact_path: str | None = None
    command_id: str | None = None
    command_payload: dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    disabled_reason: str = ""


@dataclass(frozen=True)
class CommandPaletteState:
    query: str
    items: list[CommandPaletteItem]
    highlighted_item_id: str | None


def build_command_palette_state(
    state: ControlRoomState | None,
    query: str,
    current_entry: HierarchyLaneEntry | None,
    open_tabs: list[OpenWorkspaceDescriptor],
    thread_receipts: list[ThreadReceipt],
    repo_search_results: RepoSearchResultSet | None = None,
    highlighted_item_id: str | None = None,
) -> CommandPaletteState:
    all_items = _build_palette_items(state, current_entry, open_tabs, thread_receipts, repo_search_results)
    filtered = [item for item in all_items if _matches_query(query, item.search_text)]
    filtered.sort(key=_sort_key)

    if highlighted_item_id and any(item.item_id == highlighted_item_id for item in filtered):
        next_highlight = highlighted_item_id
    else:
        next_highlight = filtered[0].item_id if filtered else None

    return CommandPaletteState(
        query=query,
        items=filtered,
        highlighted_item_id=next_highlight,
    )


def _build_palette_items(
    state: ControlRoomState | None,
    current_entry: HierarchyLaneEntry | None,
    open_tabs: list[OpenWorkspaceDescriptor],
    thread_receipts: list[ThreadReceipt],
    repo_search_results: RepoSearchResultSet | None,
) -> list[CommandPaletteItem]:
    items: list[CommandPaletteItem] = []
    hierarchy = state.hierarchy if state is not None else None

    items.extend(_global_command_items())
    if hierarchy is not None:
        items.extend(_context_command_items(hierarchy, current_entry))
        items.extend(_work_item_entries(hierarchy))
        items.extend(_artifact_entries(hierarchy, thread_receipts))
    items.extend(_repo_search_entries(repo_search_results))
    items.extend(_open_tab_entries(open_tabs))
    items.extend(_receipt_entries(thread_receipts))
    return items


def _global_command_items() -> list[CommandPaletteItem]:
    return [
        CommandPaletteItem(
            item_id="command:refresh",
            kind="command",
            group_label="Commands",
            primary_text="Refresh",
            secondary_text="Reload hierarchy and session state.",
            search_text="refresh hierarchy session state",
            command_id="refresh",
        ),
        CommandPaletteItem(
            item_id="command:new_explore",
            kind="command",
            group_label="Commands",
            primary_text="New Explore Session",
            secondary_text="Open the new-session dialog in explore mode.",
            search_text="new explore session",
            command_id="new_explore",
        ),
        CommandPaletteItem(
            item_id="command:new_execute",
            kind="command",
            group_label="Commands",
            primary_text="New Execute Session",
            secondary_text="Open the new-session dialog in execute mode.",
            search_text="new execute session",
            command_id="new_execute",
        ),
        CommandPaletteItem(
            item_id="command:open_mission_control",
            kind="command",
            group_label="Commands",
            primary_text="Open Mission Control",
            secondary_text="Focus the right-dock Mission Control pane.",
            search_text="open mission control launch terminals roster",
            command_id="open_mission_control",
        ),
        CommandPaletteItem(
            item_id="command:open_skills",
            kind="command",
            group_label="Commands",
            primary_text="Open Skills",
            secondary_text="Focus the center-workspace capability hub.",
            search_text="open skills capability hub sessions builders review stage",
            command_id="open_skills",
        ),
        CommandPaletteItem(
            item_id="command:open_automations",
            kind="command",
            group_label="Commands",
            primary_text="Open Automations",
            secondary_text="Focus the center-workspace runbook catalog.",
            search_text="open automations runbooks builder reviewer stager compact roster",
            command_id="open_automations",
        ),
    ]


def _context_command_items(
    hierarchy: HierarchyControlRoomState,
    current_entry: HierarchyLaneEntry | None,
) -> list[CommandPaletteItem]:
    if current_entry is None:
        return []

    actions = describe_hierarchy_actions(hierarchy, current_entry)
    items: list[CommandPaletteItem] = []

    if current_entry.kind == "seed" and actions.materialize_seed_ref:
        items.append(
            CommandPaletteItem(
                item_id=f"command:materialize:{actions.materialize_seed_ref}",
                kind="command",
                group_label="Commands",
                primary_text=f"Materialize {actions.materialize_seed_ref}",
                secondary_text=current_entry.objective or current_entry.title,
                search_text=f"materialize {actions.materialize_seed_ref} {current_entry.title} {current_entry.objective}",
                entity_key=current_entry.selection.key,
                command_id="materialize",
                command_payload={"seed_ref": actions.materialize_seed_ref},
                enabled=actions.materialize_enabled,
                disabled_reason=actions.materialize_reason,
            )
        )

    if current_entry.kind == "packet" and actions.start_packet_id:
        items.append(
            CommandPaletteItem(
                item_id=f"command:start:{actions.start_packet_id}",
                kind="command",
                group_label="Commands",
                primary_text=f"Start {actions.start_packet_id}",
                secondary_text=current_entry.objective or current_entry.title,
                search_text=f"start {actions.start_packet_id} {current_entry.title} {current_entry.objective}",
                entity_key=current_entry.selection.key,
                command_id="start",
                command_payload={"packet_id": actions.start_packet_id},
                enabled=actions.start_enabled,
                disabled_reason=actions.start_reason,
            )
        )

    if current_entry.kind == "packet" and current_entry.packet_id:
        _, _, changed_ids = derive_workspace_artifacts(hierarchy, current_entry)
        report_state = build_report_workspace_state(
            hierarchy,
            current_entry,
            changed_artifact_ids=changed_ids,
        )
        bound_session_exists = any(
            isinstance(candidate, dict) and candidate.get("packetId") == current_entry.packet_id
            for candidate in hierarchy.project_status.get("activeSessions", [])
        )
        items.append(
            CommandPaletteItem(
                item_id=f"command:open_session:{current_entry.packet_id}",
                kind="command",
                group_label="Commands",
                primary_text=f"Open Session {current_entry.packet_id}",
                secondary_text=current_entry.objective or current_entry.title,
                search_text=(
                    f"open session {current_entry.packet_id} "
                    f"{current_entry.title} {current_entry.objective}"
                ),
                entity_key=current_entry.selection.key,
                command_id="open_session",
                enabled=bound_session_exists,
                disabled_reason=(
                    ""
                    if bound_session_exists
                    else "Start this packet to create its bound session."
                ),
            )
        )
        items.append(
            CommandPaletteItem(
                item_id=f"command:report:{current_entry.packet_id}",
                kind="command",
                group_label="Commands",
                primary_text=f"Report {current_entry.packet_id}",
                secondary_text=current_entry.objective or current_entry.title,
                search_text=(
                    f"report {current_entry.packet_id} "
                    f"{current_entry.title} {current_entry.objective}"
                ),
                entity_key=current_entry.selection.key,
                command_id="report",
                enabled=report_state.is_reportable,
                disabled_reason=report_state.disabled_reason,
            )
        )

    if current_entry.kind in {"packet", "decision"} and current_entry.packet_id:
        for decision in ("accept", "reject"):
            items.append(
                CommandPaletteItem(
                    item_id=f"command:{decision}:{current_entry.packet_id}",
                    kind="command",
                    group_label="Commands",
                    primary_text=f"{decision.title()} {current_entry.packet_id}",
                    secondary_text=current_entry.objective or current_entry.title,
                    search_text=f"{decision} {current_entry.packet_id} {current_entry.title} {current_entry.objective}",
                    entity_key=current_entry.selection.key,
                    command_id=decision,
                    command_payload={
                        "packet_id": actions.decision_packet_id,
                        "report_id": actions.decision_report_id,
                        "decider_role": actions.decision_decider_role,
                    },
                    enabled=actions.decide_enabled,
                    disabled_reason=actions.decide_reason,
                )
            )

    return items


def _work_item_entries(hierarchy: HierarchyControlRoomState) -> list[CommandPaletteItem]:
    items: list[CommandPaletteItem] = []
    for entry in hierarchy.lane_entries:
        items.append(
            CommandPaletteItem(
                item_id=f"work:{entry.selection.key}",
                kind="work_item",
                group_label="Work Items",
                primary_text=entry.title,
                secondary_text=f"{entry.subtitle} | {entry.state}",
                search_text=" ".join(
                    [
                        entry.selection.key,
                        entry.title,
                        entry.subtitle,
                        entry.state,
                        entry.objective,
                    ]
                ).lower(),
                entity_key=entry.selection.key,
            )
        )
    return items


def _artifact_entries(
    hierarchy: HierarchyControlRoomState,
    thread_receipts: list[ThreadReceipt],
) -> list[CommandPaletteItem]:
    items: list[CommandPaletteItem] = []
    for entry in hierarchy.lane_entries:
        entry_receipts = [receipt for receipt in thread_receipts if receipt.entity_key == entry.selection.key]
        artifacts, _, _ = derive_workspace_artifacts(hierarchy, entry, entry_receipts)
        for artifact in artifacts:
            items.append(
                CommandPaletteItem(
                    item_id=f"artifact:{entry.selection.key}:{artifact.relative_path}",
                    kind="artifact",
                    group_label="Artifacts",
                    primary_text=artifact.relative_path,
                    secondary_text=f"{entry.title} | {entry.state}",
                    search_text=" ".join(
                        [
                            artifact.relative_path,
                            entry.selection.key,
                            entry.title,
                            entry.subtitle,
                            entry.objective,
                        ]
                    ).lower(),
                    entity_key=entry.selection.key,
                    artifact_path=artifact.relative_path,
                )
            )
    return items


def _repo_search_entries(repo_search_results: RepoSearchResultSet | None) -> list[CommandPaletteItem]:
    if repo_search_results is None or len(repo_search_results.query.strip()) < 2:
        return []

    file_hits = list(repo_search_results.file_hits)
    content_hits = list(repo_search_results.content_hits)
    items: list[CommandPaletteItem] = []
    if file_hits or content_hits:
        first_hit = (file_hits + content_hits)[0]
        items.append(
            CommandPaletteItem(
                item_id=f"command:open_search_results:{repo_search_results.query}",
                kind="command",
                group_label="Commands",
                primary_text="Open Search Results",
                secondary_text=f"Browse repo-wide hits for '{repo_search_results.query}'.",
                search_text=(
                    f"open search results {repo_search_results.query} repo files "
                    f"content matches"
                ).lower(),
                command_id="open_search_results",
                command_payload={"result_id": first_hit.hit_id},
            )
        )

    for hit in file_hits:
        items.append(
            CommandPaletteItem(
                item_id=f"repo_file:{hit.hit_id}",
                kind="repo_file",
                group_label="Repo Files",
                primary_text=hit.relative_path,
                secondary_text="Repo file path match",
                search_text=f"{hit.relative_path} {repo_search_results.query}".lower(),
                artifact_path=hit.relative_path,
                command_payload={"result_id": hit.hit_id},
            )
        )

    for hit in content_hits:
        suffix = f"line {hit.line_number}" if hit.line_number is not None else "content match"
        items.append(
            CommandPaletteItem(
                item_id=f"content_match:{hit.hit_id}",
                kind="content_match",
                group_label="Content Matches",
                primary_text=hit.relative_path,
                secondary_text=f"{suffix} | {hit.snippet}",
                search_text=(
                    f"{hit.relative_path} {hit.line_text} {hit.snippet} {repo_search_results.query}"
                ).lower(),
                artifact_path=hit.relative_path,
                command_payload={"result_id": hit.hit_id},
            )
        )
    return items


def _open_tab_entries(open_tabs: list[OpenWorkspaceDescriptor]) -> list[CommandPaletteItem]:
    return [
        CommandPaletteItem(
            item_id=f"open_tab:{tab.tab_id}",
            kind="open_tab",
            group_label="Open Tabs",
            primary_text=tab.title,
            secondary_text=tab.entity_key or "Summary workspace",
            search_text=f"{tab.title} {tab.entity_key or 'summary workspace'}".lower(),
            entity_key=tab.entity_key,
            command_payload={"tab_id": tab.tab_id},
        )
        for tab in open_tabs
    ]


def _receipt_entries(thread_receipts: list[ThreadReceipt]) -> list[CommandPaletteItem]:
    items: list[CommandPaletteItem] = []
    for receipt in reversed(thread_receipts[-12:]):
        items.append(
            CommandPaletteItem(
                item_id=f"receipt:{receipt.receipt_id}",
                kind="receipt",
                group_label="Recent Receipts",
                primary_text=receipt.title,
                secondary_text=receipt.body,
                search_text=f"{receipt.title} {receipt.body} {' '.join(receipt.files_changed)}".lower(),
                entity_key=receipt.entity_key,
            )
        )
    return items


def _matches_query(query: str, search_text: str) -> bool:
    terms = [term for term in query.lower().split() if term]
    if not terms:
        return True
    haystack = search_text.lower()
    return all(term in haystack for term in terms)


def _sort_key(item: CommandPaletteItem) -> tuple[int, str, str]:
    return (
        GROUP_SORT_ORDER.get(item.group_label, 99),
        item.primary_text.lower(),
        item.item_id,
    )
