$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$startScript = Join-Path $repoRoot "scripts/start-flor.ps1"

if (-not (Test-Path $startScript)) {
	throw "No se encontro el launcher: $startScript"
}

$value = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$startScript`""
$runKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"

New-Item -Path $runKey -Force | Out-Null
Set-ItemProperty -Path $runKey -Name "FlorAI" -Value $value

Write-Host "Autostart registrado para el usuario actual."