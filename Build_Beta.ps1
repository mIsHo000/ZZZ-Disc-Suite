
[CmdletBinding()]
param(
    [string]$InnoCompiler = "",
    [string]$Python = "py.exe"
)

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$root = $PSScriptRoot
$work = Join-Path $root 'Build'
$stage = Join-Path $work 'Stage'
$out = Join-Path $root 'Release'
$signDir = Join-Path $root 'Signing'

function Run([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$exe failed (exit $LASTEXITCODE)"
    }
}

# Check operating system
if (-not [Environment]::Is64BitOperatingSystem) {
    throw 'Windows x64 is required.'
}

# Locate Visual Studio and MSBuild
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"

if (-not (Test-Path $vswhere)) {
    throw 'Visual Studio with UWP tools is required on the build PC.'
}

$msbuild = (
    & $vswhere -latest -products '*' `
        -requires Microsoft.Component.MSBuild `
        -find 'MSBuild\**\Bin\MSBuild.exe' |
    Select-Object -First 1
)

if (-not $msbuild) {
    throw 'MSBuild was not found.'
}

# Locate Windows SDK signing tools
$signtool = "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.0.26100.0\x64\signtool.exe"

if (-not (Test-Path $signtool)) {
    throw 'Install Windows SDK 10.0.26100.0 signing tools.'
}

# Locate Inno Setup 7 or 6
if (-not $InnoCompiler) {
    $InnoCompiler = @(
        "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe"
        "$env:ProgramFiles\Inno Setup 7\ISCC.exe"
        "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe"
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    ) | Where-Object {
        Test-Path -LiteralPath $_
    } | Select-Object -First 1
}

if (-not $InnoCompiler -or -not (Test-Path -LiteralPath $InnoCompiler)) {
    throw 'Install Inno Setup 6 or 7, or specify -InnoCompiler.'
}

Write-Host "Using Inno Setup: $InnoCompiler" -ForegroundColor Cyan

# Prepare build directories
New-Item -ItemType Directory -Force $work, $out, $signDir | Out-Null

if (Test-Path $stage) {
    Remove-Item -LiteralPath $stage -Recurse -Force
}

New-Item -ItemType Directory -Force $stage | Out-Null

# Recover the exact existing beta signing identity before any expensive build.
# A missing Signing folder must not silently generate a different signing key.
$expectedThumb = '98107FD525372A93D7EF7B987ECBCFFAFCA04985'
$thumbFile = Join-Path $signDir 'thumbprint.txt'
if (Test-Path -LiteralPath $thumbFile) {
    $thumb = (Get-Content -LiteralPath $thumbFile -Raw).Trim()
    if ($thumb -ne $expectedThumb) { throw 'Signing thumbprint differs from Beta 0.1.0. Do not rotate the beta identity.' }
}
$cert = Get-Item "Cert:\CurrentUser\My\$expectedThumb" -ErrorAction SilentlyContinue
if (-not $cert -or -not $cert.HasPrivateKey -or $cert.NotAfter -lt (Get-Date).AddDays(14) -or $cert.NotBefore -gt (Get-Date) -or $cert.Subject -ne 'CN=ZZZDiscAssistantLocal') {
    throw 'Original Beta 0.1.0 signing certificate/private key not available. Build on the original Windows user account; do not generate a replacement silently.'
}
$expectedThumb | Set-Content -LiteralPath $thumbFile -Encoding ASCII
Write-Host "Using existing beta publisher: $expectedThumb" -ForegroundColor Cyan

# Prepare Python environment
Write-Host "`n[1/7] Preparing Python environment..." -ForegroundColor Cyan

$venv = Join-Path $work 'venv'

if (-not (Test-Path "$venv\Scripts\python.exe")) {
    if ($Python -eq 'py.exe') {
        Run $Python @('-3', '-m', 'venv', $venv)
    }
    else {
        Run $Python @('-m', 'venv', $venv)
    }
}

$py = "$venv\Scripts\python.exe"

Run $py @(
    '-c',
    "import struct; assert struct.calcsize('P') == 8, 'Use x64 Python'"
)

Run $py @(
    '-m',
    'pip',
    'install',
    '-r',
    "$root\Assistant\requirements-build.txt"
)

Run $py @(
    '-c',
    "import cv2, dxcam, PIL, tkinter, customtkinter; print('Runtime dependencies OK')"
)

# Test and package Python application
Write-Host "`n[2/7] Testing and packaging application..." -ForegroundColor Cyan

Push-Location "$root\Assistant"

try {
    Run $py @('-m', 'unittest', 'discover', '-v')

    Run $py @(
        '-m',
        'PyInstaller',
        '--noconfirm',
        '--clean',
        '--onedir',
        '--windowed',
        '--noupx',
        '--name', 'ZZZDiscSuite',
        '--icon', "$root\Assistant\app_icon.ico",
        '--distpath', "$work\Dist",
        '--workpath', "$work\PyInstaller",
        '--specpath', $work,
        '--add-data', "$root\Assistant\manager.html;.",
        '--add-data', "$root\Assistant\anchors.png;.",
        '--add-data', "$root\Assistant\equipment_anchors.png;.",
        '--add-data', "$root\Assistant\app_icon.ico;.",
        '--add-data', "$root\Assistant\app_icon.png;.",
        '--add-data', "$root\Assistant\icons;icons",
        '--add-data', "$root\Assistant\ui_icons;ui_icons",
        '--collect-all', 'dxcam',
        '--collect-data', 'customtkinter',
        '--hidden-import', 'PIL._tkinter_finder',
        '--hidden-import', 'cv2',
        'launcher.py'
    )
}
finally {
    Pop-Location
}

Copy-Item "$work\Dist\ZZZDiscSuite\*" $stage -Recurse -Force

# No third-party OCR binaries are redistributed. Remove the optional video plugin
# from the freshly staged OpenCV wheel; DXcam needs RGB conversion, not VideoIO.
Write-Host "`n[3/7] Trimming unused video components and testing frozen runtime..." -ForegroundColor Cyan
Get-ChildItem -LiteralPath $stage -Recurse -File | Where-Object {
    $_.Name -match '^opencv_videoio_ffmpeg.*\.dll$'
} | ForEach-Object { Write-Host "Removing $($_.Name)"; Remove-Item -LiteralPath $_.FullName -Force }
$remaining = @(Get-ChildItem -LiteralPath $stage -Recurse -File | Where-Object {$_.Name -match 'ffmpeg|^av(codec|format|util|device|filter).*\.dll$|^sw(scale|resample).*\.dll$' -and $_.Extension -in '.dll','.pyd','.exe'})
if ($remaining.Count) { throw 'Unexpected FFmpeg binary remains in Stage; review before packaging.' }
$smoke = Join-Path $work 'frozen-smoke.txt'
if (Test-Path -LiteralPath $smoke) { Remove-Item -LiteralPath $smoke -Force }
$env:ZZZ_BUILD_SMOKE = $smoke
try {
    $process = Start-Process -FilePath "$stage\ZZZDiscSuite.exe" -ArgumentList '--build-smoke-test' -PassThru -Wait
    if ($process.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $smoke) -or (Get-Content -LiteralPath $smoke -Raw).Trim() -ne 'OK') { throw "Frozen runtime smoke test failed. Inspect $smoke." }
} finally { Remove-Item Env:ZZZ_BUILD_SMOKE -ErrorAction SilentlyContinue }
# Collect third-party licenses
Write-Host "`n[4/7] Collecting third-party licenses..." -ForegroundColor Cyan

$licenses = Join-Path $stage 'Licenses'

New-Item -ItemType Directory -Force $licenses | Out-Null

$pythonPackages = & $py -m pip freeze

if ($LASTEXITCODE -ne 0) {
    throw 'Unable to collect Python package versions.'
}

$pythonPackages |
    Set-Content "$licenses\python-packages.txt" -Encoding UTF8

Get-ChildItem "$venv\Lib\site-packages" -Directory -Filter '*.dist-info' |
    ForEach-Object {
        $dst = Join-Path $licenses $_.Name

        New-Item -ItemType Directory -Force $dst | Out-Null

        Get-ChildItem $_.FullName -File |
            Where-Object {
                $_.Name -match 'license|notice|copying|metadata'
            } |
            Copy-Item -Destination $dst

        if (Test-Path "$($_.FullName)\licenses") {
            Copy-Item "$($_.FullName)\licenses" $dst -Recurse
        }
    }

$pythonLicense = (
    & $py -c "import sys; from pathlib import Path; print(Path(sys.base_prefix) / 'LICENSE.txt')" |
    Select-Object -Last 1
)

if ($LASTEXITCODE -ne 0) {
    throw 'Unable to locate Python license.'
}

if ($pythonLicense -and (Test-Path -LiteralPath $pythonLicense)) {
    Copy-Item $pythonLicense "$licenses\Python-LICENSE.txt"
}

Copy-Item "$root\THIRD_PARTY.md" $licenses
Copy-Item "$root\COPYRIGHT_NOTICE.txt" "$stage\Copyright.txt"
Copy-Item "$root\Assistant\ui_icons\NOTICE.txt" "$licenses\Font-Awesome-NOTICE.txt"
Copy-Item "$root\Assistant\ui_icons\LICENSE.txt" "$licenses\Font-Awesome-LICENSE.txt"
Copy-Item "$root\Assistant\third_party\Roboto-LICENSE.txt" "$licenses\Roboto-LICENSE.txt"
Run $py @(
    "$root\Assistant\audit_ctk_fonts.py",
    $stage
)

# Build UWP Game Bar widget
Write-Host "`n[5/7] Building Game Bar widget..." -ForegroundColor Cyan

$pkgDir = Join-Path $work 'AppxPackages'

if (Test-Path $pkgDir) {
    Remove-Item -LiteralPath $pkgDir -Recurse -Force
}

New-Item -ItemType Directory -Force $pkgDir | Out-Null

Run $msbuild @(
    "$root\Widget\DiscWidget\DiscWidget.csproj",
    '/restore',
    '/t:Rebuild',
    '/p:Configuration=Release',
    '/p:Platform=x64',
    # Public release candidate: use the normal Release .NET Native toolchain.
    '/p:UseDotNetNativeToolchain=true',
    '/p:AppxBundle=Never',
    '/p:UapAppxPackageBuildMode=SideloadOnly',
    '/p:GenerateAppxPackageOnBuild=true',
    '/p:AppxPackageSigningEnabled=false',
    "/p:AppxPackageDir=$pkgDir/"
)

$packages = @(
    Get-ChildItem -LiteralPath $pkgDir -Recurse -File |
        Where-Object {
            $_.Extension -in '.appx', '.msix' -and
            $_.FullName -notmatch '\\Dependencies\\'
        }
)

if ($packages.Count -ne 1) {
    throw "Expected one x64 widget package, got $($packages.Count). Inspect $pkgDir."
}

# Sign Game Bar widget with the existing Beta 0.1.0 publisher.
Write-Host "`n[6/7] Signing Game Bar widget..." -ForegroundColor Cyan

$gb = Join-Path $stage 'GameBar'

New-Item -ItemType Directory -Force $gb | Out-Null

$pkg = Join-Path $gb ('DiscWidget' + $packages[0].Extension)

Copy-Item $packages[0].FullName $pkg

Run $signtool @(
    'sign',
    '/fd', 'SHA256',
    '/sha1', $cert.Thumbprint,
    '/s', 'My',
    $pkg
)

Export-Certificate `
    -Cert $cert `
    -FilePath "$gb\BetaPublisher.cer" |
    Out-Null

$dep = Join-Path $packages[0].Directory.FullName 'Dependencies'

if (Test-Path $dep) {
    New-Item -ItemType Directory -Force "$gb\Dependencies" | Out-Null

    Get-ChildItem -LiteralPath $dep -File |
        Where-Object {
            $_.Extension -in '.appx', '.msix'
        } |
        Copy-Item -Destination "$gb\Dependencies"

    if (Test-Path "$dep\x64") {
        Copy-Item "$dep\x64" "$gb\Dependencies" -Recurse
    }
}

$packageHash = (Get-FileHash $pkg -Algorithm SHA256).Hash
$certificateHash = (Get-FileHash "$gb\BetaPublisher.cer" -Algorithm SHA256).Hash

@(
    "Certificate thumbprint: $($cert.Thumbprint)"
    "Package SHA256: $packageHash"
    "Certificate SHA256: $certificateHash"
) | Set-Content "$gb\Release-fingerprints.txt" -Encoding UTF8

# Copy notices from the exact restored NuGet packages, not SDK directories.
$assetsFile = Join-Path $root 'Widget\DiscWidget\obj\project.assets.json'
if (-not (Test-Path -LiteralPath $assetsFile)) { throw 'Missing NuGet restore metadata.' }
$assets = Get-Content -LiteralPath $assetsFile -Raw | ConvertFrom-Json
$nugetLicenses = Join-Path $licenses 'NuGet'
New-Item -ItemType Directory -Force $nugetLicenses | Out-Null
foreach ($lib in $assets.libraries.PSObject.Properties) {
    if ($lib.Value.type -ne 'package' -or $lib.Name -notmatch '^[A-Za-z0-9._-]+/[A-Za-z0-9._+-]+$') { continue }
    foreach ($cache in $assets.packageFolders.PSObject.Properties.Name) {
        $pkgPath = Join-Path $cache $lib.Value.path
        if (-not (Test-Path -LiteralPath $pkgPath)) { continue }
        $dest = Join-Path $nugetLicenses ($lib.Name.Replace('/','_'))
        Get-ChildItem -LiteralPath $pkgPath -Recurse -File | Where-Object {
            $_.Name -match 'license|notice|redist|distributable|copying|\.nuspec$' -and $_.Length -lt 5000000 -and $_.Extension -in '.txt','.md','.html','.htm','.xml','.nuspec','.rtf',''
        } | ForEach-Object {
            $rel = $_.FullName.Substring($pkgPath.Length+1)
            $target = Join-Path $dest $rel
            New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
            Copy-Item -LiteralPath $_.FullName -Destination $target -Force
        }
        break
    }
}
# Verify the actual packaged manifest and all offline framework dependencies
# before building the installer. Missing dependencies are a build error.
Run $py @("$root\Assistant\widget_install.py", '--validate-bundle', $gb)
Run $py @("$root\Assistant\validate_public_bundle.py", $gb)

Copy-Item "$root\TESTER_README.md" "$stage\Readme.txt"
Copy-Item "$root\BETA_TERMS.txt" "$stage\BetaTerms.txt"

# Compile installer
Write-Host "`n[7/7] Compiling beta installer..." -ForegroundColor Cyan

Run $InnoCompiler @(
    "/DStageDir=$stage",
    "/DOutputDir=$out",
    "$root\Installer.iss"
)

Get-ChildItem $out -Filter 'ZZZ_Disc_Suite_Beta_0.1.14_Setup.exe' |
    Get-FileHash -Algorithm SHA256 |
    Format-List

Write-Host "`nBUILD COMPLETED" -ForegroundColor Green
Write-Host "Installer location: $out"
Write-Host 'Test on a clean Windows x64 PC before distributing.'
Write-Host 'Review third-party licenses and the private beta certificate.'
