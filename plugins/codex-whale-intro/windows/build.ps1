$ErrorActionPreference = 'Stop'
$framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$compiler = Join-Path $framework 'csc.exe'
$output = Join-Path (Split-Path -Parent $PSScriptRoot) 'CodexWhaleIntro.exe'
$references = @('WindowsBase.dll', 'PresentationCore.dll', 'PresentationFramework.dll', 'UIAutomationClient.dll', 'UIAutomationTypes.dll') |
    ForEach-Object { '/reference:' + (Join-Path $framework "WPF\$_") }
$references += '/reference:' + (Join-Path $framework 'System.Xaml.dll')
$references += '/reference:' + (Join-Path $framework 'Microsoft.CSharp.dll')

& $compiler /nologo /codepage:65001 /target:winexe /platform:anycpu /optimize+ "/out:$output" @references (Join-Path $PSScriptRoot 'Launcher.cs')
if ($LASTEXITCODE -ne 0) {
    throw "Launcher build failed with exit code $LASTEXITCODE."
}
