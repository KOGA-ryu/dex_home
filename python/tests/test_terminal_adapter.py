from __future__ import annotations

import unittest

from dex_ui.hierarchy import TerminalLaunchSpec
from dex_ui.terminal_adapter import TerminalAppAdapter


class TerminalAdapterTest(unittest.TestCase):
    def test_build_launch_applescript_contains_profile_title_and_brief(self) -> None:
        spec = TerminalLaunchSpec(
            index=1,
            hat_id="root",
            hat_label="Root Dex",
            profile_name="Homebrew",
            title="Root Dex | packet-root",
            repo_root="/Users/kogaryu/dev/dex_home",
            docs_to_read=[".project_os/root/seed_status.md", ".project_os/root/packet_ledger.md"],
            assignment="Monitor root state.",
            non_goals=["Do not implement code from the root window."],
        )

        script = TerminalAppAdapter.build_launch_applescript(spec)

        self.assertIn('settings set "Homebrew"', script)
        self.assertIn('set custom title of targetTab to "Root Dex | packet-root"', script)
        self.assertIn("cd '/Users/kogaryu/dev/dex_home'", script)
        self.assertIn("__DEX_BRIEF__", script)
        self.assertIn("Monitor root state.", script)


if __name__ == "__main__":
    unittest.main()
