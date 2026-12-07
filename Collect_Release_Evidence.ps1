[CmdletBinding()]
param([string]$BuilderDir=$PSScriptRoot)
$ErrorActionPreference='Stop'
if ([string]::IsNullOrWhiteSpace($BuilderDir)) { $BuilderDir = Split-Path -Parent $MyInvocation.MyCommand.Path }
$root=(Resolve-Path -LiteralPath $BuilderDir).Path
$stage=Join-Path $root 'Build\Stage'
if(!(Test-Path -LiteralPath $stage)){throw 'Build\Stage not found. Run a build first.'}
$out=Join-Path $root ('ReleaseEvidence_0.1.14_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
New-Item -ItemType Directory -Force $out | Out-Null
Add-Type -AssemblyName System.IO.Compression.FileSystem
$rows=foreach($f in (Get-ChildItem -LiteralPath $stage -Recurse -File)){
  $relative=$f.FullName.Substring($stage.Length+1)
  [pscustomobject]@{File=$relative;Bytes=$f.Length;SHA256=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash;FileVersion=$f.VersionInfo.FileVersion;ProductVersion=$f.VersionInfo.ProductVersion;Company=$f.VersionInfo.CompanyName}
}
$rows | Export-Csv -LiteralPath (Join-Path $out 'stage-files.csv') -NoTypeInformation -Encoding UTF8
$packages=foreach($f in (Get-ChildItem -LiteralPath (Join-Path $stage 'GameBar') -Recurse -File | Where-Object {$_.Extension -in '.appx','.msix'})){
  $z=[IO.Compression.ZipFile]::OpenRead($f.FullName)
  try{
    $entry=$z.GetEntry('AppxManifest.xml'); if(!$entry){throw "Missing manifest: $($f.Name)"}
    $reader=[IO.StreamReader]::new($entry.Open()); try{$manifest=$reader.ReadToEnd()}finally{$reader.Dispose()}
    $name=$f.FullName.Substring($stage.Length+1) -replace '[^a-zA-Z0-9._-]','_'
    $manifest | Set-Content -LiteralPath (Join-Path $out ($name+'.manifest.xml')) -Encoding UTF8
    $sig=Get-AuthenticodeSignature -LiteralPath $f.FullName
    [pscustomobject]@{File=$name;Signature=[string]$sig.Status;Publisher=$sig.SignerCertificate.Subject;Thumbprint=$sig.SignerCertificate.Thumbprint}
  }finally{$z.Dispose()}
}
$packages | Export-Csv -LiteralPath (Join-Path $out 'widget-packages.csv') -NoTypeInformation -Encoding UTF8
$ocr=Join-Path $stage 'OCR\tesseract.exe'
if(Test-Path -LiteralPath $ocr){& $ocr --version | Set-Content -LiteralPath (Join-Path $out 'tesseract-version.txt') -Encoding UTF8}
if(Test-Path -LiteralPath (Join-Path $stage 'Licenses')){Copy-Item -LiteralPath (Join-Path $stage 'Licenses') -Destination $out -Recurse -Force}
$ocrNotices=Join-Path $out 'OCR-notices'; New-Item -ItemType Directory -Force $ocrNotices | Out-Null
if(Test-Path -LiteralPath (Join-Path $stage 'OCR')) { Get-ChildItem -LiteralPath (Join-Path $stage 'OCR') -Recurse -File | Where-Object {$_.Name -match 'license|notice|copying|authors|readme' -and $_.Length -lt 5000000} | ForEach-Object {
  $relative=$_.FullName.Substring((Join-Path $stage 'OCR').Length+1);$destination=Join-Path $ocrNotices $relative;New-Item -ItemType Directory -Force (Split-Path $destination) | Out-Null;Copy-Item -LiteralPath $_.FullName -Destination $destination -Force
}
}
# Only record package IDs/versions from project.assets.json, never restore paths or environment variables.
$assets=Join-Path $root 'Widget\DiscWidget\obj\project.assets.json'
if(Test-Path -LiteralPath $assets){
  $obj=Get-Content -LiteralPath $assets -Raw | ConvertFrom-Json
  $ids=@($obj.libraries.PSObject.Properties.Name)
  $ids | Set-Content -LiteralPath (Join-Path $out 'nuget-packages.txt') -Encoding UTF8
  $nugetOut=Join-Path $out 'NuGet-notices';New-Item -ItemType Directory -Force $nugetOut | Out-Null
  foreach($id in $ids){
    if($id -notmatch '^[A-Za-z0-9._-]+/[A-Za-z0-9._+-]+$'){continue}
    $relative=$id.ToLowerInvariant().Replace('/','\')
    foreach($cache in $obj.packageFolders.PSObject.Properties.Name){
      $pkgPath=Join-Path $cache $relative
      if(!(Test-Path -LiteralPath $pkgPath)){continue}
      $dest=Join-Path $nugetOut ($id.Replace('/','_'))
      New-Item -ItemType Directory -Force $dest | Out-Null
      Get-ChildItem -LiteralPath $pkgPath -Recurse -File | Where-Object {$_.Name -match 'license|notice|redist|distributable|copying|\.nuspec$' -and $_.Length -lt 5000000 -and $_.Extension -in '.txt','.md','.html','.htm','.xml','.nuspec','.rtf',''} | ForEach-Object {
        $rel=$_.FullName.Substring($pkgPath.Length+1);$to=Join-Path $dest $rel
        New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null
        Copy-Item -LiteralPath $_.FullName -Destination $to -Force
      }
      break
    }
  }
}
$py=Join-Path $root 'Build\venv\Scripts\python.exe'
if(Test-Path -LiteralPath $py){
  & $py --version | Set-Content -LiteralPath (Join-Path $out 'python-version.txt') -Encoding UTF8
  & $py -m pip freeze | Set-Content -LiteralPath (Join-Path $out 'python-packages.txt') -Encoding UTF8
  & $py -c "import cv2; print(cv2.getBuildInformation())" | Set-Content -LiteralPath (Join-Path $out 'opencv-build-info.txt') -Encoding UTF8
}
# Hash the exact source files used in the build. Do not include generated files, caches or signing material.
$sourceFiles=@(Get-ChildItem -LiteralPath (Join-Path $root 'Assistant') -Recurse -File | Where-Object {$_.FullName -notmatch '\\__pycache__\\' -and $_.Extension -ne '.pyc'})
$sourceFiles+=@(Get-ChildItem -LiteralPath (Join-Path $root 'Widget') -Recurse -File | Where-Object {$_.FullName -notmatch '\\(obj|bin|\.vs)\\'})
$sourceFiles+=@(Get-ChildItem -LiteralPath $root -File | Where-Object {$_.Name -in 'Build_Beta.ps1','Build_Beta.bat','Installer.iss','BETA_TERMS.txt','COPYRIGHT_NOTICE.txt','THIRD_PARTY.md'})
$sourceFiles | ForEach-Object {[pscustomobject]@{File=$_.FullName.Substring($root.Length+1);SHA256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}} | Export-Csv -LiteralPath (Join-Path $out 'source-hashes.csv') -NoTypeInformation -Encoding UTF8
$release=Join-Path $root 'Release'
if(Test-Path -LiteralPath $release){Get-ChildItem -LiteralPath $release -File -Filter 'ZZZ_Disc_Suite_Beta_0.1.14_Setup.exe' | ForEach-Object {
  $sig=Get-AuthenticodeSignature -LiteralPath $_.FullName
  [pscustomobject]@{File=$_.Name;Bytes=$_.Length;SHA256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash;Signature=[string]$sig.Status;Signer=$sig.SignerCertificate.Subject}
} | Export-Csv -LiteralPath (Join-Path $out 'installers.csv') -NoTypeInformation -Encoding UTF8}
Write-Host "Evidence collected locally in $out. Review for personal information; evidence is not a license clearance."
