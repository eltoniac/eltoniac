# Exercício 17 sem ecrã — Jupyter no Docker (predefinido).
$ErrorActionPreference = 'Continue'
$ScriptDir = $PSScriptRoot
& (Join-Path $ScriptDir 'run_jupyter.ps1')
exit $LASTEXITCODE
