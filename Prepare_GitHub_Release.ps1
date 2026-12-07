[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$repo='mIsHo000/ZZZ-Disc-Suite'
$tag='v0.1.14'
$name='ZZZ_Disc_Suite_Beta_0.1.14_Setup.exe'
function Run([string]$exe,[string[]]$a){ & $exe @a; if($LASTEXITCODE -ne 0){throw "$exe failed ($LASTEXITCODE)"} }
function Read-Run([string]$exe,[string[]]$a){ $r=& $exe @a; if($LASTEXITCODE -ne 0){throw "$exe failed ($LASTEXITCODE)"}; return ($r -join "`n") }
try {
    $gh=(Get-Command gh.exe -ErrorAction Stop).Source
    $git=(Get-Command git.exe -ErrorAction Stop).Source
    $py=Join-Path $root 'Build\venv\Scripts\python.exe'
    $installer=Join-Path $root "Release\$name"
    if(!(Test-Path -LiteralPath $installer -PathType Leaf)){throw 'Build 0.1.14 first.'}
    if(!(Test-Path -LiteralPath $py -PathType Leaf)){throw 'Build Python environment not found.'}
    $evidence=Get-ChildItem -LiteralPath $root -Directory -Filter 'ReleaseEvidence_0.1.14_*' | Sort-Object Name -Descending | Select-Object -First 1
    if(!$evidence){throw 'Run Collect_Release_Evidence.bat after the final build.'}
    $hash=(Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash
    $record=@(Import-Csv -LiteralPath (Join-Path $evidence.FullName 'installers.csv') | Where-Object {$_.File -eq $name})
    if($record.Count -ne 1 -or $record[0].SHA256 -ne $hash -or [long]$record[0].Bytes -ne (Get-Item -LiteralPath $installer).Length){throw 'Installer differs from the audited installer. Run the evidence collector again after the correct build.'}
    # The helper verifies the audited runtime sources against the exact allowlisted export.
    $archive=Read-Run $py @((Join-Path $root 'prepare_release_source.py'),$evidence.FullName)
    if(!(Test-Path -LiteralPath $archive -PathType Leaf)){throw 'Source archive not found.'}
    $user=Read-Run $gh @('api','--hostname','github.com','user','--jq','.login')
    if($user -ine 'mIsHo000'){throw "Unexpected GitHub account: $user. Log in to the repository owner's account."}
    $info=(Read-Run $gh @('repo','view',$repo,'--json','nameWithOwner,isPrivate,defaultBranchRef'))|ConvertFrom-Json
    if($info.nameWithOwner -ine $repo -or $info.isPrivate){throw 'Expected existing PUBLIC project repository.'}
    $branch=$info.defaultBranchRef.name
    if(!$branch){throw 'No default branch.'}
    $tags=(Read-Run $gh @('api','--paginate',"repos/$repo/releases?per_page=100",'--jq','.[].tag_name')) -split "`n"
    if($tags -contains $tag){throw "A release for $tag already exists. Review it manually; no overwrite."}
    Write-Host "Repository: $repo (PUBLIC)"
    Write-Host "Installer: $installer"
    Write-Host "SHA-256: $hash"
    Write-Host "Evidence: $($evidence.Name)"
    Write-Host 'The source commit becomes public immediately on push. The installer will only be uploaded to a draft pre-release. Existing releases are never replaced.'
    Write-Host 'Proceed only after testing the new Windows build and reviewing the exact licenses/redistribution conditions, assets and beta terms.'
    if((Read-Host 'Type PREPARE to clone and stage') -cne 'PREPARE'){throw 'Cancelled.'}
    $tmp=Join-Path ([IO.Path]::GetTempPath()) ('ZZZRelease-'+[Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $tmp | Out-Null
    $clone=Join-Path $tmp 'repo';$source=Join-Path $tmp 'source'
    Run $gh @('repo','clone',$repo,$clone)
    Expand-Archive -LiteralPath $archive -DestinationPath $source
    Push-Location $clone
    try {
        $tagExists=Read-Run $git @('ls-remote','--tags','origin',"refs/tags/$tag")
        if($tagExists){throw "Tag $tag already exists. No overwrite."}
        Run $git @('config','user.name',$user)
        $id=Read-Run $gh @('api','--hostname','github.com','user','--jq','.id')
        Run $git @('config','user.email',"$id+$user@users.noreply.github.com")
        foreach($file in (Get-ChildItem -LiteralPath $source -Recurse -File -Force)){
            $rel=$file.FullName.Substring($source.Length+1)
            $dest=Join-Path $clone $rel
            New-Item -ItemType Directory -Force (Split-Path $dest -Parent) | Out-Null
            Copy-Item -LiteralPath $file.FullName -Destination $dest -Force
            Run $git @('add','--',$rel)
        }
        Run $git @('--no-pager','diff','--cached','--stat')
        Run $git @('--no-pager','diff','--cached','--name-status')
        & $git diff --cached --quiet
        $diff=$LASTEXITCODE
        if($diff -eq 1){Run $git @('commit','-m','Prepare public beta v0.1.14')}
        elseif($diff -ne 0){throw 'git diff failed.'}
        $commit=Read-Run $git @('rev-parse','HEAD')
        if((Read-Host 'Type PUSH to publish the source commit and create the draft') -cne 'PUSH'){throw "Cancelled. Local working directory: $tmp"}
        # Recheck the installer immediately before sending it; never upload a stale hash.
        if((Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash -ne $hash){throw 'Installer changed during preparation.'}
        Run $git @('push','origin',"HEAD:refs/heads/$branch")
        $sum=Join-Path $tmp 'SHA256SUMS.txt'
        "$hash  $name" | Set-Content -LiteralPath $sum -Encoding ASCII
        $notes=Join-Path $tmp 'RELEASE_NOTES.md'
        $body=Get-Content -LiteralPath (Join-Path $source 'RELEASE_NOTES.md') -Raw -Encoding UTF8
        $body+="`r`n## Installer checksum`r`n`r`nSHA-256: $hash`r`n"
        [IO.File]::WriteAllText($notes,$body,[Text.UTF8Encoding]::new($false))
        Run $gh @('release','create',$tag,$installer,$sum,'--repo',$repo,'--target',$commit,'--draft','--prerelease','--title','v0.1.14 - Public Beta','--notes-file',$notes)
        $verify=Join-Path $tmp 'download';New-Item -ItemType Directory -Path $verify | Out-Null
        Run $gh @('release','download',$tag,'--repo',$repo,'--dir',$verify,'--pattern',$name,'--pattern','SHA256SUMS.txt')
        if((Get-FileHash -LiteralPath (Join-Path $verify $name) -Algorithm SHA256).Hash -ne $hash){throw 'Uploaded installer hash differs.'}
        if((Get-FileHash -LiteralPath (Join-Path $verify 'SHA256SUMS.txt') -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $sum -Algorithm SHA256).Hash){throw 'Uploaded checksum file differs.'}
        Write-Host "Draft created; uploaded assets verified. Review and publish manually at https://github.com/$repo/releases" -ForegroundColor Green
        Start-Process "https://github.com/$repo/releases"
    } finally {Pop-Location}
} catch {Write-Host $_ -ForegroundColor Red; Write-Host 'If source was already pushed or a draft exists, review GitHub before retrying.';exit 1}
