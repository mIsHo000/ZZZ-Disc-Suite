"""Private beta Game Bar deployment. Only the exact publisher import may elevate.

Manifest/dependency logic is platform independent and unit tested. Windows
PowerShell is used only for certificate/signature and AppX platform operations.
"""
import base64
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import threading
from datetime import datetime
import xml.etree.ElementTree as ET
import zipfile

NEEDS_TRUST = 10
PACKAGE_NAME = 'ZZZDiscAssistant.GameBarBeta'
PUBLISHER = 'CN=ZZZDiscAssistantLocal'
# Existing Beta 0.1.0 public certificate (not a private key). Do not silently rotate.
EXPECTED_THUMBPRINT = '98107FD525372A93D7EF7B987ECBCFFAFCA04985'
PACKAGE_VERSION = '0.6.8.0'


def encoded(command):
    """Windows PowerShell 5.1 EncodedCommand: UTF-16LE, no nested quote loss."""
    return base64.b64encode(command.encode('utf-16-le')).decode('ascii')


def digest(path):
    sha = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            sha.update(chunk)
    return sha.hexdigest().upper()


def version(value):
    parts = str(value).split('.')
    if len(parts) != 4 or any(not p.isdigit() or not 0 <= int(p) <= 65535 for p in parts):
        raise ValueError(f'Invalid AppX version: {value}')
    return tuple(map(int, parts))


@dataclass(frozen=True)
class Requirement:
    name: str
    publisher: str
    minimum: tuple


@dataclass(frozen=True)
class Package:
    name: str
    publisher: str
    version: tuple
    architecture: str
    path: Path
    framework: bool
    dependencies: tuple


def local_name(tag):
    return tag.rsplit('}', 1)[-1]


def children(node, name):
    return [child for child in node if local_name(child.tag) == name] if node is not None else []


def first(node, name):
    return next(iter(children(node, name)), None)


def read_package(path):
    path = Path(path)
    with zipfile.ZipFile(path) as z:
        item = z.getinfo('AppxManifest.xml')
        if item.file_size > 2_000_000:
            raise ValueError(f'Unexpectedly large manifest: {path.name}')
        root = ET.fromstring(z.read(item))
    identity = first(root, 'Identity')
    if local_name(root.tag) != 'Package' or identity is None:
        raise ValueError(f'Invalid AppX manifest: {path.name}')
    dependencies = []
    for dep in children(first(root, 'Dependencies'), 'PackageDependency'):
        # Optional framework declarations do not need to be installed.
        if any(local_name(k) == 'Optional' and v.lower() == 'true' for k,v in dep.attrib.items()):
            continue
        # All dependencies in this SDK's emitted manifests have explicit publishers.
        # Fail closed on unknown identity instead of accepting any publisher.
        if not dep.get('Name') or not dep.get('Publisher') or not dep.get('MinVersion'):
            raise ValueError(f'Incomplete dependency identity in {path.name}')
        dependencies.append(Requirement(dep.attrib['Name'], dep.attrib['Publisher'], version(dep.attrib['MinVersion'])))
    fw = first(first(root, 'Properties'), 'Framework')
    return Package(identity.attrib['Name'], identity.attrib['Publisher'], version(identity.attrib['Version']),
                   identity.get('ProcessorArchitecture','neutral').lower(), path,
                   fw is not None and (fw.text or '').strip().lower() == 'true', tuple(dependencies))


def matches(name, publisher, ver, arch, requirement, target_arch):
    return (name.casefold() == requirement.name.casefold() and
            publisher.casefold() == requirement.publisher.casefold() and
            ver >= requirement.minimum and arch.lower() in (target_arch.lower(), 'neutral'))


def dependency_plan(main, candidates, installed, log=lambda _: None):
    """Choose only missing/incompatible manifest requirements, including transitive ones.

    Installed is the current user's healthy framework inventory from Get-AppxPackage.
    Prefer the highest compatible bundled version, never a different publisher/arch.
    """
    selected = {}
    queue = list(main.dependencies)
    while queue:
        req = queue.pop(0)
        present = [f for f in installed if str(f.get('Status','')).casefold() == 'ok' and
                   matches(f['Name'],f['Publisher'],version(f['Version']),f['Architecture'],req,main.architecture)]
        if present:
            best = max(present,key=lambda f:version(f['Version']))
            log(f'Dependency satisfied: {req.name} {best["Version"]} ({best["Architecture"]})')
            continue
        options = [c for c in candidates if c.framework and matches(c.name,c.publisher,c.version,c.architecture,req,main.architecture)]
        if not options:
            raise ValueError(f'Missing required framework {req.name} >= {".".join(map(str,req.minimum))} ({main.architecture}). Reinstall from a complete beta package.')
        pick = max(options, key=lambda c:(c.version,c.architecture == main.architecture,str(c.path)))
        key = (pick.name.casefold(),pick.publisher.casefold(),pick.architecture)
        if key not in selected:
            selected[key] = pick
            log(f'Selected dependency: {pick.name} {".".join(map(str,pick.version))} ({pick.architecture}); missing/incompatible')
            queue.extend(pick.dependencies)
        elif selected[key].version < pick.version:
            selected[key] = pick
            queue.extend(pick.dependencies)
    return list(selected.values())


def candidates_for(folder):
    return [read_package(p) for p in sorted((Path(folder)/'Dependencies').rglob('*'))
            if p.is_file() and p.suffix.lower() in ('.appx','.msix')]


@dataclass(frozen=True)
class Bundle:
    package: Package
    cert: bytes
    thumb: str
    sha256: str


def bundle_info(folder):
    folder = Path(folder)
    packages = list(folder.glob('*.msix')) + list(folder.glob('*.appx'))
    cert = folder / 'BetaPublisher.cer'
    if len(packages) != 1 or not cert.is_file():
        raise ValueError('Packaged widget is missing. Reinstall Disc Suite.')
    raw = cert.read_bytes()
    thumb = hashlib.sha1(raw).hexdigest().upper()  # Windows certificate identifier
    if thumb != EXPECTED_THUMBPRINT:
        raise ValueError('Unexpected beta publisher certificate. Do not trust it; obtain a verified installer.')
    metadata = (folder / 'Release-fingerprints.txt').read_text(encoding='utf-8-sig')
    values = dict(line.split(': ', 1) for line in metadata.splitlines() if ': ' in line)
    package_hash = digest(packages[0])
    if (values.get('Certificate thumbprint','').upper() != thumb or
            values.get('Certificate SHA256','').upper() != hashlib.sha256(raw).hexdigest().upper() or
            values.get('Package SHA256','').upper() != package_hash):
        raise ValueError('Widget package or certificate fingerprint mismatch. Reinstall from a trusted source.')
    package = read_package(packages[0])
    if (package.name != PACKAGE_NAME or package.publisher != PUBLISHER or package.architecture != 'x64' or
            package.version != version(PACKAGE_VERSION) or package.framework):
        raise ValueError('Unexpected widget package identity or version.')
    return Bundle(package,raw,thumb,package_hash)


def powershell_path():
    return str(Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe')


PS_HEADER = r'''
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
try {
'''
PS_FOOTER = r'''
} catch {
    Write-Output "FAILED: $($_.Exception.Message)"
    Write-Output "HRESULT: $('0x{0:X8}' -f $_.Exception.HResult)"
    Write-Output ($_ | Out-String)
    if ($_.ErrorDetails) { Write-Output $_.ErrorDetails.Message }
    if ($_.Exception.InnerException) { Write-Output $_.Exception.InnerException.Message }
    exit 1
}
'''

# Read the exact signer and certificate validity before offering to trust it. On
# machines where WinVerifyTrust cannot return a signer for an untrusted package,
# inspect the signed CMS container. Full package validation is mandatory *after*
# trust and before registration; the pinned certificate is never substituted.
CHECK = r'''
$c = [Security.Cryptography.X509Certificates.X509Certificate2]::new([Convert]::FromBase64String($env:ZZZ_CERT))
if ($c.Thumbprint -ne $env:ZZZ_THUMB -or $c.Subject -ne 'CN=ZZZDiscAssistantLocal' -or $c.HasPrivateKey -or $c.NotBefore -gt (Get-Date) -or $c.NotAfter -le (Get-Date)) { throw 'Unexpected or expired beta publisher certificate.' }
if ((Get-FileHash -LiteralPath $env:ZZZ_WIDGET -Algorithm SHA256).Hash -ne $env:ZZZ_HASH) { throw 'Widget changed after fingerprint verification.' }
$trusted = Test-Path -LiteralPath "Cert:\LocalMachine\TrustedPeople\$($c.Thumbprint)"
$sig = Get-AuthenticodeSignature -LiteralPath $env:ZZZ_WIDGET
$signer = $sig.SignerCertificate
if ($sig.Status -eq 'HashMismatch') { throw 'Widget package signature hash mismatch.' }
if ($trusted -and $sig.Status -ne 'Valid') { throw "Full MSIX signature verification failed: $($sig.StatusMessage)" }
if (!$signer) {
    if ($trusted) { throw 'Missing MSIX signer.' }
    Add-Type -AssemblyName System.Security
    $raw = [Convert]::FromBase64String($env:ZZZ_CMS)
    $cms = New-Object System.Security.Cryptography.Pkcs.SignedCms
    $cms.Decode($raw)
    $cms.CheckSignature($true)
    if ($cms.SignerInfos.Count -ne 1) { throw 'Unexpected MSIX signer count.' }
    $signer = $cms.SignerInfos[0].Certificate
}
if (!$signer -or $signer.Thumbprint -ne $c.Thumbprint) { throw 'MSIX signer does not match beta certificate.' }
[pscustomobject]@{Trusted=$trusted;Status=[string]$sig.Status;Signer=$signer.Thumbprint;Subject=$signer.Subject} | ConvertTo-Json -Compress
'''

QUERY = r'''
$frameworks = @(Get-AppxPackage -PackageTypeFilter Framework | ForEach-Object {
    [pscustomobject]@{Name=$_.Name;Publisher=$_.Publisher;Version=[string]$_.Version;Architecture=[string]$_.Architecture;Status=[string]$_.Status}
})
$beta = @(Get-AppxPackage -Name 'ZZZDiscAssistant.GameBarBeta' | ForEach-Object {
    [pscustomobject]@{Name=$_.Name;Publisher=$_.Publisher;Version=[string]$_.Version;Architecture=[string]$_.Architecture;Status=[string]$_.Status;FullName=$_.PackageFullName}
})
$demo = @(Get-AppxPackage -Name 'ZZZDiscAssistant.GameBarDemo' | Select-Object -ExpandProperty PackageFullName)
[pscustomobject]@{User=[Security.Principal.WindowsIdentity]::GetCurrent().Name;Frameworks=$frameworks;Beta=$beta;Demo=$demo} | ConvertTo-Json -Compress -Depth 4
'''

# Elevated code contains the consented public certificate bytes, not a path to
# a user-writable script/file, and performs no deployment or application launch.
ELEVATED = r'''
$ErrorActionPreference = 'Stop'
try {
    $c = [Security.Cryptography.X509Certificates.X509Certificate2]::new([Convert]::FromBase64String('__CERT__'))
    if ($c.Thumbprint -ne '__THUMB__' -or $c.Subject -ne 'CN=ZZZDiscAssistantLocal' -or $c.HasPrivateKey -or $c.NotBefore -gt (Get-Date) -or $c.NotAfter -le (Get-Date)) { throw 'Invalid certificate.' }
    $s = [Security.Cryptography.X509Certificates.X509Store]::new([Security.Cryptography.X509Certificates.StoreName]::TrustedPeople,[Security.Cryptography.X509Certificates.StoreLocation]::LocalMachine)
    try { $s.Open([Security.Cryptography.X509Certificates.OpenFlags]::ReadWrite); $s.Add($c) }
    finally { $s.Close() }
    exit 0
} catch { exit 1 }
'''
TRUST = r'''
$proc = Start-Process -FilePath "$PSHOME\powershell.exe" -ArgumentList @('-NoProfile','-NonInteractive','-WindowStyle','Hidden','-EncodedCommand',$env:ZZZ_ELEVATED) -Verb RunAs -Wait -PassThru -ErrorAction Stop
if ($proc.ExitCode -ne 0 -or !(Test-Path -LiteralPath "Cert:\LocalMachine\TrustedPeople\$env:ZZZ_THUMB")) { throw 'Certificate import failed or was not approved.' }
Write-Output 'Certificate import verified.'
'''

VERIFY_DEPENDENCY = r'''
$sig = Get-AuthenticodeSignature -LiteralPath $env:ZZZ_DEP
if ($sig.Status -ne 'Valid' -or !$sig.SignerCertificate -or $sig.SignerCertificate.Subject -ne $env:ZZZ_PUBLISHER) { throw "Invalid dependency signature: $env:ZZZ_DEP ($($sig.Status))" }
Write-Output "Verified dependency: $env:ZZZ_DEP"
'''

DEPENDENCY_PATHS = r'''
# A top-level JSON array may be emitted as one pipeline object in PS 5.1.
# Use a named property and enumerate it explicitly to preserve separate paths.
$payload = ConvertFrom-Json -InputObject $env:ZZZ_DEPS
$deps = [string[]]@(foreach ($path in $payload.Paths) {
    if ($path -isnot [string] -or [string]::IsNullOrWhiteSpace($path)) { throw 'Invalid dependency path.' }
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Dependency file missing: $path" }
    Write-Host "Dependency path: $path"
    $path
})
Write-Output "DependencyPath count: $($deps.Count)"
'''

DEPLOY = r'''
if ((Get-FileHash -LiteralPath $env:ZZZ_WIDGET -Algorithm SHA256).Hash -ne $env:ZZZ_HASH) { throw 'Widget changed after fingerprint verification.' }
$sig = Get-AuthenticodeSignature -LiteralPath $env:ZZZ_WIDGET
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Thumbprint -ne $env:ZZZ_THUMB) { throw 'Full MSIX signature verification failed.' }
''' + DEPENDENCY_PATHS + r'''
$deploy = @{Path=$env:ZZZ_WIDGET;ErrorAction='Stop';ForceTargetApplicationShutdown=$true}
if ($deps.Count -gt 0) { $deploy.DependencyPath = [string[]]$deps }
Add-AppxPackage @deploy
Write-Output 'Add-AppxPackage completed.'
'''


def ps(command, env, log, timeout=60, as_json=False):
    result = subprocess.run([powershell_path(),'-NoProfile','-NonInteractive','-EncodedCommand',encoded(PS_HEADER+command+PS_FOOTER)],
                            env=dict(os.environ,**env), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            encoding='utf-8',errors='replace',creationflags=0x08000000,timeout=timeout)
    stdout, stderr = result.stdout.strip(),result.stderr.strip()
    if stdout:log(stdout)
    if stderr:log(stderr)
    if result.returncode:
        raise RuntimeError(next((s.split('FAILED: ',1)[1] for s in stdout.splitlines() if 'FAILED: ' in s),stderr or f'PowerShell exit {result.returncode}'))
    return json.loads(stdout) if as_json else stdout


def environment(info):
    # CMS is only used as a pre-trust fallback, never as the final MSIX integrity check.
    with zipfile.ZipFile(info.package.path) as z:
        signature = z.read('AppxSignature.p7x')
    if len(signature) <= 4 or signature[:4] != b'PKCX':
        raise ValueError('Invalid MSIX signature container.')
    return {'ZZZ_WIDGET':str(info.package.path),'ZZZ_THUMB':info.thumb,'ZZZ_HASH':info.sha256,
            'ZZZ_CERT':base64.b64encode(info.cert).decode('ascii'),
            'ZZZ_CMS':base64.b64encode(signature[4:]).decode('ascii')}


def check(info, log):
    env = environment(info)
    log(f'Widget {info.package.name} {".".join(map(str,info.package.version))}, certificate {info.thumb}')
    state = ps(CHECK,env,log,as_json=True)
    log(f'Machine TrustedPeople: {state["Trusted"]}; signature status: {state["Status"]}')
    return state,env


def registered(info, inventory):
    p = info.package
    return [b for b in inventory['Beta'] if b['Name']==p.name and b['Publisher']==p.publisher and
            b['Architecture'].lower()==p.architecture and b['Status'].lower()=='ok' and version(b['Version'])>=p.version]


def execute(info, phase, log):
    state,env = check(info,log)
    if phase == 'check':
        return 0 if state['Trusted'] else NEEDS_TRUST
    if not state['Trusted']:
        if phase != 'trust-install':
            raise RuntimeError('Certificate not trusted. Retry and approve the certificate prompt.')
        # The GUI has explicitly requested consent for this exact public cert.
        if info.thumb != EXPECTED_THUMBPRINT:
            raise RuntimeError('Unexpected publisher fingerprint.')
        command = ELEVATED.replace('__CERT__',env['ZZZ_CERT']).replace('__THUMB__',EXPECTED_THUMBPRINT)
        log('Requesting UAC only for certificate import.')
        ps(TRUST,dict(env,ZZZ_ELEVATED=encoded(command)),log,timeout=None)
        state,env = check(info,log)
        if not state['Trusted']:
            raise RuntimeError('Certificate trust was not established.')
    if state['Status'] != 'Valid':
        raise RuntimeError('Full MSIX signature verification failed.')
    inventory = ps(QUERY,{},log,as_json=True)
    log(f'Widget deployment account: {inventory["User"]}')
    for fw in inventory['Frameworks']:
        log(f'Installed framework: {fw["Name"]} {fw["Version"]} {fw["Architecture"]} {fw["Status"]}')
    for demo in inventory['Demo']:
        log(f'Separate development package retained: {demo}')
    for beta in inventory['Beta']:
        log(f'Existing beta: {beta["FullName"]} {beta["Status"]}')
    existing = registered(info,inventory)
    if existing:
        log(f'Current/newer beta already registered: {existing[0]["FullName"]}; no downgrade or redundant installation.')
        return 0
    selected = dependency_plan(info.package,candidates_for(info.package.path.parent),inventory['Frameworks'],log)
    for item in selected:
        ps(VERIFY_DEPENDENCY,{'ZZZ_DEP':str(item.path),'ZZZ_PUBLISHER':item.publisher},log)
    log(f'Installing widget with {len(selected)} dependency package(s). Only target app shutdown is allowed.')
    ps(DEPLOY,dict(env,ZZZ_DEPS=json.dumps({"Paths": [str(item.path) for item in selected]})),log,timeout=None)
    current = ps(QUERY,{},log,as_json=True)
    if not registered(info,current):
        raise RuntimeError('Deployment returned success but the beta package is not registered for this user.')
    log(f'Registered: {registered(info,current)[0]["FullName"]}')
    return 0


class WidgetJob:
    """Background worker with the poll/returncode interface used by the Tk UI."""
    def __init__(self,info,phase,file):
        self.returncode = None
        def log(message):
            file.write(f'{datetime.now().astimezone().isoformat()} {message}\n');file.flush()
        def worker():
            code = 1
            try:
                code = execute(info,phase,log)
            except Exception as exc:
                log(f'FAILED: {exc}')
            finally:
                log(f'Phase {phase} completed with exit {code}.')
                self.returncode = code
        self.thread = threading.Thread(target=worker,name='widget-install',daemon=False)
        self.thread.start()
    def poll(self):
        return self.returncode


def start_process(info, phase, log):
    return WidgetJob(info,phase,log)


def error_summary(path):
    text = Path(path).read_text(encoding='utf-8', errors='replace')
    codes = re.findall(r'0x[0-9A-Fa-f]{8}', text)
    messages = {
        '800B0109': 'Windows does not trust the beta publisher. Verify the fingerprint and approve certificate installation.',
        '80073D02': 'A required resource is in use. Close the apps named in the log and retry. Unrelated apps were not forcibly closed.',
        '80073CF3': 'A package dependency or version conflict was detected. See the log for the affected framework.',
        '800704C7': 'The administrator approval was cancelled. Retry or use Native window mode.',
        '80073D06': 'A newer package is already installed. No downgrade is allowed.'}
    code = next((c[2:].upper() for c in codes if c[2:].upper() in messages),'')
    failed = next((line.split('FAILED: ',1)[1] for line in reversed(text.splitlines()) if 'FAILED: ' in line),'Windows rejected widget installation.')
    if code: failed = '0x'+code+': '+messages[code]
    elif 'cancel' in failed.lower():failed='Administrator approval cancelled or deployment cancelled. Retry or use Native window mode.'
    return failed[:700] + '\n\nDetails: ' + str(path)


if __name__ == '__main__':
    import sys
    if len(sys.argv)!=3 or sys.argv[1]!='--validate-bundle':
        raise SystemExit('Usage: widget_install.py --validate-bundle GAMEBAR_FOLDER')
    info=bundle_info(sys.argv[2])
    plan=dependency_plan(info.package,candidates_for(sys.argv[2]),[],print)
    print(f'Complete offline dependency set: {len(plan)} framework package(s).')
