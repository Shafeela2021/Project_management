$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$containerName = "project-management-mvp"
$imageName = "project-management-mvp"

if (Get-Command docker -ErrorAction SilentlyContinue) {
    $dockerBin = "docker"
} else {
    $dockerDesktop = "/Applications/Docker.app/Contents/Resources/bin/docker"
    if (Test-Path $dockerDesktop) {
        $dockerBin = $dockerDesktop
    } else {
        throw "Docker is not installed or not on PATH. Start Docker Desktop, then try again."
    }
}

if (& $dockerBin compose version 2>$null) {
    & $dockerBin compose up --build
    exit 0
}

& $dockerBin build -t $imageName .
& $dockerBin rm -f $containerName 2>$null | Out-Null
& $dockerBin run -d --name $containerName --env-file .env -p 8000:8000 $imageName
