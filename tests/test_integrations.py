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

"""Tests for scripts/integrations.py render_catalog macro."""

import textwrap
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Import the module under test
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import integrations


@pytest.fixture
def docs_dir(tmp_path):
    """Create a temporary docs directory with sample markdown files."""
    return tmp_path


def _make_md(docs_dir, rel_path, content):
    """Helper to write a markdown file under docs_dir."""
    full = docs_dir / rel_path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")
    return full


def _build_env(docs_dir):
    """Build a mock MkDocs env object whose conf['docs_dir'] points at docs_dir."""
    env = MagicMock()
    env.conf = {"docs_dir": str(docs_dir)}
    captured = {}

    def macro_decorator(fn):
        captured["render_catalog"] = fn
        return fn

    env.macro = macro_decorator
    integrations.define_env(env)
    return captured["render_catalog"]


# --- Frontmatter parsing ---


class TestFrontmatterTitleExtraction:
    """Verify title is picked from catalog_title, title, H1, or filename."""

    def test_catalog_title_takes_priority(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/my-tool.md",
            textwrap.dedent("""\
                ---
                catalog_title: Catalog Title
                title: Page Title
                ---
                # Heading Title
            """),
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "Catalog Title" in html
        assert "Page Title" not in html

    def test_title_field_used_when_no_catalog_title(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/my-tool.md",
            textwrap.dedent("""\
                ---
                title: Page Title
                ---
                # Heading Title
            """),
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "Page Title" in html

    def test_h1_used_when_no_frontmatter_title(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/my-tool.md",
            textwrap.dedent("""\
                ---
                description: some desc
                ---
                # My Great Tool
            """),
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "My Great Tool" in html

    def test_filename_fallback(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/cool-widget.md",
            "No frontmatter, no heading.\n",
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "Cool Widget" in html


# --- Tag handling ---


class TestTagHandling:
    def test_tags_appear_as_filter_buttons(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            textwrap.dedent("""\
                ---
                title: Tool A
                catalog_tags:
                  - Search
                  - MCP
                ---
            """),
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert 'data-filter="search"' in html
        assert 'data-filter="mcp"' in html

    def test_mcp_tag_displayed_uppercase(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            textwrap.dedent("""\
                ---
                title: Tool A
                catalog_tags: [mcp]
                ---
            """),
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert ">MCP</button>" in html

    def test_string_tag_coerced_to_list(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            textwrap.dedent("""\
                ---
                title: Tool A
                catalog_tags: solo-tag
                ---
            """),
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert 'data-filter="solo-tag"' in html

    def test_all_button_always_present(self, docs_dir):
        _make_md(docs_dir, "tools/a.md", "---\ntitle: T\n---\n")
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert 'data-filter="all"' in html


# --- Index.md skipping ---


class TestIndexSkipping:
    def test_index_md_is_skipped(self, docs_dir):
        _make_md(docs_dir, "tools/index.md", "---\ntitle: Index\n---\n")
        _make_md(docs_dir, "tools/real-tool.md", "---\ntitle: Real Tool\n---\n")
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "Index" not in html
        assert "Real Tool" in html


# --- Icon paths ---


class TestIconPaths:
    def test_default_icon_when_none_specified(self, docs_dir):
        _make_md(docs_dir, "tools/a.md", "---\ntitle: T\n---\n")
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "/integrations/assets/toolbox.svg" in html

    def test_absolute_icon_preserved(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            "---\ntitle: T\ncatalog_icon: /custom/icon.svg\n---\n",
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "/custom/icon.svg" in html

    def test_relative_icon_gets_leading_slash(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            "---\ntitle: T\ncatalog_icon: assets/icon.png\n---\n",
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "/assets/icon.png" in html

    def test_http_icon_preserved(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            "---\ntitle: T\ncatalog_icon: https://example.com/icon.svg\n---\n",
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "https://example.com/icon.svg" in html


# --- Description handling ---


class TestDescriptionHandling:
    def test_catalog_description_takes_priority(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            textwrap.dedent("""\
                ---
                catalog_description: Catalog Desc
                description: Meta Desc
                title: T
                ---
            """),
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "Catalog Desc" in html
        assert "Meta Desc" not in html

    def test_description_fallback(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            "---\ntitle: T\ndescription: Fallback Desc\n---\n",
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "Fallback Desc" in html


# --- HTML structure ---


class TestHTMLStructure:
    def test_card_link_is_root_relative(self, docs_dir):
        _make_md(docs_dir, "tools/my-tool.md", "---\ntitle: T\n---\n")
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert 'href="/tools/my-tool/"' in html

    def test_grid_wrapper_present(self, docs_dir):
        _make_md(docs_dir, "tools/a.md", "---\ntitle: T\n---\n")
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert 'class="tool-card-grid"' in html

    def test_filter_bar_present(self, docs_dir):
        _make_md(docs_dir, "tools/a.md", "---\ntitle: T\n---\n")
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert 'class="catalog-filter-bar"' in html

    def test_javascript_block_present(self, docs_dir):
        _make_md(docs_dir, "tools/a.md", "---\ntitle: T\n---\n")
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "<script>" in html
        assert "initCatalog" in html


# --- XSS escaping ---


class TestXSSEscaping:
    def test_title_is_escaped(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            '---\ntitle: <script>alert("xss")</script>\n---\n',
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "<script>alert" not in html
        assert "&lt;script&gt;" in html

    def test_description_is_escaped(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            '---\ntitle: T\ndescription: <img onerror="alert(1)">\n---\n',
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert 'onerror="alert' not in html


# --- Empty / no matches ---


class TestEmptyCatalog:
    def test_no_matching_files_returns_empty_grid(self, docs_dir):
        render = _build_env(docs_dir)
        html = render("nonexistent/*.md")
        assert 'class="tool-card-grid"' in html
        assert 'class="tool-card"' not in html


# --- Multiple cards sorted ---


class TestMultipleCards:
    def test_cards_are_rendered_for_each_file(self, docs_dir):
        _make_md(docs_dir, "tools/alpha.md", "---\ntitle: Alpha\n---\n")
        _make_md(docs_dir, "tools/beta.md", "---\ntitle: Beta\n---\n")
        _make_md(docs_dir, "tools/gamma.md", "---\ntitle: Gamma\n---\n")
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        assert "Alpha" in html
        assert "Beta" in html
        assert "Gamma" in html

    def test_tags_deduplicated_across_cards(self, docs_dir):
        _make_md(
            docs_dir,
            "tools/a.md",
            "---\ntitle: A\ncatalog_tags: [search]\n---\n",
        )
        _make_md(
            docs_dir,
            "tools/b.md",
            "---\ntitle: B\ncatalog_tags: [search, cloud]\n---\n",
        )
        render = _build_env(docs_dir)
        html = render("tools/*.md")
        # "search" filter button should appear only once
        assert html.count('data-filter="search"') == 1
