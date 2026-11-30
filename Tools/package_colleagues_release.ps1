$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$releaseFolder = Join-Path $projectRoot "dist_collegas_release_v4\MacroInvertebratenStudio"
$zipPath = Join-Path $projectRoot "Macro-Invertebraten-Studio_Collegas.zip"

if (-not (Test-Path -LiteralPath (Join-Path $releaseFolder "MacroInvertebratenStudio.exe"))) {
    throw "Release niet gevonden. Bouw eerst MacroInvertebratenStudio_Collegas.spec."
}

# Remove incompatible ICU DLLs that can be picked up from unrelated tools on
# the build machine's PATH. Windows 11 supplies the compatible ICU DLLs.
foreach ($dll in @("icuuc.dll", "icudt78.dll")) {
    $dllPath = Join-Path $releaseFolder "_internal\$dll"
    if (Test-Path -LiteralPath $dllPath) {
        Remove-Item -LiteralPath $dllPath -Force
    }
}

# Keep the determination keys editable beside the application. Exclude local
# observations and session data from the colleague distribution.
$dataRoot = Join-Path $releaseFolder "Data"
$determinationSource = Join-Path $projectRoot "Data\Determination"
if (-not (Test-Path -LiteralPath $determinationSource)) {
    throw "Determinatiebestanden ontbreken: $determinationSource"
}
New-Item -ItemType Directory -Path $dataRoot -Force | Out-Null
Copy-Item -LiteralPath $determinationSource -Destination $dataRoot -Recurse -Force
$operatorsSource = Join-Path $projectRoot "Data\operators.json"
if (Test-Path -LiteralPath $operatorsSource) {
    Copy-Item -LiteralPath $operatorsSource -Destination $dataRoot -Force
}

$readme = @"
Macro-Invertebraten Studio — installatie en gegevens bijwerken
Appbuild: $(Get-Date -Format 'dd/MM/yyyy')

EERSTE INSTALLATIE
1. Pak Macro-Invertebraten-Studio_Collegas.zip volledig uit naar een vaste map.
2. Start MacroInvertebratenStudio.exe vanuit die map.
3. Laat Data naast de .exe staan. Daar bewaart de app meetpuntgegevens, foto's, determinaties en Excelbestanden.

DETERMINATIEGEGEVENS BIJWERKEN
De bestanden in Data\Determination staan apart van de appcode. Vervang of voeg bestanden en foto's toe in deze map. Behoud de mapstructuur, namen en CSV-indeling. Sluit de app tijdens het aanpassen en maak vooraf een kopie van Data.

APP LATER BIJWERKEN
Wanneer een nieuwe appversie wordt verspreid, sluit je de app en vervang je MacroInvertebratenStudio.exe en de map _internal. Behoud de bestaande Data-map, zodat registraties en lokale updates niet verloren gaan.

Maak regelmatig een reservekopie van Data.
"@
Set-Content -LiteralPath (Join-Path $releaseFolder "LEESMIJ.txt") -Value $readme -Encoding utf8

# Verify the release before replacing the distributable archive.
$missingRuntimeFiles = @(
    "_internal\PySide6\Qt6Core.dll",
    "_internal\PySide6\Qt6Gui.dll"
) | Where-Object { -not (Test-Path -LiteralPath (Join-Path $releaseFolder $_)) }
if ($missingRuntimeFiles.Count -gt 0) {
    throw "Qt-bestanden ontbreken: $($missingRuntimeFiles -join ', ')"
}

$temporaryZip = "$zipPath.tmp"
if (Test-Path -LiteralPath $temporaryZip) {
    Remove-Item -LiteralPath $temporaryZip -Force
}
Compress-Archive -Path $releaseFolder -DestinationPath $temporaryZip -CompressionLevel Optimal
Move-Item -LiteralPath $temporaryZip -Destination $zipPath -Force

Write-Host "Collega-release bijgewerkt: $zipPath"
