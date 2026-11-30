# Third-Party Notices

`fpga-agent` is licensed under the BSD 3-Clause License (see `LICENSE`).
The `fpga-tools` image and the development environment install or invoke
the components below. All are unmodified executables or package-manager
installs run as subprocesses; none is import-linked into `fpga`
(ADR-0002). Nothing in this repository is a vendor (AMD/Xilinx, Intel,
Lattice, Gowin) tool or binary.

| Component | Version pin | License | Use |
|---|---|---|---|
| Ubuntu 26.04 | `ubuntu:26.04@sha256:da6fc2be…` | various | Base image |
| uv | `ghcr.io/astral-sh/uv:0.13.10` | Apache-2.0 / MIT | Python and package manager |
| CPython | 3.14.x via uv | PSF-2.0 | Runtime |
| OSS CAD Suite | release `2026-11-30`, asset `oss-cad-suite-linux-x64-20261130.tgz`, sha256 `854854d1763bfb4bd3bb8af99b6a04c0e9df86cf83f9c66e2616337e6c3130f5` | bundle of the tools below; each keeps its license in `/opt/oss-cad-suite/license` | Toolchain bundle |
| Yosys (+ ABC) | 0.71+34 (suite) | ISC (ABC: BSD-style) | Synthesis |
| GHDL Yosys plugin | suite | GPL-3.0 | VHDL front end for synthesis and formal |
| GHDL | 7.0.0-dev (suite) | GPL-2.0 | Optional VHDL tool |
| nextpnr (ice40, ecp5, himbaechel) | 0.11.1-92 (suite) | ISC | Place and route |
| Project IceStorm | suite | ISC | iCE40 database and `icepack` |
| Project Trellis | suite | ISC | ECP5 database and `ecppack` |
| Apicula | suite | MIT | Gowin database and `gowin_pack` |
| SymbiYosys, yosys-smtbmc | suite | ISC | Formal verification |
| Yices 2 | 2.7.0 (suite) | GPL-3.0 | Default SMT solver |
| Z3 | 4.15.5 (suite) | MIT | Optional SMT solver |
| Boolector | 3.2.4 (suite) | MIT | Optional SMT solver |
| Icarus Verilog | 14.0-dev (suite) | GPL-2.0 | Verilog simulation |
| Verilator | 5.055-dev (suite) | LGPL-3.0 or Artistic-2.0 | Verilog lint and simulation coverage |
| GCC (g++), GNU Make | Ubuntu 26.04 apt | GPL-3.0-or-later (runtime library exception) | Build Verilator coverage models |
| openFPGALoader | 1.2.0 (suite) | Apache-2.0 | Host-only programming |
| NVC | 1.23.1, asset `nvc_1.23.1-1_amd64_ubuntu-26.04.deb`, sha256 `ea4f2b691788deb71c51ad4b850d6512970dd2b9bb73c1826684752d2f6082d5` | GPL-3.0-or-later | VHDL analysis, lint and simulation |
| coverage | `7.18.0` (dev group) | Apache-2.0 | Test coverage measurement |
| pytest-cov | `7.1.0` (dev group) | MIT | Pytest coverage integration |
| pydantic | `>=2` via `uv.lock` | MIT | Contract models |
| mcp | `>=2` via `uv.lock` | MIT | MCP server |
| jsonschema | `>=4` via `uv.lock` | MIT | MCP tool input validation |
| openhands-sdk / openhands-tools | `1.65.0` (sdk-check group) | MIT | Plugin-load verification |

Sources: OSS CAD Suite <https://github.com/YosysHQ/oss-cad-suite-build>
(each tool's upstream revision is recorded in its license file); NVC
<https://github.com/nickg/nvc>. The image records source, release,
checksum and license in `/usr/share/doc/oss-cad-suite/SOURCE` and
`/usr/share/doc/nvc-release/SOURCE`.

## HDL libraries (not redistributed)

| Library | Revision | License | Use |
|---|---|---|---|
| [Colibri](https://gitlab.com/colibri-cern/colibri) (CERN) | `3fa784121ccea86d9e65b2e0dc08d2a3327f5f2f` | CERN-OHL-W-2.0 (some files Apache-2.0 / CC-BY-SA-4.0) | UART in `examples/uart-echo-icebreaker` |
| [Open Logic](https://github.com/open-logic/open-logic) (PSI) | `d9f123aae1c6022288782668067311f9794da0a2` | LGPL-2.1-or-later WITH PSI HDL exception | `olo` VHDL library components |
| [hdl-modules](https://github.com/hdl-modules/hdl-modules) | `8142d3a1d878651811427e609293946e699c5cb7` | BSD-3-Clause | per-module VHDL libraries (`common`, `fifo`, `math`, `bfm`, …) |
| [verilog-axis](https://github.com/alexforencich/verilog-axis) | `48ff7a7e2ef782cf778d47910cf85835c64b1bce` | MIT | AXI-Stream components |
| [verilog-uart](https://github.com/alexforencich/verilog-uart) | `1b867e53af738e4a8bc7c839ca2f1c07f40382dc` | MIT | minimal UART rx/tx |
| [libfpga](https://github.com/libfpga/libfpga) | `a4ef4a3fa4ac1de6aa485baf3efc56f14a6df704` | MIT | uart/spi/i2c/fifo/cdc/arbiter/crc/lfsr/axi4lite |
| [SERV](https://github.com/olofk/serv) | `f200eb2ed7b69ac1c6b8eddd47654522aeee5ce8` | ISC | bit-serial RV32I core (`serv_rf_top`/`serving`) |
| [PicoRV32](https://github.com/YosysHQ/picorv32) | `ef203c2b0a3fb793280f5114941416c425c5b461` | ISC | RV32IMC core (`picorv32`/`picorv32_axi`/`picorv32_wb`) |
| [NEORV32](https://github.com/stnolting/neorv32) | `84743cdbeefccb531f836d66933c8478f1d9bf71` | BSD-3-Clause | VHDL RISC-V MCU SoC (`neorv32_top`) |
| [Hazard3](https://github.com/Wren6991/Hazard3) | `8af992930f71a69b0e06c38734c1094f41a05ca0` | Apache-2.0 | RV32IMACZb core (`hazard3_cpu_1port`/`2port`; also on RP2350) |
| [pythondata-cpu-vexriscv](https://github.com/litex-hub/pythondata-cpu-vexriscv) | `642ecfed1c84460555d6d803d660cc60cfc1ecb6` | MIT | prebuilt VexRiscv variants (select via `files`, e.g. `VexRiscv_Lite.v`) |

These libraries are fetched by `scripts/fetch_hdl_libraries.py` (registry:
`scripts/hdl_libraries.json`) into `third_party/` (gitignored) and
compiled unmodified into their own HDL libraries. `fpga.provenance`
records the license, pinned revision and per-file license evidence in
every gate report.

Obligations when shipping bitstreams or products built from them:

- Colibri: keep notices; publish modifications to Colibri files under
  CERN-OHL-W-2.0.
- Open Logic: the PSI HDL exception explicitly allows distributing
  bitstreams under your own terms; source-level redistribution stays
  LGPL-2.1-or-later.
- hdl-modules, verilog-axis, verilog-uart, libfpga: permissive; keep
  copyright notices.

## Device data

`src/fpga/devices/*.json` are generated by
`scripts/extract_device_profiles.py` from the device databases shipped in
the OSS CAD Suite: Project IceStorm (ISC), Project Trellis (ISC; database
CC0-1.0) and Apicula (MIT).

`plugins/fpga/hooks/scripts/safety_rail.py`, `protect_generated.py` and
the vision/profile hooks are adapted from `VibeBB/firmware-agent`
(BSD-3-Clause, same copyright holder).

## Workflow security lint tools

- zizmor 1.33.1: MIT; downloaded as the pinned PyPI wheel by workflow lint and
  run unmodified against `.github/workflows`.
- actionlint 1.7.12: MIT; downloaded as the pinned release tarball by workflow
  lint and run unmodified against `.github/workflows`.
