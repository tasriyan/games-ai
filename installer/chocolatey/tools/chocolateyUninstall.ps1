$ErrorActionPreference = 'Stop'

$key = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Games-AI' -ErrorAction SilentlyContinue
if (-not $key) {
    Write-Warning 'Games-AI is not installed for this user. It may have been removed already.'
    return
}

# "_?=" makes the uninstaller stay until it is done, so its result can be checked. It then cannot delete itself.
$app = $key.InstallLocation
$uninstaller = Join-Path $app 'Uninstall.exe'
Uninstall-ChocolateyPackage -PackageName 'games-ai' -FileType 'exe' -File $uninstaller -SilentArgs "/S _?=$app" -ValidExitCodes @(0)

Remove-Item $uninstaller -Force -ErrorAction SilentlyContinue
if ((Test-Path $app) -and -not (Get-ChildItem $app -Force)) { Remove-Item $app -Force }
