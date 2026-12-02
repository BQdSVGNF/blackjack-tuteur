param([string]$Mode = 'fermer')
$ErrorActionPreference = 'SilentlyContinue'

Add-Type -TypeDefinition @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class Win {
    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetWindow(IntPtr h, uint cmd);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
    [DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow();
}
"@

# Elements de Windows a ne jamais fermer (barre des taches, bureau, menu Demarrer, cette console)
$classesExclues = @('Shell_TrayWnd','Shell_SecondaryTrayWnd','Progman','WorkerW','ConsoleWindowClass',
                    'CASCADIA_HOSTING_WINDOW_CLASS','PseudoConsoleWindow','Windows.UI.Core.CoreWindow')
$processExclus  = @('cmd','powershell','pwsh','conhost','OpenConsole','WindowsTerminal','TextInputHost',
                    'ShellExperienceHost','StartMenuExperienceHost','SearchHost','SearchApp','LockApp',
                    'dwm','csrss','winlogon',
                    'python','pythonw','py')   # fsociety tourne en Python : on ne se ferme pas soi-meme

$console = [Win]::GetConsoleWindow()

function Get-Fenetres {
    $liste = New-Object System.Collections.Generic.List[object]
    $cb = [Win+EnumProc]{
        param($h, $l)
        if (-not [Win]::IsWindowVisible($h)) { return $true }
        if ([Win]::GetWindow($h, 4) -ne [IntPtr]::Zero) { return $true }
        if ($h -eq $console) { return $true }
        $t = New-Object System.Text.StringBuilder 256
        [void][Win]::GetWindowText($h, $t, 256)
        if ($t.Length -eq 0) { return $true }
        $c = New-Object System.Text.StringBuilder 256
        [void][Win]::GetClassName($h, $c, 256)
        if ($classesExclues -contains $c.ToString()) { return $true }
        [uint32]$procId = 0
        [void][Win]::GetWindowThreadProcessId($h, [ref]$procId)
        $p = Get-Process -Id $procId
        if (-not $p -or $processExclus -contains $p.ProcessName) { return $true }
        $liste.Add([pscustomobject]@{ Handle = $h; Titre = $t.ToString(); ProcId = $procId; Nom = $p.ProcessName })
        return $true
    }
    [void][Win]::EnumWindows($cb, [IntPtr]::Zero)
    return ,$liste
}

# Tout ce qui tourne sans fenetre et n'est pas Windows (hors C:\Windows), services compris
$protegesWindows = @('MsMpEng','NisSrv','MpDefenderCoreService','MpCopyAccelerator','SecurityHealthService',
                     'SecurityHealthSystray','smartscreen','MsSense',
                     # antivirus tiers : on ne les arrete JAMAIS
                     'AvastSvc','AvastUI','aswEngSrv','aswToolsSvc','AVGSvc','AVGUI','avgsvc',
                     'avp','avpui','kavtray','ksde','ksdeui',
                     'bdagent','bdservicehost','vsserv','updatesrv','bdredline',
                     'ekrn','egui','eguiProxy',
                     'MBAMService','mbamtray','Malwarebytes','mbam',
                     'NortonSecurity','NortonUI','nsWscSvc','ns',
                     'mcshield','mfemms','mfevtps','McUICnt','ModuleCoreService','mfefire',
                     'SophosHealth','SophosUI','SAVService','sophosui',
                     'WRSA','PSANHost','psuaservice','FortiClient','fortitray',
                     'Sentinel*','CSFalconService','CSFalconContainer','cb','RepMgr')
function Test-Protege([string]$nom) {
    foreach ($motif in $protegesWindows) { if ($nom -like $motif) { return $true } }
    return $false
}

function Get-ArrierePlan {
    $svcParPid = @{}
    Get-CimInstance Win32_Service | Where-Object { $_.ProcessId -gt 0 -and $_.State -eq 'Running' } | ForEach-Object {
        $svcParPid[[int]$_.ProcessId] = @($svcParPid[[int]$_.ProcessId]) + $_.Name | Where-Object { $_ }
    }
    $avecFenetre = @((Get-Fenetres) | ForEach-Object { [int]$_.ProcId })
    $res = Get-Process | Where-Object {
        $_.Path -and
        -not $_.Path.StartsWith($env:windir, [System.StringComparison]::OrdinalIgnoreCase) -and
        $avecFenetre -notcontains $_.Id -and
        $processExclus -notcontains $_.ProcessName -and
        -not (Test-Protege $_.ProcessName) -and
        $_.Id -ne $PID
    } | Group-Object ProcessName | ForEach-Object {
        $svcs = @($_.Group | ForEach-Object { $svcParPid[[int]$_.Id] } | Where-Object { $_ } | Select-Object -Unique)
        [pscustomobject]@{
            Nom       = $_.Name
            Nb        = $_.Count
            MemoireMo = [math]::Round((($_.Group | Measure-Object WorkingSet64 -Sum).Sum) / 1MB)
            Ids       = @($_.Group | ForEach-Object { $_.Id })
            Services  = $svcs
        }
    } | Sort-Object MemoireMo -Descending
    return ,@($res)
}

function Show-Fenetres($liste) {
    if ($liste.Count -eq 0) { Write-Host "  (aucune)"; return }
    $liste | ForEach-Object { Write-Host ("  - {0}  [{1}]" -f $_.Titre, $_.Nom) }
}

function Show-ArrierePlan($liste) {
    if ($liste.Count -eq 0) { Write-Host "  (aucun)"; return }
    $liste | ForEach-Object {
        $tag = ''
        if ($_.Services.Count) { $tag = '  [service : ' + ($_.Services -join ', ') + ']' }
        Write-Host ("  - {0,-35} {1,3} processus  {2,6} Mo{3}" -f $_.Nom, $_.Nb, $_.MemoireMo, $tag)
    }
}

# ---------- Mode liste : on montre sans rien fermer ----------
if ($Mode -eq 'liste') {
    Write-Host "=== Programmes ouverts (fenetres) ==="
    Show-Fenetres (Get-Fenetres)
    Write-Host ""
    Write-Host "=== Programmes en arriere-plan (hors Windows) ==="
    Show-ArrierePlan (Get-ArrierePlan)
    exit
}

# ---------- Mode fermer ----------
$fen = Get-Fenetres
Write-Host "=== Fenetres qui vont etre fermees ==="
Show-Fenetres $fen

if ($fen.Count -gt 0) {
    Write-Host ""
    Write-Host "Enregistre ton travail avant de continuer."
    $r = Read-Host "Fermer toutes ces fenetres ? (O/N)"
    if ($r -match '^[oO]') {
        foreach ($f in $fen) { [void][Win]::PostMessage($f.Handle, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) }
        Write-Host "Fermeture en cours (5 secondes)..."
        Start-Sleep -Seconds 5

        $reste = Get-Fenetres
        if ($reste.Count -gt 0) {
            Write-Host ""
            Write-Host "Ces fenetres sont encore ouvertes (elles demandent peut-etre d'enregistrer) :"
            Show-Fenetres $reste
            $r2 = Read-Host "Forcer leur fermeture ? Le travail NON enregistre sera PERDU (O/N)"
            if ($r2 -match '^[oO]') {
                foreach ($f in $reste) {
                    if ($f.Nom -eq 'explorer') {
                        [void][Win]::PostMessage($f.Handle, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero)
                    } else {
                        Stop-Process -Id $f.ProcId -Force
                    }
                }
                Start-Sleep -Seconds 2
            }
        }

        $encore  = Get-Fenetres
        $handles = @($encore | ForEach-Object { $_.Handle })
        $fermees = @($fen | Where-Object { $handles -notcontains $_.Handle })

        Write-Host ""
        Write-Host "=== Programmes fermes ==="
        Show-Fenetres $fermees
        if ($encore.Count -gt 0) {
            Write-Host ""
            Write-Host "=== Fenetres toujours ouvertes ==="
            Show-Fenetres $encore
        }
    } else {
        Write-Host "Fermeture des fenetres annulee."
    }
}

# ---------- Arriere-plan ----------
$ap = Get-ArrierePlan
Write-Host ""
Write-Host "=== Programmes en arriere-plan (hors Windows) ==="
Show-ArrierePlan $ap

if ($ap.Count -gt 0) {
    Write-Host ""
    Write-Host "Attention : cette liste peut contenir des pilotes (son, carte graphique, touchpad)."
    Write-Host "Les services sont seulement arretes, pas desactives : tout revient au prochain redemarrage."
    $r3 = Read-Host "Fermer aussi ces programmes en arriere-plan ? (O/N)"
    if ($r3 -match '^[oO]') {
        $ok = @(); $refus = @()
        foreach ($a in $ap) {
            $a.Services | ForEach-Object { Stop-Service -Name $_ -Force -NoWait }
            $a.Ids | ForEach-Object { Stop-Process -Id $_ -Force }
            Start-Sleep -Milliseconds 300
            if (Get-Process -Name $a.Nom) { $refus += $a.Nom } else { $ok += $a.Nom }
        }
        Write-Host ""
        Write-Host "=== Programmes en arriere-plan fermes ==="
        if ($ok.Count) { $ok | ForEach-Object { Write-Host "  - $_" } } else { Write-Host "  (aucun)" }
        if ($refus.Count) {
            Write-Host ""
            Write-Host "=== Toujours actifs (proteges ou relances automatiquement) ==="
            $refus | ForEach-Object { Write-Host "  - $_" }
        }
    }
}

Write-Host ""
Write-Host "Termine. Windows reste ouvert."
