# MuMacros v0.5b

MuMacros is a Windows-oriented desktop macro recorder, editor, and playback tool. Version 0.5b adds a GitHub Releases update checker, a Nuitka Windows build, an Inno Setup installer, and removes the `winotify` dependency. Windows notifications now use a native Shell_NotifyIcon balloon where supported.

## Run and test from source

Use 64-bit CPython 3.10 or newer on Windows. From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Run the full regression suite with `python -m pytest -q` or `python tests/tester.py`.

PySide6 provides the desktop interface. `pynput` captures global keyboard and mouse events and remains available as an alternative sender. PyDirectInput is the default sender and uses DirectInput-compatible desktop input injection. PyDirectInput is Windows-only and is imported only when selected. The backend maps stored virtual-key identifiers to physical key names, releases held inputs at the end of playback, and uses Windows `SendInput` for wheel scrolling and extended mouse buttons.

NumPy and OpenCV are installed for image-template matching and screenshot encoding. OpenCV is imported lazily when a template-search or screenshot action executes. Windows per-monitor DPI awareness is configured before the Qt window is created. pywin32 is used for window enumeration, foregrounding, closing, and GDI capture. Sound playback uses pygame. The Windows notification action no longer requires winotify; it uses the Windows notification-area API through ctypes and is best-effort.

Desktop input injection is subject to Windows User Interface Privilege Isolation (UIPI). Windows may reject injected events when MuMacros runs at a lower integrity level than the target application. Run MuMacros at the same or higher privilege level as the target when necessary. Foreground activation can also be denied by Windows focus-stealing policy.

## Update checker and GitHub Releases

The updater is manual and user-initiated. Open **Settings → Check for updates**. It checks public GitHub Releases in the repository configured in `update_config.json`. It does not silently replace files or start an installer. When a newer version is available, the app can open the release page or download the configured installer. Downloaded installers are written only after their SHA-256 digest has been verified using the digest exposed by GitHub's Releases API or a `SHA256SUMS.txt` file attached to the same release.

### One-time GitHub setup

Create a public GitHub repository for MuMacros and push the project source to it. Then edit `update_config.json` before building a release:

```json
{
  "github_repository": "YOUR_ACCOUNT/MuMacros",
  "include_prereleases": true,
  "installer_asset": "MuMacros-Setup.exe",
  "request_timeout": 10
}
```

The repository must be public because the updater currently uses the unauthenticated public GitHub API. `include_prereleases` controls whether GitHub pre-releases are considered. `installer_asset` must match the generated installer filename exactly. You can override the repository at runtime by setting the `MUMACROS_GITHUB_REPOSITORY` environment variable.

Commit and push the project, then tag the version that is in `src/mumacros/version.py`:

```powershell
git add .
git commit -m "Prepare MuMacros v0.5b"
git push origin main
git tag v0.5b
git push origin v0.5b
```

The workflow in `.github/workflows/release.yml` runs only when a `v*` tag is pushed. It first verifies that the tag exactly matches `CURRENT_VERSION` (for example, tag `v0.5b` for source version `0.5b`), then installs dependencies and Inno Setup, runs tests, compiles the app with Nuitka, creates a portable ZIP and `MuMacros-Setup.exe`, generates `SHA256SUMS.txt`, and attaches the files to a GitHub Release. Beta tags such as `v0.5b` are marked as pre-releases. For a later release, update `CURRENT_VERSION` in `src/mumacros/version.py` and the PEP 440 version in `pyproject.toml`, commit, create a matching tag (for example `v0.6`), and push it.

After the first release, the installed app can check the public feed. The updater chooses the highest parseable published tag (including beta/alpha/RC versions when enabled). It does not install automatically: close MuMacros and run the verified installer yourself. Inno Setup installs per-user under `%LOCALAPPDATA%\Programs\MuMacros` by default, so administrator rights are not required. The installer preserves user-created macros/settings during upgrades; it does not bundle your local launch settings or macro library into a release.

For a private repository, a GitHub token and authenticated API support would be required. Do not embed a personal access token in the shipped app. Keep release repositories public or add a server-side release proxy if private distribution is necessary.

### Easier manual alternative

You can skip the updater setup entirely and publish the installer on a GitHub Release page for users to download manually. That is the simplest reliable first release. The in-app checker becomes useful once `update_config.json` points at the public repository and each release includes `MuMacros-Setup.exe` plus `SHA256SUMS.txt`.

## Build a Windows executable and installer

Builds must be performed on Windows. The repository includes `build/build_windows.ps1`, `build/requirements-build.txt`, and `build/installer.iss`.

Install **Inno Setup 6** (for example, `winget install --id JRSoftware.InnoSetup -e -s winget -i`), open PowerShell in the project directory, and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r build/requirements-build.txt
.\build\build_windows.ps1
```

Nuitka needs a C compiler. It can use an installed Visual Studio C++ toolchain or offer to download its supported MinGW64 toolchain on the first build. Accept the compiler download prompt when using the automatic route.

The build script runs the tests, invokes Nuitka in standalone mode with its PySide6 plugin, and packages the compiled application. It produces:

- `build/artifacts/MuMacros-Setup.exe` — per-user Windows installer for Windows 10/11 x64.
- `build/artifacts/MuMacros-v0.5b-portable.zip` — portable standalone distribution.
- `build/artifacts/SHA256SUMS.txt` — SHA-256 checksums used by the updater.

To compile without running tests during an already-verified local iteration, use `-SkipTests`. To skip Inno Setup packaging and produce the portable ZIP only, use `-SkipInstaller`.

### Why Nuitka, and what it does not do

Nuitka translates Python modules into C-level code and compiles that code into native binaries, but it still uses CPython runtime components and existing extension modules. It is not a full rewrite of MuMacros or its dependencies into standalone hand-written C. OpenCV, NumPy, Qt, and Windows APIs already do most heavy numerical/OS work in native code, so do not expect a large playback-speed gain solely from compiling the UI/controller layer. Benchmark representative recording/playback workloads before deciding whether the extra build complexity is worthwhile.

The provided release build uses **standalone** mode first. Nuitka's standalone output is a directory containing the executable and required libraries; Inno Setup packages that directory into a familiar installer. This is generally easier to debug and update than onefile. Nuitka onefile mode is an option later, but it extracts its payload at launch and changes how bundled data paths should be handled. Confirm standalone behavior on a clean Windows 10/11 virtual machine before experimenting with onefile.

## Code signing and SmartScreen

The included GitHub Actions workflow currently produces **unsigned** artifacts. The local build script can sign both `MuMacros.exe` and `MuMacros-Setup.exe` when a code-signing certificate with an accessible private key is installed in the current user's Windows certificate store (`Cert:\CurrentUser\My`). `signtool.exe` from the Windows SDK must be available on `PATH`.

To sign a local build, install your certificate using its provider's instructions, then inspect the certificate store:

```powershell
Get-ChildItem Cert:\CurrentUser\My | Format-Table Subject, Thumbprint, NotAfter, HasPrivateKey
$env:MUMACROS_SIGN_CERT_THUMBPRINT = "YOUR_CERTIFICATE_THUMBPRINT"
.\build\build_windows.ps1
Remove-Item Env:\MUMACROS_SIGN_CERT_THUMBPRINT
```

The build script signs the application executable before packaging and signs the installer after Inno Setup creates it. It applies SHA-256 file digests and a DigiCert timestamp. Do not put a `.pfx`, private key, certificate password, or token in source control. The current GitHub Actions workflow does not import signing credentials or configure a cloud signing provider; GitHub releases made by that workflow will remain unsigned until you add a protected CI signing integration or sign artifacts in a trusted Windows release environment.

For public Windows distribution, these are the practical options:

- **Microsoft Store/MSIX:** Microsoft re-signs accepted MSIX packages. This is the least operational work for users and avoids SmartScreen download warnings for Store-distributed apps, but requires Store submission and MSIX packaging. If submitting an EXE installer to the Store instead, the publisher still has to sign it.
- **Microsoft Artifact Signing (formerly Trusted Signing):** Microsoft's managed signing service is designed for CI pipelines. Current Microsoft documentation lists organizational availability in the US, Canada, EU, and UK; individual availability is currently listed for the US and Canada. The Basic plan is listed at about USD $9.99/month, subject to current terms and billing. For an individual publisher based in the EU, this is currently not the obvious route; an eligible EU organization can consider it.
- **Traditional OV code-signing certificate:** buy from a trusted certificate authority. Microsoft lists typical OV pricing around USD $150–300/year, but prices vary. OV private keys must be held on an HSM or hardware token under current CA/Browser Forum requirements. The included `sign.ps1` script supports a certificate available in the Windows certificate store; check that your token/vendor exposes it there and that SignTool can access the private key.
- **SignPath Foundation:** a possible route for qualifying open-source projects; acceptance and eligibility are subject to its program rules.
- **Self-signed certificate:** suitable only for local testing or managed networks where you deploy trust for the certificate. It is not suitable for ordinary public downloads.

A valid signature identifies the publisher; it does **not** guarantee that a new application will avoid every SmartScreen warning. SmartScreen evaluates both publisher and file-hash reputation, so first releases can still show warnings while reputation builds. EV certificates no longer bypass this process by default; do not pay an EV premium solely to suppress first-run SmartScreen prompts. Keep the same signing identity across releases and never modify a signed binary after signing it.

## Recording and playback

Lossless sampling is the default. It records every keyboard transition, mouse-button transition, scroll callback, and mouse-move callback delivered by the input listener, including repeated key-down callbacks. Balanced and Reduced modes coalesce mouse movement only; they never filter keyboard, button, or scroll events. Balanced uses an 8 ms / 2 px threshold, while Reduced uses 25 ms / 5 px. The selected mode takes effect when the next recording begins.

Action timestamps are monotonic offsets in seconds. Playback sorts by timestamp and preserves original order for equal timestamps. Wait actions extend the remaining timeline. Playback supports finite or infinite looping, cancellation, and best-effort release of held keyboard and mouse inputs after completion or failure. The pynput hooks guard callback exceptions and a watchdog restarts a hook if it unexpectedly stops.

## Actions

Every action has a `type`, a `time`, and structured `data`. Current actions include keyboard press/release, mouse movement/button/scroll, wait, open directory, launch file, play sound, Windows notification, image-template search, run another macro, run script, activate window, close window, and screenshot.

`Run script` takes a `.py` file path and launches it in a separate Python process without blocking macro playback. Its standard input and output streams are detached from the macro process. The script runs with its containing directory as the working directory.

`Activate window` and `Close window` accept either a numeric HWND or a visible window title. Title lookup prefers an exact case-insensitive match and accepts a partial match only when it identifies one unambiguous window. Activate uses the existing foreground-window helper. Close posts a graceful `WM_CLOSE` request; it does not forcibly terminate a process.

`Screenshot` captures the current screen or selected target window only when the action is reached. With an empty output-directory path, files are saved under `<project>/screenshots/`; a supplied path overrides that directory. Filenames are allocated sequentially as `s_1`, `s_2`, and so on. The format is `png` by default, with `jpg` also supported. Screenshots use the existing on-demand GDI frame provider; there is no always-on screen capture loop.

Run script, activate window, close window, and screenshot are best-effort actions. Errors such as a missing script, unavailable window, denied foreground change, failed close request, or capture/write failure are logged as warnings and skipped. They do not raise an action error or stop later actions in the macro. Python scripts are arbitrary executable code: only run scripts that you trust.

`Find image template` loads the template and searches either the virtual desktop or selected target window only while that action is running. It supports grayscale/color search, threshold, timeout, refresh interval, optional click in the random match area or at its center, and an optional key press. A timeout without a match is a silent no-op.

## Macro storage

Settings → Macro saving mode selects `mmz` (default), `json`, or `csv`. Settings → Update live controls whether newly recorded actions are appended to the visible action list while recording. Settings → Input sender selects `pydirectinput` (default) or `pynput`. The selected options are persisted in `launch_settings.json`.

`.mmz` is the native binary format. Its header contains a magic signature, format version, flags, uncompressed payload size, and CRC-32 checksum, followed by a zlib DEFLATE stream compressed at level 9. The payload interns repeated strings, uses zig-zag variable-length integers, stores timestamps and floating-point values as exact IEEE-754 binary64, and encodes nested values with compact type tags. The decoder validates the version, checksum, payload size, references, and structure before accepting actions.

JSON macros include a schema version and an actions array. CSV macros use versioned columns with JSON-encoded action payloads. Files are stored in `macros/`; older prototype macro formats are not supported.

## Project structure

```text
main.py                         Application launcher
launch_settings.json            Per-user launch settings (created at runtime)
update_config.json               GitHub repository/update-feed configuration
requirements.txt                 Runtime and test dependencies
pyproject.toml                    Project/package metadata
build/
    build_windows.ps1             Nuitka + Inno Setup build pipeline
    installer.iss                 Windows installer definition
    requirements-build.txt        Build-only dependencies
.github/workflows/release.yml     Tag-triggered GitHub release pipeline
src/mumacros/
    actions/                       Action registry and grouped handlers
    gui/                           Qt windows, dialogs, editor, and theme
    playback/                      Input senders and timeline engine
    platform/                      Windows APIs, capture, DPI, keyboard
    storage/                       MMZ, JSON, CSV persistence
    vision/                        Lazy template matching
    update.py                      GitHub release checking and verified downloads
    config.py                      Launch settings persistence and validation
    models.py                      Canonical macro action model
    recording.py                   Thread-safe timestamped recorder
    version.py                     Application and schema versions
tests/                             Regression suite and tester runner
ui/                                Generated Qt interfaces and resources
resources_rc.py                    Generated Qt resource module
```

## Stability tests

The tests cover model validation, key normalization, lossless recording and sampling, held-input cleanup, exact MMZ round-tripping and corruption detection, repository round-trips, safe macro names, settings persistence, playback ordering/timing/repeats/cancellation, both desktop input backends, target foregrounding, template matching, screenshot naming/encoding, script launching, non-fatal window actions, updater version comparison, GitHub release parsing, and checksum-verified installer downloads. Actual PyDirectInput delivery, GDI capture, application-specific template matching, and window activation/close behavior should be verified on a Windows desktop session.
