## SBOM attestations

The image publish workflow generates and attests a package-level SPDX-2.3 SBOM
for the published digest with predicate type
`https://spdx.dev/Document/v2.3`, and records its URL as `sbom_attestation`.
File entries and relationships involving files are omitted to stay below the
16 MiB attestation limit. The full Syft SBOM is attached to the workflow run
as an artifact retained for 90 days.
Locked-image checks verify the attestation when present and warn when absent.
# fpga-tools image

`fpga-tools.Dockerfile` bundles every tool the gates call on Ubuntu 26.04
(see `THIRD_PARTY_NOTICES.md` and ADR-0002). Build and smoke-test it with:

```bash
docker build -f docker/fpga-tools.Dockerfile -t fpga-tools:dev .
docker run --rm --network none fpga-tools:dev python -m fpga doctor
```

Installed releases use the digest verified from their GitHub Release assets.
The developer override is `FPGA_TOOLS_IMAGE`. In a development checkout the
launcher uses `plugins/fpga/tools-image.json` or the `fpga_tools` entry of
`docker/image-digests.json`.
`.github/workflows/publish-fpga-images.yml` publishes a commit-specific
`${sha}-tools` candidate and attests it only after passing all gates.
The approved `release.yml` job promotes the verified digest to the release
version and `latest`. The build runs
the ULX3S example's full gates offline as a smoke test. External HDL such as
Colibri is not in the image; fetch it into the workspace with
`scripts/fetch_hdl_libraries.py` before running the gates.

Locked-image checks still verify development lock attestations against this
repository's publisher workflow when present. Published plugins verify the
per-version metadata bundle against the release workflow before using the
image.
