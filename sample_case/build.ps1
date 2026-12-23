# Builds the fictional sample case and runs both programs on it.
# PowerShell version of build.sh
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force -Path out | Out-Null

python -W ignore invoices.py 2>&1 | Out-Null

for ($pass = 1; $pass -le 3; $pass++) {
    if (Test-Path out/documents) { Remove-Item -Recurse -Force out/documents }
    python -W ignore render.py 2>&1 | Out-Null
    python export_case.py 2>&1 | Out-Null
    python -W ignore ../wordworth/engine.py out > out/engine_log.txt
    python -W ignore invoices.py 2>&1 | Out-Null
    python patch_numbers.py 2>&1 | Out-Null
}

Remove-Item -Recurse -Force out/documents -ErrorAction SilentlyContinue
python -W ignore render.py
python export_case.py
python -W ignore ../wordworth/engine.py out > out/engine_log.txt
python -W ignore invoices.py
python export_case.py

if (Test-Path out/reports) { Remove-Item -Recurse -Force out/reports }
python -W ignore ../wordworth/wordworth.py out
python -W ignore ../padlock/padlock.py out
python -W ignore readme.py
