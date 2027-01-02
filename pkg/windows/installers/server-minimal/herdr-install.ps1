# Checked against herdr v0.9.5 on 2027-01-02:
# https://herdr.dev/docs/install/
$ErrorActionPreference = 'Stop'

$tmp = Join-Path $env:TEMP ("herdr-install-" + [Guid]::NewGuid().ToString("N") + ".ps1")
curl.exe --fail --silent --show-error --location --output $tmp -- https://herdr.dev/install.ps1
$exitCode = $LASTEXITCODE
if ($exitCode -eq 0) {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $tmp
    $exitCode = $LASTEXITCODE
}
Remove-Item $tmp -Force -ErrorAction SilentlyContinue
if ($exitCode -ne 0) {
    exit $exitCode
}

$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
herdr --version
