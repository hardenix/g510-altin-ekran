# Windows acilisinda G510 altin ekranini, RSS sunucusunu ve fotograflari baslatan kisayollari
# olusturur ve hepsini hemen baslatir.
# Calistirma:  powershell -ExecutionPolicy Bypass -File baslangica_ekle.ps1
$klasor = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path (Split-Path -Parent (Get-Command python).Source) "pythonw.exe"
$baslangic = [Environment]::GetFolderPath("Startup")
$sh = New-Object -ComObject WScript.Shell

$programlar = @(
    @{ Ad = "G510 Altin Ekrani"; Betik = "g510_ekran.py"; Aciklama = "G510 LCD - Dunya Katilim fiyatlari" },
    @{ Ad = "G510 Fiyat RSS";    Betik = "g510_rss.py";   Aciklama = "Fiyat RSS sunucusu (127.0.0.1:8765)" },
    @{ Ad = "G510 Fotograf 1";   Betik = "g510_foto.py";  Arg = " 1"; Aciklama = "G510 LCD - 1. fotograf" },
    @{ Ad = "G510 Fotograf 2";   Betik = "g510_foto.py";  Arg = " 2"; Aciklama = "G510 LCD - 2. fotograf" }
)

foreach ($p in $programlar) {
    $yol = Join-Path $baslangic ($p.Ad + ".lnk")
    $l = $sh.CreateShortcut($yol)
    $l.TargetPath = $pythonw
    $l.Arguments = '"' + (Join-Path $klasor $p.Betik) + '"' + $p.Arg
    $l.WorkingDirectory = $klasor
    $l.Description = $p.Aciklama
    $l.Save()
    Write-Host "Kisayol: $yol"

    # zaten calisiyorsa ikinci kopyayi acma
    $calisiyor = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
        Where-Object { $_.CommandLine -like ("*" + $p.Betik + '"' + $p.Arg + "*") }
    if (-not $calisiyor) {
        Start-Process $yol
        Write-Host "Baslatildi: $($p.Ad)"
    } else {
        Write-Host "Zaten calisiyor: $($p.Ad)"
    }
}
