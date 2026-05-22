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

$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Resolve-ToolPath -Preferred "python" -Candidates @(
	"C:\Users\MONTALVO\AppData\Local\Programs\Python\Python312\python.exe"
)
$npmCmd = Resolve-ToolPath -Preferred "npm" -Candidates @(
	"C:\Program Files\nodejs\npm.cmd"
)

$nodeDir = Split-Path -Parent $npmCmd
$pythonDir = Split-Path -Parent $pythonExe
$env:Path = "$nodeDir;$pythonDir;$env:Path"

Write-Host "Linting backend..."
& $pythonExe -m ruff check (Join-Path $repoRoot "apps/backend")

Write-Host "Linting desktop..."
& $npmCmd --prefix (Join-Path $repoRoot "apps/desktop") run lint
