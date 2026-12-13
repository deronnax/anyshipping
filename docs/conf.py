"""Sphinx configuration for the anyshipping documentation (built on Read the Docs)."""

from __future__ import annotations

from typing import Any

import django
from django.conf import settings

import anyshipping
from anyshipping import __version__

# The API reference imports anyshipping.contrib.django, which needs configured settings.
settings.configure(INSTALLED_APPS=["anyshipping.contrib.django"])
django.setup()

project = "anyshipping"
author = "anyshipping contributors"
copyright = f"2026, {author}"
release = __version__
version = release

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
    "sphinx_copybutton",
    "sphinxcontrib.autodoc_pydantic",
]

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build"]

# Markdown (MyST): GitHub-style anchors, so `page.md#section-title` links keep working.
myst_heading_anchors = 3
myst_enable_extensions = ["colon_fence"]

# API reference. autodoc_pydantic still plugs into the class-based autodoc of Sphinx < 9.
autodoc_use_legacy_class_based = True
autodoc_member_order = "bysource"
autodoc_typehints = "signature"
autodoc_preserve_defaults = True
autodoc_default_options = {"exclude-members": "model_config"}
autodoc_pydantic_model_show_json = False
autodoc_pydantic_model_show_config_summary = False
autodoc_pydantic_model_show_validator_summary = False
autodoc_pydantic_model_show_validator_members = False
autodoc_pydantic_model_show_field_summary = False
autodoc_pydantic_model_member_order = "bysource"
autodoc_pydantic_field_list_validators = False
autodoc_pydantic_field_show_constraints = False
autodoc_pydantic_settings_show_json = False
autodoc_pydantic_settings_show_config_summary = False
autodoc_pydantic_settings_show_validator_summary = False
autodoc_pydantic_settings_show_validator_members = False
autodoc_pydantic_settings_show_field_summary = False
autodoc_pydantic_settings_member_order = "bysource"

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "pydantic": ("https://pydantic.dev/docs/validation/latest/", None),
    "django": (
        "https://docs.djangoproject.com/en/stable/",
        "https://docs.djangoproject.com/en/stable/_objects/",
    ),
    "pytest": ("https://docs.pytest.org/en/stable/", None),
}

html_theme = "furo"
html_title = f"anyshipping {release}"
html_theme_options = {
    "source_repository": "https://github.com/deronnax/django-anyshipping",
    "source_branch": "main",
    "source_directory": "docs/",
}
copybutton_prompt_text = r"\$ "
copybutton_prompt_is_regexp = True


def _resolve_public_name(app: Any, env: Any, node: Any, contnode: Any) -> Any:
    """Resolve ``anyshipping.Name`` and bare public names to the module that defines them.

    Docstrings and annotations use the public import path (``anyshipping.ShippingClient``) or a bare
    name from another module; the reference documents each object where it is defined.
    """
    if node.get("refdomain") != "py":
        return None
    target = node["reftarget"].removeprefix("anyshipping.")
    name = target.partition(".")[0]
    if name.startswith("_") or name not in anyshipping.__all__:
        return None
    module = getattr(getattr(anyshipping, name), "__module__", None)
    if not module or not module.startswith("anyshipping."):
        return None
    domain = env.get_domain("py")
    return domain.resolve_xref(
        env, node["refdoc"], app.builder, node["reftype"], f"{module}.{target}", node, contnode
    )


def setup(app: Any) -> None:
    app.connect("missing-reference", _resolve_public_name)
