param(
    [string]$Remote = "https://github.com/NotNadav/next-train.git"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force (Join-Path $root "out") | Out-Null
$log = Join-Path $root "out\publish.log"

function Write-Log([string]$msg) {
    $line = "{0}  {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
    Add-Content -Path $log -Value $line -Encoding utf8
    Write-Host $line
}

$env:GIT_TERMINAL_PROMPT = "0"
$env:GCM_INTERACTIVE = "never"
$env:PYTHONIOENCODING = "utf-8"

try {
    Write-Log "build start"
    $ErrorActionPreference = "Continue"
    $out = & python -I scripts\build_schedule.py --out out\schedule.json 2>&1
    $code = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
    $out | ForEach-Object { Write-Log "  $_" }
    if ($code -ne 0) { throw "build_schedule.py failed ($code); data branch left untouched" }

    $tmp = Join-Path $env:TEMP ("nt-data-" + [guid]::NewGuid())
    New-Item -ItemType Directory $tmp | Out-Null
    Copy-Item out\schedule.json $tmp
    Push-Location $tmp
    try {
        git init -q -b data
        git config user.name "schedule-bot"
        git config user.email "schedule-bot@users.noreply.github.com"
        git add schedule.json
        git commit -q -m ("schedule " + (Get-Date -Format "yyyy-MM-ddTHH:mm"))
        $ErrorActionPreference = "Continue"
        $pushOut = & git -c credential.interactive=never push -q --force $Remote data 2>&1
        $pushCode = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        if ($pushCode -ne 0) { throw "git push to $Remote failed: $pushOut" }
    } finally {
        Pop-Location
        Remove-Item -Recurse -Force $tmp
    }
    Write-Log "published to $Remote (data)"
    exit 0
} catch {
    Write-Log "ERROR: $_"
    exit 1
}
