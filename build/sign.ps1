[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$FilePath
)

$ErrorActionPreference = 'Stop'
$Thumbprint = ($env:MUMACROS_SIGN_CERT_THUMBPRINT -replace '\s', '').ToUpperInvariant()
if (-not $Thumbprint) {
    Write-Host 'Signing skipped: MUMACROS_SIGN_CERT_THUMBPRINT is not set.'
    exit 0
}

$SignTool = Get-Command 'signtool.exe' -ErrorAction SilentlyContinue
if (-not $SignTool) {
    throw 'signtool.exe was not found. Install the Windows SDK and add SignTool to PATH.'
}
$Certificate = Get-ChildItem -Path "Cert:\CurrentUser\My\$Thumbprint" -ErrorAction SilentlyContinue
if (-not $Certificate) {
    throw 'The signing certificate was not found in CurrentUser\My for the configured thumbprint.'
}
if (-not $Certificate.HasPrivateKey) {
    throw 'The signing certificate does not have an accessible private key.'
}
$ResolvedFile = (Resolve-Path $FilePath).Path

& $SignTool.Source sign /sha1 $Thumbprint /fd SHA256 /tr 'http://timestamp.digicert.com' /td SHA256 $ResolvedFile
if ($LASTEXITCODE -ne 0) { throw "Authenticode signing failed: $ResolvedFile" }
& $SignTool.Source verify /pa /v $ResolvedFile
if ($LASTEXITCODE -ne 0) { throw "Authenticode verification failed: $ResolvedFile" }
Write-Host "Signed and verified: $ResolvedFile"
