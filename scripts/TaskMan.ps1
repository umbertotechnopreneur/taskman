#requires -Version 7.0
<#
.SYNOPSIS
    Local development commands for taskman.
.EXAMPLE
    pwsh -NoProfile -File ./scripts/TaskMan.ps1 -Command status
#>
[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Command = 'menu',
    [switch]$Help,
    [Parameter(ValueFromRemainingArguments)][string[]]$Options = @()
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repository = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$tasks = [ordered]@{
    'status' = { git status --short --branch }
    'package-help' = { python -B ./tools/build_release.py --help }
    'msi' = { Publish-TaskManPackage -Format msi }
    'deb' = { Publish-TaskManPackage -Format deb }
}

function Publish-TaskManPackage {
    # Keep the matching installer, portable archive and checksum together.
    param([ValidateSet('msi','deb')][string]$Format)
    $stage = Join-Path $runPath 'release'
    $previousRoot = $env:TASKMAN_LOCAL_ARTIFACTS
    try {
        $env:TASKMAN_LOCAL_ARTIFACTS = $runPath
        python -B ./tools/build_release.py "--$Format" @Options
        if ($LASTEXITCODE) { throw 'TaskMan packaging failed.' }
    } finally {
        $env:TASKMAN_LOCAL_ARTIFACTS = $previousRoot
    }
    $target = if ($Format -eq 'msi') { 'windows-x64' } else { 'linux-amd64' }
    $final = Join-Path $artifactRoot.FullName $target
    $previous = Join-Path $artifactRoot.FullName ('.previous-' + [IO.Path]::GetFileName($final))
    if (Test-Path -LiteralPath $previous) {
        if (Test-Path -LiteralPath $final) { throw "Review interrupted replacement: $previous" }
        [IO.Directory]::Move($previous, $final)
    }
    if (Test-Path -LiteralPath $final) {
        $existing = Get-Item -LiteralPath $final -Force
        if (!$existing.PSIsContainer -or $existing.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Invalid output directory: $final"
        }
        [IO.Directory]::Move($final, $previous)
    }
    try {
        [IO.Directory]::Move($stage, $final)
    } catch {
        if (Test-Path -LiteralPath $previous) {
            [IO.Directory]::Move($previous, $final)
        }
        throw
    }
    if (Test-Path -LiteralPath $previous) {
        [IO.Directory]::Move($previous, (Join-Path $runPath 'superseded'))
    }
    Write-Host "Ready: $final"
}
if ($Help -or $Command -eq 'help' -or ($Command -eq 'menu' -and [Console]::IsInputRedirected)) {
    Write-Output "Usage: TaskMan.ps1 -Command <task> [options]"
    Write-Output ($tasks.Keys -join '  ')
    return
}
if ($Command -eq 'menu') {
    while ($true) {
        Write-Host "`n  taskman" -ForegroundColor Cyan
        $number = 0
        foreach ($task in $tasks.Keys) {
            Write-Host ('  {0,2}  {1}' -f (++$number), $task)
        }
        $choice = Read-Host '  Select a task (0 to exit)'
        if (!$choice -or $choice -eq '0') { return }
        $index = 0
        if ([int]::TryParse($choice, [ref]$index) -and $index -ge 1 -and $index -le $tasks.Count) {
            $selected = @($tasks.Keys)[$index - 1]
            & pwsh -NoProfile -File $PSCommandPath -Command $selected
            if ($LASTEXITCODE) { Write-Warning "Exit code $LASTEXITCODE" }
        }
    }
}
if (!$tasks.Contains($Command)) { throw "Unknown task: $Command. Use -Help." }

# Each invocation owns a new directory. Never clean a caller's temporary folder.
$artifactRoot = [IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot '../artifacts'))
if ($artifactRoot.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked artifacts directory.' }
$scratchRoot = [IO.Directory]::CreateDirectory((Join-Path $artifactRoot.FullName 'tmp'))
if ($scratchRoot.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked scratch directory.' }
$runPath = Join-Path $scratchRoot.FullName ([guid]::NewGuid().ToString('N'))
$runDirectory = New-Item -Path $runPath -ItemType Directory -ErrorAction Stop
$originalTempPaths = @{ TMP = $env:TMP; TEMP = $env:TEMP; TMPDIR = $env:TMPDIR }
try {
    foreach ($variableName in $originalTempPaths.Keys) {
        [Environment]::SetEnvironmentVariable($variableName, $runPath, 'Process')
    }

    Push-Location -LiteralPath $repository
    try {
        $selected = $tasks[$Command]
        $PSNativeCommandUseErrorActionPreference = $true
        . $selected
        if (!$?) { throw "$Command failed." }
    } finally {
        Pop-Location
    }
} finally {
    foreach ($variableName in $originalTempPaths.Keys) {
        [Environment]::SetEnvironmentVariable($variableName, $originalTempPaths[$variableName], 'Process')
    }
    $runDirectory.Refresh()
    if ($runDirectory.Exists -and $runDirectory.Parent.FullName -eq $scratchRoot.FullName -and
        $runDirectory.FullName -eq $runPath -and !($runDirectory.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Remove-Item -LiteralPath $runPath -Recurse -Force -ErrorAction Continue
    }
}
