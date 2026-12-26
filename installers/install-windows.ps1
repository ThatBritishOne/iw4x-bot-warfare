param(
    [string]$Destination = "$env:LOCALAPPDATA\BotWarfareManager",
    [string]$Python
)
$ErrorActionPreference = 'Stop'
$source = Split-Path -Parent $PSScriptRoot
if (-not $Python) {
    $venv = Join-Path $source '.venv\Scripts\python.exe'
    if (Test-Path $venv) { $Python = $venv }
    else { $Python = (Get-Command python.exe -ErrorAction Stop).Source }
}
$Python = (Resolve-Path $Python).Path
& $Python -c "import sys; assert sys.version_info >= (3, 10)"
if ($LASTEXITCODE -ne 0) { throw 'Python 3.10+ is required for the source installation.' }
$Destination = [IO.Path]::GetFullPath($Destination)
if (Test-Path $Destination) { throw 'Choose a new installation directory; existing files are preserved.' }
$parent = Split-Path -Parent $Destination
New-Item -ItemType Directory -Force $parent | Out-Null
$stage = Join-Path $parent ('.bw-install-' + [Guid]::NewGuid())
New-Item -ItemType Directory $stage | Out-Null
try {
    foreach ($name in @('manager','config','tools','docs','integrations','installers','manager_entry.py','launch-manager.cmd','README.md')) {
        Copy-Item -LiteralPath (Join-Path $source $name) -Destination $stage -Recurse
    }
    Move-Item -LiteralPath $stage -Destination $Destination
} finally {
    if (Test-Path $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$link = Join-Path $desktop 'Bot Warfare Manager.lnk'
if (Test-Path $link) { Write-Warning 'Existing desktop shortcut preserved.' }
else {
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($link)
    $shortcut.TargetPath = $Python
    $shortcut.Arguments = '-m manager desktop'
    $shortcut.WorkingDirectory = $Destination
    $shortcut.Save()
}
Write-Host "Installed to $Destination. Private workspaces and game files were not changed."
