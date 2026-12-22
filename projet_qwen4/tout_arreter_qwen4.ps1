# « Tout arreter » : arrete le serveur Qwen4 (port 8091) et le harnais du profil qwen4 (port 3091).
# Ne touche JAMAIS au harnais DeepSeek habituel (port 3080).
param([switch]$SansFenetre)

Add-Type -AssemblyName System.Windows.Forms
$lignes = @()

# 1) Serveur Qwen4 (script dedie : verifie le dossier et le port)
$lignes += (& powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\Projet_Qwen4\arreter_qwen4.ps1' -SansFenetre 6>&1 | Out-String).Trim()

# 2) Harnais qwen4 : le processus qui ecoute sur 3091, s'il a bien « --profile qwen4 » et « 3091 » dans sa ligne
#    de commande (ou celle de ses parents cmd/npx) ; jamais celui du port 3080.
$protege = @((Get-NetTCPConnection -LocalPort 3080 -State Listen -ErrorAction SilentlyContinue).OwningProcess)
$ecoute = Get-NetTCPConnection -LocalPort 3091 -State Listen -ErrorAction SilentlyContinue
if (-not $ecoute) {
    $lignes += 'Harnais qwen4 : ne tournait pas.'
} else {
    $cible = $ecoute.OwningProcess | Select-Object -First 1
    $chaine = @()
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$cible"
    while ($p -and $p.CommandLine -match '3091|dsh') { $chaine += $p; $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($p.ParentProcessId)" }
    $ok = ($chaine.CommandLine -join ' ') -match '--profile\s+qwen4' -and ($cible -notin $protege)
    if (-not $ok) {
        $lignes += "Harnais qwen4 : processus $cible non reconnu, NON arrete (securite)."
    } else {
        $chaine | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep 2
        $lignes += if (Get-NetTCPConnection -LocalPort 3091 -State Listen -ErrorAction SilentlyContinue) { 'Harnais qwen4 : port 3091 encore occupe !' } else { 'Harnais qwen4 : arrete.' }
    }
}
$lignes += if (Get-NetTCPConnection -LocalPort 3080 -State Listen -ErrorAction SilentlyContinue) { 'DeepSeek (port 3080) : intact.' } else { 'DeepSeek (port 3080) : ne tournait pas.' }
$msg = $lignes -join "`n"
Write-Host $msg
if (-not $SansFenetre) { [void][System.Windows.Forms.MessageBox]::Show($msg, 'Tout arreter') }
exit 0
