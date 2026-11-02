# Checks which build of Lighthouse.exe you have. Run it from the folder that contains Lighthouse.exe:
#     powershell -ExecutionPolicy Bypass -File .\check_build.ps1
# It reads the raw bytes of the exe (no line splitting, so it is more reliable than Select-String on a binary) and also
# searches for a string that is ALWAYS in Lighthouse as a control, so a wrong answer can be told apart from a broken check.
$exe = Join-Path (Get-Location) "Lighthouse.exe"
if (-not (Test-Path $exe)) { Write-Host "Lighthouse.exe not found in $(Get-Location)"; exit 1 }
$text = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($exe))
$control = $text.Contains("Starting Lighthouse version")
$module  = $text.Contains("gRemote.Archipelago")
$marker  = $text.Contains("ARCHIPELAGO-MODULE-r7")
Write-Host "file: $exe"
Write-Host "size: $((Get-Item $exe).Length) bytes, modified $((Get-Item $exe).LastWriteTime)"
Write-Host "control string ('Starting Lighthouse version') ......... $control   (must be True, otherwise this check is not trustworthy)"
Write-Host "Archipelago module present (gRemote.Archipelago) ....... $module"
Write-Host "r7 marker (ARCHIPELAGO-MODULE-r7) ...................... $marker"
if (-not $control) { Write-Host "RESULT: the search itself failed; use the log file instead (see ARCHIPELAGO_SETUP.txt)." }
elseif ($marker)   { Write-Host "RESULT: this is the r7 build." }
elseif ($module)   { Write-Host "RESULT: the module is present but this is NOT r7: it was built from an OLDER patch." }
else               { Write-Host "RESULT: no Archipelago module in this exe at all." }
