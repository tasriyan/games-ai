$ErrorActionPreference = 'Stop'

$setup = Get-ChildItem (Split-Path -Parent $MyInvocation.MyCommand.Definition) -Filter '*-setup.exe' | Select-Object -First 1

Install-ChocolateyInstallPackage -PackageName 'games-ai' -FileType 'exe' -File $setup.FullName -SilentArgs '/S' -ValidExitCodes @(0)

# The setup file has done its work. Left here it would take up space and get a command of its own.
Remove-Item $setup.FullName -Force -ErrorAction SilentlyContinue
