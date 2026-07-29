$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
$containerName = "project-management-mvp"

if (Get-Command docker -ErrorAction SilentlyContinue) {
    $dockerBin = "docker"
} else {
    $dockerDesktop = "/Applications/Docker.app/Contents/Resources/bin/docker"
    if (Test-Path $dockerDesktop) {
        $dockerBin = $dockerDesktop
    } else {
        throw "Docker is not installed or not on PATH."
    }
}

if (& $dockerBin compose version 2>$null) {
    & $dockerBin compose down
    exit 0
}

& $dockerBin rm -f $containerName 2>$null | Out-Null
