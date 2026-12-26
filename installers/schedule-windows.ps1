param(
    [Parameter(Mandatory=$true)][string]$Workspace,
    [string]$Python,
    [switch]$Remove
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$Workspace = (Resolve-Path $Workspace).Path
$hash = [Security.Cryptography.SHA256]::Create()
$id = [BitConverter]::ToString($hash.ComputeHash([Text.Encoding]::UTF8.GetBytes($Workspace))).Replace('-','').Substring(0,12)
$name = "BotWarfareTraining-$id"
if ($Remove) {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false
    return
}
if (-not $Python) { $Python = (Get-Command python.exe -ErrorAction Stop).Source }
$Python = (Resolve-Path $Python).Path
if ($Workspace.Contains('"') -or $Workspace.EndsWith('\')) { throw 'Invalid workspace path.' }
$cfg = Get-Content -Raw (Join-Path $Workspace 'manager.json') | ConvertFrom-Json
$schedule = Get-Content -Raw (Join-Path $Workspace 'schedule.json') | ConvertFrom-Json
if ($null -ne $cfg.game -or -not $schedule.enabled) { throw 'Configure an enabled offline schedule first.' }
if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) { throw 'Task already exists; remove first to change registration.' }
$action = New-ScheduledTaskAction -Execute $Python -Argument "-m manager --data `"$Workspace`" schedule tick" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
$principal = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal
