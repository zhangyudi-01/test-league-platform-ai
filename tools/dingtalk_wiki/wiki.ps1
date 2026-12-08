[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ForwardArgs
)

$ErrorActionPreference = 'Stop'
$cmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $cmd) {
    throw "Missing python in PATH"
}
$cli = Join-Path $PSScriptRoot 'wiki_tool.py'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
& $cmd.Source $cli @ForwardArgs
exit $LASTEXITCODE
