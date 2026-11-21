<#
.SYNOPSIS
  Install Cline as the autonomous coding brain in an office VM (Windows).

.EXAMPLE
  pwsh install-cline.ps1 -Profile product    # Office #1
  pwsh install-cline.ps1 -Profile skincare   # Office #2
  pwsh install-cline.ps1 -Profile legal      # Office #3

Idempotent: safe to re-run. Needs Node 20+.
#>
param(
  [ValidateSet('product', 'skincare', 'legal')]
  [string]$Profile = 'product'
)

$ErrorActionPreference = 'Stop'
Write-Host "==> Installing Cline for the '$Profile' office" -ForegroundColor Cyan

# 1) Node 20+
$node = Get-Command node -ErrorAction SilentlyContinue
if (-not $node) { throw "Node.js is required (20+, 22 recommended). Install it, then re-run." }
$major = [int](& node -p "process.versions.node.split('.')[0]")
if ($major -lt 20) { throw "Node $major is too old; Cline needs 20+." }

# 2) Cline CLI (idempotent)
$cline = Get-Command cline -ErrorAction SilentlyContinue
if ($cline) {
  Write-Host "==> Cline already installed: $(& cline --version)"
} else {
  Write-Host "==> Installing Cline CLI"
  npm install -g cline
}

# 3) Per-office toolchain
Write-Host "==> Installing the '$Profile' toolchain"
switch ($Profile) {
  'product' {
    npm install -g @google/clasp http-server 2>$null
    npx --yes playwright install chromium 2>$null
  }
  'skincare' {
    py -m pip install --quiet pillow openpyxl requests 2>$null
    npm install -g sharp-cli 2>$null
  }
  'legal' {
    py -m pip install --quiet requests pypdf python-docx 2>$null
    npx --yes playwright install chromium 2>$null
  }
}

# 4) Foundry bridge
if ($env:FOUNDRY_ENDPOINT -and $env:FOUNDRY_API_KEY) {
  Write-Host "==> Linking Cline to Azure Foundry"
  $model = if ($env:CLINE_MODEL) { $env:CLINE_MODEL } elseif ($env:OFFICE_MODEL) { $env:OFFICE_MODEL } else { 'gpt-4.1' }
  $authArgs = @('auth', '-p', 'openai-compatible', '-b', $env:FOUNDRY_ENDPOINT, '-k', $env:FOUNDRY_API_KEY, '-m', $model)
  if ($env:FOUNDRY_API_VERSION) { $authArgs += @('--azure-api-version', $env:FOUNDRY_API_VERSION) }
  & cline @authArgs
} else {
  Write-Host "==> FOUNDRY_ENDPOINT / FOUNDRY_API_KEY not set; Cline will use the FOUNDRY_* values from .env at run time."
}

# 5) Enable the office plugin
if (Test-Path 'run.py') {
  py run.py plugin-enable cline
} else {
  Write-Host "==> Run 'python run.py plugin-enable cline' from the python/ directory."
}

Write-Host "==> Done. Verify with: cline --version; cline config" -ForegroundColor Green