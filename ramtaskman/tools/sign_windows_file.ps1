# Sign and verify the release files with the certificate selected by the operator.
[CmdletBinding(DefaultParameterSetName = 'Verify')]
param(
    [Parameter(Mandatory)]
    [string]$Path,
    [Parameter(Mandatory, ParameterSetName = 'Certificate')]
    [string]$CertificatePath,
    [Parameter(Mandatory, ParameterSetName = 'Verify')]
    [string]$ExpectedThumbprint,
    [Parameter(Mandatory, ParameterSetName = 'Verify')]
    [Parameter(ParameterSetName = 'Certificate')]
    [switch]$VerifyOnly
)

$ErrorActionPreference = 'Stop'
$file = Get-Item -LiteralPath $Path
if ($file.PSIsContainer -or $file.Extension -notin @('.exe', '.msi')) {
    throw "Expected a Windows EXE or MSI: $Path"
}

function Assert-OfficialCertificate($Certificate) {
    if (-not $Certificate -or $Certificate.Subject -notmatch 'Umberto Giacobbi' -or
        $Certificate.Issuer -notmatch 'Certum' -or $Certificate.Subject -eq $Certificate.Issuer) {
        throw 'The selected certificate is not the official personal Certum certificate.'
    }
}
if ($CertificatePath) {
    $cer = (Get-Item -LiteralPath $CertificatePath).FullName
    $certificate = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new($cer)
    try {
        Assert-OfficialCertificate $certificate
        $ExpectedThumbprint = $certificate.Thumbprint
    } finally { $certificate.Dispose() }
}
if ($ExpectedThumbprint -notmatch '^[0-9a-fA-F]{40}$') {
    throw 'Supply the exact public certificate thumbprint (40 hex characters).'
}

$tool = Get-Command signtool.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($tool) {
    $signTool = $tool.Source
} else {
    $sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits/10/bin'
    $signTool = Get-ChildItem -LiteralPath $sdk -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^\d+\.\d+\.\d+\.\d+$' } |
        Sort-Object { [version]$_.Name } -Descending |
        ForEach-Object { Join-Path $_.FullName 'x64/signtool.exe' } |
        Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
        Select-Object -First 1
}
if (-not $signTool) { throw 'Install the Windows SDK SignTool or add it to PATH.' }
if (-not $VerifyOnly) {
    $storeCertificate = Get-Item -LiteralPath "Cert:/CurrentUser/My/$ExpectedThumbprint" -ErrorAction SilentlyContinue
    if (-not $storeCertificate -or -not $storeCertificate.HasPrivateKey) {
        throw 'Connect SimplySign Desktop in this Windows account before signing.'
    }
    Assert-OfficialCertificate $storeCertificate
    & $signTool sign /s My /sha1 $ExpectedThumbprint /fd SHA256 /tr http://time.certum.pl /td SHA256 $file.FullName
    if ($LASTEXITCODE -ne 0) { throw "SignTool sign failed for $($file.Name), exit code $LASTEXITCODE." }
}
& $signTool verify /pa /all /tw /v $file.FullName
if ($LASTEXITCODE -ne 0) { throw "SignTool verify failed for $($file.Name), exit code $LASTEXITCODE." }

$signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
Assert-OfficialCertificate $signature.SignerCertificate
if ($signature.Status -ne 'Valid' -or $signature.SignatureType -ne 'Authenticode' -or
    $signature.SignerCertificate.Thumbprint -ne $ExpectedThumbprint -or
    -not $signature.TimeStamperCertificate) {
    throw "The file does not have the expected valid Windows signature: $($file.Name)"
}
