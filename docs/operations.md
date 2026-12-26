# Operations

AgentCanvas with OpenHands SDK 1.66 has a 300-second MCP client deadline.
Run gates or solver jobs expected to take longer through the plugin CLI
from the selected workspace. MCP workers have a 240-second execution budget
so timed-out calls leave time for cleanup before the client deadline.

## AgentCanvas MCP workspace binding

Every MCP tool call requires the absolute path of a workspace registered in
`$HOME/.openhands/workspaces.json` by default. Custom deployments can set
`OH_PERSISTENCE_DIR` in the broker process through operator-controlled
configuration; the bundled MCP configuration does not expand it from
conversation secrets. The registry includes registered projects within the
state's `agent-canvas/workspaces` directory.
The launcher rejects missing, unregistered,
parent and symlink paths. The Docker worker binds only that workspace.
This binding is not authenticated per conversation: the model can name any
registered workspace. Do not register workspaces that this agent must not access.

## Release process

Configure `production` with required reviewers, administrator bypass disabled,
and exactly one deployment policy: the `v*` tag pattern.

1. Check `git ls-remote --exit-code --tags origin refs/tags/vX.Y.Z` returns
   exit status 2 (no matching tag).
2. Run `uv run python scripts/bump_version.py --set X.Y.Z` and merge the
   version update through a PR. Verify a successful image publisher run
   for the tagged commit or an ancestor with unchanged image and gate inputs.
3. Push the unsigned `vX.Y.Z` tag on the verified `main` commit. After CI
   and the tag-based install smoke pass, approve the `production` deployment.
   Publication rechecks the policy and exact digest and refuses any existing
   Release, including drafts. It never creates or moves the Git tag.
4. Install as before from the Git tag. Runtime image metadata and the
   signature bundle are assets of that exact Release. Install a recent
   GitHub CLI (`gh`) on the runtime host; no GitHub login is needed for
   bundle verification. Run `fpga_launcher.py prewarm` online with a CLI that
   supports `gh attestation trusted-root` and
   `gh attestation verify --custom-trusted-root`. Once the pinned image and
   verified metadata are cached locally, the launcher can reverify and run
   offline. See the compatibility boundary below.

Default-branch installs and exact detached version checkouts can use the
checked-in lock while no public Release exists. Installed copies also retain
lock fallback for legacy versions that predate the verifier. Published versions
with a verifier require both assets; partial or invalid metadata fails closed.
In an exact detached version checkout, the signed commit must also match HEAD.
Neither path resolves a mutable `:latest` tag.

After publication, the separate protected promotion job verifies the published
metadata and moves `:latest` only if this tag is still GitHub's latest Release.
If verification or promotion fails, rerun the failed job and approve its
`production` deployment if prompted. Do not rerun successful publication:
it refuses to modify the existing Release. With a recent `gh` and a local
checkout of the published tag, you can also run the same verifier without
changing GitHub or GHCR:

```bash
PYTHONPATH=plugins/fpga/scripts python3 - <<'PY'
import subprocess
from pathlib import Path

from fpga_release_image import IMAGE, resolve

metadata = resolve(Path("plugins/fpga/.plugin/plugin.json"))
commit = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], encoding="utf-8"
).strip()
if metadata.commit != commit:
    raise SystemExit("published metadata does not match the checked-out tag")
print(f"{IMAGE}@{metadata.digest}")
PY
```

Compare the printed digest with the candidate recorded by the release job.
If verification still fails or the digest differs, leave that Release
untouched and publish a fix on a new version tag.

## Launcher-side verification

`FPGA_VERIFY_ATTESTATION` accepts `auto` (the default), `require`, or `off`.
Before pulling a lock-provided image, and on every `prewarm`, the launcher
uses `gh attestation verify` with the lock entry and publisher workflow.
`auto` prints one note and skips for an image override, missing attestation,
missing `gh`, or failed `gh auth status`; once verification starts, failure
or timeout prevents the pull. `require` makes skip conditions errors, while
`off` never verifies an image lock. Ordinary invocations do not re-verify a
locally present lock-provided image. Signed Release metadata is verified
independently of this setting, including when it is read from the offline cache.

## Container hardening

Three layers were adopted after a comparative evaluation of Lynis,
`docker build --check`, Trivy, Grype, Dockle, and hadolint:

- **Dockerfile lint** (`dockerfile-lint` job in `ci.yml`): hadolint
  v2.15.1 via `hadolint-action` v3.5.0 plus `docker build --check`
  (BuildKit built-in). `.hadolint.yaml` allows only docker.io and
  ghcr.io registries and waives DL3008 (exact deb pins rot when archives
  drop them; downloaded tools are already version+sha256 pinned).
- **Image scan on publish** (`publish-fpga-images.yml`): Trivy v0.75.0
  via `trivy-action` v0.36.0 then scans the pushed digest for
  CRITICAL/HIGH fixable vulnerabilities, secrets, and misconfiguration —
  a full JSON report first (always produced, even when the gate fails),
  then the gated SARIF scan (`exit-code 1`) uploaded to code scanning
  (`category: trivy-fpga-tools`). The publisher attests the digest only
  after all gates pass. The Release job publishes the version tag on the image;
  a separate protected job promotes `:latest` after verification. The action is
  SHA-pinned and `version:`
  is explicit — the
  March 2026 Trivy supply-chain compromise made both non-negotiable.
- **Weekly audit** (`container-audit.yml`, Mondays 03:32 UTC): pulls the
  pinned digest from `docker/image-digests.json`, re-scans with a fresh
  vulnerability DB (new CVEs against the frozen image), runs the Docker
  CIS compliance report, runs an informational in-image Lynis 3.1.7
  audit (cloned at tag `3.1.7` then checked out detached at the pinned
  commit `2e99f92265760b73fd6b139868eb8d4116624030`), aggregates
  `container-hardening.json` (artifact), and
  edits/creates a "Container hardening report" issue. The issue closes
  automatically when fixable HIGH/CRITICAL findings reach zero. The
  Lynis Hardening Index is recorded as a trend metric only — its
  denominator shifts with container-skipped tests, so it never gates.
  The CIS aggregator walks `Results` recursively for `MisconfSummary`
  nodes and fails the step when zero checks were evaluated, so dead
  telemetry cannot masquerade as coverage. The plain-CLI CIS scan reuses
  a weekly `actions/cache` Trivy DB (`TRIVY_CACHE_DIR` under
  `$RUNNER_TEMP`).

Not adopted, with reasons: `lynis audit dockerfile` (~6 greps, frozen
since 2018, subset of hadolint, hardening index always 1);
Dockle (v0.4.15 stale; its CIS-derived checks are covered by Trivy's
`--compliance docker-cis` report); Grype (equivalent for the SBOM path,
kept as fallback); checkov (redundant third linter); `cisofy/lynis`
Docker image (does not exist — Lynis runs from a pinned git clone);
non-root USER enforcement and HEALTHCHECK enforcement (CI tools images —
deferred policy decisions).

Changelog evaluation for the adopted pins is in the introducing PR.
Suppressions: `.hadolint.yaml` waivers above; `.trivyignore` holds
time-boxed finding IDs — entries must carry an `exp:` date and a
rationale line here when added.

The uv-managed CPython's bundled `pip` payload (vendored urllib3,
msgpack, setuptools — never invoked; dependencies install via `uv` and
the shipped venv is pip-less) is stripped in the `uv python install`
layer, so the publish gate stays clean without `.trivyignore` waivers.

The first publish-gate run against the pushed digest (2026-10-03)
surfaced 9 HIGH findings — 6 unique CVEs — all inside the
OSS CAD Suite's vendored `python2.7`/`python3.11` site-packages
(`Flask` 2.1.2, `Werkzeug` 2.3.7, `pip` 19.2.3, `setuptools` 41.2.0 and
65.5.0). The pinned release (`OSS_CAD_SUITE_RELEASE=2026-10-07`) still
vendors the same interpreters, so no in-repo upgrade can clear them and
nothing in the image invokes Flask/Werkzeug or the vendored
pip/setuptools; the IDs carry `.trivyignore` waivers expiring 2027-01-03
and are re-verified by the publish-gate Trivy scan on every suite bump
(see `scripts/dependency_update_deferrals.json`).

The 2026-10-12 publish-gate reproduction also surfaced `/usr/bin/pebble`
(Ubuntu archive 2.6.0+ds1-1build1 built with Go 1.26.7) carrying
CVE-2026-78667/78669/97031 — the resolute archive still ships that build,
so the stdlib HIGHs are unfixable until Ubuntu rebuilds against Go
>=1.26.9. Waived to 2027-01-12 (same posture as circuit-agent's identical
binary) and re-verified on each `ubuntu:26.04` base-digest bump.
fpga-tools is the only published image — there is no second image left
unscanned.

The weekly audit runs Lynis as container root (`--user 0`) with the
committed `docker/lynis-container.prf` profile, which skips tests that
are inapplicable inside a container (kernel/systemd/mounts/storage/
network/PAM/accounting are governed by the runtime flags below, not the
image fs). The profile keeps the Hardening Index and suggestion list to
image-actionable items; remaining suggestions are fixed in the
Dockerfile (`UMASK 027` in login.defs) or silenced only with a
documented reason.

`fpga_launcher.py` applies the runtime-hardening flags the container
profile defers to: `--network none`, `--user uid:gid`,
`--cap-drop ALL`, `--security-opt no-new-privileges`. A `--read-only`
root filesystem stays an optional hardening for callers that supply
tmpfs for tools that need scratch space.

### CIS baseline

The Trivy CIS compliance scan reports `DS-0002` (image runs as root) and
`DS-0026` (no `HEALTHCHECK`) on every tools image. Both are waived with
`exp:` entries in `.trivyignore`: these are CI build/tool containers, not
deployed services — workflows that need a non-root UID already run the
image with `docker run --user`, and batch tooling has no health endpoint
to probe. The waivers renew or get re-fixed by Dockerfile changes when
they lapse.

## Local verification

pytest selects subsets directly for a faster local check — `-k <expr>`,
a test path, or `-n 0` to disable the default `-n auto` workers:

```bash
uv run pytest -q tests/test_gates.py
uv run pytest -q -k synth
uv run pytest -q -n 0 tests/test_gates.py::test_loads
```

Run the full `uv run pytest -q` before submitting.

Local `fpga-tools` builds can reuse the CI-warmed registry buildcache; it is
a public `buildcache` tag, so no GHCR login is needed:

```bash
docker buildx build --load \
  -f docker/fpga-tools.Dockerfile -t fpga-tools:local \
  --cache-from type=registry,ref=ghcr.io/vibebb/fpga-tools:buildcache \
  .
```

## CI runner network auditing

Every job in every workflow starts with `step-security/harden-runner` in
audit-only mode (the pinned v2.21.1 step is kept byte-identical across the
family's shared workflows). It observes network egress without blocking
requests; per-run insights are available in the GitHub Actions job
summary.

## Image publish rehearsal

`publish-fpga-images.yml` accepts a `dry_run` dispatch input that rehearses
the publish: the image builds into the local daemon and the Trivy gate,
SBOM chain, measurement, and smoke checks still run against it, but nothing
is pushed or attested, and no SARIF reaches code scanning.

The verify job runs pytest through `scripts/structural_coverage.py run`,
which enforces `[tool.coverage.report] fail_under` (statement+branch) and
the C0, C1, decision, C2, MC/DC and boundary floors in
`[tool.vibebb-coverage]` (see [test-coverage.md](test-coverage.md) and
ADR-0011, which supersedes the ADR-0007 line-coverage gate).

SPDX generation prefers the GHCR registry source, writes temporary data under
the runner's temporary directory, and disables file metadata. The publisher
removes file entries and relationships involving files to produce the
package-level SPDX-2.3 SBOM. A guard reports disk space and the attested SBOM
size after transformation and fails above 16 MiB; the full Syft SBOM is
uploaded as a 90-day workflow-run artifact.

## Scheduled hygiene

`ghcr-tag-retention.yml` runs weekly and deletes orphaned `<sha>-tools`
tags from the fpga-tools package — failed publishes push a per-sha tag
that is never promoted, locked, or attested. A tag is only removed when
it is older than 14 days, its digest is not the one pinned by
`docker/image-digests.json`, and no build-provenance attestation exists
for the digest; `workflow_dispatch` offers a `dry_run` report mode.
CodeQL (python) is analyzed by GitHub's default code-scanning setup in
repository Settings — an in-repo `codeql.yml` must not be added, since
Code Scanning rejects SARIF uploads from advanced configurations while
default setup is enabled.

## Python canary promotion policy

The `3.15` canary leg in `ci.yml` is advisory: step-level
`continue-on-error` converts its failure into a `::warning::` signal so a
forward-incompatible interpreter never blocks the gate chain. Promote it
to a required matrix leg only when all of these hold:

1. The interpreter is a stable release — release candidates and earlier
   pre-releases stay advisory.
2. Every required dependency publishes wheels carrying the new ABI tag.
   The blockers seen so far are `cadquery-ocp-novtk` (no `cp315` wheels)
   and PyO3-based transitive pins such as `fastuuid` via the OpenHands
   SDK. The leg detects the landing itself: it goes green once wheels
   exist.
3. Three consecutive green runs on main — weekly or push-triggered runs
   with no canary `::warning::` in their logs.

Promotion moves `3.15` into the required version list and drops the
`continue-on-error`/`::warning::` reporting step; record the adoption in
`docs/dependency-updates.md` where that file exists, otherwise in this
section. A regression after promotion is handled like any main CI
failure — the leg does not silently revert to advisory.

## Settings-level posture (recorded decisions)

The following live in repository Settings rather than code; they are
intentional for the solo-maintainer bot-merge workflow and are recorded
here so audits do not re-flag them:

- Require CODEOWNERS review for Actions changes. Configure the `production`
  Environment with at least one required reviewer, administrator bypass
  disabled, and only the custom `v*` tag policy.
- The Dependency graph must stay enabled for `dependency-review.yml` to
  evaluate pull requests.

## Dependency update sweep procedure

When sweeping dependencies to latest releases:

1. Refresh `EXPECTED` hashes from the repo's actual canonical files
   (`sha256sum`); never copy a value from another repo.
2. Regenerate every lockfile (`uv.lock` plus language-specific locks).
3. Grep the whole repo for the previous version literals to catch a
   second hardcoded copy outside the checker's covered files.
4. Verify heavyweight pins end-to-end (download the artifact and run it);
   "latest" is not always adoptable (e.g. the OSS CAD 2026-10-18 ghdl.so
   ABI break).
5. Newly fixable Debian CVEs can land between PR CI and the publish
   gate; done means post-merge publish and CI runs are green.

- 2026-10-29: Added a `pull_request` dry-run rehearsal to
  `publish-fpga-images.yml` and `scripts/trivy_gate_triage.py`.
- 2026-11-14: Added `jsonschema>=4` as a runtime dependency.
  `src/fpga/mcp_server.py` uses `Draft202012Validator` to restore the
  mcp 1.x request-layer inputSchema validation that mcp 2.x dropped —
  `call_tool` validates `arguments` against the tool's `input_schema`
  and returns an `Input validation error` `CallToolResult` on failure.
  The checker covers it as a direct PyPI dependency; no checker change
  needed (ADR-0016).
- 2026-11-14: `OSS_CAD_SUITE_RELEASE` 2026-10-12 → 2026-11-12; the
  ghdl-yosys plugin load break that forced the 2026-10-29 deferral is
  fixed upstream, so the deferral entry is removed.
- 2026-11-17: `OSS_CAD_SUITE_RELEASE` 2026-11-12 → 2026-11-16 (asset
  sha256 re-verified by download); ghdl-yosys plugin load re-verified
  in a ubuntu:26.04 container and inside the rebuilt `fpga-tools:dev`
  image. Bundled tool versions now recorded in
  `THIRD_PARTY_NOTICES.md` (Yosys 0.71+34, nextpnr 0.11.1-92,
  Verilator 5.055-dev, openFPGALoader 1.2.0); stale `uv` and `NVC`
  entries corrected to the Dockerfile pins (0.13.8, 1.23.1).

### 2026-11-14 dependency sweep

`openhands-sdk`/`openhands-tools` `==1.59.0` → `==1.62.0`; `mcp`
`>=1.29,<2` → `>=2` (forced — SDK 1.62.0 requires `fastmcp>=4`, whose
slim client extra pins `mcp>=2`); `jsonschema>=4` added (ADR-0016 —
restores the mcp 1.x inputSchema validation mcp 2.x dropped); uv
`0.13.6` → `0.13.8`; ruff → `0.17.5`; pydantic → `2.14.3`; zizmor
`1.32.0`, trivy `0.76.2`; harden-runner v2.22.4; docker/login-action
v4.8.0; codeql-action v4.39.3. `src/fpga/mcp_server.py` migrated to
the mcp 2.x API (`on_list_tools`/`on_call_tool`, snake_case params) and
validates `arguments` against each tool's `input_schema` before
dispatch. `OSS_CAD_SUITE_RELEASE` `2026-10-12` → `2026-11-12` (asset
re-pinned, sha256 verified by download); the prior deferral is lifted —
its ghdl-yosys plugin now loads cleanly under the bundled yosys
(`plugin -i ghdl` verified in a ubuntu:26.04 container; the 2026-10-29
`undefined symbol _ZN5Yosys7autoidxE` break is gone). Full changelog
review: `docs/research/sdk-v1.62.0-feature-evaluation.md`.

CI e2e then surfaced two behavioral changes in the 2026-11-12 suite:

- `gowin_pack` (apycula) now prepends `//CheckSum:`/`//UserCode:` comment
  lines to the ASCII `.fs` bitstream before the 0/1 body. The bitstream
  structure gate (`flow.bitstream_problems`) now skips `//` comment lines
  instead of rejecting them; verified end-to-end on all five examples
  with the pinned suite.
- Verilator 5.055 split branch coverage out of `--coverage-line` into
  `--coverage-branch`; without it `coverage.dat` carries no `t=branch`
  points and if/else misses surface as line-coverage gaps instead.
  `coverage.py` now passes both flags.

### 2026-11-17 dependency sweep

`OSS_CAD_SUITE_RELEASE` `2026-11-12` → `2026-11-16` (asset
`oss-cad-suite-linux-x64-20261116.tgz`, sha256 re-verified by
download). This is the only candidate the checker surfaced; every other
surface (uv pin, PyPI direct/transitive, GitHub Actions SHA pins, uvx
and workflow download pins, Docker ARGs, NVC) already matched upstream.
`THIRD_PARTY_NOTICES.md` version strings refreshed against the
extracted bundle (Yosys 0.71+34, nextpnr 0.11.1-92, Verilator
5.055-dev, Icarus 14.0 s20260301-1123, GHDL 7.0.0-dev, Yices 2.7.0,
Z3 4.15.5, Boolector 3.2.4, openFPGALoader 1.2.0) and the stale `uv`
(0.12.23 → 0.13.8) and `NVC` (1.23.0 → 1.23.1, sha256) entries
corrected to the Dockerfile pins.

Changelog review: the suite is a rolling bundle, so per-tool upstream
changes were reviewed per tool. No behavioral changes affecting the
gates were found between the two releases: Yosys 0.69+158 → 0.71+34
(synth/techmap improvements, no JSON surface change), nextpnr
0.11.1-40 → 0.11.1-92 (place-and-route fixes), Verilator 5.053 →
5.055 (the `--coverage-branch` split already handled in the 2026-11-12
adoption), apycula/gowin_pack unchanged since the `//CheckSum` comment
handling landed. The 2026-10-29 ghdl-yosys ABI break stays fixed —
`plugin -i ghdl` loads cleanly under the bundled Yosys.

Verification: `fpga-tools:dev` rebuilt (in-image `fpga doctor` verdict
pass, ghdl-yosys-plugin ok); all five example contracts pass their full
gate sets inside the image; `pytest -m tools` in the image passes.
Deferrals unchanged: Python minor still deferred (3.15 canary only).

- 2026-11-29: Dependency sweep. sdk/tools `==1.63.1` -> `==1.64.1`, uv `==0.13.9`
  -> `==0.13.10`, zizmor `1.32.0` -> `1.33.1`, codeql-action v4.39.5,
  anchore/sbom-action v0.24.4 where used. Repo-specific updates: OSS CAD Suite 2026-11-20 -> 2026-11-29.
  Full changelog review:
  [SDK v1.64.1 feature evaluation](research/sdk-v1.64.1-feature-evaluation.md).

- 2026-11-30: Dependency sweep. sdk/tools `==1.64.1` -> `==1.65.0`;
  Python lockfiles regenerated with current compatible transitive versions.
  Repo-specific update: OSS CAD Suite 2026-11-29 -> 2026-11-30.

  Verification: exact 2026-11-30 archive downloaded; sha256 matched;
  extracted Yosys/GHDL smoke plus a one-cell VHDL synthesis through
  `plugin -i ghdl` passed.
  Full changelog review:
  [SDK v1.65.0 feature evaluation](research/sdk-v1.65.0-feature-evaluation.md).

- 2026-12-10: Dependency sweep. sdk/tools `==1.66.0` -> `==1.67.0`,
  codeql-action v4.39.5 -> v4.39.6; Python lockfiles regenerated without a
  broad transitive upgrade. Repo-specific update: OSS CAD Suite 2026-12-06 -> 2026-12-09; Ubuntu 27.04 deferred.
  Full changelog review:
  [SDK v1.67.0 feature evaluation](research/sdk-v1.67.0-feature-evaluation.md).

- 2026-12-26: Dependency sweep. mcp `2.3.0` -> `2.4.1`, harden-runner `v2.24.0` -> `v2.24.1`, and Python lockfiles were regenerated with uv 0.14.0, including checker-visible transitive maintenance updates. Heavyweight external artifacts were downloaded and hash-verified before pinning. The dependency checker reports zero non-deferred outdated rows after the sweep. Full changelog review: [dependency sweep 2026-12-26](research/dependency-sweep-2026-12-26.md).
  Repo-specific evaluation: OSS CAD Suite `2026-12-25` was hash-verified but rejected after the tangnano9k gate exposed a vendored ghdl/yosys startup crash; the pin remains `2026-12-17` with a dated deferral.

- 2026-12-18: Dependency sweep. sdk/tools `==1.67.0` -> `==1.73.1`,
  uv `==0.13.13` -> `==0.14.0`, pytest-xdist `3.8.0` -> `3.9.0`,
  ruff `0.17.6` -> `0.17.8`, and codeql-action v4.39.6 -> v4.39.7.
  Python lockfiles were regenerated with uv 0.14.0, including checker-visible
  transitive maintenance updates.
  The dependency checkers now parse uv dry-run update lines from stderr as well
  as stdout because uv 0.14.0 emits those lines on stderr; this keeps the
  transitive-drift surface exhaustive.
  Full shared changelog review:
  [SDK v1.73.1 feature evaluation](research/sdk-v1.73.1-feature-evaluation.md).
  Repo-specific update: OSS CAD Suite `2026-12-09` -> `2026-12-17`. The
  upstream daily release entries publish no changelog and the build repository
  tag comparison contains no commits, so there is no feature list to adopt;
  the exact artifact hash was re-verified and tool flags remain unchanged.
  Compatibility is delegated to the fpga-tools image E2E gates.

2026-12-18 rolling-toolchain deferral: OSS CAD Suite `2026-12-18` was
published after the `2026-12-17` artifact had been hash-verified and passed
the fpga-tools E2E gates in this sweep. The zero-day daily refresh is deferred
only until 2026-12-20 while compatibility evidence is gathered; the deferral is
recorded in `scripts/dependency_update_deferrals.json` rather than hidden.

2026-12-18 publish-gate follow-up: the refreshed Trivy DB reports
CVE-2026-97044/97047/97048/97049/97050/97053 in Ubuntu's `/usr/bin/pebble`
binary (stdlib v1.27.3; fixed upstream in Go 1.27.5). The Ubuntu archive has
not rebuilt pebble with the fixed toolchain, so the IDs are waived to
2027-03-18 and re-verified on the next ubuntu:26.04 base-digest bump.

2026-12-18 publish-cache hardening: the tools-image publish build now passes a
per-run `SECURITY_UPDATE_CACHE_BUSTER` build argument and the Dockerfile uses it
in the final apt security-refresh layer. This preserves cache reuse for heavy
toolchain/dependency layers while preventing a stale cached apt layer from
hiding security fixes that were published after the pinned base digest. Local
builds keep the deterministic `local` default.
