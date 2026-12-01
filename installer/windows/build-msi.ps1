param(
    [Parameter(Mandatory = $true)][string]$SourceDir,
    [Parameter(Mandatory = $true)][string]$OutputDir,
    [ValidatePattern('^\d+\.\d+\.\d+$')][string]$Version,
    [ValidateSet("x86", "x64", "arm64")][string]$Architecture = "x64",
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
foreach ($tool in @("heat.exe", "candle.exe", "light.exe")) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "Install WiX Toolset v3 and add its bin directory to PATH ($tool is missing)."
    }
}

$source = (Resolve-Path -LiteralPath $SourceDir).Path
$target = (New-Item -ItemType Directory -Force -Path $OutputDir).FullName
if (-not (Test-Path -LiteralPath (Join-Path $source "XPad.exe") -PathType Leaf)) {
    throw "XPad.exe was not found at $source."
}

function Invoke-Wix {
    param([string]$Tool, [string[]]$Arguments)
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Tool failed with exit code $LASTEXITCODE."
    }
}

function New-WixElement {
    param([xml]$Document, [string]$Name, [hashtable]$Attributes)
    $element = $Document.CreateElement($Name, $Document.DocumentElement.NamespaceURI)
    foreach ($attribute in $Attributes.GetEnumerator()) {
        $element.SetAttribute($attribute.Key, $attribute.Value)
    }
    return $element
}

function Set-PerUserComponents {
    param([string]$Path)
    [xml]$document = Get-Content -LiteralPath $Path -Raw
    $ns = New-Object System.Xml.XmlNamespaceManager($document.NameTable)
    $ns.AddNamespace("w", $document.DocumentElement.NamespaceURI)
    $group = $document.SelectSingleNode("//w:ComponentGroup[@Id='HarvestedFiles']", $ns)
    $directories = $document.SelectNodes("//w:DirectoryRef | //w:Directory", $ns)
    foreach ($directory in $directories) {
        $first = $directory.SelectSingleNode("./w:Component", $ns)
        if (-not $first) {
            $id = "cleanup." + $directory.Id
            $first = New-WixElement $document "Component" @{ Id = $id; Guid = "*" }
            $directory.AppendChild($first) | Out-Null
            $reference = New-WixElement $document "ComponentRef" @{ Id = $id }
            $group.AppendChild($reference) | Out-Null
        }
        $remove = New-WixElement $document "RemoveFolder" @{
            Id = "remove." + $directory.Id; On = "uninstall"
        }
        $first.AppendChild($remove) | Out-Null
    }

    $hash = [Security.Cryptography.SHA256]::Create()
    try {
        foreach ($component in $document.SelectNodes("//w:Component", $ns)) {
            foreach ($file in $component.SelectNodes("./w:File[@KeyPath]", $ns)) {
                $file.RemoveAttribute("KeyPath")
            }
            # WiX requires an explicit GUID for components with files and registry key paths.
            $bytes = $hash.ComputeHash([Text.Encoding]::UTF8.GetBytes("xpad.windows.v1/$Architecture/$($component.Id)"))
            $bytes[7] = ($bytes[7] -band 0x0f) -bor 0x80
            $bytes[8] = ($bytes[8] -band 0x3f) -bor 0x80
            $component.SetAttribute("Guid", ([Guid]::new([byte[]]($bytes[0..15]))).ToString("D"))
            $entry = New-WixElement $document "RegistryValue" @{
                Root = "HKCU"; Key = "Software\XPad Team\XPad\Files"; Name = $component.Id
                Type = "integer"; Value = "1"; KeyPath = "yes"
            }
            $component.AppendChild($entry) | Out-Null
        }
    } finally {
        $hash.Dispose()
    }
    $document.Save($Path)
}

$scratch = Join-Path $target ([guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $scratch | Out-Null
$harvested = Join-Path $scratch "harvested.wxs"
$filesObject = Join-Path $scratch "harvested.wixobj"
$productObject = Join-Path $scratch "product.wixobj"
$license = Join-Path $scratch "License.rtf"

try {
    $generator = Join-Path $PSScriptRoot "..\..\scripts\gen_license_rtf.py"
    $metadataJson = & $Python $generator --output $license --metadata
    if ($LASTEXITCODE -ne 0) {
        throw "Could not generate the MSI license or metadata."
    }
    $metadata = $metadataJson | ConvertFrom-Json
    if (-not $Version) {
        $Version = $metadata.Version
    }
    $msi = Join-Path $target "$($metadata.Name)-$Version-windows-$Architecture.msi"
    Invoke-Wix "heat.exe" @("dir", $source, "-cg", "HarvestedFiles", "-ag", "-scom", "-sreg",
                           "-sfrag", "-srd", "-dr", "INSTALLFOLDER", "-var", "var.SourceDir",
                           "-out", $harvested)
    Set-PerUserComponents $harvested
    Invoke-Wix "candle.exe" @("-arch", $Architecture, "-dSourceDir=$source", "-out", $filesObject, $harvested)
    Invoke-Wix "candle.exe" @("-arch", $Architecture, "-dSourceDir=$source", "-dProductVersion=$Version",
                            "-dProductName=$($metadata.Name)", "-dPublisher=$($metadata.Publisher)",
                            "-dDescription=$($metadata.Description)", "-dLicenseFile=$license",
                            "-dWebsite=$($metadata.Website)", "-dSupport=$($metadata.Support)", "-out", $productObject,
                            (Join-Path $PSScriptRoot "product.wxs"))
    # ICE91 covers per-machine installs, while XPad is always per user.
    Invoke-Wix "light.exe" @("-ext", "WixUIExtension", "-sice:ICE91", "-out", $msi, $productObject, $filesObject)
} finally {
    foreach ($file in @($harvested, $filesObject, $productObject, $license)) {
        Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
    }
    Remove-Item -LiteralPath $scratch -Force -ErrorAction SilentlyContinue
}

Write-Host "MSI package created at $msi."
