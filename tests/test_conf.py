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

"""Tests for tools/python-api-docs/source/conf.py skip_pydantic_init logic."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# We test skip_pydantic_init in isolation, without importing the full conf.py
# (which requires google.adk and sphinx packages). Instead, we extract the
# function by patching unavailable imports.

# Patch heavy dependencies before importing
_mock_google_adk_version = MagicMock()
_mock_google_adk_version.__version__ = "0.0.0-test"

_mock_pydantic = MagicMock()


class _FakeBaseModel:
    pass


_mock_pydantic.BaseModel = _FakeBaseModel


@pytest.fixture(autouse=True)
def _patch_imports(monkeypatch):
    """Patch imports that conf.py needs but aren't available in test env."""
    monkeypatch.setitem(sys.modules, "google", MagicMock())
    monkeypatch.setitem(sys.modules, "google.adk", MagicMock())
    monkeypatch.setitem(sys.modules, "google.adk.version", _mock_google_adk_version)
    monkeypatch.setitem(sys.modules, "pydantic", _mock_pydantic)
    monkeypatch.setitem(sys.modules, "sphinxcontrib", MagicMock())
    monkeypatch.setitem(sys.modules, "sphinxcontrib.autodoc_pydantic", MagicMock())
    monkeypatch.setitem(sys.modules, "sphinxcontrib.googleanalytics", MagicMock())
    monkeypatch.setitem(sys.modules, "myst_parser", MagicMock())
    monkeypatch.setitem(sys.modules, "sphinx", MagicMock())
    monkeypatch.setitem(sys.modules, "sphinx.ext", MagicMock())
    monkeypatch.setitem(sys.modules, "sphinx.ext.autodoc", MagicMock())
    monkeypatch.setitem(sys.modules, "sphinx.ext.napoleon", MagicMock())
    monkeypatch.setitem(sys.modules, "sphinx_autodoc_typehints", MagicMock())


def _import_conf():
    """Import conf.py after patching. Returns the module."""
    conf_path = str(
        Path(__file__).resolve().parent.parent
        / "tools"
        / "python-api-docs"
        / "source"
    )
    if conf_path not in sys.path:
        sys.path.insert(0, conf_path)
    # Remove cached module if any
    if "conf" in sys.modules:
        del sys.modules["conf"]
    import conf

    return conf


class TestSkipPydanticInit:
    """Tests for the skip_pydantic_init autodoc hook."""

    def test_clears_default_basemodel_docstring(self):
        conf = _import_conf()

        class MyModel(_FakeBaseModel):
            pass

        lines = ["Create a new model by parsing and validating input data."]
        conf.skip_pydantic_init(None, "pydantic_model", "MyModel", MyModel, {}, lines)
        assert lines == [""]

    def test_preserves_custom_docstring(self):
        conf = _import_conf()

        class MyModel(_FakeBaseModel):
            pass

        lines = ["This is my custom documentation."]
        conf.skip_pydantic_init(None, "pydantic_model", "MyModel", MyModel, {}, lines)
        assert lines == ["This is my custom documentation."]

    def test_ignores_non_pydantic_model(self):
        conf = _import_conf()

        class RegularClass:
            pass

        lines = ["Create a new model by parsing and validating input data."]
        conf.skip_pydantic_init(
            None, "pydantic_model", "RegularClass", RegularClass, {}, lines
        )
        # Lines should remain unchanged since RegularClass is not a BaseModel subclass
        assert lines == ["Create a new model by parsing and validating input data."]

    def test_handles_method_init_for_basemodel(self):
        conf = _import_conf()

        class MyModel(_FakeBaseModel):
            pass

        lines = ["Some init docs"]
        conf.skip_pydantic_init(None, "method", "__init__", MyModel, {}, lines)
        assert lines == [""]

    def test_ignores_method_init_for_non_basemodel(self):
        conf = _import_conf()

        class RegularClass:
            pass

        lines = ["Some init docs"]
        conf.skip_pydantic_init(
            None, "method", "__init__", RegularClass, {}, lines
        )
        assert lines == ["Some init docs"]

    def test_handles_non_class_gracefully(self):
        conf = _import_conf()

        # Create an object whose __mro__ raises TypeError (the path conf.py catches)
        class BadMRO:
            @property
            def __mro__(self):
                raise TypeError("not a class")

        obj = BadMRO()
        lines = ["Create a new model by parsing and validating input data."]
        # Should not raise - conf.py catches TypeError
        conf.skip_pydantic_init(None, "pydantic_model", "obj", obj, {}, lines)

    def test_empty_lines_not_modified_for_pydantic(self):
        conf = _import_conf()

        class MyModel(_FakeBaseModel):
            pass

        lines = []
        conf.skip_pydantic_init(None, "pydantic_model", "MyModel", MyModel, {}, lines)
        # Empty lines - condition `if lines and lines[0].startswith(...)` is False
        assert lines == []

    def test_ignores_unrelated_what_values(self):
        conf = _import_conf()

        class MyModel(_FakeBaseModel):
            pass

        lines = ["Create a new model by parsing and validating input data."]
        conf.skip_pydantic_init(None, "function", "my_func", MyModel, {}, lines)
        assert lines == ["Create a new model by parsing and validating input data."]


class TestSetup:
    """Tests for the Sphinx setup() function."""

    def test_setup_connects_autodoc_event(self):
        conf = _import_conf()
        app = MagicMock()
        conf.setup(app)
        app.connect.assert_called_once_with(
            "autodoc-process-docstring", conf.skip_pydantic_init
        )
