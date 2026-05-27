"""
Tests for TODO-9: query_router_node.py.j2 and requirements.txt.j2 vendor-neutrality.

Covers both the OpenAI default path (byte-identity) and the Anthropic path
(correct imports and constructor kwarg).
"""
import ast
import subprocess
import warnings

import pytest
import yaml
from jinja2 import Environment, BaseLoader, StrictUndefined

from agentforge.schema.models import LLMModel, ProjectConfig
from agentforge.engine.renderer import TemplateRenderer


def _load_config(extra_workflow: dict | None = None) -> ProjectConfig:
    """Load full.yaml and optionally override workflow fields."""
    with open("tests/fixtures/full.yaml") as f:
        data = yaml.safe_load(f)
    if extra_workflow:
        data["workflow"].update(extra_workflow)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return ProjectConfig(**data)


def _render_router(renderer: TemplateRenderer, ctx: dict) -> str:
    tmpl = renderer._env.get_template("query_router_node.py.j2")
    return tmpl.render(**ctx)


def _render_requirements(renderer: TemplateRenderer, ctx: dict) -> str:
    tmpl = renderer._env.get_template("requirements.txt.j2")
    return tmpl.render(**ctx)


def _render_original_router(ctx: dict) -> str:
    """Render the router template from the git HEAD version for byte-identity comparison."""
    orig_bytes = subprocess.check_output(
        ["git", "show", "HEAD:agentforge/templates/query_router_node.py.j2"]
    )
    env = Environment(
        loader=BaseLoader(),
        autoescape=False,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return env.from_string(orig_bytes.decode("utf-8")).render(**ctx)


def _make_pure_openai_config() -> ProjectConfig:
    """
    Build a pure-openai ProjectConfig from full.yaml.

    full.yaml includes an analytics_agent that uses a Claude model for
    multi-provider coverage. Because A1.2 correctly derives used_providers
    from all agent models (not just the router), using full.yaml verbatim
    in pure-openai assertions would include langchain-anthropic. This helper
    overrides every Claude-model agent to gpt-4o-mini so used_providers
    resolves to {"openai"} only.
    """
    base = _load_config()
    openai_only_agents = [
        a.model_copy(update={"llm_model": LLMModel.GPT4O_MINI})
        if a.llm_model.value.startswith("claude-")
        else a
        for a in base.agents
    ]
    return base.model_copy(update={"agents": openai_only_agents})


class TestRouterDefaultProviderOpenAI:
    """
    Tests for the default openai provider path — must be byte-identical to HEAD.

    Note: requirements.txt assertions use _make_pure_openai_config() rather than
    _load_config() directly. full.yaml contains an analytics_agent backed by a Claude
    model (multi-provider fixture); after A1.2 that correctly triggers langchain-anthropic
    inclusion. To verify the pure-openai contract we override those agents to gpt-4o-mini.
    Router template tests are unaffected (router_llm_provider drives router output only).
    """

    def test_router_default_provider_openai_byte_identity(self):
        """
        Rendering query_router_node.py.j2 with the default openai provider must
        produce output byte-identical to what the HEAD template produces.
        """
        config = _load_config()
        assert config.workflow.router_llm_provider == "openai"

        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)

        rendered = _render_router(renderer, ctx)
        original = _render_original_router(ctx)

        assert rendered == original, (
            "query_router_node.py rendered with openai provider is NOT byte-identical "
            "to the HEAD template output"
        )

    def test_router_openai_imports_chatopenai(self):
        """The openai path must import ChatOpenAI from langchain_openai."""
        config = _load_config()
        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)
        rendered = _render_router(renderer, ctx)

        assert "from langchain_openai import ChatOpenAI" in rendered
        assert "ChatOpenAI(model=" in rendered
        assert "ChatAnthropic" not in rendered
        assert "langchain_anthropic" not in rendered

    def test_router_openai_parses_as_valid_python(self):
        """The rendered openai router must be valid Python."""
        config = _load_config()
        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)
        rendered = _render_router(renderer, ctx)
        ast.parse(rendered)  # raises SyntaxError on failure

    def test_requirements_openai_structural_correctness(self):
        """
        Rendering requirements.txt.j2 for a pure-openai project must contain the
        expected core packages and NOT include langchain-anthropic.

        NOTE: The requirements.txt.j2 template was intentionally updated in
        TODO-v2-2 to bump langgraph to >=0.2 (required by langgraph.prebuilt.ToolNode
        used by the react pattern overlay) and to add langchain-openai>=0.1.0.
        A strict byte-identity check against git HEAD would fail by design here;
        structural assertions are the correct guard for this template.

        Uses _make_pure_openai_config() — see class docstring for rationale.
        """
        config = _make_pure_openai_config()
        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)
        rendered = _render_requirements(renderer, ctx)

        # Core deps must be present.
        assert "fastapi>=0.110.0" in rendered
        assert "langgraph>=0.2" in rendered
        assert "langchain-openai>=0.1.0" in rendered
        assert "openai>=1.12.0" in rendered

        # The pure-openai path must NOT include the anthropic adapter.
        assert "langchain-anthropic" not in rendered

    def test_requirements_openai_no_langchain_anthropic(self):
        """
        A pure-openai project must NOT include langchain-anthropic in requirements.

        Uses _make_pure_openai_config() — see class docstring for rationale.
        """
        config = _make_pure_openai_config()
        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)
        rendered = _render_requirements(renderer, ctx)
        assert "langchain-anthropic" not in rendered


class TestRouterAnthropicProvider:
    """Tests for the anthropic provider path."""

    def test_router_anthropic_provider_renders_chatanthropic(self):
        """
        Rendering query_router_node.py.j2 with router_llm_provider=anthropic must
        import ChatAnthropic and use model_name= (not model=).
        """
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            config = _load_config(
                extra_workflow={
                    "router_llm_provider": "anthropic",
                    "router_llm_model": LLMModel.CLAUDE_3_HAIKU.value,
                }
            )

        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)
        rendered = _render_router(renderer, ctx)

        assert "from langchain_anthropic import ChatAnthropic" in rendered
        assert "ChatAnthropic(model_name=" in rendered
        assert "ChatOpenAI" not in rendered
        assert "langchain_openai" not in rendered

    def test_router_anthropic_parses_as_valid_python(self):
        """The rendered anthropic router must be valid Python."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            config = _load_config(
                extra_workflow={
                    "router_llm_provider": "anthropic",
                    "router_llm_model": LLMModel.CLAUDE_3_HAIKU.value,
                }
            )

        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)
        rendered = _render_router(renderer, ctx)
        ast.parse(rendered)  # raises SyntaxError on failure

    def test_requirements_anthropic_has_langchain_anthropic(self):
        """The anthropic path must include langchain-anthropic>=0.1.0,<0.4.0."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            config = _load_config(
                extra_workflow={
                    "router_llm_provider": "anthropic",
                    "router_llm_model": LLMModel.CLAUDE_3_HAIKU.value,
                }
            )

        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)
        rendered = _render_requirements(renderer, ctx)

        assert "langchain-anthropic>=0.1.0,<0.4.0" in rendered

    def test_router_anthropic_model_name_kwarg_correct(self):
        """The Anthropic instantiation must use model_name= with the configured model value."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            config = _load_config(
                extra_workflow={
                    "router_llm_provider": "anthropic",
                    "router_llm_model": LLMModel.CLAUDE_3_HAIKU.value,
                }
            )

        renderer = TemplateRenderer()
        ctx = renderer._build_context(config)
        rendered = _render_router(renderer, ctx)

        expected = f'ChatAnthropic(model_name="{LLMModel.CLAUDE_3_HAIKU.value}", temperature=0)'
        assert expected in rendered
