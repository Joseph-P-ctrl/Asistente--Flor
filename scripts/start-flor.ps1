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

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Resolve-ToolPath -Preferred "python" -Candidates @(
	"C:\Users\MONTALVO\AppData\Local\Programs\Python\Python312\python.exe"
)
$npmCmd = Resolve-ToolPath -Preferred "npm" -Candidates @(
	"C:\Program Files\nodejs\npm.cmd"
)

$backendDir = Join-Path $repoRoot "apps/backend"
$desktopDir = Join-Path $repoRoot "apps/desktop"

Write-Host "Launching backend and desktop outside VS Code..."
Start-Process -FilePath $pythonExe -ArgumentList @(
	"-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"
) -WorkingDirectory $backendDir -WindowStyle Hidden

Start-Process -FilePath $npmCmd -ArgumentList @("run", "dev") -WorkingDirectory $desktopDir -WindowStyle Hidden

Write-Host "Flor AI launched. The processes keep running after VS Code closes."