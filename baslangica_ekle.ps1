# Windows acilisinda G510 altin ekranini baslatan kisayolu olusturur.
# Calistirma:  powershell -ExecutionPolicy Bypass -File baslangica_ekle.ps1
$klasor = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path (Split-Path -Parent (Get-Command python).Source) "pythonw.exe"
$kisayol = Join-Path ([Environment]::GetFolderPath("Startup")) "G510 Altin Ekrani.lnk"

$sh = New-Object -ComObject WScript.Shell
$l = $sh.CreateShortcut($kisayol)
$l.TargetPath = $pythonw
$l.Arguments = '"' + (Join-Path $klasor "g510_ekran.py") + '"'
$l.WorkingDirectory = $klasor
$l.Description = "G510 LCD - Dunya Katilim fiyatlari"
$l.Save()
Write-Host "Kisayol olusturuldu: $kisayol"
