#!/usr/bin/env bash
#
# Regenerate the Python and TypeScript bindings from the canonical JSON Schemas.
#
# The schemas in schemas/ are the ONLY hand-authored definition of a widget's
# content shape (ADR-0001).  Everything under generated/ is derived and must
# never be edited by hand -- CI runs this script and fails on any diff.
#
# Determinism is load-bearing, not a nicety: the CI check is `generate.sh &&
# git diff --exit-code`, so any timestamp or nondeterministic ordering in the
# output would fail every run regardless of whether a schema changed.  Hence
# --disable-timestamp below; without it datamodel-codegen stamps the generation
# time into a header comment and the check can never pass.
#
# The codegen toolchain is provisioned by this script, pinned, rather than
# added to any package's dependencies: it is a build tool, not something
# agentforge or the runtime needs at import time. The pins are exact because a
# different generator version emits different code, which would surface as
# spurious CI diffs rather than as a real schema change.
#
# Usage:  bash scripts/generate.sh      (needs `uv`, and `npm ci` in this dir)

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCHEMA_DIR="$HERE/schemas"
# Both bindings land INSIDE the package that ships them, not beside the schemas.
# A wheel packages only `agentforge_runtime` and an npm package cannot import
# across a directory boundary, so generated code parked in widget-schemas/ would
# be committed, diffed, and then shipped to nobody.
PY_OUT="$HERE/../agentforge-runtime/agentforge_runtime/widgets/generated"
# TypeScript lands INSIDE the renderer package, not beside the Python.
# A published npm package cannot import from a sibling directory: tsc would
# mirror the escaping path into dist/ (leaving no dist/index.d.ts at all) and
# `npm publish` would not carry the files. The renderer is the only TypeScript
# consumer, and it re-exports these types for anyone else.
TS_OUT="$HERE/../widget-renderer/src/generated"

# Exact pins: a generator upgrade changes the emitted code, so it must be a
# deliberate, reviewed commit rather than whatever the machine resolved today.
DATAMODEL_CODEGEN_VERSION="0.26.3"

mkdir -p "$PY_OUT" "$TS_OUT"

# `find` rather than a globstar glob: macOS ships bash 3.2, which has no
# globstar, so a `**` pattern would work in CI (ubuntu, bash 5) and fail on
# every developer's machine. Also makes a schema-less tree a clean no-op --
# TODO-0 lands this pipeline before any schema exists.
schemas=()
while IFS= read -r line; do
  schemas+=("$line")
done < <(find "$SCHEMA_DIR" -type f -name '*.schema.json' | sort)

if [ ${#schemas[@]} -eq 0 ]; then
  echo "No schemas in $SCHEMA_DIR yet -- nothing to generate."
  exit 0
fi

for schema in "${schemas[@]}"; do
  rel="${schema#"$SCHEMA_DIR"/}"
  stem="$(echo "${rel%.schema.json}" | tr '/' '_')"
  echo "==> $rel"

  uv run --no-project --with "datamodel-code-generator==${DATAMODEL_CODEGEN_VERSION}" datamodel-codegen \
    --input "$schema" \
    --input-file-type jsonschema \
    --output "$PY_OUT/${stem}.py" \
    --output-model-type pydantic_v2.BaseModel \
    --target-python-version 3.11 \
    --use-standard-collections \
    --use-union-operator \
    --enum-field-as-literal all \
    --collapse-root-models \
    --disable-timestamp \
    --use-schema-description \
    --use-field-description

  # Resolved by path, not via `npx`: npx looks for node_modules relative to the
  # CURRENT directory, so running this from the repo root (as CI does) failed
  # with "could not determine executable to run" while running it from
  # widget-schemas/ worked. The script must not care where it is invoked from.
  "$HERE/node_modules/.bin/json2ts" \
    --input "$schema" \
    --output "$TS_OUT/${stem}.ts" \
    --unreachableDefinitions \
    --bannerComment ""
done

echo "Generated ${#schemas[@]} schema(s)."
