# Demarrer Qwen4 (configuration retenue le 21/12/2026, voir RESULTATS.md).
# Accessible seulement depuis ce PC : 127.0.0.1:8091.
# -SansFenetre : aucune boite de dialogue ni navigateur (pour les tests).
param([switch]$SansFenetre, [int]$Contexte = 32768, [int]$CacheRamMo = -1, [string[]]$Extra = @(), [int]$ExpertsCpu = 25)

$ErrorActionPreference = 'Stop'
$Dossier  = 'D:\Projet_Qwen4'
$Serveur  = "$Dossier\llama\llama-server.exe"
$Port     = 8091
$Adresse  = "http://127.0.0.1:$Port"
$RamMinGo = 10   # en dessous, Windows risque de ralentir fort pendant que Qwen4 tourne
$Journal  = "$Dossier\resultats\serveur_quotidien.log"

Add-Type -AssemblyName System.Windows.Forms
function Show-Message($texte, $boutons = 'OK', $icone = 'Information') {
    Write-Host $texte
    if ($SansFenetre) { return 'Yes' }
    return [System.Windows.Forms.MessageBox]::Show($texte, 'Qwen4', $boutons, $icone)
}
function Open-Page {
    if ($SansFenetre) { return }
    $opera = @("$env:LOCALAPPDATA\Programs\Opera\opera.exe", "$env:LOCALAPPDATA\Programs\Opera GX\opera.exe",
               'C:\Program Files\Opera\opera.exe') | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($opera) { Start-Process $opera $Adresse } else { Start-Process $Adresse }
}

# 1) Deja en marche ?
if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
    $cmd = (Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" | Select-Object -First 1).CommandLine
    $ctx = if ($cmd -match '-c\s+"?(\d+)') { $Matches[1] } else { '?' }
    Show-Message "Qwen4 tourne deja (contexte $ctx jetons).`nAdresse : $Adresse`nPour changer de mode : Arreter Qwen4, puis relancer." | Out-Null
    Open-Page
    exit 0
}

# 2) RAM disponible
$dispoGo = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1)
$perf = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory -ErrorAction SilentlyContinue
if ($perf) { $dispoGo = [math]::Round($perf.AvailableMBytes / 1024, 1) }
if ($dispoGo -lt $RamMinGo) {
    $r = Show-Message ("RAM disponible : $dispoGo Go (il en faut au moins $RamMinGo).`n" +
        "Ferme ChatGPT, Chrome ou d'autres logiciels lourds.`n`nDemarrer quand meme ?") 'YesNo' 'Warning'
    if ("$r" -ne 'Yes') { exit 1 }
}

# 3) Lancement (fenetre cachee)
$m = "$Dossier\modeles\qwen4"
$args = @('-m', "$m\UD-IQ4_XS\Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf",
          '--mmproj', "$m\mmproj-F16.gguf",
          '-md', "$m\MTP\mtp-Qwen4-35B-A3B-Q4_K.gguf", '--spec-type', 'draft-mtp', '--spec-draft-n-max', '1',
          '-c', "$Contexte", '-np', '1', '-ngl', '99', '--n-cpu-moe', "$ExpertsCpu", '-fa', 'on', '--jinja',
          '-t', '6', '--host', '127.0.0.1', '--port', "$Port")
if ($CacheRamMo -ge 0) { $args += @('--cache-ram', "$CacheRamMo") }
if ($Extra) { $args += ($Extra -join ' ') -split '[\s,]+' | Where-Object { $_ } }
$p = Start-Process $Serveur -ArgumentList $args -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $Journal -RedirectStandardError "$Journal.err"

# 4) Attendre qu'il soit pret (jusqu'a 4 min)
$debut = Get-Date
while (((Get-Date) - $debut).TotalSeconds -lt 240) {
    Start-Sleep 2
    if ($p.HasExited) {
        $fin = (Get-Content "$Journal.err" -Tail 5 -ErrorAction SilentlyContinue) -join "`n"
        Show-Message "Qwen4 n'a pas pu demarrer.`n`n$fin" 'OK' 'Error' | Out-Null
        exit 2
    }
    try { if ((Invoke-RestMethod "$Adresse/health" -TimeoutSec 2).status -eq 'ok') { break } } catch {}
}
$s = [math]::Round(((Get-Date) - $debut).TotalSeconds)
Write-Output "PRET en $s s (pid $($p.Id)) : $Adresse"
Open-Page
exit 0
