# Validation

The current single-file builder pins OMP 18.15.0 and Bun 1.4.4 with the complete
production dependency tree. Portable adds Python, trafilatura, and a native
browser. Full and model payloads are not implemented. The Nix flake remains
independently pinned to Lite 18.13.2. Older results below describe earlier builds.

## Independent Lite publication (packaging r6)

The previous combined workflow's push run at `dc2e959` passed all four hosted
Lite targets, but never published: pushes triggered verification only. Its two
failed Linux Portable jobs remained individually red despite the overall green
run. Release publication also waited for the entire mixed matrix.

The release workflow now runs only Lite on main pushes, schedules, and manual
dispatch. Portable has its own downstream workflow, using the successful Lite
run's exact source SHA, release ID/tag, and hashed dependency locks. Publication
and artifact validation are separate commands: Lite publishes a complete set;
Portable can only append validated target-specific files, never clobber assets.
The optional handoff is recorded and uploaded after publication; handoff errors
do not change Lite's successful result. Revision r6 leaves older drafts alone.

Local verification of this split:

- All three workflows passed actionlint with ShellCheck.
- All 36 Python tests passed with Apple's compiler/linker selected. One
  Bun-on-PATH check skipped there and passed in the targeted 11-test run.
  The initial full-suite attempt hit the local non-Apple linker, not a test
  assertion; selecting `/usr/bin/clang` resolved it without source changes.
- A throwaway act probe using the Portable workflow's actual step conditions
  injected build exit 42: publication was skipped and the job succeeded, which
  is the intended best-effort behavior. Portable handles build, append, and
  handoff failures at the step level and lists them in its summary without
  failing the workflow. A Lite probe retained the actual publish
  dependency/condition: build exit 42 failed the run and publication did not
  execute.
- The publication CLI validated the real macOS ARM64 Lite binary, manifest,
  report, and checksum in an isolated one-target dry run with no Portable lock.
- Regression coverage rejects bad Lite artifacts before remote writes, invalid
  Portable artifacts, changed lock/source/tag handoffs, wrong destination
  releases, and missing Lite assets. Portable reruns preserve identical files
  and reject replacements. Lite uploads exclude Portable even when present.

No push, workflow dispatch, or release write was performed during implementation.
Hosted workflow_run delivery and notification behavior require deployment to
GitHub; the local probes do not establish those hosted results.

## Lite runtime recovery and optional Portable failures

The recurring October 28 release failure was reproduced in hosted logs: OMP
18.13.3 and later require Bun >=1.4.4, while the builder bundled 1.3.14. Release
preparation now reads the published engine range, retains a compatible runtime,
or locks a compatible stable Bun for all four targets after npm integrity checks.
Bun 1.4.4 lock generation must omit `--production`; frozen installation still
uses it. Actual local preparation generated the shared OMP 18.15.0 lock.

On native macOS ARM64, the finished Lite executable passed all 24 strict offline
checks, including config writes, profiles, update interception, the private shim,
RPC shell execution, and a symlinked extension sharing the host registry. All 32
Python tests and eight Rust tests passed, along with Clippy and Rust formatting.
The actual Linux ARM64 verification workflow passed under act 0.2.70 using a
local Ubuntu 24.04 runner: Rust checks, build, all 24 strict offline checks, and
the Python suite (one Bun-on-PATH semver test skipped; it passed on macOS).
The workflow now installs the archive tests' zstandard dependency in a venv.
The macOS x64 Lite build also passed all 24 strict offline checks under Rosetta
using an x64 Python and x64 Bun. This is translated execution, not native Intel
hosted-runner verification. A repeated live release preparation retained Bun
1.4.4 and reproduced the identical dependency-lock SHA-256.
Linux x64 compiled and packaged successfully in an emulated Ubuntu 24.04
container, but the mandatory seccomp guard could not be installed under the
local x64 emulator. The strict smoke run therefore failed before executing OMP;
its artifact remains an unverified candidate, not a shippable `dist` binary.
Separate Docker `--network none` checks passed version, config reads/writes,
update interception, and RPC state/shell execution. The placeholder API key was
never sent. No network guard or smoke requirement was relaxed.

Publication regressions cover missing binaries/reports, malformed metadata,
failed smoke reports, bad checksums, missing Portable locks, and resumed drafts.
Portable build, append, and handoff failures are tolerated at the step level and
listed in its summary; the equivalent Lite defects reject publication. A
Portable run appends only to the packaging revision its tree declares, because a
release that predates a pin repair otherwise reinstalls the same rotted lock
from its retained handoff on every Lite run.
Runtime regressions also reject corrupt downloaded archives without changing the
pin. Ubuntu runtime pins must stay on the immutable snapshot host; a rotted lock
is rejected before the download-heavy build, with the revision bump that repairs
it in the error. The real macOS ARM64 artifact passed the publication validator.
All 16 release/runtime regressions and both workflows' actionlint checks
passed.

An injected Portable-only failure probe exposed act 0.2.70's lack of effective
job-level `continue-on-error` handling: it returns failure even for an optional
job. GitHub's documented semantics and an existing successful hosted release
with failed Portable jobs establish the intended workflow behavior; notification
delivery itself cannot be verified locally. No remote writes were performed.

## Unpacked Lite Nix package

The flake pins Lite 18.13.2, packaging r5. On Apple silicon macOS, the Nix
package built and passed its version check, upstream `--smoke-test`, archive
regressions, and a native Sharp PNG encode/decode round-trip. Separate checks
with Internet access blocked covered configuration writes, profiles, update
interception, RPC shell execution, and a symlinked extension with nested SDK
imports sharing the live host registry. The interactive setup screen rendered
in a real PTY. No portable extraction cache was created by the Nix launcher.

A same-release macOS comparison measured 10.528 seconds for the single-file cold
launch and 0.776 seconds cached, versus 3.202 seconds for the first unpacked Nix
launch and 0.066 seconds cached. These are individual local observations, not
performance guarantees or thresholds.

Linux ARM64 (native) and Linux x64 (emulated on ARM64) built in local Docker
and passed archive regressions, version, upstream startup smoke checks, and the
native Sharp PNG round-trip. ELF fixups resolved every native dependency.
Both also passed isolated `nix profile add` installs, configuration writes,
update interception, decoded-pixel checks, and reading the PNG through OMP's
actual `read` command. All four flake outputs evaluated.
The bundled musl Sharp packages are excluded on Linux so autoPatchelf cannot
bind the glibc Sharp addon to the wrong libvips. Intel macOS execution remains
unverified.

The first Linux x64 install failed in the Sharp check because Nixpkgs' default
patchelf 0.15.2 corrupted libvips when growing its RPATH: `.init` and `.plt`
moved, but `DT_INIT` still pointed to offset `0x25c`, matching the reported crash
address. The flake now uses `patchelfUnstable` (0.18.0 snapshot, pinned by the
existing Nixpkgs lock), which preserves those code sections. Both corrected
Linux builds passed the unchanged image check; neither Bun nor Sharp was
replaced, and no check was disabled.

## Startup performance and regression review

Packaging revision 4 was not acceptable: the complete package tree exposed a
per-file disk flush and unbuffered manifest parsing, and a roughly 145-second
local cold start was allowed through by raising the smoke timeout. A user then
reported extraction lasting more than five minutes on Linux. A functional pass
did not establish usable startup performance.

The corrected launcher removes per-file flushes, buffers manifest parsing,
reuses the verified manifest, copies through one 128 KiB buffer, and enables
CPU-dispatched SHA-256 acceleration. Four bounded workers overlap independent
file checks. Every payload and extracted-file checksum remains checked on every launch.
The cache does not promise full power-loss durability; corrupt caches fail closed.

For future packaging, extraction, or startup changes, measure the current finished
executable before editing, then repeat after the change on the same machine with
comparable conditions. Include fresh-HOME extraction, repeated cached launches,
and the private shim using the real payload. Record both results and exercise
the affected user-facing behavior; small fixtures are not performance evidence.

Investigate and fix material regressions before declaring completion. Do not
increase timeouts, weaken integrity checks, or treat functional success as proof
of acceptable performance. An unavoidable tradeoff requires an explanation of
the user impact and explicit agreement before it is accepted.

`scripts/smoke.py` prints startup measurements and build reports retain them for
review. There are no fixed performance cutoffs or timing-based publication
rejections. Existing command timeouts remain safeguards against hung smoke
checks, not app runtime limits or substitutes for before-and-after review.
Shippable means the requested behavior works, existing compatibility and recovery
checks pass, and no material performance regression is silently accepted.

On local macOS ARM64, the final Lite artifact measured 11.111 seconds cold,
0.732/0.715/0.638 seconds cached, and 0.853 seconds for the private shim. All 24
offline checks, 23 lifecycle/platform tests, 8 Rust tests, Clippy, and formatting
passed. These are observations on the measured machine, not shipping thresholds
or guarantees for every filesystem.
Linux ARM64 Lite, built and run in a local Ubuntu 24.04 container, measured
3.677 seconds cold and 0.390/0.373/0.375 seconds cached. Its private shim took
0.249 seconds; all 24 strict offline checks and 23 lifecycle/platform tests passed.
Linux amd64 and Intel macOS performance still require native hosted verification.
The final macOS ARM64 Portable artifact measured 22.006 seconds cold,
1.180/1.166/1.129 seconds cached, and 0.910 seconds for the private shim. Its 29
strict offline checks passed, including Python, HTML extraction, Chromium,
extension imports, and explicit browser override preservation.

## Extension runtime verification

The macOS ARM64 Lite artifact passed 20 strict offline smoke checks, including
a symlinked extension with nested SDK imports, wildcard TUI imports, and access
to the live host registry. All 22 lifecycle/platform tests passed after adapting
the launcher fixtures to the source-entry contract. The final Portable artifact
passed 25 strict offline checks, including Python, HTML extraction, Chromium,
and extension imports.

The actual `side.ts` and `session-injector.ts` extensions ran against the packaged
runtime on macOS ARM64 and Linux amd64. A scripted offline provider triggered
the real `fork_task` tool; its child inherited the conversation, called `yield`,
and delivered its result back to the parent. Linux used an Ubuntu 24.04 amd64
container with networking disabled. This Linux check exercised the runtime,
not a finished Linux self-extracting artifact.

All three reported extensions loaded together on macOS ARM64 and Linux amd64,
including `model-ladder` and its SQLite state under an isolated HOME. The finished
macOS Lite artifact also passed the real fork/yield scenario and started an agent
through `/side`. No paid model requests were used. Intel macOS and Linux ARM64
execution of this packaging change has not been verified locally.

Clippy and Python syntax checks passed. Workflow syntax passed with ShellCheck
disabled; the normal run reports existing SC2193 warnings for matrix expressions
in both workflows. Throwaway publication fixtures accepted the complete Lite
set and rejected a stale production dependency lock without remote writes.

## Hosted Lite builds and publication

All four native Lite targets passed GitHub verification and release:

- [Four-platform verification](https://github.com/nikvdp/omp-portable/actions/runs/35490959363).
- [Build and publication](https://github.com/nikvdp/omp-portable/actions/runs/35490966175).
- [Published Lite 18.2.6 release](https://github.com/nikvdp/omp-portable/releases/tag/omp-v18.2.6).

The Mac packaging fix disables temporary-path-dependent linker UUIDs. The
corruption test changes the actual embedded payload and re-signs the Mac fixture
so it exercises the distribution's digest check. All 22 lifecycle/platform tests
passed on the hosted platforms. The published release now contains four
executables and four SHA-256 files; its build reports and manifests were removed.

## Hosted combined release

The [eight-build release workflow](https://github.com/nikvdp/omp-portable/actions/runs/35500466819)
passed for Lite and Portable on Linux ARM64/x64 and macOS ARM64/x64.
It published [OMP 18.2.6 packaging revision 2](https://github.com/nikvdp/omp-portable/releases/tag/omp-v18.2.6-r2)
from commit `6c44c349a2acac1b80f82e9994d2f54f9a3a722c`.
All 16 assets were uploaded: eight executables and eight SHA-256 files, with no
build reports or manifests. Each downloaded checksum matched GitHub's digest of
the corresponding executable.

The hosted Linux fix puts smoke state under a short private directory in `/tmp`.
Long checkout-relative temporary paths exceeded Chromium's Unix socket pathname
limit. Network guards and browser protocol assertions were unchanged.

After all eight builds passed, account billing blocked the publisher from
starting. Making the repository public allowed the publisher-only rerun to
complete using the existing verified artifacts and the workflow's own token.

## Local Portable verification

Portable was built and exercised on macOS ARM64 and Linux ARM64:

- Rust formatting, Clippy with warnings denied, and eight Rust tests passed.
- All 22 existing Python lifecycle/platform tests passed on both hosts.
- Each Portable artifact passed 24 strict offline checks. These cover the existing
  OMP commands, profiles, config writes, update protection, private shim, and RPC
  execution, plus bundled Python, HTML extraction, browser JavaScript rendering,
  browser-path selection, and preservation of an explicit browser override.
- The Mac build verified the finished ad-hoc signature. The browser smoke command
  uses a separate profile and Puppeteer's automation settings, including no
  first-run setup, background networking, or real keychain access.
- The Linux preparation/build/upload jobs passed under `act` on a native ARM64
  Docker engine. The local runner image used Ubuntu 24.04 and Rust 1.98.1.
  Publication was disabled. The uploaded executable and internal sidecars were
  recovered locally, and the executable's SHA-256 matched its build report.

Every build smoke run proves its network guard is active before testing OMP.
Linux denies Internet socket creation with seccomp; macOS uses `sandbox-exec`.
Fresh HOME and an empty host-tool PATH prevent use of installed Python or browsers.

### Minimal Linux host

The recovered Linux Portable executable also ran in an unmodified `ubuntu:24.04`
ARM64 container with `--network none`. No packages were installed in that
container, and the check first confirmed that Python, Chromium, and trafilatura
were absent from PATH. The executable then:

1. Extracted and launched official OMP.
2. Ran bundled Python with working SQLite and SSL modules.
3. Extracted a local HTML article through bundled trafilatura.
4. Rendered JavaScript through bundled headless Chromium.
5. Answered a DevTools protocol request through the native launcher's inherited
   pipes, the transport OMP uses for browser control.

The minimal image emits desktop DBus/GSettings diagnostics; the headless rendering
and protocol checks passed. This verifies the Ubuntu 24.04 headless runtime, not a
complete desktop session or arbitrary Linux distribution compatibility.

The Linux runtime lock includes packages already installed on a typical build
runner: it was resolved against an empty dpkg state. The builder stages shared
libraries, fonts, and copyright notices without installing the packages. glibc
libraries are excluded from the browser search path to keep the host loader and
C runtime paired.

## Release gates and remaining verification

`actionlint` passed both workflows. Throwaway publication checks verified the
binary/checksum-only public asset list and that internal reports and manifests
remain required. Missing artifacts, failed smoke reports, and mismatched
checksums reject publication. Fixture checks are not evidence of native
execution on additional platforms.

The hourly workflow is active on the default branch at minute 49. Its actual
discovery code recognized the live complete release and emitted `needed=false`,
preventing duplicate builds. A synthetic next-version check selected a new
upstream tag and updated all four asset pins; changed integration source bytes
correctly stopped preparation without modifying the lock. These checks verify
discovery behavior, not a future upstream build. A clock-triggered scheduled run
had not yet been observed when this evidence was recorded.

Full, Windows, musl, signing identities/notarization, and a full dependency license
audit remain outside the implemented scope.
Lite retains upstream's on-demand optional downloads; successful optional downloads
were not tested here.

## Restricted-host config writes

Some Linux sandboxes deny the abstract Unix socket upstream uses for config-write
locks. Normal smoke mode records this limitation only when the same packaged OMP
runtime reproduces the error without the launcher. `--strict-host` rejects it.
The native Mac and local ARM64 workflow checks used strict mode; no config-write
failure was waived.
