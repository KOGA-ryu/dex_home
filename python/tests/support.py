from __future__ import annotations

from dex_ui.hierarchy import build_hierarchy_control_room_state
from dex_ui.state import ControlRoomState


def sample_project_status(
    include_decision: bool = False,
    include_reportable: bool = False,
    repo_root: str = "/Users/kogaryu/dev/dex_home",
) -> dict:
    builder_packet = {
        "id": "packet-builder-backend",
        "projectId": "dex_home",
        "kind": "builder_packet",
        "parentPacketId": "packet-backend-manager",
        "seedTemplateId": "desktop_reader_session",
        "seedSuggestionId": "builder.backend.session_persistence",
        "seedDependencySuggestionIds": ["manager.backend.desktop_reader_session"],
        "materializedSeedDependencyPacketIds": ["packet-backend-manager"],
        "ownerRole": "builder:session-state",
        "ownerRoleKind": "builder",
        "domain": "backend",
        "objective": "Implement session persistence.",
        "writeScope": [".project_os/managers/backend.md"],
        "grantedRefs": [".project_os/managers/backend.md", "session/state_machine"],
        "doneProof": ["python/tests/test_state_controller.py"],
        "nonGoals": ["No Qt widget work"],
        "status": "reported" if include_decision else ("active" if include_reportable else "ready"),
    }
    packets = [
        {
            "id": "packet-root",
            "projectId": "dex_home",
            "kind": "directive_packet",
            "seedTemplateId": "desktop_reader_session",
            "seedSuggestionId": "directive.desktop_reader_session.architecture",
            "seedDependencySuggestionIds": [],
            "materializedSeedDependencyPacketIds": [],
            "ownerRole": "root",
            "ownerRoleKind": "root",
            "domain": "project",
            "objective": "Lock architecture.",
            "writeScope": [".project_os/root/project-brief.md"],
            "grantedRefs": [".project_os/root/project_manifest.yaml", ".project_os/root/roadmap.md"],
            "doneProof": ["python/tests/test_hierarchy.py"],
            "nonGoals": ["No code changes"],
            "status": "ready",
        },
        {
            "id": "packet-ui-manager",
            "projectId": "dex_home",
            "kind": "manager_packet",
            "parentPacketId": "packet-root",
            "seedTemplateId": "desktop_reader_session",
            "seedSuggestionId": "manager.ui.desktop_reader_session",
            "seedDependencySuggestionIds": ["directive.desktop_reader_session.architecture"],
            "materializedSeedDependencyPacketIds": ["packet-root"],
            "ownerRole": "manager-ui",
            "ownerRoleKind": "manager",
            "domain": "ui",
            "objective": "Own UI orchestration.",
            "writeScope": [],
            "grantedRefs": [".project_os/managers/ui.md", "ui/orchestration_surface"],
            "doneProof": ["python/tests/test_main_window.py"],
            "nonGoals": ["No persistence work"],
            "status": "ready",
        },
        {
            "id": "packet-backend-manager",
            "projectId": "dex_home",
            "kind": "manager_packet",
            "parentPacketId": "packet-root",
            "seedTemplateId": "desktop_reader_session",
            "seedSuggestionId": "manager.backend.desktop_reader_session",
            "seedDependencySuggestionIds": ["directive.desktop_reader_session.architecture"],
            "materializedSeedDependencyPacketIds": ["packet-root"],
            "ownerRole": "manager-backend",
            "ownerRoleKind": "manager",
            "domain": "backend",
            "objective": "Own backend session state.",
            "writeScope": [],
            "grantedRefs": [".project_os/managers/backend.md", "session/state_machine"],
            "doneProof": ["python/tests/test_state_controller.py"],
            "nonGoals": ["No Qt widget work"],
            "status": "ready",
        },
    ]
    if include_decision or include_reportable:
        packets.append(builder_packet)

    return {
        "manifest": {
            "projectId": "dex_home",
            "repoRoot": repo_root,
            "phase": "phase-1",
            "milestone": "milestone-1",
            "rootDex": {
                "id": "root",
                "owner": "ace",
                "defaultRefs": [
                    ".project_os/root/project_manifest.yaml",
                    ".project_os/root/roadmap.md",
                ],
            },
            "managers": [
                {"id": "manager-ui", "domain": "ui", "defaultRefs": [".project_os/managers/ui.md"]},
                {
                    "id": "manager-backend",
                    "domain": "backend",
                    "defaultRefs": [".project_os/managers/backend.md"],
                },
            ],
        },
        "packets": packets,
        "assignments": (
            [
                {
                    "id": "assignment-builder-backend",
                    "packetId": "packet-builder-backend",
                    "attempt": 1,
                    "status": "reported" if include_decision else "active",
                    "reportId": "report-builder-backend" if include_decision else None,
                }
            ]
            if include_decision or include_reportable
            else []
        ),
        "reports": (
            [
                {
                    "id": "report-builder-backend",
                    "packetId": "packet-builder-backend",
                    "assignmentId": "assignment-builder-backend",
                    "attempt": 1,
                    "outcome": "completed",
                    "summary": "Session persistence is implemented and wired into the backend manager contract.",
                    "proofRefs": ["python/tests/test_state_controller.py"],
                    "risks": ["Persistence replay edge cases need confirmation."],
                    "escalation": "Escalate to manager-backend if replay state diverges.",
                    "filesChanged": [f"{repo_root}/.project_os/managers/backend.md"],
                }
            ]
            if include_decision
            else []
        ),
        "decisionBacklog": (
            [
                {
                    "packetId": "packet-builder-backend",
                    "reportId": "report-builder-backend",
                    "assignmentId": "assignment-builder-backend",
                    "expectedDeciderRole": "manager-backend",
                    "updatedAt": "2026-04-24T00:00:00Z",
                }
            ]
            if include_decision
            else []
        ),
        "activeSessions": (
            [
                {
                    "id": "session-builder-backend",
                    "projectId": "dex_home",
                    "packetId": "packet-builder-backend",
                    "assignmentId": "assignment-builder-backend",
                    "hierarchyRole": "builder:session-state",
                    "sessionMode": "execute",
                    "sessionStatus": "running",
                    "updatedAt": "2026-04-24T00:00:00Z",
                }
            ]
            if include_reportable
            else []
        ),
        "seedDrift": [
            {
                "packetId": "packet-root",
                "templateId": "desktop_reader_session",
                "suggestionId": "directive.desktop_reader_session.architecture",
                "status": "current",
            },
            {
                "packetId": "packet-ui-manager",
                "templateId": "desktop_reader_session",
                "suggestionId": "manager.ui.desktop_reader_session",
                "status": "current",
            },
            {
                "packetId": "packet-backend-manager",
                "templateId": "desktop_reader_session",
                "suggestionId": "manager.backend.desktop_reader_session",
                "status": "current",
            },
        ]
        + (
            [
                {
                    "packetId": "packet-builder-backend",
                    "templateId": "desktop_reader_session",
                    "suggestionId": "builder.backend.session_persistence",
                    "status": "current",
                }
            ]
            if include_decision or include_reportable
            else []
        ),
        "seedDependencyReview": [],
        "seedMaterialization": [
            {
                "templateId": "desktop_reader_session",
                "suggestionId": "directive.desktop_reader_session.architecture",
                "state": "materialized",
                "packetId": "packet-root",
                "graphOnlyPrereqs": [],
                "missingDependencies": [],
            },
            {
                "templateId": "desktop_reader_session",
                "suggestionId": "manager.ui.desktop_reader_session",
                "state": "materialized",
                "packetId": "packet-ui-manager",
                "runtimeParentDependency": "directive.desktop_reader_session.architecture",
                "graphOnlyPrereqs": [],
                "missingDependencies": [],
            },
            {
                "templateId": "desktop_reader_session",
                "suggestionId": "builder.ui.desktop_reader_window",
                "state": "ready",
                "runtimeParentDependency": "manager.ui.desktop_reader_session",
                "graphOnlyPrereqs": ["manager.backend.desktop_reader_session"],
                "missingDependencies": [],
            },
            {
                "templateId": "desktop_reader_session",
                "suggestionId": "manager.backend.desktop_reader_session",
                "state": "materialized",
                "packetId": "packet-backend-manager",
                "runtimeParentDependency": "directive.desktop_reader_session.architecture",
                "graphOnlyPrereqs": [],
                "missingDependencies": [],
            },
            {
                "templateId": "desktop_reader_session",
                "suggestionId": "builder.backend.session_persistence",
                "state": "materialized" if (include_decision or include_reportable) else "ready",
                "packetId": "packet-builder-backend" if (include_decision or include_reportable) else None,
                "runtimeParentDependency": "manager.backend.desktop_reader_session",
                "graphOnlyPrereqs": [],
                "missingDependencies": [],
            },
        ],
        "templateSeeds": [
            {
                "templateId": "desktop_reader_session",
                "summary": "Seed a desktop reader.",
                "starterPacketSuggestions": [
                    {
                        "suggestionId": "directive.desktop_reader_session.architecture",
                        "kind": "directive_packet",
                        "recommendedOwnerRoleKind": "root",
                        "recommendedOwnerRole": "root",
                        "domain": "project",
                        "objective": "Lock architecture.",
                        "dependsOn": [],
                        "suggestedWriteScopeRefs": [".project_os/root/project-brief.md"],
                        "suggestedContextRefs": [],
                        "doneProofRefs": ["python/tests/test_hierarchy.py"],
                        "nonGoals": ["No code changes"],
                    },
                    {
                        "suggestionId": "manager.ui.desktop_reader_session",
                        "kind": "manager_packet",
                        "recommendedOwnerRoleKind": "manager",
                        "recommendedOwnerRole": "manager-ui",
                        "domain": "ui",
                        "objective": "Own UI orchestration.",
                        "dependsOn": ["directive.desktop_reader_session.architecture"],
                        "suggestedWriteScopeRefs": [],
                        "suggestedContextRefs": ["ui/orchestration_surface"],
                        "doneProofRefs": ["python/tests/test_main_window.py"],
                        "nonGoals": ["No persistence work"],
                    },
                    {
                        "suggestionId": "builder.ui.desktop_reader_window",
                        "kind": "builder_packet",
                        "recommendedOwnerRoleKind": "builder",
                        "recommendedOwnerRole": "builder:ui-window",
                        "domain": "ui",
                        "objective": "Build the reader window.",
                        "dependsOn": [
                            "manager.ui.desktop_reader_session",
                            "manager.backend.desktop_reader_session",
                        ],
                        "suggestedWriteScopeRefs": [],
                        "suggestedContextRefs": ["ui/highlight_state"],
                        "doneProofRefs": ["python/tests/test_main_window.py"],
                        "nonGoals": ["No session-state changes"],
                    },
                    {
                        "suggestionId": "manager.backend.desktop_reader_session",
                        "kind": "manager_packet",
                        "recommendedOwnerRoleKind": "manager",
                        "recommendedOwnerRole": "manager-backend",
                        "domain": "backend",
                        "objective": "Own backend session state.",
                        "dependsOn": ["directive.desktop_reader_session.architecture"],
                        "suggestedWriteScopeRefs": [],
                        "suggestedContextRefs": ["session/state_machine"],
                        "doneProofRefs": ["python/tests/test_state_controller.py"],
                        "nonGoals": ["No Qt widget work"],
                    },
                    {
                        "suggestionId": "builder.backend.session_persistence",
                        "kind": "builder_packet",
                        "recommendedOwnerRoleKind": "builder",
                        "recommendedOwnerRole": "builder:session-state",
                        "domain": "backend",
                        "objective": "Implement session persistence.",
                        "dependsOn": ["manager.backend.desktop_reader_session"],
                        "suggestedWriteScopeRefs": [],
                        "suggestedContextRefs": ["session/state_machine"],
                        "doneProofRefs": ["python/tests/test_state_controller.py"],
                        "nonGoals": ["No Qt widget work"],
                    },
                ],
            }
        ],
    }


def sample_control_room_state(
    include_decision: bool = False,
    include_reportable: bool = False,
    repo_root: str = "/Users/kogaryu/dev/dex_home",
    active_session_id: str | None = None,
) -> ControlRoomState:
    hierarchy = build_hierarchy_control_room_state(
        sample_project_status(
            include_decision=include_decision,
            include_reportable=include_reportable,
            repo_root=repo_root,
        ),
        ["Basic", "Homebrew", "Ocean", "Grass", "Red Sands", "Pro"],
    )
    bound_session_details = (
        {
            "session-builder-backend": {
                "id": "session-builder-backend",
                "mode": "execute",
                "status": "running",
                "objective": "Implement session persistence.",
                "repoRoot": repo_root,
                "packetId": "packet-builder-backend",
                "assignmentId": "assignment-builder-backend",
                "hierarchyRole": "builder:session-state",
                "scope": {
                    "scopeFrozen": False,
                    "selectedFiles": [".project_os/managers/backend.md"],
                    "selectedDocs": [".project_os/managers/backend.md"],
                },
            }
        }
        if include_reportable
        else {}
    )
    active_session = (
        dict(bound_session_details[active_session_id])
        if active_session_id is not None and active_session_id in bound_session_details
        else None
    )
    return ControlRoomState(
        hierarchy=hierarchy,
        hierarchy_error=None,
        dex_state={"activeSessionId": active_session_id},
        sessions=[],
        active_session=active_session,
        bound_session_details=bound_session_details,
        packs=[],
        approvals=[],
        snapshots=[],
        budget=None,
        events=[],
    )
