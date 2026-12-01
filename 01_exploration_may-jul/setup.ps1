# One-time setup: virtual environment + packages. Run from this folder: .\setup.ps1
Set-Location $PSScriptRoot
py -3.11 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
Write-Host "Done. Activate with .\.venv\Scripts\Activate.ps1"
