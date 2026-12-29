# Toolchain

Everything here is public. Nothing is needed from a private tree.

| Tool | For | From |
|---|---|---|
| `cc`, `make`, `python3` | host tests, generated files | the PC |
| `glslangValidator`, `spirv-opt`, `spirv-val` | GLSL to SPIR-V | glslang 16.2, SPIRV-Tools 2026.1 (Ubuntu packages `glslang-tools`, `spirv-tools`) |
| the PSBC compiler library (`PSBC_DIR`) | SPIR-V to PS5 GPU code, on the PC, through `tools/ngsc` | see below |
| `clang`, `ld.lld`, `llvm-objcopy`, `llvm-readelf`, `llvm-objdump` | the in-game stub and core | LLVM 21 |
| `prospero-clang` (`PS5_PAYLOAD_SDK`) | the loader | ps5-payload-dev SDK v0.50 with [updated startup code for 14.40 and 14.42](#loader-sdk-for-firmware-1440-and-1442) |

## The shader compiler

The compiler is `opengnm-psbc` (Mesa NIR and ACO, MIT) with the PS5 patch of the ps5-opengl SDK 1.0.2
(GPL-3.0-or-later). The SDK pins every source by revision and hash:

| Source | Revision |
|---|---|
| `PS4-OpenGNM/opengnm-psbc` | `a92a1228ea3a64e4be9f0e61c2a65a5aa7ffed92`, then `toolchain/opengnm-psbc-ps5.patch` (sha256 `790d9e2e...`), giving tree `440507d2689bcd6f4e398ed66380edd43ddad0f3` |
| `PS4-OpenGNM/opengnm` | `4b295ca54c82c83acf308d1c646a2dfa9ae57350` |
| `KhronosGroup/SPIRV-Headers` | `0d25db97cb9b8f725e4c95e4553001710e7fc39d` |
| `KhronosGroup/Vulkan-Headers` | `b51f6b865c18fc5b33990d12f75e8dfd672cede6` |

Build, inside a checkout of the SDK (its first home is gone; mirrors exist, for example `darkxex/ps5-opengl`):

```sh
# the four sources above go into third_party/, the patch is applied with `git apply --index`
python3 tools/fetch-sources.py --verify-psbc     # must print: PSBC: exact pinned source tree verified
bash toolchain/build-opengnm-psbc.sh             # needs gcc, g++, python3 with mako
export PSBC_DIR=$PWD/third_party/opengnm-psbc     # holds libpsbc.a and libpsbc/psbc_compile.h
```

The compiler runs on the PC only. No release file of NG contains it.

**Not yet proven:** that code from this PC build runs on a console. Sword's build uses an older state of the same
patch (his `psbc_compile.c` differs from this one in about 300 lines). The first console test of the GPU layer
settles it.

## Loader SDK for firmware 14.40 and 14.42

The SDK startup code checks the console firmware before FGNG starts. The published 1.0.0 loaders
recognize 14.00 and 14.10 in the 14.xx series. The stock v0.50 SDK adds 14.20 and 14.22.
The [14.40 branch](https://github.com/lippdev/ps5-fgng/commit/e7962c27cde983a5ae83bd16e58c027d9733c11b)
already pairs the v0.50 tools with `crt1.o` from
[SDK revision dfcd88c](https://github.com/ps5-payload-dev/sdk/commit/dfcd88c5b30c6afd60a8ee771e46fef23e6a6aa0),
which added 14.42 and retained 14.40. You can reuse an SDK prepared by that branch.

Set `PSBC_DIR` as described above. The loader also needs Python 3, `unzip`, `tar` and GNU Make.
The r2 preview uses LLVM 21.1.8 for the core and LLVM 18.1.8 for the SDK startup object and loader,
with Clang, LLD and the LLVM tools installed for both versions. In a fresh checkout on Ubuntu 26.04,
keep LLVM 21 first on `PATH` and set `LLVM_CONFIG` to the absolute path for LLVM 18.

```sh
export PATH="/usr/lib/llvm-21/bin:$PATH"
export LLVM_CONFIG=/usr/bin/llvm-config-18
make loader-14.42
```

With `PS5_PAYLOAD_SDK` unset, the target prepares a private SDK in `build/ps5-payload-sdk` on first use.
The helper verifies both downloads by SHA-256 and replaces only `target/lib/crt1.o` in the new SDK.
If `PS5_PAYLOAD_SDK` is set, the target checks that installation without modifying it. If it points
to the stock SDK, unset it and run the command again to use the private copy.

The target checks `crt1.o` first, then relinks both loaders even when the selected SDK is older
than a previous build. It runs `make check-release` and checks both unstripped files with `llvm-objdump`.
The MOTION/FSR3 release file is `build/release/ps5-fg-ng.elf`. Its debug counterpart is `build/debug/ps5-fg-ng.elf`.
The check looks for the two firmware comparisons in `__kernel_init`. It works with LLVM 18 and 21.
It does not exercise the console. Run `make test` for the host checks, including both profile registrations,
their Settings and Graphics tabs, and the corresponding patch tables. To regenerate the menu tables for
both profiles, run `make gen-gametab`.

For the full PC test suite after the default build, run `make all PS5_PAYLOAD_SDK=build/ps5-payload-sdk`.
The private SDK works in a checkout with spaces in its path. For a separate SDK or `PSBC_DIR`,
choose a path without spaces.
To keep a private SDK across `make clean`, use `python3 -I tools/prepare_loader_sdk.py /path/to/new-sdk`
and set `PS5_PAYLOAD_SDK` to that directory. The helper refuses to overwrite an existing directory.
