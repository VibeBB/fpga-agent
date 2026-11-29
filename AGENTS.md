# AGENTS.md — VibeBB fpga-agent

Guidance for AI agents and humans working on this repository, the FPGA
sibling in the VibeBB OpenHands plugin family.

## Authoring rules

- Executable logic is Python 3.12 under `src/fpga/` (stdlib + pydantic v2
  + mcp). Agents, commands and skills under `plugins/fpga/` are Markdown
  and delegate every step to `python -m fpga` through
  `plugins/fpga/scripts/fpga_launcher.py`.
- The contract `<name>.fpga.json` is the source of truth. `*.fpga.pcf`,
  `*.fpga.lpf`, `*.fpga.cst`, `*.fpga-pinmap.*`, `*.fpga-report.*`,
  `sim-*.log`, `formal-*.log`, `observations/fpga/*.jsonl` and
  `intake/attachments/manifest.jsonl` are generated; never edit them by
  hand.
- Gates fail closed: missing tools, files or unparseable output are
  failures.
- Device profiles under `src/fpga/devices/` are generated from the open
  device databases by `scripts/extract_device_profiles.py`; regenerate,
  do not hand-edit.
- External HDL (e.g. Colibri, CERN-OHL-W-2.0) is referenced from a pinned
  checkout under `third_party/` (gitignored), never copied into the tree.
- Sibling cooperation is JSON artifacts in the workspace; never import a
  sibling's code and never edit a sibling's inputs (write an
  `fpga_request`).
- External tools run as subprocesses. Do not import GPL code. Downloaded
  tools are pinned by version and sha256 and listed in
  `THIRD_PARTY_NOTICES.md`.
- Programming hardware is host-only and human-confirmed; it is never a
  gate or MCP tool; the `deny-programming` hook denies it for agents.
- Version expectations and pins in source code must derive from files
  the dependency-update checker covers (pyproject pins, lockfiles,
  Dockerfiles, workflow pins); do not hardcode a second copy.
- New dependencies or tools need an ADR under `docs/adr/`.

## Voice and commit policy

- Code, comments, docs, commit messages and PR text are English.
- Commit style: `feat(scope): imperative summary`, max 72 chars.
- PRs follow `.github/PULL_REQUEST_TEMPLATE.md`.

## Verification

```bash
uv sync --locked
python3 scripts/fetch_hdl_libraries.py
uv run ruff check . && uv run ruff format --check .
uv run pyright
uv run pytest
uv run python scripts/check_plugin_load.py
uv run python scripts/verify_docs.py
```

`tests/test_flows.py` (marker `tools`) runs only when the OSS CAD Suite
and NVC are on PATH. The `e2e` CI job builds
`docker/fpga-tools.Dockerfile` and runs those tests plus the full gates
of every example inside it with `--network none`.

Shared workflows are canonical across the family; change all 11 copies together and update `EXPECTED` in `scripts/check_shared_workflows.py`.

## CI/CD

Maintainers bump the version in a PR, then push an unsigned stable tag on
`main`. The release validates the candidate digest and publishes its
signed per-version metadata after `production` approval. Installed copies
verify the metadata on the host; development copies may use the local lock.
A separate protected job re-verifies publication before promoting `:latest`.

`publish-fpga-images.yml` accepts a `dry_run` dispatch input that rehearses
the publish: the image is built into the local daemon (`push: false`,
`load: true`) and the Trivy gate, SBOM chain, measurement, and smoke checks
still run against the local tag, but nothing is pushed or attested and no
SARIF reaches code scanning. The publisher never opens a lock PR or
promotes stable tags; it attests candidates only after their gates pass.

SPDX SBOM generation prefers registry pulls (the local daemon under
`dry_run`), uses runner temporary storage, and disables file metadata. The
attested SBOM is package-level SPDX 2.3; file entries and relationships
involving files are omitted to stay below 16 MiB. The full Syft SBOM is
attached to the workflow run as a 90-day artifact.
