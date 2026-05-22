function Resolve-ToolPath {
	param(
		[string]$Preferred,
		[string[]]$Candidates
	)

	foreach ($candidate in $Candidates) {
		if (Test-Path $candidate) {
			return $candidate
		}
	}

	$cmd = Get-Command $Preferred -ErrorAction SilentlyContinue
	if ($cmd) {
		return $cmd.Source
	}

	throw "No se encontro herramienta requerida: $Preferred"
}

$scriptRoot = Split-Path -Parent $PSScriptRoot
$npmCmd = Resolve-ToolPath -Preferred "npm" -Candidates @(
	"C:\Program Files\nodejs\npm.cmd"
)
$pythonExe = Resolve-ToolPath -Preferred "python" -Candidates @(
	"C:\Users\MONTALVO\AppData\Local\Programs\Python\Python312\python.exe"
)

$nodeDir = Split-Path -Parent $npmCmd
$pythonDir = Split-Path -Parent $pythonExe
$env:Path = "$nodeDir;$pythonDir;$env:Path"

Write-Host "Installing desktop dependencies..."
& $npmCmd --prefix (Join-Path $scriptRoot "apps/desktop") install

Write-Host "Installing backend dependencies..."
& $pythonExe -m pip install -r (Join-Path $scriptRoot "apps/backend/requirements.txt")

Write-Host "Setting up offline voice model (Vosk)..."
& powershell -ExecutionPolicy Bypass -File (Join-Path $scriptRoot "scripts/setup-voice.ps1")

Write-Host "Bootstrap complete."
