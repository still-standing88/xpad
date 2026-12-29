param([Parameter(Mandatory = $true)][string]$Package)
$ErrorActionPreference = "Stop"

$installer = New-Object -ComObject WindowsInstaller.Installer
$invoke = [Reflection.BindingFlags]::InvokeMethod
$property = [Reflection.BindingFlags]::GetProperty
$path = (Resolve-Path -LiteralPath $Package).Path
$db = $installer.GetType().InvokeMember("OpenDatabase", $invoke, $null, $installer, @($path, 0))

function Read-MsiRows {
    param([string]$Query, [int]$Columns)
    $view = $db.GetType().InvokeMember("OpenView", $invoke, $null, $db, @($Query))
    try {
        $view.GetType().InvokeMember("Execute", $invoke, $null, $view, $null) | Out-Null
        while ($row = $view.GetType().InvokeMember("Fetch", $invoke, $null, $view, $null)) {
            ,@(foreach ($column in 1..$Columns) {
                $row.GetType().InvokeMember("StringData", $property, $null, $row, @($column))
            })
        }
    } finally {
        $view.GetType().InvokeMember("Close", $invoke, $null, $view, $null) | Out-Null
    }
}

$properties = @{}
foreach ($row in (Read-MsiRows 'SELECT `Property`, `Value` FROM `Property`' 2)) {
    $properties[$row[0]] = $row[1]
}
if ($properties.ProductName -ne "XPad" -or $properties.Manufacturer -ne "Joybytes" -or $properties.ALLUSERS) {
    throw "Unexpected product identity, manufacturer, or install scope."
}
if ($env:APP_VERSION -and ($properties.ProductVersion -ne $env:APP_VERSION)) {
    throw "The MSI version does not match the workflow version."
}
$directories = @{}
foreach ($row in (Read-MsiRows 'SELECT `Directory`, `Directory_Parent`, `DefaultDir` FROM `Directory`' 3)) {
    $directories[$row[0]] = @{ Parent = $row[1]; Name = ($row[2] -split '\|')[-1] }
}
if ($directories.INSTALLFOLDER.Parent -ne 'JoybytesFolder' -or
    $directories.INSTALLFOLDER.Name -cne 'XPad' -or
    $directories.JoybytesFolder.Parent -ne 'AppDataFolder' -or
    $directories.JoybytesFolder.Name -cne 'Joybytes' -or
    $directories.AppDataFolder.Parent -ne 'TARGETDIR') {
    throw 'The MSI must default to %APPDATA%\Joybytes\XPad.'
}
$license = $null
foreach ($row in (Read-MsiRows 'SELECT `Dialog_`, `Control`, `Text` FROM `Control`' 3)) {
    if ($row[0] -eq 'LicenseAgreementDlg' -and $row[1] -eq 'LicenseText') {
        $license = $row[2]
    }
}
if ($license -notmatch 'GNU GENERAL PUBLIC LICENSE' -or $license -notmatch 'support@joybytes.dev') {
    throw "The installer is missing the XPad GPL license or its support details."
}
Write-Host "Verified XPad $($properties.ProductVersion) MSI, Joybytes publisher, per-user scope, %APPDATA%\Joybytes\XPad install folder, and GPL license."
