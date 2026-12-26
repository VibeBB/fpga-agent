# Dependency update review

## 2026-12-26 update (mcp 2.4.1, harden-runner v2.24.1)

mcp `2.3.0` -> `2.4.1`, harden-runner `v2.24.0` -> `v2.24.1`, and Python lockfiles were regenerated with uv 0.14.0, including checker-visible transitive maintenance updates. Heavyweight external artifacts were downloaded and hash-verified before pinning. The dependency checker reports zero non-deferred outdated rows after the sweep. Full changelog review: [dependency sweep 2026-12-26](research/dependency-sweep-2026-12-26.md).
Repo-specific updates: OSS CAD Suite `2026-12-17` -> `2026-12-25`.

## 2026-12-18 update (sdk 1.73.1, uv 0.14.0, codeql-action v4.39.7)

sdk/tools `==1.67.0` -> `==1.73.1`, uv `==0.13.13` -> `==0.14.0`,
pytest-xdist `3.8.0` -> `3.9.0`, ruff `0.17.6` -> `0.17.8`, and
codeql-action v4.39.6 -> v4.39.7. Python lockfiles were regenerated with
uv 0.14.0, including checker-visible transitive maintenance updates. The
dependency checker now parses uv dry-run update lines from stderr as well as
stdout because uv 0.14.0 emits those lines on stderr; this keeps the
transitive-drift surface exhaustive.
Full shared changelog review:
[SDK v1.73.1 feature evaluation](research/sdk-v1.73.1-feature-evaluation.md).

Repo-specific update: OSS CAD Suite `2026-12-09` -> `2026-12-17`. Upstream publishes no detailed changelog or build-to-build commit compare; the exact linux-x64 tarball hash was verified. Heavy toolchain E2E remains delegated to the Docker gates.

## 2026-12-06 tooling update

- [Ubuntu 26.04](https://hub.docker.com/_/ubuntu): refresh the Resolute
  LTS image from the October 24 base to the November 23 base. Keep the
  supported LTS release and its package baseline; the official 27.04 tag
  is the `devel` image, not a stable release.

- [OSS CAD Suite 2026-12-06](https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-12-06):
  adopt the latest Linux x64 bundle with its published digest. The six daily
  releases since 2026-11-30 have no release notes and the build-repository tag
  comparison contains no commits. Keep existing tool flags and test the bundle
  in the tools-image E2E gates; no change to the scan exceptions.

- [uv 0.13.11](https://github.com/astral-sh/uv/releases/tag/0.13.11),
  [0.13.12](https://github.com/astral-sh/uv/releases/tag/0.13.12), and
  [0.13.13](https://github.com/astral-sh/uv/releases/tag/0.13.13): adopt
  credential selection/redaction, archive extraction, and resolver fixes
  through the existing required version. Keep preview indexes and lockfile
  features disabled; no package-index migration or Pyodide build is needed.
  The managed Python refresh does not change the selected Python minor.
- [Harden-Runner v2.24.0](https://github.com/step-security/harden-runner/releases/tag/v2.24.0):
  adopt the network attribution, DNS, and cache-mode fixes without changing
  network policy or enabling the enterprise Secure Registry.
- [setup-uv v10.4.1](https://github.com/astral-sh/setup-uv/releases/tag/v10.4.1)
  and [v10.4.2](https://github.com/astral-sh/setup-uv/releases/tag/v10.4.2):
  adopt the checksum refresh and version-manifest mirror fix. Keep the current
  mirror policy and resolve the version from the project pin where configured.

- [Trivy 0.77.0](https://github.com/aquasecurity/trivy/compare/v0.76.2...v0.77.0):
  adopt containerd image export, Node lockfile parsing, and secret detection
  fixes through the binary update. Keep existing scanners, severities, and
  exception handling; the new crypto scanner is not enabled.
- [OpenHands SDK and tools 1.67.0](https://github.com/OpenHands/software-agent-sdk/releases/tag/v1.67.0):
  adopt the pause and condensation fixes for SDK conversations, URL-safe
  Fernet derivation, and fail-closed settings reads in server builds. Existing
  encrypted tokens retain the same key bytes. Keep the configured models and
  gateway metadata behavior; this update does not deploy the remote server.

Run the report locally with:

```bash
uv sync --locked
uv run --no-sync python scripts/check_dependency_updates.py \
  --markdown /tmp/fpga-dependencies.md \
  --json /tmp/fpga-dependencies.json
```

The report checks direct and locked PyPI dependencies, the uv pin, GitHub
Actions SHA pins (including subpath actions such as
`github/codeql-action/upload-sarif`, resolved to the owning repository),
pinned `uvx` tools, Docker ARG release pins, the Ubuntu base
tag, `git clone --branch` pins inside workflows, and Python-version support.
Direct-download pins in workflows are tracked too: the sha256-pinned
actionlint tarball and zizmor wheel in `workflow-lint.yml`, and tool
`version:` inputs on actions (the Trivy version given to
`aquasecurity/trivy-action` and `aquasecurity/setup-trivy`).
Review candidates against upstream release notes and compatibility with the
FPGA gates. Regenerate `uv.lock` with uv; do not edit it by hand.

Workflow `git clone --branch` pins are treated as a `git-clone` surface and
each ref is compared against the upstream repo's latest semver tag, so a new
release of the pinned CISOfy/lynis checkout in `container-audit.yml` surfaces
in the weekly report.

These Dockerfile surfaces require manual review before changing:

- `OSS_CAD_SUITE_ASSET` and `OSS_CAD_SUITE_SHA256` must match the selected
  OSS CAD Suite release asset and its upstream checksum.
- `NVC_ASSET` and `NVC_SHA256` must match the selected NVC release asset and
  its upstream checksum.
- The Ubuntu base-image digest is a security pin. Review the immutable digest
  against the supported `26.04` tag; do not update it from a local build or an
  unverified mirror.

The report checks the OSS CAD Suite date-tag and NVC release-tag candidates
but cannot validate their platform-specific asset names or checksums.
Deferrals and review dates are tracked in
`scripts/dependency_update_deferrals.json`; a deferred candidate still needs
an owner to revisit it by the listed date.

## 2026-11-30 update (sdk 1.65.0)

sdk/tools `==1.64.1` -> `==1.65.0`. Python lockfiles were regenerated
with current compatible transitive versions. No GitHub Actions, uv, zizmor,
or workflow pins moved in this round. Repo-specific update: OSS CAD Suite 2026-11-29 -> 2026-11-30. Full changelog review:
[SDK v1.65.0 feature evaluation](research/sdk-v1.65.0-feature-evaluation.md).

## 2026-11-29 update (sdk 1.64.1, uv 0.13.10, zizmor 1.33.1, codeql v4.39.5)

sdk/tools `==1.63.1` -> `==1.64.1`, uv `==0.13.9` -> `==0.13.10`,
zizmor `1.32.0` -> `1.33.1`, codeql-action v4.39.4 -> v4.39.5,
anchore/sbom-action v0.24.3 -> v0.24.4 where used. Python lockfiles were
regenerated with current transitive versions. Repo-specific updates: OSS CAD Suite 2026-11-20 -> 2026-11-29.
Full changelog review:
[SDK v1.64.1 feature evaluation](research/sdk-v1.64.1-feature-evaluation.md).

## 2026-11-21 update (sdk 1.63.1, uv 0.13.9, actions v5.0.1/v2.6.0/v4.39.4/v2.23.0/v10.4.0)

| Component | From -> to | Changelog review decision |
| --- | --- | --- |
| openhands-sdk / openhands-tools | 1.62.0 -> 1.63.1 | All PRs in `v1.62.0..v1.63.1` reviewed ([evaluation](research/sdk-v1.63.1-feature-evaluation.md)). Plugin-hook dedupe on double load, disabled-plugin cleanup on resume, parent secret sources into task sub-agents, image-loss rejection, MCP auto-negotiation, and the litellm 1.108.3 import fix adopted implicitly. Experimental-features/reactions/factories flags not adopted (no agent-server wiring). |
| uv | 0.13.8 -> 0.13.9 | Adopted across `required-version`, Dockerfile ARG+digest, setup-uv `version:` input, THIRD_PARTY_NOTICES. |
| GitHub Actions | harden-runner v2.23.0, setup-uv v10.4.0, codeql-action v4.39.4, dependency-review-action v5.0.1, scorecard-action v2.6.0 | Adopted as pin bumps; `EXPECTED` in `check_shared_workflows.py` refreshed from the canonical files. setup-uv `require-checksums` and scorecard `fail_on_publish_error` evaluated, not adopted. |
| filelock override | `filelock>=4.2.1` -> dropped | litellm 1.108.3 (SDK constraint-dependencies pin) allows filelock<5; lock resolves 4.2.12. |
| pydantic / ruff / transitive drift | -> 2.14.4 / 0.17.5-0.17.6 | Lock drift via `uv lock --upgrade`. |
| OSS CAD Suite | 2026-11-16 -> 2026-11-20 | Adopted; asset sha256 verified from the release digest. |

## Current deferrals


| Surface | Name | Latest | Re-check | Reason |
| --- | --- | --- | --- | --- |
| pypi | mcp | 2.3.0 | 2027-04-01 | `openhands-sdk` 1.54.0 -> `fastmcp<4` -> `fastmcp-slim` requires `mcp>=1.24.0,<2.0`; mcp 2.x cannot coexist with the SDK pin. |
| docker-arg | OSS_CAD_SUITE_RELEASE | 2026-10-18 | 2027-01-03 | Vendored python2.7/3.11 site-packages carry 6 upstream CVEs waived in `.trivyignore`; re-scan on every suite bump. |
| python-version | Python version (all surfaces) | 3.15 | 2027-01-08 | `openhands-sdk->litellm->fastuuid 0.14.0` (sdist only, PyO3 fails on 3.15); sole remaining blocker after pydantic-core 2.50.1 shipped cp315 wheels. |

## Decisions — 2026-10-03 round

| Component | Change | Decision | Reason |
| --- | --- | --- | --- |
| openhands-sdk / openhands-tools | 1.50.1 -> 1.51.0 | adopted | Per-commit review in `research/sdk-v1.51.0-feature-evaluation.md`; no agent-profile/persona features adopted (plugin keeps its `.fpga.json` contract). |
| uv | 0.12.21 -> 0.12.22 | adopted | Bug-fix release (relock hash verification, workspace default groups); no repo-visible behavior change; CPython 3.12.15 ships via `uv python install` on rebuild. |
| OSS CAD Suite | 2026-10-01 -> 2026-10-03 | adopted | Newest dated release with the linux-x64 asset published; sha256 computed from the downloaded tarball (`41b1e1c6…`). `.trivyignore` waivers stay until the publish-gate Trivy scan re-verifies the new image. |
| anchore/sbom-action | stays v0.24.3 | no-op | Already pinned at `66cbf4b` (# v0.24.3); nothing to change. |
| ruff | stays 0.16.10 | no-op | `>=0.16` already resolved to the latest 0.16.10 in `uv.lock`. |
| mcp | stays `>=1.29,<2` | deferred | `fastmcp<4` constraint in openhands-sdk 1.52.0 still caps `mcp<2.0`; deferral refreshed to latest 2.3.0. |

## Decisions — 2026-10-05 round (SDK 1.52.0)

| Component | Change | Decision | Reason |
| --- | --- | --- | --- |
| openhands-sdk / openhands-tools | 1.51.0 -> 1.52.0 | adopted | Per-commit review in `research/sdk-v1.52.0-feature-evaluation.md`; everything repo-facing adopted implicitly or not applicable (bug fixes + agent-server/TS-client housekeeping, no plugin-surface change). |
| mcp | stays `>=1.29,<2` | deferred | `fastmcp<4` constraint in openhands-sdk 1.52.0 still caps `mcp<2.0`; deferral reason refreshed to cite 1.52.0. |

## Decisions — 2026-10-07 round (SDK 1.54.0)

| Component | Change | Decision | Reason |
| --- | --- | --- | --- |
| openhands-sdk / openhands-tools | 1.52.0 -> 1.54.0 | adopted | Per-commit review in `research/sdk-v1.54.0-feature-evaluation.md`; everything repo-facing adopted implicitly or not applicable (one skills-scan fix lands with the pin; canvas-extension icon, release CI and docs/test sweeps carry no plugin-surface change). |
| mcp | stays `>=1.29,<2` | deferred | `fastmcp<4` constraint in openhands-sdk 1.54.0 still caps `mcp<2.0`; deferral reason refreshed to cite 1.54.0. |

## Decisions — 2026-10-04 round (GitHub Actions latest-state wave)

| Component | Change | Decision | Reason |
| --- | --- | --- | --- |
| actions/cache | v4.3.0 -> v6.1.0 | adopted | v4's Node20 runtime was deleted 2026-09-23 and forced onto node24; v6 is the ESM line the rest of the family already pins. SHA `55cc8345…`. |
| uv | 0.12.22 -> 0.13.0 | adopted | Patch release; keeps `required-version`, Dockerfile `UV_VERSION`, and the setup-uv `version:` input in lockstep. |
| CPython | 3.12/3.13 -> 3.14 adopted, 3.15 canary | adopted | Latest stable minor is 3.14.x (3.15 lands 2026-10-09). Matrix gains a 3.14 leg plus a `3.15` experimental leg gated at step level (`::warning::` annotation, not a gate failure). `fastuuid`/`PyO3 0.26` already fails 3.15 — that is the canary working. |
| actions/setup-node / python surfaces | `python-version:`/`node-version:`/`.python-version`/Dockerfile `uv venv`/`python3.x` now monitored | adopted | Dep-checker coverage review found these pins unmonitored; `check_python_versions` now scans every workflow and the dotfile. |
| codeql-action | new shared `codeql.yml` (actions + python) | adopted | Advanced config analyses both languages; requires repo-level "default setup" to be disabled or the upload is rejected — tracked outside this file. |

## Decisions — 2026-10-08 round

| Component | Change | Decision | Reason |
| --- | --- | --- | --- |
| openhands-sdk / openhands-tools | stays 1.54.0 | no-op | Report row was stale; the 1.52.0 -> 1.54.0 bump already landed on main (`research/sdk-v1.54.0-feature-evaluation.md`). |
| step-security/harden-runner | v2.21.1 -> v2.22.1 | adopted | Supersedes the report's v2.22.0: v2.22.0 adds Linux ARM64 + GHES self-hosted support, v2.22.1 fixes security-rules init and GHES connectivity in block mode. All uses are audit-mode; no behavior change on ubuntu runners. SHA `ccd8616d…`. |
| actions/upload-artifact | v7.0.1 -> v7.0.2 | adopted | `@actions/artifact` 6.3.1: download retries honor HTTP 429 `Retry-After` headers. SHA `cf430e03…`. |
| actions/download-artifact | v8.0.1 -> v8.0.2 | adopted | Same `@actions/artifact` 6.3.1 429-retry fix plus README updates. SHA `9000827c…`. |
| OSS CAD Suite | 2026-10-03 -> 2026-10-07 | adopted | Newest dated release with the linux-x64 asset published; sha256 computed from the downloaded tarball (`f9dcfd79…`). Vendored `python2.7`/`python3.11` site-packages still ship `Flask` 2.1.2, `Werkzeug` 2.3.7, `pip` 19.2.3 and `setuptools` 41.2.0/65.5.0, so all six `.trivyignore` CVE waivers stay; the publish-gate Trivy scan re-verifies on the next image build. |
| OSS CAD Suite | 2026-10-07 -> 2026-10-12 | adopted | Newest dated release (verified 2026-10-12) with the linux-x64 asset; sha256 `2eb5c50c…` computed from the downloaded tarball. The six vendored-interpreter `.trivyignore` waivers stay; re-verified by the publish-gate Trivy scan. Same gate run also surfaced `/usr/bin/pebble` Go-stdlib HIGHs — waived to 2027-01-12 (unfixable until Ubuntu rebuilds; see operations.md). |
| Python floor | pyproject `>=3.12`, ci.yml 3.12/3.13 legs | deferred | 3.12/3.13 remain the supported floor; 3.14+ is exercised by the canary legs. New `python-version` deferral records, review_by 2027-01-08. |
| mcp | stays `>=1.29,<2` | deferred | `fastmcp<4` constraint in openhands-sdk 1.54.0 still caps `mcp<2.0`; deferral in force until 2027-04-01. |
| uv 0.13.0, NVC r1.23.0, ubuntu 26.04, actionlint v1.7.12, zizmor 1.30.1, trivy v0.75.0, lynis 3.1.7 | — | no-op | Report rows all `up to date`; nothing to change. |

The scheduled workflow writes its Markdown and JSON reports under the runner's
temporary directory, adds the report and run URL to the step summary, and
exposes outdated and unknown counts. Fetch failures are reported as unknown;
the tracking issue is only created or kept open while either count is
nonzero; a clean run edits/closes an existing issue and otherwise writes
just the step summary. Dependabot groups
GitHub Actions updates and applies a seven-day cooldown to Actions and Docker
updates.

## Decisions — 2026-10-18 round (SDK 1.55.1; OSS CAD Suite 2026-10-18 deferred)

sdk `==1.54.0` -> `==1.55.1` (sdk + tools), uv `==0.13.0` -> `==0.13.1`,
zizmor `1.30.1` -> `1.31.1`, trivy `v0.75.0` -> `v0.76.0`, codeql-action
v4.38.3 -> v4.39.0. Full changelog review:
[SDK v1.55.1 feature evaluation](research/sdk-v1.55.1-feature-evaluation.md).
Deferrals unchanged (mcp 2.x, Python 3.15 default, Tauri 3.0.0-alpha where
applicable); reasons refreshed to cite SDK 1.55.1.

OSS CAD Suite `2026-10-18` downloaded and sha256-verified, but its `share/yosys/plugins/ghdl.so` cannot load under the bundled yosys (`undefined symbol: _ZN5Yosys5RTLIL6Module6derive` — the same upstream ABI-break class as ghdl-yosys-plugin#229), so the pin stays at `2026-10-12` and the bump is deferred to a fixed nightly. The six vendored-interpreter `.trivyignore` waivers stay.

## Decisions — 2026-10-29 round (SDK 1.59.0; NVC r1.23.1)

sdk `==1.55.1` -> `==1.59.0` (sdk + tools), uv `==0.13.1` -> `==0.13.6`,
pytest `9.1.1` -> `9.2.0`, ruff `0.17.x` -> `0.17.3` (lock), trivy
`v0.76.0` -> `v0.76.1`, codeql-action v4.39.0 -> v4.39.1, harden-runner
v2.22.1 -> v2.22.3, setup-uv v10.3.0 -> v10.3.3, docker/login-action
v4.6.0 -> v4.7.0. Full changelog review:
[SDK v1.59.0 feature evaluation](research/sdk-v1.59.0-feature-evaluation.md).
Deferrals unchanged (mcp 2.x, Python 3.15 default); the mcp deferral
reason now cites SDK 1.59.0.

NVC `1.23.0` -> `r1.23.1` (Ubuntu 26.04 deb downloaded and sha256-verified).

OSS CAD Suite: 2026-10-29 was downloaded, sha256-verified and re-tested
for the ghdl.so ABI break that deferred 2026-10-18. The plugin still fails
to load under the bundled yosys in a `ubuntu:26.04` container
(`undefined symbol: _ZN5Yosys7autoidxE`), so the pin stays at `2026-10-12`
and the deferral is renewed with the new evidence (review_by 2027-01-12).
Base image `ubuntu:26.04` digest re-pinned.
