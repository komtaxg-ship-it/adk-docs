# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests for tools/python-api-docs/discover_modules.py."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "tools" / "python-api-docs")
)
import discover_modules


# --- _collect_modules ---


class TestCollectModules:
    """Tests for the _collect_modules filtering logic."""

    def _fake_walk(self, module_names):
        """Return a mock walk result: list of (importer, name, ispkg) tuples."""
        return [(None, name, True) for name in module_names]

    def test_depth1_module_included(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(["google.adk.agents"])
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.agents" in result

    def test_private_module_excluded(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(["google.adk._internal"])
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk._internal" not in result

    def test_excluded_package_filtered(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(["google.adk.cli"])
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.cli" not in result

    def test_depth2_module_included_if_in_prefix(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(
                ["google.adk.tools.google_search"]
            )
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.tools.google_search" in result

    def test_depth2_module_excluded_if_not_in_prefix(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(
                ["google.adk.agents.submodule"]
            )
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.agents.submodule" not in result

    def test_depth3_always_excluded(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(
                ["google.adk.tools.google_search.deep"]
            )
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.tools.google_search.deep" not in result

    def test_root_package_excluded(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            # google.adk itself is in EXCLUDE but we can't reach depth 0
            # from walk; test that dependencies is excluded
            mock_walk.return_value = self._fake_walk(
                ["google.adk.dependencies"]
            )
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.dependencies" not in result

    def test_features_excluded(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(["google.adk.features"])
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.features" not in result

    def test_labs_excluded_but_depth2_child_included(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(
                ["google.adk.labs", "google.adk.labs.openai"]
            )
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.labs" not in result
            assert "google.adk.labs.openai" in result

    def test_integrations_depth2_included(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(
                ["google.adk.integrations.langchain"]
            )
            result = discover_modules._collect_modules([], "google.adk.")
            assert "google.adk.integrations.langchain" in result

    def test_multiple_modules_returned_together(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(
                [
                    "google.adk.agents",
                    "google.adk.runners",
                    "google.adk.tools.search",
                ]
            )
            result = discover_modules._collect_modules([], "google.adk.")
            assert len(result) == 3

    def test_private_nested_module_excluded(self):
        with patch("pkgutil.walk_packages") as mock_walk:
            mock_walk.return_value = self._fake_walk(
                ["google.adk.tools._private_helper"]
            )
            result = discover_modules._collect_modules([], "google.adk.")
            assert result == []


# --- generate_rst ---


class TestGenerateRst:
    """Tests for RST generation."""

    def test_single_module_rst(self):
        rst = discover_modules.generate_rst(["google.adk.agents"])
        assert "Submodules" in rst
        assert "google.adk.agents module" in rst
        assert ".. automodule:: google.adk.agents" in rst
        assert ":members:" in rst
        assert ":undoc-members:" in rst
        assert ":show-inheritance:" in rst

    def test_empty_modules_list(self):
        rst = discover_modules.generate_rst([])
        assert "Submodules" in rst
        assert "automodule" not in rst

    def test_multiple_modules_all_present(self):
        modules = ["google.adk.agents", "google.adk.tools.search"]
        rst = discover_modules.generate_rst(modules)
        assert "google.adk.agents module" in rst
        assert "google.adk.tools.search module" in rst

    def test_underscores_escaped_in_heading(self):
        rst = discover_modules.generate_rst(["google.adk.my_module"])
        assert r"google.adk.my\_module module" in rst

    def test_underline_length_matches_label(self):
        rst = discover_modules.generate_rst(["google.adk.agents"])
        lines = rst.strip().splitlines()
        # Find the heading and its underline
        for i, line in enumerate(lines):
            if "google.adk.agents module" in line:
                label = "google.adk.agents module"
                underline = lines[i + 1]
                assert len(underline) == len(label)
                assert set(underline) == {"-"}
                break
        else:
            pytest.fail("Heading not found")


# --- main ---


class TestMain:
    """Tests for the CLI main function."""

    def test_missing_arg_exits_with_error(self):
        with patch.object(sys, "argv", ["discover_modules.py"]):
            with pytest.raises(SystemExit) as exc_info:
                discover_modules.main()
            assert exc_info.value.code == 1

    def test_writes_output_file(self, tmp_path):
        output = tmp_path / "output.rst"
        with patch.object(sys, "argv", ["discover_modules.py", str(output)]):
            with patch.object(
                discover_modules, "discover_modules", return_value=["google.adk.agents"]
            ):
                discover_modules.main()
        content = output.read_text()
        assert "google.adk.agents module" in content
