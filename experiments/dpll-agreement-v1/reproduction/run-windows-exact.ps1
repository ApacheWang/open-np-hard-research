[CmdletBinding()]
param([string]$WorkDir = (Join-Path $PSScriptRoot 'dpll-agreement-audit'))
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Python = py -3.13 -c "import sys; print(sys.executable)"
$ExpectedVersion = '3.13.14 (tags/v3.13.14:fd17997, Jun 10 2026, 13:03:48) [MSC v.1944 64 bit (AMD64)]'
$Version = & $Python -c "import sys; print(sys.version)"
$Platform = & $Python -c "import platform; print(platform.platform())"
$Machine = & $Python -c "import platform; print(platform.machine())"
if ($Version -ne $ExpectedVersion) { throw "Python build mismatch: $Version" }
if ($Platform -ne 'Windows-10-10.0.19045-SP0') { throw "Platform mismatch: $Platform" }
if ($Machine -ne 'AMD64') { throw "Machine mismatch: $Machine" }
& $Python (Join-Path $PSScriptRoot 'reproduce.py') `
  --workdir $WorkDir --python $Python --require-byte-identical --full-dpll
if ($LASTEXITCODE -ne 0) { throw "Reproduction failed with exit $LASTEXITCODE" }
