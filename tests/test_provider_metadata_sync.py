"""Contract tests: agentforge/templates/llm_factory.py.j2 stays in sync with
agentforge/cli/providers_meta.py.

The template is the single source of truth for RUNTIME behaviour; providers_meta.py
is a scaffold-time mirror used by the engine for capability gating and conditional
dependency emission. These tests catch drift between the two sides.

When adding a new provider:
  1. Add the @register_provider entry to llm_factory.py.j2.
  2. Add a matching entry to agentforge/cli/providers_meta.py.
  3. All three tests here will pass.
"""
import ast
from pathlib import Path

from agentforge.cli.providers_meta import PROVIDERS

_FACTORY_TEMPLATE = (
    Path(__file__).parent.parent
    / "agentforge"
    / "templates"
    / "llm_factory.py.j2"
)


def _extract_template_providers() -> dict[str, dict]:
    """Parse llm_factory.py.j2 and extract {provider_name: {capabilities, env_vars}}."""
    tree = ast.parse(_FACTORY_TEMPLATE.read_text())
    found: dict[str, dict] = {}
    for node in ast.iter_child_nodes(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        # Look for @register_provider("name") decorator
        for dec in node.decorator_list:
            if (
                isinstance(dec, ast.Call)
                and isinstance(dec.func, ast.Name)
                and dec.func.id == "register_provider"
                and dec.args
                and isinstance(dec.args[0], ast.Constant)
            ):
                provider_name = dec.args[0].value
                # Extract `capabilities = Capabilities(...)` and `env_vars = [EnvVar(...)]`
                caps: dict[str, bool] = {}
                env_vars: list[dict] = []
                for stmt in node.body:
                    if not isinstance(stmt, ast.Assign):
                        continue
                    target_name = (
                        stmt.targets[0].id
                        if isinstance(stmt.targets[0], ast.Name)
                        else None
                    )
                    if target_name == "capabilities" and isinstance(stmt.value, ast.Call):
                        for kw in stmt.value.keywords:
                            if isinstance(kw.value, ast.Constant):
                                caps[kw.arg] = kw.value.value
                    elif target_name == "env_vars" and isinstance(stmt.value, ast.List):
                        for elt in stmt.value.elts:
                            if (
                                isinstance(elt, ast.Call)
                                and isinstance(elt.func, ast.Name)
                                and elt.func.id == "EnvVar"
                            ):
                                ev: dict = {}
                                # positional: first arg is name
                                if elt.args and isinstance(elt.args[0], ast.Constant):
                                    ev["name"] = elt.args[0].value
                                # keyword args
                                for kw in elt.keywords:
                                    if isinstance(kw.value, ast.Constant):
                                        ev[kw.arg] = kw.value.value
                                ev.setdefault("required", True)
                                ev.setdefault("secret", True)
                                env_vars.append(ev)
                found[provider_name] = {"capabilities": caps, "env_vars": env_vars}
    return found


def test_template_providers_match_cli_meta() -> None:
    """Every provider in the factory template has a matching entry in providers_meta."""
    template_providers = _extract_template_providers()
    assert set(template_providers) == set(PROVIDERS), (
        f"Provider set mismatch:\n"
        f"  template: {sorted(template_providers)}\n"
        f"  cli meta: {sorted(PROVIDERS)}\n"
        "Update both sides when adding/removing a provider."
    )


def test_template_capabilities_match_cli_meta() -> None:
    """Each provider's capability flags match between template and CLI meta."""
    template_providers = _extract_template_providers()
    mismatches = []
    for name, tmpl in template_providers.items():
        cli_caps = PROVIDERS[name].capabilities
        for cap_name, tmpl_val in tmpl["capabilities"].items():
            cli_val = getattr(cli_caps, cap_name)
            if cli_val != tmpl_val:
                mismatches.append(f"{name}.{cap_name}: template={tmpl_val} cli={cli_val}")
    assert not mismatches, "Capability mismatches:\n  " + "\n  ".join(mismatches)


def test_template_env_vars_match_cli_meta() -> None:
    """Each provider's env_vars match between template and CLI meta."""
    template_providers = _extract_template_providers()
    mismatches = []
    for name, tmpl in template_providers.items():
        cli_evs = PROVIDERS[name].env_vars
        tmpl_evs = tmpl["env_vars"]
        if len(cli_evs) != len(tmpl_evs):
            mismatches.append(
                f"{name}: env_var count differs (template={len(tmpl_evs)} cli={len(cli_evs)})"
            )
            continue
        for tev, cev in zip(tmpl_evs, cli_evs):
            for field in ("name", "required", "secret"):
                if tev.get(field) != getattr(cev, field):
                    mismatches.append(
                        f"{name}.{tev.get('name')}.{field}: template={tev.get(field)} cli={getattr(cev, field)}"
                    )
    assert not mismatches, "EnvVar mismatches:\n  " + "\n  ".join(mismatches)
