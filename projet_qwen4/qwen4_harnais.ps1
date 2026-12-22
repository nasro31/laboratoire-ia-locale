# « Qwen4 harnais » : Qwen4 en mode harnais (48 000 jetons) + harnais DSH profil qwen4 sur le port 3091.
# Ne touche jamais au harnais DeepSeek habituel (port 3080).
param([switch]$SansFenetre)

$Dossier = 'D:\Projet_Qwen4'
$Journal = "$Dossier\resultats\harnais_qwen4.log"
Add-Type -AssemblyName System.Windows.Forms
function Show-Message($t, $icone = 'Information') {
    Write-Host $t
    if (-not $SansFenetre) { [void][System.Windows.Forms.MessageBox]::Show($t, 'Qwen4 harnais', 'OK', $icone) }
}

# 0) Securite : le menu des modeles du harnais REECRIT le modele par defaut du profil (constate le 21/12/2026 :
#    apres un essai DeepSeek, le profil « local » envoyait tout a DeepSeek). On verifie avant de lancer.
$profil = "$env:USERPROFILE\.dsh\profiles\qwen4\cordis.patch.yml"
$bloc = (Get-Content $profil -Raw) -split '- id: agent-default-model' | Select-Object -Skip 1 -First 1
if ($bloc -notmatch 'provider:\s*qwen4-local') {
    Show-Message ("ATTENTION : le modele par defaut du profil qwen4 n'est plus Qwen4 local.`n" +
        "Les messages partiraient vers un service en ligne.`n`nCorrige dans $profil (bloc agent-default-model : provider: qwen4-local, model: qwen4), puis relance.") 'Warning'
    exit 3
}

# 1) Modele : configuration harnais (essai B du 21/12/2026, voir RESULTATS.md)
$serveur = Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" | Select-Object -First 1
if ($serveur -and $serveur.CommandLine -notmatch '-c\s+"?48000') {
    Show-Message "Qwen4 tourne deja en mode discussion (32 000 jetons).`nClique d'abord sur « Arreter Qwen4 », puis relance « Qwen4 harnais »." 'Warning'
    exit 1
}
if (-not $serveur) {
    # Lance dans un processus a part, sans tuyau : llama-server herite des poignees de son parent,
    # et un tuyau capture bloquerait ce script indefiniment (constate le 21/12/2026).
    $d = Start-Process powershell -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$Dossier\demarrer_qwen4.ps1",
        '-SansFenetre', '-Contexte', '48000', '-CacheRamMo', '0', '-ExpertsCpu', '25', '-Extra', '"--ctx-checkpoints 4 -ctk q8_0 -ctv q8_0"' `
        -WindowStyle Hidden -PassThru
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep 2
        try { if ((Invoke-RestMethod 'http://127.0.0.1:8091/health' -TimeoutSec 2).status -eq 'ok') { break } } catch {}
        if ($d.HasExited -and -not (Get-Process llama-server -ErrorAction SilentlyContinue)) { break }
    }
    if (-not (Get-NetTCPConnection -LocalPort 8091 -State Listen -ErrorAction SilentlyContinue)) {
        Show-Message "Qwen4 n'a pas pu demarrer (RAM trop basse ou erreur). Voir $Dossier\resultats\serveur_quotidien.log.err" 'Error'
        exit 2
    }
}

# 2) Harnais profil qwen4 (port 3091)
if (-not (Get-NetTCPConnection -LocalPort 3091 -State Listen -ErrorAction SilentlyContinue)) {
    Remove-Item $Journal, "$Journal.err" -ErrorAction SilentlyContinue
    Start-Process cmd -ArgumentList '/c', 'npx', '--yes', '@deepseek-ai/dsh@0.2.2-rc.5', '--profile', 'qwen4', '--no-open', '--port', '3091' `
        -WorkingDirectory "$Dossier\essai_harnais" -WindowStyle Hidden -RedirectStandardOutput $Journal -RedirectStandardError "$Journal.err"
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep 2
        if (Get-NetTCPConnection -LocalPort 3091 -State Listen -ErrorAction SilentlyContinue) { break }
    }
}
Start-Sleep 1
$url = $null
if (Test-Path $Journal) {
    $m = Select-String -Path $Journal -Pattern 'http://127\.0\.0\.1:3091/\?token=\S+' | Select-Object -Last 1
    if ($m) { $url = $m.Matches[0].Value }
}
if (-not $url) { $url = 'http://127.0.0.1:3091/' }
Write-Host "PRET : harnais Qwen4 sur http://127.0.0.1:3091"
if (-not $SansFenetre) {
    $opera = @("$env:LOCALAPPDATA\Programs\Opera\opera.exe", 'C:\Program Files\Opera\opera.exe') | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($opera) { Start-Process $opera $url } else { Start-Process $url }
}
exit 0
