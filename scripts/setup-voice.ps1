$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$modelRoot = Join-Path $repoRoot "apps/backend/models"
$modelName = "vosk-model-small-es-0.42"
$modelDir = Join-Path $modelRoot $modelName
$zipPath = Join-Path $modelRoot "$modelName.zip"
$url = "https://alphacephei.com/vosk/models/$modelName.zip"

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if (Test-Path $modelDir) {
    Write-Host "Modelo ya existe en $modelDir"
    exit 0
}

New-Item -ItemType Directory -Path $modelRoot -Force | Out-Null
Write-Host "Descargando modelo Vosk en espanol..."
try {
    Invoke-WebRequest -Uri $url -OutFile $zipPath
}
catch {
    Write-Host "Fallo TLS estandar, aplicando fallback de certificado para descarga local..."
    $previous = [System.Net.ServicePointManager]::ServerCertificateValidationCallback
    [System.Net.ServicePointManager]::ServerCertificateValidationCallback = { $true }
    try {
        Invoke-WebRequest -Uri $url -OutFile $zipPath
    }
    finally {
        [System.Net.ServicePointManager]::ServerCertificateValidationCallback = $previous
    }
}

Write-Host "Extrayendo modelo..."
Expand-Archive -Path $zipPath -DestinationPath $modelRoot -Force
if (Test-Path $zipPath) {
    Remove-Item $zipPath -Force
}

Write-Host "Modelo listo en $modelDir"
