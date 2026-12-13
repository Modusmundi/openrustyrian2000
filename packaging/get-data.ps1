# Downloads the Tyrian 2000 data (OpenRustyrian2000 does not ship it), checks
# its SHA-256 and installs the game files where OpenRustyrian2000 looks for
# them: %APPDATA%\openrustyrian2000\data.
#
# Usage: powershell -ExecutionPolicy Bypass -File get-data.ps1 [-Destination DIR]
param([string]$Destination)

$ErrorActionPreference = 'Stop'
# Invoke-WebRequest is very slow with its progress bar on Windows PowerShell 5.1.
$ProgressPreference = 'SilentlyContinue'

$Url = 'https://www.camanis.net/tyrian/tyrian2000.zip'
$Sha256 = '348bc76e73514e452279b8730cf217daf0f70a282f07b6b94af653d87e921667'

if (-not $Destination) {
    if (-not $env:APPDATA) {
        throw 'APPDATA is not set; name the directory: get-data.ps1 -Destination DIR'
    }
    $Destination = Join-Path (Join-Path $env:APPDATA 'openrustyrian2000') 'data'
}

$tmp = Join-Path ([IO.Path]::GetTempPath()) ('openrustyrian2000-data-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
    $zip = Join-Path $tmp 'tyrian2000.zip'
    Write-Output "Downloading $Url"
    [Net.ServicePointManager]::SecurityProtocol =
        [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $Url -OutFile $zip -UseBasicParsing
    $got = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($got -ne $Sha256) {
        throw "tyrian2000.zip SHA-256 mismatch: expected $Sha256, got $got"
    }

    # Flat, with lowercase names: the game opens its files by lowercase name.
    $files = Join-Path $tmp 'files'
    Expand-Archive -LiteralPath $zip -DestinationPath $files
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
    $count = 0
    foreach ($f in Get-ChildItem -LiteralPath $files -Recurse -File) {
        $target = Join-Path $Destination $f.Name.ToLowerInvariant()
        Copy-Item -LiteralPath $f.FullName -Destination $target -Force
        $count++
    }
    if (-not (Test-Path -LiteralPath (Join-Path $Destination 'tyrian5.lvl'))) {
        throw 'tyrian2000.zip did not contain tyrian5.lvl'
    }
    Write-Output "Installed $count files into $Destination"
} finally {
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
}
