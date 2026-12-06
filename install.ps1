# VTLOlit3r — installation Windows (PowerShell)
$ErrorActionPreference = "Stop"
$Repo = "https://github.com/VTLO/VTLOlit3r"
$Dest = Join-Path $env:USERPROFILE ".vtlolit3r"
$Bin  = Join-Path $env:USERPROFILE ".local\bin"
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw "Python 3.8+ requis" }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "git requis" }
if (Test-Path (Join-Path $Dest ".git")) { git -C $Dest pull --ff-only } else { git clone --depth 1 $Repo $Dest }
New-Item -ItemType Directory -Force -Path $Bin | Out-Null
Set-Content -Path (Join-Path $Bin "vtlolit3r.cmd") -Value "@echo off`r`nset PYTHONPATH=$Dest`r`npython -m vtlolit3r %*"
$p = [Environment]::GetEnvironmentVariable("Path", "User")
if ($p -notlike "*$Bin*") { [Environment]::SetEnvironmentVariable("Path", "$p;$Bin", "User") }
& (Join-Path $Bin "vtlolit3r.cmd") integrer
Write-Host "✔ VTLOlit3r installé : ouvre un nouveau terminal et lance « vtlolit3r »"
