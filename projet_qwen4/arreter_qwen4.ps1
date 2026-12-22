# Arreter Qwen4 : seulement le llama-server de D:\Projet_Qwen4 qui ecoute sur le port 8091.
param([switch]$SansFenetre)

$Port = 8091
$Exe  = 'D:\Projet_Qwen4\llama\llama-server.exe'
Add-Type -AssemblyName System.Windows.Forms
function Show-Message($texte) {
    Write-Host $texte
    if (-not $SansFenetre) { [void][System.Windows.Forms.MessageBox]::Show($texte, 'Qwen4') }
}
function Get-VramMo { [int](nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits) }

$cibles = Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" |
          Where-Object { $_.ExecutablePath -eq $Exe -and $_.CommandLine -match "--port\s+$Port\b" }
if (-not $cibles) { Show-Message "Qwen4 ne tourne pas. Rien a arreter."; exit 0 }

$avant = Get-VramMo
$cibles | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep 3
$encore = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
$apres = Get-VramMo
$ram = [math]::Round((Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory).AvailableMBytes / 1024, 1)
if ($encore) { Show-Message "Attention : le port $Port est encore occupe."; exit 1 }
Show-Message ("Qwen4 arrete.`nCarte graphique : {0:N1} Go -> {1:N1} Go occupes.`nRAM disponible : {2} Go." -f ($avant/1024), ($apres/1024), $ram)
exit 0
