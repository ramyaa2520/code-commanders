param([ValidateSet('start','stop','status')] [string]$Action = 'start')
$ErrorActionPreference = 'Stop'
$local = Join-Path $PSScriptRoot '..\.local'
$bin = Join-Path $local 'node_modules\@embedded-postgres\windows-x64\native\bin'
$dataDir = Join-Path $local 'pgdata'
$config = Join-Path $PSScriptRoot '.env'
if (!(Test-Path "$bin\initdb.exe")) { throw 'Install the portable PostgreSQL binaries per README first.' }
if ($Action -ne 'start') {
    & "$bin\pg_ctl.exe" -D $dataDir $Action
    return
}
if (!(Test-Path "$dataDir\PG_VERSION")) {
    if (Test-Path $config) { throw 'Existing backend/.env found. Use the configured server or move that file before initializing a portable database.' }
    $password = [Guid]::NewGuid().ToString('N')
    $passwordFile = Join-Path $local 'init.pw'
    try {
        Set-Content -LiteralPath $passwordFile -Value $password -Encoding ascii
        & "$bin\initdb.exe" -D $dataDir -U cloudwise -A scram-sha-256 "--pwfile=$passwordFile" -E UTF8 --locale=C
        if ($LASTEXITCODE) { throw 'PostgreSQL initialization failed.' }
        Set-Content -LiteralPath $config -Encoding ascii -Value "DATABASE_URL=postgresql://cloudwise:$password@127.0.0.1:55432/cloudwise"
    } finally {
        Remove-Item -LiteralPath $passwordFile -ErrorAction SilentlyContinue
    }
}
& "$bin\pg_ctl.exe" -D $dataDir status | Out-Null
if ($LASTEXITCODE) {
    & "$bin\pg_ctl.exe" -D $dataDir -l "$local\postgres.log" -o "-h 127.0.0.1 -p 55432" -w start
    if ($LASTEXITCODE) { throw 'Check .local/postgres.log for startup errors.' }
}
