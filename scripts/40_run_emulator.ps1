[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Avd,

    [string]$AvdHome = $env:ANDROID_AVD_HOME,

    [string]$SdkRoot = $(if ($env:ANDROID_SDK_ROOT) { $env:ANDROID_SDK_ROOT } elseif ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { '' }),

    [string]$UserHome = $env:ANDROID_USER_HOME,

    [string]$Ramdisk = (Join-Path (Split-Path -Parent $PSScriptRoot) 'boot\ramdisk-cm-patched.img'),

    [string]$Gpu = 'swiftshader',

    [switch]$WritableSystem,

    [switch]$WithAudio,

    [switch]$Wait
)

$ErrorActionPreference = 'Stop'

if (-not $SdkRoot) {
    throw 'Set ANDROID_SDK_ROOT/ANDROID_HOME or pass -SdkRoot.'
}
if (-not $AvdHome) {
    throw 'Set ANDROID_AVD_HOME or pass -AvdHome (the directory that contains <name>.avd).'
}

$SdkRoot = (Resolve-Path -LiteralPath $SdkRoot).Path
$AvdHome = (Resolve-Path -LiteralPath $AvdHome).Path
$AvdDir = Join-Path $AvdHome "$Avd.avd"
$SystemImage = Join-Path $AvdDir 'system.img'
$RamdiskPath = (Resolve-Path -LiteralPath $Ramdisk).Path

$Emulator = Join-Path $SdkRoot 'emulator\emulator.exe'
if (-not (Test-Path -LiteralPath $Emulator)) {
    $Emulator = Join-Path $SdkRoot 'emulator\emulator'
}
if (-not (Test-Path -LiteralPath $Emulator)) {
    throw "Emulator binary not found under $SdkRoot\emulator"
}
if (-not (Test-Path -LiteralPath $AvdDir)) {
    throw "AVD directory not found: $AvdDir"
}
if (-not (Test-Path -LiteralPath $SystemImage)) {
    throw "system.img not found in $AvdDir. Copy the baked system.img there first."
}

$SdCard = Join-Path $AvdDir 'sdcard.img'
if (-not (Test-Path -LiteralPath $SdCard)) {
    Write-Warning "sdcard.img is missing in $AvdDir. Run scripts\30_make_sdcard.py or FileManager/camera may crash."
}

$HardwareIni = Join-Path $AvdDir 'hardware-qemu.ini'
if (Test-Path -LiteralPath $HardwareIni) {
    $initLine = Select-String -LiteralPath $HardwareIni -Pattern '^\s*disk\.systemPartition\.initPath\s*=' | Select-Object -First 1
    if ($initLine) {
        $configuredPath = ($initLine.Line -split '=', 2)[1].Trim()
        if ($configuredPath -ne $SystemImage) {
            Write-Warning "hardware-qemu.ini points system to '$configuredPath', not '$SystemImage'. Delete hardware-qemu.ini and relaunch if the wrong image boots."
        }
    }
}

$env:ANDROID_SDK_ROOT = $SdkRoot
$env:ANDROID_HOME = $SdkRoot
$env:ANDROID_AVD_HOME = $AvdHome
if ($UserHome) {
    $env:ANDROID_USER_HOME = $UserHome
    $env:ANDROID_EMULATOR_HOME = $UserHome
}

$emuArgs = @(
    '-avd', $Avd,
    '-ramdisk', $RamdiskPath,
    '-gpu', $Gpu,
    '-no-snapshot'
)
if (-not $WithAudio) {
    $emuArgs += '-no-audio'
}
if ($WritableSystem) {
    $emuArgs += '-writable-system'
}

$display = "$Emulator $($emuArgs -join ' ')"
Write-Host "Launching: $display"
if ($WritableSystem) {
    Write-Host 'Writable system mode: after boot run scripts\10_apply_fixes.py --stock-dir work\stock'
}

if ($Wait) {
    & $Emulator @emuArgs
    exit $LASTEXITCODE
}

$argLine = ($emuArgs | ForEach-Object {
    if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ }
}) -join ' '
$process = Start-Process -FilePath $Emulator -ArgumentList $argLine -PassThru
Write-Host "Emulator PID: $($process.Id) (booted without -WritableSystem unless specified)"
