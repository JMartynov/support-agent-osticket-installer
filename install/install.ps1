<#
Installs the support agent for this user: no administrator rights, nothing outside one folder, no
other packages needed.
  powershell -ExecutionPolicy Bypass -File install.ps1             install and start the setup
  powershell -ExecutionPolicy Bypass -File install.ps1 -Check      only look whether this computer has everything
  powershell -ExecutionPolicy Bypass -File install.ps1 -NoSetup    only install
The folder is support-agent in your user folder, or SUPPORT_AGENT_HOME. To remove the program,
delete that folder after "support-agent undo".
#>
param([switch]$NoSetup, [switch]$Check)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$uvVersion = '@UV_VERSION@'
$homeFolder = if ($env:SUPPORT_AGENT_HOME) { $env:SUPPORT_AGENT_HOME } else { Join-Path $env:USERPROFILE 'support-agent' }
$app = [IO.Path]::Combine($homeFolder, 'app')
$log = [IO.Path]::Combine($homeFolder, 'install.log')
$bin = [IO.Path]::Combine($app, 'bin')
$uv = [IO.Path]::Combine($bin, 'uv.exe')
$python = [IO.Path]::Combine($app, 'venv\Scripts\python.exe')
$start = [IO.Path]::Combine($homeFolder, 'support-agent.cmd')
$again = "Then run this again: powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`""
$script:problems = 0

function Write-Note($text) {
    if (Test-Path -LiteralPath $homeFolder) {
        Add-Content -LiteralPath $log -Encoding UTF8 -Value ("{0:yyyy-MM-dd HH:mm:ss} {1}" -f (Get-Date), $text)
    }
}
function Write-Ok($text) { Write-Host "  ok  $text" }
function Write-Problem($code, $text, $next) {
    $script:problems++
    Write-Note "problem: $code"
    Write-Host "  X   $text`n      -> $next"
}
function Stop-Setup($code, $text, $next) {
    Write-Note "stopped: $code"
    Write-Host "`nStopped: $text`nNext: $next"
    if (Test-Path -LiteralPath $log) { Write-Host "Log: $log" }
    exit 1
}
function Test-Sum($file, $sum) { (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -eq $sum }
# Runs a program, writes what it says to the log, and tells whether it worked.
function Test-Run($program, $words) {
    # Without "Continue", PowerShell 5.1 would stop at the first line that a program writes to stderr.
    $ErrorActionPreference = 'Continue'
    if (-not (Test-Path -LiteralPath $program)) { return $false }
    & $program @words 2>&1 | ForEach-Object { Write-Note "$_" }
    return $LASTEXITCODE -eq 0
}
# PowerShell 5.1 does not read HTTPS_PROXY itself.
$net = @{ UseBasicParsing = $true }
if ($env:HTTPS_PROXY) { $net.Proxy = $env:HTTPS_PROXY }
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
function Get-Reach($place) {
    try { Invoke-WebRequest @net -Method Head -TimeoutSec 15 -Uri "https://$place/" | Out-Null; return 'yes' }
    catch {
        if ($null -ne $_.Exception.Response) { return 'yes' }  # an answer such as 404 is an answer
        if ("$($_.Exception.Status)" -eq 'TrustFailure') { return 'certificate' }
        return 'no'
    }
}
# Whatever nobody has foreseen: stop, say so, and name the log.
trap {
    Write-Note "unexpected: $($_.Exception.GetType().Name) in line $($_.InvocationInfo.ScriptLineNumber)"
    Stop-Setup 'unexpected' "An unexpected error: $($_.Exception.GetType().Name)" "$again If it stops here again, send the log to the person who gave you this package."
}

# ---------------------------------------------------------------- what this computer must have

function Test-Computer {
    Write-Host 'Looking at this computer'
    $version = [Environment]::OSVersion.Version
    if ([Environment]::Is64BitOperatingSystem -and $version.Major -ge 10) { Write-Ok "Windows $version" }
    else { Write-Problem 'system' "This Windows is not supported: $version" 'Use a 64-bit Windows 10 or later.' }
    $other = 'Choose another folder first: $env:SUPPORT_AGENT_HOME = "D:\support-agent"'
    try {
        New-Item -ItemType Directory -Force -Path $homeFolder | Out-Null
        Write-Note "started: Windows $version"
        $free = [math]::Floor((Get-Item -LiteralPath $homeFolder).PSDrive.Free / 1MB)
        if ($free -ge 600) { Write-Ok "$homeFolder can be written, $free MB are free" }
        else { Write-Problem 'space' "Only $free MB are free for $homeFolder" "Make 600 MB free. $other" }
    } catch { Write-Problem 'folder' "$homeFolder cannot be written" $other }
    $list = Join-Path $PSScriptRoot 'SHA256SUMS'
    $damaged = if (-not (Test-Path -LiteralPath $list)) { 'SHA256SUMS' } else { foreach ($line in Get-Content -LiteralPath $list) {
        $sum, $name = $line -split '  ', 2
        $file = Join-Path $PSScriptRoot $name
        if (-not (Test-Path -LiteralPath $file) -or -not (Test-Sum $file $sum)) { $name }
    } }
    if ($damaged) { Write-Problem 'package' "Files of this package are damaged or were changed: $($damaged -join ', ')" 'Unpack the package again from the original file.' }
    else { Write-Ok 'This package is complete and unchanged' }
    foreach ($place in 'github.com', 'pypi.org', 'files.pythonhosted.org') {
        $reach = Get-Reach $place
        if ($reach -eq 'certificate') {
            Write-Problem 'certificate' "The certificate of $place is not trusted here" 'If your company checks HTTPS traffic, ask its IT to install the company certificate on this computer.'
        } elseif ($reach -eq 'no') {
            Write-Problem 'reach' "$place cannot be reached" 'Check the internet connection. Behind a company proxy: $env:HTTPS_PROXY = "http://proxy:port"'
        }
    }
    if (Get-Process -Name python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$app\*" }) {
        Write-Problem 'running' 'The support agent is running, so its files are locked' 'Close Claude and your IDE.'
    }
    if (Get-Command claude -ErrorAction SilentlyContinue) { Write-Ok 'Claude Code is installed' }
    else { Write-Host "  !   Claude Code was not found; the installation works without it`n      -> For later: https://code.claude.com/docs/en/setup" }
}

# ---------------------------------------------------------------- the steps

# A step looks first whether it can start, works then, and looks at the result.
function Invoke-Step($code, $text, $next, [scriptblock]$ready, [scriptblock]$work, [scriptblock]$verify) {
    Write-Note "step $code"
    if (-not (& $ready)) { Stop-Setup "$code-not-ready" "`"$text`" cannot start, because an earlier step is not complete." $again }
    if ($code -notin 'packages', 'start' -and (& $verify)) { Write-Ok "$text (already there)"; return }
    try { $worked = & $work } catch { $worked = $false; Write-Note $_.Exception.GetType().Name }
    if (-not $worked) { Stop-Setup $code "`"$text`" was not reached." "$next $again" }
    if (-not (& $verify)) { Stop-Setup "$code-result" "`"$text`" was checked and is not right." "$next $again" }
    Write-Note "step $code done"
    Write-Ok $text
}

$haveUv = { (Test-Path -LiteralPath $uv) -and ((& $uv --version) -split ' ')[1] -eq $uvVersion }
$loadUv = {
    New-Item -ItemType Directory -Force -Path $bin | Out-Null
    $archive = Join-Path $app 'uv.zip'
    Invoke-WebRequest @net -TimeoutSec 120 -OutFile $archive `
        -Uri "https://github.com/astral-sh/uv/releases/download/$uvVersion/uv-x86_64-pc-windows-msvc.zip"
    # A file with another checksum is never unpacked.
    $right = Test-Sum $archive '@SUM_WINDOWS@'
    if ($right) { Expand-Archive -LiteralPath $archive -DestinationPath $bin -Force } else { Write-Note 'wrong checksum' }
    Remove-Item -LiteralPath $archive
    $right
}
$havePython = { Test-Run $python @('-c', 'import sys; sys.exit(sys.version_info[:2] != tuple(map(int, ''@PYTHON@''.split(''.''))))') }
$loadPython = { Test-Run $uv @('venv', '--quiet', '--clear', '--python', '@PYTHON@', (Join-Path $app 'venv')) }
$havePackages = {
    (Test-Run $uv @('pip', 'check', '--python', $python)) -and
    (Test-Run $python @('-c', 'import saf_setup.cli, saf_mcp_server.server'))
}
$loadPackages = {
    $wheels = (Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'packages') -Filter *.whl).FullName
    (Test-Run $uv @('pip', 'install', '--quiet', '--python', $python, '--require-hashes', '--only-binary', ':all:', '-r', (Join-Path $PSScriptRoot 'third-party.txt'))) -and
    (Test-Run $uv (@('pip', 'install', '--quiet', '--python', $python, '--no-deps', '--no-index', '--reinstall') + $wheels))
}
# Only a helpdesk with a part for its server has this folder. Another one's stays as it is.
$serverPart = Join-Path $PSScriptRoot 'server'
$haveStart = {
    ((-not (Test-Path -LiteralPath $serverPart)) -or (Test-Path -LiteralPath (Join-Path $app 'server\setup.php'))) -and
    (Test-Run $start @('--help'))
}
$makeStart = {
    if (Test-Path -LiteralPath $serverPart) {
        $server = Join-Path $app 'server'
        if (Test-Path -LiteralPath $server) { Remove-Item -LiteralPath $server -Recurse -Force }
        Copy-Item -LiteralPath $serverPart -Destination $server -Recurse
    }
    # %~dp0 instead of a written path: a batch file cannot hold every letter of a user name.
    Set-Content -LiteralPath $start -Encoding ASCII -Value @(
        '@echo off'
        'setlocal'
        'set "SUPPORT_AGENT_HOME=%~dp0."'
        'set "SUPPORT_AGENT_COMMAND=%~f0"'
        'set "SUPPORT_AGENT_SERVER_FILES=%~dp0app\server"'
        'if exist "%~dp0app\venv\Scripts\python.exe" if exist "%~dp0app\venv\Lib\site-packages\saf_setup\cli.py" goto run'
        'echo support-agent: files of the program are missing. 1>&2'
        'echo Next: install it again from the package, with install.ps1 1>&2'
        'exit /b 1'
        ':run'
        '"%~dp0app\venv\Scripts\python.exe" -m saf_setup.cli %*'
    )
    $true
}

Test-Computer
if ($script:problems) { Stop-Setup 'preconditions' "$($script:problems) problem(s) found; nothing was installed." "Solve the points marked with X. $again" }
if ($Check) { Write-Host "`nEverything is ready. Next: powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`""; exit 0 }

$env:UV_CACHE_DIR = Join-Path $app 'cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $app 'python'
$env:UV_NO_CONFIG = '1'
$env:UV_PYTHON_PREFERENCE = 'only-managed'
foreach ($name in 'VIRTUAL_ENV', 'PYTHONPATH', 'PYTHONHOME') { [Environment]::SetEnvironmentVariable($name, $null) }
Write-Host "`nInstalling, a few minutes at the first time"
$offline = 'Check the internet connection.'
Invoke-Step 'uv' "The helper program uv $uvVersion is loaded" $offline { Test-Path -LiteralPath $homeFolder } $loadUv $haveUv
Invoke-Step 'python' 'Python @PYTHON@ is installed, only for this program' $offline $haveUv $loadPython $havePython
Invoke-Step 'packages' 'All packages are installed and fit together' $offline $havePython $loadPackages $havePackages
Invoke-Step 'start' 'The program starts' 'Send the log to the person who gave you this package.' $havePackages $makeStart $haveStart
Test-Run $uv @('cache', 'clean', '--quiet') | Out-Null
Write-Host "`nInstalled: $start"
if ($NoSetup) { Write-Host "Next: & `"$start`" setup --helpdesk @HELPDESK@"; exit 0 }
& $start setup --helpdesk @HELPDESK@
exit $LASTEXITCODE
