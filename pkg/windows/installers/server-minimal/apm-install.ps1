# Checked against microsoft/apm v1.0.2 on 2027-01-02:
# https://microsoft.github.io/apm/getting-started/installation/
$ErrorActionPreference = 'Stop'

if (Get-Command scoop -ErrorAction SilentlyContinue) {
    scoop install apm
} else {
    $installer = irm https://aka.ms/apm-windows
    Invoke-Expression $installer
}

apm --version
