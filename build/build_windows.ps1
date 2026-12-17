[CmdletBinding()]
param(
    [switch]$SkipTests,
    [switch]$SkipInstaller
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $ProjectRoot
try {
    Write-Host 'Installing project dependencies...'
    python -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw 'Failed to upgrade pip.' }
    python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install application dependencies.' }
    python -m pip install -r build/requirements-build.txt
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install build dependencies.' }

    if (-not $SkipTests) {
        Write-Host 'Running regression tests...'
        python -m pytest -q
        if ($LASTEXITCODE -ne 0) { throw 'Regression tests failed.' }
    }

    $Version = python -c "import sys; sys.path.insert(0, 'src'); from mumacros.version import CURRENT_VERSION; print(CURRENT_VERSION)"
    if ($LASTEXITCODE -ne 0 -or -not $Version) { throw 'Unable to read application version.' }

    $DistRoot = Join-Path $ProjectRoot 'build/dist'
    $ArtifactRoot = Join-Path $ProjectRoot 'build/artifacts'
    if (Test-Path $DistRoot) { Remove-Item $DistRoot -Recurse -Force }
    if (Test-Path $ArtifactRoot) { Remove-Item $ArtifactRoot -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $DistRoot, $ArtifactRoot | Out-Null

    Write-Host "Compiling MuMacros v$Version with Nuitka..."
    $env:PYTHONPATH = "$ProjectRoot\src;$ProjectRoot;$env:PYTHONPATH"
    $NuitkaArgs = @(
        '-m', 'nuitka',
        '--assume-yes-for-downloads',
        '--standalone',
        '--enable-plugin=pyside6',
        '--include-qt-plugins=platforms,styles,imageformats,iconengines',
        '--windows-console-mode=disable',
        '--output-dir=build/dist',
        '--output-filename=MuMacros.exe',
        '--include-package=mumacros',
        '--include-module=ui.ui_main',
        '--include-module=ui.ui_settings',
        '--include-module=ui.ui_target',
        '--include-module=resources_rc',
        '--include-package=pynput',
        # pynput selects platform backends through importlib at runtime.
        '--include-module=pynput.keyboard._win32',
        '--include-module=pynput.mouse._win32',
        '--include-module=pynput._util.win32',
        '--include-module=pynput._util.win32_vks',
        '--include-package=pydirectinput',
        '--include-package=cv2',
        '--include-package=numpy',
        '--include-package=certifi',
        '--include-package-data=certifi',
        '--include-module=win32api',
        '--include-module=win32con',
        '--include-module=win32gui',
        '--include-module=win32process',
        '--nofollow-import-to=pytest',
        '--nofollow-import-to=unittest',
        '--include-data-files=update_config.json=update_config.json',
        '--report=build/dist/nuitka-report.xml',
        'main.py'
    )
    & python @NuitkaArgs
    if ($LASTEXITCODE -ne 0) { throw 'Nuitka compilation failed.' }

    $DistDir = Join-Path $DistRoot 'main.dist'
    $Executable = Join-Path $DistDir 'MuMacros.exe'
    if (-not (Test-Path $Executable)) {
        # Be tolerant of Nuitka output-directory naming differences while
        # still requiring exactly one generated MuMacros.exe.
        $exeMatches = @(Get-ChildItem -Path $DistRoot -Filter 'MuMacros.exe' -Recurse -File)
        if ($exeMatches.Count -ne 1) {
            throw 'Could not locate a unique MuMacros.exe in Nuitka output.'
        }
        $Executable = $exeMatches[0].FullName
        $DistDir = $exeMatches[0].Directory.FullName
    }

    # Normalize Nuitka's distribution directory name for the Inno Setup file.
    $ExpectedDistDir = Join-Path $DistRoot 'main.dist'
    if ($DistDir -ne $ExpectedDistDir) {
        if (Test-Path $ExpectedDistDir) {
            Remove-Item $ExpectedDistDir -Recurse -Force
        }
        Move-Item -Path $DistDir -Destination $ExpectedDistDir
        $DistDir = $ExpectedDistDir
        $Executable = Join-Path $DistDir 'MuMacros.exe'
    }

    # Embed the Windows Explorer icon after Nuitka compilation. This avoids
    # Nuitka's PySide6 QApplication icon-extraction hook and keeps the compiled
    # Qt startup path independent from executable icon extraction.
    Copy-Item (Join-Path $ProjectRoot 'icon.ico') $DistDir -Force
    Write-Host 'Embedding the MuMacros executable icon...'
    & python (Join-Path $ProjectRoot 'build/embed_icon.py') $Executable (Join-Path $ProjectRoot 'icon.ico')
    if ($LASTEXITCODE -ne 0) { throw 'Embedding the MuMacros executable icon failed.' }

    # Smoke-test the actual standalone executable before creating portable or
    # installer artifacts. The offscreen Qt platform allows this on CI runners
    # without an interactive desktop session.
    Write-Host 'Smoke-testing the compiled application and Qt forms...'
    $PreviousQtPlatform = $env:QT_QPA_PLATFORM
    $env:QT_QPA_PLATFORM = 'offscreen'
    try {
        & $Executable '--smoke-test'
        $SmokeTestExitCode = $LASTEXITCODE
    }
    finally {
        if ($null -eq $PreviousQtPlatform) {
            Remove-Item Env:\QT_QPA_PLATFORM -ErrorAction SilentlyContinue
        }
        else {
            $env:QT_QPA_PLATFORM = $PreviousQtPlatform
        }
    }
    if ($SmokeTestExitCode -ne 0) {
        $SmokeLog = Join-Path $DistDir 'mumacros.log'
        if (Test-Path $SmokeLog) {
            Write-Host 'Compiled application smoke-test log:'
            Get-Content $SmokeLog
        }
        throw "The compiled application failed its startup smoke test (exit code $SmokeTestExitCode)."
    }
    # The build-only diagnostic log must not be shipped to end users.
    Remove-Item (Join-Path $DistDir 'mumacros.log') -Force -ErrorAction SilentlyContinue
    Get-ChildItem $DistDir -Filter 'mumacros.log.*' -File | Remove-Item -Force -ErrorAction SilentlyContinue

    # Optional Authenticode signing. The certificate must already be installed
    # in CurrentUser\My; the thumbprint is supplied through the environment.
    if ($env:MUMACROS_SIGN_CERT_THUMBPRINT) {
        & (Join-Path $ProjectRoot 'build/sign.ps1') -FilePath $Executable
        if ($LASTEXITCODE -ne 0) { throw 'Signing MuMacros.exe failed.' }
    }

    # Keep mutable user data out of the installation payload. The installer
    # creates these directories in the user's install location.
    Copy-Item (Join-Path $ProjectRoot 'update_config.json') $DistDir -Force

    $PortableZip = Join-Path $ArtifactRoot "MuMacros-v$Version-portable.zip"
    Compress-Archive -Path (Join-Path $DistDir '*') -DestinationPath $PortableZip -CompressionLevel Optimal

    if (-not $SkipInstaller) {
        $IsccCommand = Get-Command 'ISCC.exe' -ErrorAction SilentlyContinue
        $IsccPath = if ($IsccCommand) { $IsccCommand.Path } else { $null }
        if (-not $IsccPath) {
            $Candidates = @(
                "$env:ProgramFiles(x86)\Inno Setup 6\ISCC.exe",
                "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
            )
            $IsccPath = $Candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
        }
        if (-not $IsccPath) {
            throw 'Inno Setup 6 was not found. Install it or run with -SkipInstaller.'
        }
        Write-Host 'Building the Windows installer with Inno Setup...'
        & $IsccPath "build/installer.iss" "/DAppVersion=$Version"
        if ($LASTEXITCODE -ne 0) { throw 'Inno Setup compilation failed.' }

        $Installer = Join-Path $ArtifactRoot 'MuMacros-Setup.exe'
        if ($env:MUMACROS_SIGN_CERT_THUMBPRINT -and (Test-Path $Installer)) {
            & (Join-Path $ProjectRoot 'build/sign.ps1') -FilePath $Installer
            if ($LASTEXITCODE -ne 0) { throw 'Signing MuMacros-Setup.exe failed.' }
        }
    }

    # SHA-256 manifest is uploaded with each GitHub Release. The app updater
    # uses it when the GitHub API does not expose a digest for an asset.
    $Files = Get-ChildItem -Path $ArtifactRoot -File | Where-Object { $_.Extension -in '.exe', '.zip' }
    $Manifest = Join-Path $ArtifactRoot 'SHA256SUMS.txt'
    $Lines = foreach ($File in $Files) {
        $Hash = (Get-FileHash -Algorithm SHA256 -Path $File.FullName).Hash.ToLowerInvariant()
        "$Hash  $($File.Name)"
    }
    Set-Content -Path $Manifest -Value $Lines -Encoding ascii

    Write-Host "Build completed. Artifacts: $ArtifactRoot"
    Get-ChildItem $ArtifactRoot | Format-Table Name, Length
}
finally {
    Pop-Location
}
