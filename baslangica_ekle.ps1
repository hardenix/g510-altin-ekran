# Windows acilisinda G510 programlarini (fiyatlar, RSS, fotograflar, hava, bilgisayar) baslatan kisayollari
# olusturur ve hepsini hemen baslatir.
# Calistirma:  powershell -ExecutionPolicy Bypass -File baslangica_ekle.ps1
$klasor = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path (Split-Path -Parent (Get-Command python).Source) "pythonw.exe"
$baslangic = [Environment]::GetFolderPath("Startup")
$sh = New-Object -ComObject WScript.Shell

$programlar = @(
    @{ Ad = "G510 Altin Ekrani"; Betik = "g510_ekran.py"; Aciklama = "G510 LCD - Dunya Katilim fiyatlari" },
    @{ Ad = "G510 Fiyat RSS";    Betik = "g510_rss.py";   Aciklama = "Fiyat RSS sunucusu (127.0.0.1:8765)" },
    @{ Ad = "G510 Fotograflar";  Betik = "g510_foto.py";  Aciklama = "G510 LCD - fotograflar" },
    @{ Ad = "G510 Hava Durumu";  Betik = "g510_hava.py";  Aciklama = "G510 LCD - hava durumu" },
    @{ Ad = "G510 Bilgisayar";   Betik = "g510_bilgisayar.py"; Aciklama = "G510 LCD - bilgisayar durumu" }
)

# Logitech listesinde kendi simgeleriyle gorunsunler diye programlar\*.exe (yoksa pythonw.exe kullanilir)
& python (Join-Path $klasor "simgeli_exe.py")

foreach ($p in $programlar) {
    $exe = Join-Path $klasor ("programlar\" + $p.Ad + ".exe")
    if (-not (Test-Path $exe)) { $exe = $pythonw }
    $yol = Join-Path $baslangic ($p.Ad + ".lnk")
    $l = $sh.CreateShortcut($yol)
    $l.TargetPath = $exe
    $l.Arguments = '"' + (Join-Path $klasor $p.Betik) + '"'
    $l.WorkingDirectory = $klasor
    $l.Description = $p.Aciklama
    $l.Save()
    Write-Host "Kisayol: $yol"

    # zaten calisiyorsa ikinci kopyayi acma
    $calisiyor = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name LIKE 'G510 %.exe'" |
        Where-Object { $_.CommandLine -like ("*" + $p.Betik + "*") }
    if (-not $calisiyor) {
        Start-Process $yol
        Write-Host "Baslatildi: $($p.Ad)"
    } else {
        Write-Host "Zaten calisiyor: $($p.Ad)"
    }
}
