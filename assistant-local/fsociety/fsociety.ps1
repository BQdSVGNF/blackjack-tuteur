#Requires -Version 5.1
<#
    fsociety.ps1  ───  "hello, friend."            made by CLM
    Multitool Network / OSINT / chiffrement aux couleurs de MR. ROBOT.
    Plein écran au lancement, F11 pour passer en fenêtre : l'affichage s'adapte à toutes les tailles.

    Lancement : double-clic sur lancer.bat   (ou installer.bat pour créer un raccourci sur le bureau)

    Options   : -SkipIntro      saute la pluie et l'intro
                -NoFullscreen   ne passe pas en plein écran
                -Palette nom    thème : rouge, glace, matrix, blanc, violet
                                (sinon le thème choisi dans le menu fsociety, sinon rouge)

    Les outils OSINT n'utilisent que des sources publiques. Le scanner de ports et le scanner réseau
    sont faits pour TES appareils / ton réseau (ou ceux pour lesquels tu as l'autorisation).
#>
param([switch]$SkipIntro, [switch]$NoFullscreen, [switch]$InWT, [string]$Palette = '')

$Version = '3.0'
$ESC = [char]27
function Fg([int]$r, [int]$g, [int]$b) { "$ESC[38;2;${r};${g};${b}m" }
function FgA($c) { Fg $c[0] $c[1] $c[2] }
function BgC($c) { "$ESC[48;2;" + $c[0] + ';' + $c[1] + ';' + $c[2] + 'm' }

# ── THÈMES (les mêmes que le menu fsociety.py) ──────────────────────────────────────────
# A = couleur principale, A2 = moyenne, AD = sombre, Drip = 6 teintes des coulures,
# Rain = 5 teintes de la pluie (de la tête claire à la traîne sombre).
# Le thème vient de -Palette, sinon du choix fait dans le menu fsociety.py
# (%LOCALAPPDATA%\fsociety\theme.txt), sinon rouge.
$Palettes = @{
    rouge = @{
        A    = @(235, 20, 45)
        A2   = @(170, 10, 30)
        AD   = @(95, 6, 18)
        Drip = @(@(255, 36, 48), @(215, 18, 32), @(160, 8, 22), @(255, 90, 70), @(255, 150, 160), @(255, 230, 230))
        Rain = @(@(255, 255, 255), @(255, 120, 130), @(235, 20, 45), @(150, 10, 28), @(70, 5, 14))
    }
    glace = @{
        A    = @(80, 180, 250)
        A2   = @(50, 110, 210)
        AD   = @(25, 45, 90)
        Drip = @(@(120, 200, 255), @(70, 150, 235), @(40, 90, 180), @(150, 220, 255), @(200, 235, 255), @(235, 248, 255))
        Rain = @(@(255, 255, 255), @(170, 225, 255), @(80, 180, 250), @(40, 100, 190), @(15, 35, 80))
    }
    matrix = @{
        A    = @(40, 220, 90)
        A2   = @(20, 150, 60)
        AD   = @(8, 70, 28)
        Drip = @(@(60, 255, 120), @(30, 200, 80), @(15, 140, 50), @(120, 255, 160), @(180, 255, 200), @(230, 255, 235))
        Rain = @(@(230, 255, 235), @(140, 255, 170), @(40, 220, 90), @(15, 130, 50), @(5, 55, 20))
    }
    blanc = @{
        A    = @(235, 238, 245)
        A2   = @(150, 155, 168)
        AD   = @(70, 74, 84)
        Drip = @(@(245, 245, 250), @(200, 204, 214), @(150, 155, 168), @(255, 255, 255), @(220, 225, 235), @(180, 185, 195))
        Rain = @(@(255, 255, 255), @(210, 215, 225), @(160, 165, 178), @(100, 104, 115), @(45, 48, 55))
    }
    violet = @{
        A    = @(175, 90, 255)
        A2   = @(120, 50, 200)
        AD   = @(55, 20, 95)
        Drip = @(@(190, 110, 255), @(150, 70, 230), @(100, 40, 170), @(230, 120, 255), @(240, 180, 255), @(250, 230, 255))
        Rain = @(@(255, 255, 255), @(215, 160, 255), @(175, 90, 255), @(110, 45, 180), @(45, 15, 80))
    }
}
$PalName = ([string]$Palette).Trim().ToLower()
if (-not $PalName -and $env:LOCALAPPDATA) {
    $ThemeFile = Join-Path $env:LOCALAPPDATA 'fsociety\theme.txt'
    if (Test-Path -LiteralPath $ThemeFile) { try { $PalName = ([IO.File]::ReadAllText($ThemeFile)).Trim().ToLower() } catch {} }
}
if (-not $PalName -or -not $Palettes.ContainsKey($PalName)) { $PalName = 'rouge' }
$CurPal = $Palettes[$PalName]
# texte de la ligne sélectionnée : sombre si la couleur principale est claire (lisible)
$SelTxt = "$ESC[1m" + (Fg 255 255 255)
if ((0.299 * $CurPal.A[0] + 0.587 * $CurPal.A[1] + 0.114 * $CurPal.A[2]) -gt 140) { $SelTxt = "$ESC[1m" + (Fg 8 8 8) }

$BG = "$ESC[48;2;0;0;0m"
$Theme = @{
    Red    = FgA $CurPal.A
    Red2   = FgA $CurPal.A2
    RedDim = FgA $CurPal.AD
    White  = Fg 245 245 245
    WhiteB = "$ESC[1m" + (Fg 255 255 255)
    Gray   = Fg 150 150 150
    Dark   = Fg 75 75 75
    Bold   = "$ESC[1m"
    Reset  = "$ESC[0m" + $BG
    SelBg  = BgC $CurPal.A
    SelFg  = $SelTxt
    Bad    = Fg 235 20 45
}
function W([string]$s) { [Console]::Write($s) }
function At([int]$row, [int]$col) { "$ESC[${row};${col}H" }
function CenterCol([int]$len) { [Math]::Max(1, [int][Math]::Floor(([Console]::WindowWidth - $len) / 2) + 1) }
$Rnd        = New-Object System.Random
$NoiseChars = '░▒▓█<>/\|#$%&@*+=01'.ToCharArray()

# ═══════════════════════════════════════════════════════════════════════════
#  LOGO : masque haute résolution de "fsociety"  ( # = lettre blanche, f = lettre rouge )
#  Il est redimensionné automatiquement à la taille de l'écran.
# ═══════════════════════════════════════════════════════════════════════════
$MaskSrc = @(
    '                                                                                                                                                                                   ########                                                                                                                                     '
    '              fffffffffffffffff                                                                                                                                                  ############                                                                                                                                   '
    '           fffffffffffffffffffff                                                                                                                                               ################                                                                                                                                 '
    '         ffffffffffffffffffffff                                                                                                                                                ################                                                                                                                                 '
    '        fffffffffffffffffffffff                                                                                                                                                ################                                                         ###############                                                         '
    '       fffffffffffffffffffffff                                                                                                                                                  ##############                                                         ################                                                         '
    '       fffffffffffffffffffffff                                                                                                                                                   ############                                                          #################                                                        '
    '       fffffffffffffffff                                                                                                                                                             ####                                                              #################                                                        '
    '      ffffffffffffffffff                          #########                                      ########                                        ########                                                             ########                        ##################                                                        '
    'ffffffffffffffffffffffffffffff             #######################                        ######################                          ######################               ################                 #####################             ############################    ################              ################'
    'ffffffffffffffffffffffffffffff         ##############################                  ############################                    ############################            ################              ###########################          ############################    #################            #################'
    'fffffffffffffffffffffffffffffff       #################################              ################################                ################################          ################            ###############################        ############################     #################          ################# '
    'fffffffffffffffffffffffffffffff     #####################################          ####################################            ###################################         ################          ##################################       ############################     #################          ################  '
    'ffffffffffffffffffffffffffffff      ######################################        ######################################          #####################################        ################         #####################################     ############################      #################        #################  '
    ' fffffffffffffffffffffffffffff     #################     #################       ########################################        #######################################       ################        ################### ###################     ###########################       ################       #################   '
    '      fffffffffffffffff            ##################      ##########            #################      ##################      ##################      #################      ################       ################        ################         #################              ################      ################    '
    '      fffffffffffffffff            ###########################                  #################        #################      #################        ###############       ################       #########################################        #################              ################     ################     '
    '      fffffffffffffffff             #################################           #################         #################    #################          ########             ################      ##########################################        #################               ################   ################      '
    '      fffffffffffffffff              ###################################       #################          #################    #################                               ################      ##########################################        #################                ###############   ################      '
    '      fffffffffffffffff               ####################################     #################          #################    #################                               ################      ##########################################        #################                 ############### ################       '
    '      fffffffffffffffff                  ##################################     ################          #################    #################           ####                ################      ##########################################        #################                 ###############################        '
    '      fffffffffffffffff                     ###############################     #################        #################      #################         ##############       ################      #################                                 #################                  #############################         '
    '      fffffffffffffffff             ##############      ###################     ##################      ##################      ##################       ################      ################       ################          ######                 #################                   ############################         '
    '      fffffffffffffffff            #################      #################      ########################################        #######################################       ################       ##################      ################         ######################              ###########################          '
    '      fffffffffffffffff            ########################################       ######################################          ######################################       ################        #######################################         #######################              #########################           '
    '      fffffffffffffffff             ######################################         ####################################            ####################################        ################         #####################################           ######################               #######################            '
    '      fffffffffffffffff              ####################################           ##################################              #################################          ################           ##################################            #######################               ######################            '
    '      fffffffffffffffff                ################################               ##############################                  #############################            ################             ##############################                #####################                ####################             '
    '       ffffffffffffffff                   ##########################                     ########################                        ########################              ################                ########################                     ###################                ###################              '
    '        fffffffffffff                          ###############                                ##############                                  ##############                     #############                     ###############                              #############                   #################               '
    '                                                                                                                                                                                                                                                                                               ##################               '
    '                                                                                                                                                                                                                                                                                       #########################                '
    '                                                                                                                                                                                                                                                                                      #########################                 '
    '                                                                                                                                                                                                                                                                                      ########################                  '
    '                                                                                                                                                                                                                                                                                     #######################                    '
    '                                                                                                                                                                                                                                                                                     #####################                      '
    '                                                                                                                                                                                                                                                                                      ################                          '
)

# "made by CLM" (police "Slant")
$MadeByArt = @(
    '                        __        __             ________    __  ___'
    '   ____ ___  ____ _____/ /__     / /_  __  __   / ____/ /   /  |/  /'
    '  / __ `__ \/ __ `/ __  / _ \   / __ \/ / / /  / /   / /   / /|_/ / '
    ' / / / / / / /_/ / /_/ /  __/  / /_/ / /_/ /  / /___/ /___/ /  / /  '
    '/_/ /_/ /_/\__,_/\__,_/\___/  /_.___/\__, /   \____/_____/_/  /_/   '
    '                                    /____/                          '
)

# couleurs des coulures de sang : 6 teintes x 5 niveaux de luminosité
$DripPal  = $CurPal.Drip
$DripW    = @(3, 3, 2, 1.5, 1, 0.4)
$Levels   = @(1.0, 0.82, 0.64, 0.46, 0.3)
$DripAnsi = New-Object 'string[]' 30
for ($p = 0; $p -lt 6; $p++) { for ($l = 0; $l -lt 5; $l++) {
    $DripAnsi[$p * 5 + $l] = Fg ([int]($DripPal[$p][0] * $Levels[$l])) ([int]($DripPal[$p][1] * $Levels[$l])) ([int]($DripPal[$p][2] * $Levels[$l]))
} }
function Get-PalIndex { $t = $Rnd.NextDouble() * 10.9; $a = 0; for ($i = 0; $i -lt 6; $i++) { $a += $DripW[$i]; if ($t -lt $a) { return $i } }; return 0 }

# Redimensionne un masque texte (' ' vide, '#' plein, 'f' plein rouge) vers $tc colonnes
function Scale-Mask([string[]]$Src, [int]$tc) {
    $srcRows = $Src.Count; $srcCols = $Src[0].Length
    $tr = [Math]::Max(1, [int][Math]::Round($tc * $srcRows / $srcCols))
    $m = New-Object 'int[,]' $tr, $tc
    for ($r = 0; $r -lt $tr; $r++) {
        $y0 = [int][Math]::Floor($r * $srcRows / $tr); $y1 = [Math]::Max($y0 + 1, [int][Math]::Floor(($r + 1) * $srcRows / $tr))
        for ($c = 0; $c -lt $tc; $c++) {
            $x0 = [int][Math]::Floor($c * $srcCols / $tc); $x1 = [Math]::Max($x0 + 1, [int][Math]::Floor(($c + 1) * $srcCols / $tc))
            $n = 0; $fn = 0; $tot = 0
            for ($y = $y0; $y -lt $y1; $y++) {
                $line = $Src[$y]
                for ($x = $x0; $x -lt $x1; $x++) { $tot++; $ch = $line[$x]; if ($ch -ne ' ') { $n++; if ($ch -eq 'f') { $fn++ } } }
            }
            if ($n * 2 -ge $tot) { if ($fn * 2 -ge $n) { $m[$r, $c] = 2 } else { $m[$r, $c] = 1 } }
        }
    }
    return , $m
}

$LogoCacheByWidth = @{}
function Build-Logo([int]$tc) {
    if ($LogoCacheByWidth.ContainsKey($tc)) { return $LogoCacheByWidth[$tc] }
    $m = Scale-Mask $MaskSrc $tc; $tr = $m.GetLength(0)
    $maxLen = [Math]::Max(2, [int][Math]::Round($tr * 0.55))
    $rows = $tr + $maxLen
    $bot = New-Object int[] $tc; $top = New-Object int[] $tc
    for ($c = 0; $c -lt $tc; $c++) {
        $bot[$c] = -1; $top[$c] = 0
        for ($r = $tr - 1; $r -ge 0; $r--) { if ($m[$r, $c] -ne 0) { $bot[$c] = $r; break } }
        for ($r = 0; $r -lt $tr; $r++) { if ($m[$r, $c] -ne 0) { $top[$c] = $r; break } }
    }
    $ov = New-Object int[] $tc; $len = New-Object int[] $tc; $pal = New-Object int[] $tc
    $c = 0
    while ($c -lt $tc) {
        $w = $Rnd.Next(1, 4); $on = $Rnd.NextDouble() -lt 0.8
        $fr = 0.22 + $Rnd.NextDouble() * 0.25
        $L0 = [int][Math]::Round($maxLen * [Math]::Pow($Rnd.NextDouble(), 1.5))
        $p = Get-PalIndex
        for ($k = 0; $k -lt $w; $k++) {
            if ($c -ge $tc) { break }
            if ($on -and $bot[$c] -ge 0) {
                $ov[$c]  = [Math]::Max(1, [int][Math]::Round(($bot[$c] - $top[$c] + 1) * $fr))
                $len[$c] = [Math]::Max(0, [Math]::Min($maxLen, $L0 + $Rnd.Next(-1, 2)))
            }
            $pal[$c] = $p; $c++
        }
    }
    $lvl = New-Object 'int[,]' $rows, $tc
    for ($c = 0; $c -lt $tc; $c++) {
        for ($r = 0; $r -lt $rows; $r++) {
            if ($r -le $bot[$c]) { $lvl[$r, $c] = [int]($Rnd.NextDouble() -lt 0.33) }
            else { $k = $r - $bot[$c]; $lvl[$r, $c] = [Math]::Min(4, [int][Math]::Floor($k * 4 / $maxLen) + [int]($Rnd.NextDouble() -lt 0.33)) }
        }
    }
    $dc = @(); for ($c = 0; $c -lt $tc; $c++) { if ($ov[$c] -gt 0) { $dc += $c } }
    $g = @{ tc = $tc; tr = $tr; rows = $rows; m = $m; bot = $bot; ov = $ov; len = $len; pal = $pal; lvl = $lvl; maxLen = $maxLen; dc = $dc }
    $LogoCacheByWidth[$tc] = $g
    return $g
}

# Une cellule du logo (mode normal) -> couleur + caractère  (utilisé pour les petites mises à jour)
function Get-LogoCellStr([int]$r, [int]$c) {
    $g = $script:LG; $b = $g.bot[$c]; $mm = $g.m; $lv = $g.lvl
    if ($r -lt 0 -or $r -ge $g.rows) { return ' ' }
    if ($r -le $b) {
        $v = 0; if ($r -lt $g.tr) { $v = $mm[$r, $c] }
        if ($v -eq 0) { return ' ' }
        if ($g.ov[$c] -gt 0 -and $r -gt $b - $g.ov[$c]) { return $DripAnsi[$g.pal[$c] * 5 + $lv[$r, $c]] + '$' }
        if ($v -eq 2) { return $Theme.Red + '$' }
        return $Theme.White + '$'
    }
    if ($b -ge 0 -and ($r - $b) -le $g.len[$c]) {
        $ch = '█'; if (($r - $b) -eq $g.len[$c]) { $ch = '▓' }
        return $DripAnsi[$g.pal[$c] * 5 + $lv[$r, $c]] + $ch
    }
    return ' '
}

# mode : normal (f rouge + lettres blanches) | red | white | dim
# Le contenu de chaque ligne du logo est mis en cache par mode (recalculé quand les coulures bougent).
$script:RowCache = @{}; $script:CacheVer = -1; $script:DripVer = 0
function Get-LogoRows([string]$Mode) {
    if ($script:CacheVer -ne $script:DripVer) { $script:RowCache = @{}; $script:CacheVer = $script:DripVer }
    if ($script:RowCache.ContainsKey($Mode)) { return , $script:RowCache[$Mode] }
    $g = $script:LG
    $m = $g.m; $bot = $g.bot; $ov = $g.ov; $len = $g.len; $pal = $g.pal; $lvl = $g.lvl; $tc = $g.tc; $tr = $g.tr
    $cWhite = $Theme.White; $cRed = $Theme.Red
    if ($Mode -eq 'white') { $cWhite = $Theme.WhiteB; $cRed = $Theme.WhiteB } elseif ($Mode -eq 'red') { $cWhite = $Theme.Red } elseif ($Mode -eq 'dim') { $cWhite = $Theme.RedDim; $cRed = $Theme.RedDim }
    $dim = $Mode -eq 'dim'; $cDim = $Theme.RedDim
    $out = New-Object 'string[]' $g.rows
    $sb = New-Object System.Text.StringBuilder
    for ($r = 0; $r -lt $g.rows; $r++) {
        [void]$sb.Clear(); $cur = ''
        for ($c = 0; $c -lt $tc; $c++) {
            $b = $bot[$c]; $ch = ' '; $col = ''
            if ($r -le $b) {
                $v = 0; if ($r -lt $tr) { $v = $m[$r, $c] }
                if ($v -ne 0) {
                    $ch = '$'
                    if ($dim) { $col = $cDim }
                    elseif ($ov[$c] -gt 0 -and $r -gt $b - $ov[$c]) { $col = $DripAnsi[$pal[$c] * 5 + $lvl[$r, $c]] }
                    elseif ($v -eq 2) { $col = $cRed }
                    else { $col = $cWhite }
                }
            } elseif ($b -ge 0 -and ($r - $b) -le $len[$c]) {
                if (($r - $b) -eq $len[$c]) { $ch = '▓' } else { $ch = '█' }
                if ($dim) { $col = $cDim } else { $col = $DripAnsi[$pal[$c] * 5 + $lvl[$r, $c]] }
            }
            if ($col -ne '' -and $col -ne $cur) { [void]$sb.Append($col); $cur = $col }
            [void]$sb.Append($ch)
        }
        $out[$r] = $sb.ToString().TrimEnd(' ') + $Theme.Reset
    }
    $script:RowCache[$Mode] = $out
    return , $out
}

function Draw-Logo([string]$Mode = 'normal', [double]$Noise = 0, [int]$Jitter = 0) {
    $rows = Get-LogoRows $Mode
    $sb = New-Object System.Text.StringBuilder
    for ($r = 0; $r -lt $rows.Count; $r++) {
        $row = $script:LogoTop + $r
        $off = 0; if ($Jitter -gt 0 -and $Rnd.NextDouble() -lt 0.5) { $off = $Rnd.Next(-$Jitter, $Jitter + 1) }
        [void]$sb.Append("$ESC[" + $row + ';1H').Append($Theme.Reset).Append("$ESC[2K")
        [void]$sb.Append("$ESC[" + $row + ';' + [Math]::Max(1, $script:LogoLeft + $off) + 'H').Append($rows[$r])
    }
    if ($Noise -gt 0) {
        # glitch : caractères parasites posés sur les lettres
        $pos = $script:LogoPos; $n = [int]($pos.Count * $Noise)
        for ($i = 0; $i -lt $n; $i++) {
            if ($Rnd.NextDouble() -lt 0.5) { $nc = $Theme.Red } else { $nc = $Theme.White }
            [void]$sb.Append($pos[$Rnd.Next($pos.Count)]).Append($nc).Append($NoiseChars[$Rnd.Next($NoiseChars.Length)])
        }
        [void]$sb.Append($Theme.Reset)
    }
    W $sb.ToString()
}

# animation des coulures : elles s'allongent / raccourcissent, avec des reflets blancs
$script:Sparks = @()
function Update-Drips {
    $g = $script:LG; if ($g.dc.Count -eq 0) { return }
    $sb = New-Object System.Text.StringBuilder
    foreach ($s in $script:Sparks) { [void]$sb.Append((At ($script:LogoTop + $s[0]) ($script:LogoLeft + $s[1]))).Append((Get-LogoCellStr $s[0] $s[1])) }
    $script:Sparks = @()
    $n = [Math]::Max(2, [int]($g.dc.Count * 0.05))
    for ($i = 0; $i -lt $n; $i++) {
        $c = $g.dc[$Rnd.Next($g.dc.Count)]
        $new = [Math]::Max(0, [Math]::Min($g.maxLen, $g.len[$c] + $Rnd.Next(-1, 2)))
        if ($new -eq $g.len[$c]) { continue }
        $g.len[$c] = $new; $script:DripVer++
        for ($k = 1; $k -le $g.maxLen; $k++) {
            $r = $g.bot[$c] + $k
            [void]$sb.Append((At ($script:LogoTop + $r) ($script:LogoLeft + $c))).Append((Get-LogoCellStr $r $c))
        }
    }
    for ($i = 0; $i -lt 3; $i++) {
        $c = $g.dc[$Rnd.Next($g.dc.Count)]
        $r = $g.bot[$c] - $g.ov[$c] + 1 + $Rnd.Next(0, $g.ov[$c] + $g.len[$c])
        if ((Get-LogoCellStr $r $c) -ne ' ') {
            [void]$sb.Append((At ($script:LogoTop + $r) ($script:LogoLeft + $c))).Append($Theme.WhiteB).Append('$').Append($Theme.Reset)
            $script:Sparks += , @($r, $c)
        }
    }
    W $sb.ToString()
}

function Invoke-LogoFlicker([double]$Seconds = 2.6) {
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $Seconds) {
        if (Test-Resized) { if (Update-Layout) { Clear-Screen } else { return } }
        $p = $Rnd.NextDouble()
        if     ($p -lt 0.35) { Draw-Logo 'normal' }
        elseif ($p -lt 0.60) { Draw-Logo 'red' }
        elseif ($p -lt 0.80) { Draw-Logo 'white' }
        elseif ($p -lt 0.90) { Draw-Logo 'dim' }
        else                 { Draw-Logo 'normal' 0.08 2 }
        Start-Sleep -Milliseconds ($Rnd.Next(45, 130))
    }
    Draw-Logo 'normal'
}

# ═══════════════════════════════════════════════════════════════════════════
#  CONSOLE  /  PLEIN ÉCRAN  /  REDIMENSIONNEMENT
# ═══════════════════════════════════════════════════════════════════════════
function Initialize-Console {
    try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
    try { [Console]::InputEncoding = [System.Text.Encoding]::UTF8 } catch {}
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}
    if ($env:OS -eq 'Windows_NT') {
        try {
            if (-not ('FsNativeV3' -as [type])) {
                Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class FsNativeV3 {
    [DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int h);
    [DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out uint m);
    [DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m);
    [DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow();
    [DllImport("user32.dll")]   public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")]   public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")]   public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
}
'@
            }
            $hOut = [FsNativeV3]::GetStdHandle(-11); $mode = [uint32]0
            if ([FsNativeV3]::GetConsoleMode($hOut, [ref]$mode)) { [void][FsNativeV3]::SetConsoleMode($hOut, ($mode -bor 4)) }
        } catch {}
    }
    try { $Host.UI.RawUI.WindowTitle = 'fsociety :: made by CLM' } catch {}
    if (-not $NoFullscreen) { Enter-Fullscreen }
    $script:LastW = [Console]::WindowWidth; $script:LastH = [Console]::WindowHeight
    Clear-Screen; W "$ESC[?25l"
}

function Send-Keys([byte[]]$keys) {
    foreach ($k in $keys) { [FsNativeV3]::keybd_event($k, 0, 0, [UIntPtr]::Zero) }
    [array]::Reverse($keys)
    foreach ($k in $keys) { [FsNativeV3]::keybd_event($k, 0, 2, [UIntPtr]::Zero) }
}

# Plein écran au lancement. Ensuite F11 (ou Alt+Entrée) bascule plein écran / fenêtre à volonté.
function Enter-Fullscreen {
    if (-not ('FsNativeV3' -as [type])) { return }
    $w0 = [Console]::WindowWidth; $h0 = [Console]::WindowHeight
    try {
        if ($env:WT_SESSION) {
            if (-not $InWT) { Send-Keys @(0x7A) }            # Windows Terminal : F11
        } else {
            $hwnd = [FsNativeV3]::GetConsoleWindow()
            [void][FsNativeV3]::ShowWindow($hwnd, 3)         # console classique : agrandir...
            [void][FsNativeV3]::SetForegroundWindow($hwnd)
            Start-Sleep -Milliseconds 150
            Send-Keys @(0x12, 0x0D)                          # ...puis Alt+Entrée
        }
    } catch {}
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 50
        if ([Console]::WindowWidth -ne $w0 -or [Console]::WindowHeight -ne $h0) { Start-Sleep -Milliseconds 250; break }
    }
}

function Switch-Fullscreen {
    # appelé si F11 arrive jusqu'au script (console classique) : on bascule avec Alt+Entrée
    if ($env:WT_SESSION -or -not ('FsNativeV3' -as [type])) { return }
    try { Send-Keys @(0x12, 0x0D) } catch {}
}

function Clear-Screen { W ($Theme.Reset + "$ESC[2J$ESC[3J$ESC[H") }

# Vrai si la fenêtre a changé de taille depuis le dernier affichage
function Test-Resized {
    $w = [Console]::WindowWidth; $h = [Console]::WindowHeight
    if ($w -eq $script:LastW -and $h -eq $script:LastH) { return $false }
    # on attend que l'utilisateur ait fini de redimensionner
    do {
        $w = [Console]::WindowWidth; $h = [Console]::WindowHeight
        Start-Sleep -Milliseconds 120
    } while ($w -ne [Console]::WindowWidth -or $h -ne [Console]::WindowHeight)
    $script:LastW = $w; $script:LastH = $h
    return $true
}

function Restore-Console { W "$ESC[0m$ESC[2J$ESC[3J$ESC[H$ESC[?25h" }

# ═══════════════════════════════════════════════════════════════════════════
#  INTRO 1 : PLUIE MATRIX ROUGE & BLANCHE
# ═══════════════════════════════════════════════════════════════════════════
function Invoke-Rain([double]$Seconds = 7) {
    $pool = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$#@%&*+=<>?/\|'.ToCharArray()
    $sc = @($CurPal.Rain | ForEach-Object { Fg $_[0] $_[1] $_[2] })
    $white = $Theme.White; $red = $sc[2]
    $sb = New-Object System.Text.StringBuilder
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $Seconds) {
        # (ré)initialisation à la taille actuelle de la fenêtre
        $Wd = [Console]::WindowWidth; $Ht = [Console]::WindowHeight - 1
        $script:LastW = $Wd; $script:LastH = $Ht + 1
        Clear-Screen
        $trail = [Math]::Max(8, [int]($Ht * 0.5))
        $nDrops = $Wd * 2                                   # 2 gouttes par colonne = pluie dense
        $head = New-Object int[] $nDrops; $speed = New-Object double[] $nDrops; $acc = New-Object double[] $nDrops
        for ($d = 0; $d -lt $nDrops; $d++) { $head[$d] = - $Rnd.Next(0, $Ht * 2); $speed[$d] = 0.45 + $Rnd.NextDouble() * 0.7 }
        $grid = New-Object 'char[]' ($Ht * $Wd)
        $pos  = New-Object 'string[]' ($Ht * $Wd)
        for ($y = 0; $y -lt $Ht; $y++) { for ($x = 0; $x -lt $Wd; $x++) { $pos[$y * $Wd + $x] = "$ESC[" + ($y + 1) + ';' + ($x + 1) + 'H' } }
        $sk = @(0, 1, 3, [int]($trail * 0.5), [int]($trail * 0.8))
        while ($sw.Elapsed.TotalSeconds -lt $Seconds) {
            if (Test-Resized) { break }
            [void]$sb.Clear()
            $respawn = $sw.Elapsed.TotalSeconds -lt ($Seconds * 0.75)
            for ($d = 0; $d -lt $nDrops; $d++) {
                $acc[$d] += $speed[$d]
                if ($acc[$d] -lt 1) { continue }
                $acc[$d] -= 1; $head[$d]++; $y = $head[$d]; $x = $d % $Wd
                if ($y -ge 0 -and $y -lt $Ht) { $grid[$y * $Wd + $x] = $pool[$Rnd.Next($pool.Length)] }
                for ($s = 0; $s -lt 5; $s++) {
                    $yy = $y - $sk[$s]
                    if ($yy -ge 0 -and $yy -lt $Ht) { $i = $yy * $Wd + $x; [void]$sb.Append($pos[$i]).Append($sc[$s]).Append($grid[$i]) }
                }
                $ye = $y - $trail
                if ($ye -ge 0 -and $ye -lt $Ht) { [void]$sb.Append($pos[$ye * $Wd + $x]).Append(' ') }
                if ($ye -ge $Ht -and $respawn) { $head[$d] = - $Rnd.Next(0, $Ht); $speed[$d] = 0.45 + $Rnd.NextDouble() * 0.7 }
            }
            for ($n = 0; $n -lt 60; $n++) {
                $d = $Rnd.Next($nDrops); $yy = $head[$d] - $Rnd.Next(2, $trail)
                if ($yy -ge 0 -and $yy -lt $Ht) {
                    $i = $yy * $Wd + ($d % $Wd); $grid[$i] = $pool[$Rnd.Next($pool.Length)]
                    if ($Rnd.NextDouble() -lt 0.35) { $col = $white } else { $col = $red }
                    [void]$sb.Append($pos[$i]).Append($col).Append($grid[$i])
                }
            }
            W $sb.ToString()
            Start-Sleep -Milliseconds 30
        }
    }
    Clear-Screen
}

# ═══════════════════════════════════════════════════════════════════════════
#  INTRO 2 : "made by CLM"   puis   "BIENVENUE SUR"
# ═══════════════════════════════════════════════════════════════════════════
function Draw-MadeBy([int]$upTo, [string]$color) {
    $artW = $MadeByArt[0].Length; $artH = $MadeByArt.Count
    $col = CenterCol $artW; $row = [Math]::Max(1, [int][Math]::Floor(([Console]::WindowHeight - $artH) / 2) + 1)
    $sb = New-Object System.Text.StringBuilder
    for ($i = 0; $i -lt $artH; $i++) {
        [void]$sb.Append((At ($row + $i) $col)).Append($color).Append($MadeByArt[$i].Substring(0, [Math]::Min($upTo, $artW)))
    }
    W ($sb.ToString() + $Theme.Reset)
}

function Invoke-MadeBy {
    Clear-Screen
    $artW = $MadeByArt[0].Length
    for ($x = 0; $x -le $artW; $x += 2) {
        if (Test-Resized) { Clear-Screen }
        Draw-MadeBy $x $Theme.Red; Start-Sleep -Milliseconds 22
    }
    Draw-MadeBy $artW $Theme.Red
    Start-Sleep -Milliseconds 500
    for ($i = 0; $i -lt 6; $i++) {
        if (Test-Resized) { Clear-Screen }
        if ($i % 2) { Draw-MadeBy $artW $Theme.WhiteB } else { Draw-MadeBy $artW $Theme.RedDim }
        Start-Sleep -Milliseconds 70
    }
    for ($t = 0; $t -lt 10; $t++) { if (Test-Resized) { Clear-Screen }; Draw-MadeBy $artW $Theme.Red; Start-Sleep -Milliseconds 100 }
    Clear-Screen
    $wl = 'B I E N V E N U E   S U R'
    for ($x = 1; $x -le $wl.Length; $x++) {
        if (Test-Resized) { Clear-Screen }
        W ((At ([int][Math]::Floor([Console]::WindowHeight / 2)) (CenterCol $wl.Length)) + $Theme.Gray + $wl.Substring(0, $x))
        Start-Sleep -Milliseconds 45
    }
    Start-Sleep -Milliseconds 700
    Clear-Screen
}

# ═══════════════════════════════════════════════════════════════════════════
#  OUTILS  —  Id, nom, description, fonction
# ═══════════════════════════════════════════════════════════════════════════
function T([string]$id, [string]$name, [string]$desc, $action) { [pscustomobject]@{ Id = $id; Name = $name; Desc = $desc; Action = $action } }
$Panels = @(
    @{ Title = 'Network'; Items = @(
        (T '01' 'Ip Port Scanner'      "Ports TCP ouverts d'une machine (la tienne ou autorisée)"   { Invoke-PortScan })
        (T '02' 'Ip Pinger'            'Ping : la machine répond-elle, et en combien de ms ?'         { Invoke-PingHost })
        (T '03' 'Traceroute'           'Chemin réseau jusqu''à une machine, saut par saut'             { Invoke-Traceroute })
        (T '04' 'Dns Lookup'           'Enregistrements DNS : A, AAAA, MX, NS, TXT, CNAME, SOA, CAA'  { Invoke-DnsLookup })
        (T '05' 'Reverse Dns'          "Nom d'hôte associé à une adresse IP"                         { Invoke-ReverseDns })
        (T '06' 'Mac Lookup'           "Fabricant d'une carte réseau à partir de son adresse MAC"    { Invoke-MacLookup })
        (T '07' 'Ssl Checker'          'Certificat HTTPS : émetteur, validité, domaines couverts'     { Invoke-SslCheck })
        (T '08' 'Proxy Checker'        'Teste un proxy HTTP (ou une liste) : en ligne, vitesse, IP'   { Invoke-ProxyCheck })
        (T '09' 'Network Scanner'      'Appareils connectés à ton réseau local (IP, nom, MAC)'        { Invoke-NetworkScan })
        (T '10' 'Banner Grabber'       "Bannière d'un service (SSH, FTP, SMTP, HTTP...)"             { Invoke-BannerGrab })
        (T '11' 'Http Headers'         'En-têtes HTTP + vérification des en-têtes de sécurité'       { Get-HttpHeaders })
        (T '12' 'Ip Config'            'Ta configuration réseau : IP locales, passerelle, DNS'        { Show-Network })
        (T '13' 'Public Ip'            'Ton adresse IP publique et ton fournisseur'                  { Show-PublicIp })
        (T '14' 'Ip Geolocation'       "Pays, ville, FAI et ASN d'une IP ou d'un domaine"            { Invoke-IpGeo })
        (T '15' 'Url Expander'         'Dévoile la vraie destination d''un lien raccourci'             { Invoke-UrlExpand })
        (T '16' 'Wifi Info'            'Infos sur ta connexion Wi-Fi et les réseaux autour'          { Show-WifiInfo })
    ) }
    @{ Title = 'Osint'; Items = @(
        (T '17' 'Email Breach Checker' 'Une adresse email apparaît-elle dans des fuites publiques ?'  { Invoke-EmailBreach })
        (T '18' 'Password Leak Check'  'Un mot de passe a-t-il fuité ? (il ne quitte jamais ton PC)'  { Invoke-PasswordLeak })
        (T '19' 'Email Validator'      'Email valide ? domaine, serveurs mail, jetable, Gravatar'     { Invoke-EmailCheck })
        (T '20' 'Phone Number Lookup'  'Pays, indicatif, type de ligne et format d''un numéro'         { Invoke-PhoneLookup })
        (T '21' 'Username Finder'      'Sherlock : cherche un pseudo sur 60+ sites publics (charte avant)' { Invoke-UsernameSearch })
        (T '22' 'Domain Whois'         "Âge d'un domaine, registrar, dates, serveurs DNS"            { Invoke-DomainWhois })
        (T '23' 'Subdomain Finder'     "Sous-domaines connus d'un site (certificats publics)"        { Invoke-SubdomainFind })
        (T '24' 'Wayback Machine'      "Archives d'un site : première et dernière capture"           { Invoke-Wayback })
        (T '25' 'File Metadata Viewer' "Métadonnées d'un fichier + EXIF et GPS des photos"           { Show-FileMetadata })
        (T '26' 'Password Generator'   'Mots de passe solides (aléa cryptographique)'                { New-Passwords })
        (T '27' 'Hash Identifier'      "Devine l'algorithme d'un hash (MD5, SHA, bcrypt...)"         { Invoke-HashIdentifier })
        (T '28' 'Hash Tool'            "Hash d'un texte : MD5, SHA-1, SHA-256, SHA-512"              { Invoke-HashTool })
        (T '29' 'File Hasher'          "Empreinte d'un fichier : MD5, SHA-1, SHA-256"                { Get-FileFingerprint })
        (T '30' 'Text Encoder/Decoder' 'Base64, URL, Hex, Binaire, Morse'                            { Invoke-TextCodec })
        (T '31' 'Crypter / Decrypter'  'Chiffre et déchiffre textes et fichiers en AES-256'          { Invoke-Crypter })
        (T '32' 'Classic Ciphers'      'César, ROT13, Vigenère, Atbash (+ force brute César)'        { Invoke-ClassicCipher })
        (T '33' 'Archive Tool'         'Compresse un fichier/dossier en .zip ou extrait un .zip'     { Invoke-ArchiveTool })
        (T '34' 'Recon complète'      'TOUT sur un site : DNS, certificat, hébergeur, sous-domaines, archives' { Invoke-ReconComplete })
    ) }
)
$Modules = @($Panels[0].Items) + @($Panels[1].Items)
$LastId  = $Modules[-1].Id
$script:SelP = 0; $script:SelI = 0; $script:Scroll = @(0, 0)

# ═══════════════════════════════════════════════════════════════════════════
#  MISE EN PAGE — recalculée à chaque changement de taille (plein écran ou fenêtre)
# ═══════════════════════════════════════════════════════════════════════════
function Update-Layout {
    $Wd = [Console]::WindowWidth; $Ht = [Console]::WindowHeight
    $script:LastW = $Wd; $script:LastH = $Ht
    $script:LayoutOk = $false
    if ($Wd -lt 86 -or $Ht -lt 24) { return $false }
    $gap = [Math]::Max(3, [Math]::Min(12, [int]($Wd / 20)))
    $bw  = [Math]::Max(40, [Math]::Min(58, [int](($Wd - 8 - $gap) / 2)))
    if (2 * $bw + $gap -gt $Wd - 2) { $bw = [int](($Wd - 2 - $gap) / 2) }
    $maxItems = [Math]::Max($Panels[0].Items.Count, $Panels[1].Items.Count)
    $ratio = $MaskSrc[0].Length / $MaskSrc.Count
    # on cherche la disposition la plus confortable qui rentre dans la fenêtre
    $found = $false; $tabs = 3; $vis = $maxItems; $avail = 0
    foreach ($tabs in 3, 0) {
        for ($vis = $maxItems; $vis -ge 6; $vis--) {
            if ($tabs -eq 3 -and $vis -lt 10) { break }
            $avail = $Ht - 3 - ($tabs + $vis + 7)
            if ($avail -ge 11) { $found = $true; break }
        }
        if ($found) { break }
    }
    if (-not $found) { return $false }
    # logo : environ 60 % de la largeur maximum
    $lh = [Math]::Min([int][Math]::Floor($avail / 1.55), [int][Math]::Floor($Wd * 0.60 / $ratio))
    $lh = [Math]::Max(6, $lh)
    $tc = [int][Math]::Round($lh * $ratio)
    $script:LG = Build-Logo $tc
    $total = $script:LG.rows + 1 + $tabs + $vis + 7
    $top = [Math]::Max(1, [int][Math]::Floor(($Ht - $total) / 2) + 1)
    $script:LogoTop = $top; $script:LogoLeft = CenterCol $tc
    $script:TabsH = $tabs; $script:Vis = $vis
    $script:TabsRow = $top + $script:LG.rows + 1
    $script:BoxRow = $script:TabsRow + $tabs
    $script:DescRow = $script:BoxRow + $vis + 2
    $script:FootRow = $script:DescRow + 1
    $script:PromptRow = $script:FootRow + 2
    $script:BW = $bw
    $x0 = CenterCol ($bw * 2 + $gap)
    $script:PanelX = @($x0, ($x0 + $bw + $gap))
    $script:RowCache = @{}; $script:CacheVer = -1; $script:Sparks = @()
    $g = $script:LG; $mm = $g.m; $lp = New-Object System.Collections.Generic.List[string]
    for ($r = 0; $r -lt $g.tr; $r++) { for ($c = 0; $c -lt $g.tc; $c++) { if ($mm[$r, $c] -ne 0) { $lp.Add("$ESC[" + ($script:LogoTop + $r) + ';' + ($script:LogoLeft + $c) + 'H') } } }
    $script:LogoPos = $lp
    for ($p = 0; $p -lt 2; $p++) {
        $mx = [Math]::Max(0, $Panels[$p].Items.Count - $vis)
        if ($script:Scroll[$p] -gt $mx) { $script:Scroll[$p] = $mx }
    }
    [void](Sync-Scroll)
    $script:LayoutOk = $true
    return $true
}

# garde l'outil sélectionné visible dans sa liste ; renvoie vrai si la liste a défilé
function Sync-Scroll {
    $p = $script:SelP; $i = $script:SelI; $v = $script:Vis
    $s = $script:Scroll[$p]
    if ($i -lt $s) { $s = $i } elseif ($i -ge $s + $v) { $s = $i - $v + 1 }
    $mx = [Math]::Max(0, $Panels[$p].Items.Count - $v); if ($s -gt $mx) { $s = $mx }
    $changed = ($s -ne $script:Scroll[$p])
    $script:Scroll[$p] = $s
    return $changed
}

function Wait-ForBigger {
    while ($true) {
        Clear-Screen; W "$ESC[?25l"
        $l1 = 'F E N Ê T R E   T R O P   P E T I T E'
        $l2 = 'Agrandis la fenêtre ou appuie sur F11 (plein écran)'
        $l3 = "taille actuelle : $([Console]::WindowWidth) x $([Console]::WindowHeight)   (minimum 86 x 24)   ·   Échap = quitter"
        $mid = [Math]::Max(1, [int]([Console]::WindowHeight / 2) - 1)
        W ((At $mid (CenterCol $l1.Length)) + $Theme.Red + $l1)
        W ((At ($mid + 2) (CenterCol $l2.Length)) + $Theme.White + $l2)
        W ((At ($mid + 3) (CenterCol $l3.Length)) + $Theme.Dark + $l3 + $Theme.Reset)
        while ($true) {
            Start-Sleep -Milliseconds 100
            if ([Console]::KeyAvailable) {
                $k = [Console]::ReadKey($true)
                if ($k.Key -eq 'Escape') { return $false }
                if ($k.Key -eq 'F11') { Switch-Fullscreen }
            }
            if (Test-Resized) { break }
        }
        if (Update-Layout) { return $true }
    }
}

# ═══════════════════════════════════════════════════════════════════════════
#  ÉCRAN PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════
function Get-PanelColors([int]$p) {
    if ($p -eq 0) { return @($Theme.Gray, $Theme.Red, $Theme.White, $Theme.Red) }     # bordure, onglet, titre, noms
    return @($Theme.Red, $Theme.Gray, $Theme.Red, $Theme.White)
}

function Draw-PanelFrame([int]$p) {
    $x = $script:PanelX[$p]; $bw = $script:BW; $cl = Get-PanelColors $p
    $border = $cl[0]; $tabB = $cl[1]; $tabT = $cl[2]
    $title = $Panels[$p].Title; $count = $Panels[$p].Items.Count
    if ($script:TabsH -eq 3) {
        $t = '  ' + $title + '  '
        $tx = $x + [int][Math]::Floor(($bw - $t.Length - 2) / 2)
        W ((At $script:TabsRow $tx) + $tabB + '┌' + ('─' * $t.Length) + '┐')
        W ((At ($script:TabsRow + 1) $tx) + $tabB + '│' + $Theme.Bold + $tabT + $t + $Theme.Reset + $tabB + '│')
        W ((At ($script:TabsRow + 2) $tx) + $tabB + '└' + ('─' * $t.Length) + '┘')
        W ((At $script:BoxRow $x) + $border + '┌' + ('─' * ($bw - 2)) + '┐')
    } else {
        $t = ' ' + $title + ' '
        W ((At $script:BoxRow $x) + $border + '┌─' + $tabB + '┤' + $Theme.Bold + $tabT + $t + $Theme.Reset + $tabB + '├' + $border + ('─' * ($bw - 5 - $t.Length)) + '┐')
    }
    $s = $script:Scroll[$p]; $v = $script:Vis
    $bottom = $script:BoxRow + $v + 1
    W ((At $bottom $x) + $border + '└' + ('─' * ($bw - 2)) + '┘')
    if ($count -gt $v) {
        $info = ' {0}-{1} / {2} ' -f ($s + 1), [Math]::Min($count, $s + $v), $count
        W ((At $bottom ($x + 2)) + $Theme.Dark + $info)
        if ($s -gt 0) { W ((At $script:BoxRow ($x + $bw - 5)) + $Theme.Red + ' ▲ ') }
        if ($s + $v -lt $count) { W ((At $bottom ($x + $bw - 5)) + $Theme.Red + ' ▼ ') }
    }
    W $Theme.Reset
}

function Draw-Item([int]$p, [int]$i) {
    $items = $Panels[$p].Items; $x = $script:PanelX[$p]; $bw = $script:BW
    $r = $script:BoxRow + 1 + ($i - $script:Scroll[$p])
    if ($r -le $script:BoxRow -or $r -gt $script:BoxRow + $script:Vis) { return }
    $cl = Get-PanelColors $p; $border = $cl[0]; $nameC = $cl[3]
    $nw = $bw - 10
    if ($i -ge $items.Count) { W ((At $r $x) + $border + '│' + (' ' * ($bw - 2)) + '│' + $Theme.Reset); return }
    $m = $items[$i]
    $sel = ($p -eq $script:SelP -and $i -eq $script:SelI)
    $name = $m.Name; if ($name.Length -gt $nw) { $name = $name.Substring(0, $nw) }
    $s = $border + '│'
    if ($sel) { $s += $Theme.Red + '►' } else { $s += ' ' }
    $s += ' ' + $Theme.Red + '[' + $Theme.White + $m.Id + $Theme.Red + '] '
    if ($sel) { $s += $Theme.SelBg + $Theme.SelFg + $name.PadRight($nw) + $Theme.Reset }
    else { $s += $nameC + $name.PadRight($nw) }
    $s += $border + '│' + $Theme.Reset
    W ((At $r $x) + $s)
}

function Draw-PanelItems([int]$p) {
    for ($j = 0; $j -lt $script:Vis; $j++) { Draw-Item $p ($script:Scroll[$p] + $j) }
}

function Draw-Desc {
    $m = $Panels[$script:SelP].Items[$script:SelI]
    $d = $m.Desc; $max = [Console]::WindowWidth - 8; if ($d.Length -gt $max) { $d = $d.Substring(0, $max) }
    W ((At $script:DescRow 1) + $Theme.Reset + "$ESC[2K" + (At $script:DescRow (CenterCol ($d.Length + 2))) + $Theme.Red + '» ' + $Theme.Gray + $d + $Theme.Reset)
}

function Draw-Footer {
    $parts = @(@('↑↓←→', ' naviguer'), @('ENTRÉE', ' lancer'), @("01-$LastId", ' accès direct'), @('F11', ' plein écran'), @('00', ' quitter'))
    $sepLen = 5
    $len = 0; foreach ($q in $parts) { $len += $q[0].Length + $q[1].Length + 2 + $sepLen }
    if ($len -gt [Console]::WindowWidth - 2) { $sepLen = 2; $len = 0; foreach ($q in $parts) { $len += $q[0].Length + $q[1].Length + 2 + $sepLen } }
    $s = ''; foreach ($q in $parts) { $s += $Theme.Red + '[' + $Theme.White + $q[0] + $Theme.Red + ']' + $Theme.Gray + $q[1] + (' ' * $sepLen) }
    W ((At $script:FootRow 1) + $Theme.Reset + "$ESC[2K" + (At $script:FootRow (CenterCol ($len - $sepLen))) + $s + $Theme.Reset)
}

function Draw-Panels([switch]$Animate) {
    Draw-PanelFrame 0; Draw-PanelFrame 1
    for ($j = 0; $j -lt $script:Vis; $j++) {
        Draw-Item 0 ($script:Scroll[0] + $j); Draw-Item 1 ($script:Scroll[1] + $j)
        if ($Animate) { Start-Sleep -Milliseconds 25 }
    }
    Draw-Desc; Draw-Footer
}

function Show-Main([switch]$Animate) {
    if (-not (Update-Layout)) { return $false }
    Clear-Screen; W "$ESC[?25l"
    if ($Animate) {
        for ($f = 0; $f -lt 14; $f++) {
            if (Test-Resized) { if (Update-Layout) { Clear-Screen } else { return $false } }
            Draw-Logo 'white' (0.9 - $f * 0.065) ([Math]::Max(0, 6 - $f)); Start-Sleep -Milliseconds 45
        }
        Invoke-LogoFlicker 2.6
        if (-not $script:LayoutOk) { return $false }
    } else {
        for ($f = 0; $f -lt 4; $f++) { Draw-Logo 'white' (0.4 - $f * 0.1) 2; Start-Sleep -Milliseconds 35 }
        Draw-Logo 'normal'
    }
    Draw-Panels -Animate:$Animate
    return $true
}

function Draw-Prompt {
    $p = $script:PromptRow; $col = $script:PanelX[0]
    W ((At $p 1) + $Theme.Reset + "$ESC[2K" + (At $p $col) + $Theme.Dark + '┌──(' + $Theme.Red + 'root' + $Theme.Dark + '@' + $Theme.White + 'fsociety' + $Theme.Dark + ')-[' + $Theme.Gray + '~/CLM' + $Theme.Dark + ']')
    W ((At ($p + 1) 1) + "$ESC[2K" + (At ($p + 1) $col) + $Theme.Dark + '└─' + $Theme.Red + '$ ' + $Theme.White)
}

function Show-PromptMessage([string]$msg) {
    W ((At $script:PromptRow $script:PanelX[1]) + $Theme.Red + $msg + $Theme.Reset)
}

# lit le choix (flèches ou numéro) pendant que le logo saigne et scintille
function Read-Choice {
    Draw-Prompt; W "$ESC[?25h"
    $buf = ''; $tick = 0
    while ($true) {
        while (-not [Console]::KeyAvailable) {
            Start-Sleep -Milliseconds 50; $tick++
            if (Test-Resized) { W "$ESC[?25l"; return '__resize' }
            $flick = $Rnd.NextDouble() -lt 0.03
            if (($tick % 3 -eq 0) -or $flick) {
                W ("$ESC[?25l" + $ESC + '7')
                if ($flick) {
                    $p = $Rnd.NextDouble()
                    if ($p -lt 0.4) { Draw-Logo 'white' } elseif ($p -lt 0.7) { Draw-Logo 'red' } else { Draw-Logo 'normal' 0.06 2 }
                    Start-Sleep -Milliseconds ($Rnd.Next(50, 110))
                    Draw-Logo 'normal'
                } else { Update-Drips }
                W ($ESC + '8' + "$ESC[?25h" + $Theme.Reset + $Theme.White)
            }
        }
        $k = [Console]::ReadKey($true)
        $oldP = $script:SelP; $oldI = $script:SelI; $moved = $true
        $cnt = $Panels[$script:SelP].Items.Count
        switch ($k.Key) {
            'UpArrow'    { $script:SelI = ($script:SelI - 1 + $cnt) % $cnt }
            'DownArrow'  { $script:SelI = ($script:SelI + 1) % $cnt }
            'PageUp'     { $script:SelI = [Math]::Max(0, $script:SelI - $script:Vis) }
            'PageDown'   { $script:SelI = [Math]::Min($cnt - 1, $script:SelI + $script:Vis) }
            'Home'       { $script:SelI = 0 }
            'End'        { $script:SelI = $cnt - 1 }
            'LeftArrow'  { $script:SelP = 0 }
            'RightArrow' { $script:SelP = 1 }
            'Tab'        { $script:SelP = 1 - $script:SelP }
            default      { $moved = $false }
        }
        if ($moved) {
            $cnt = $Panels[$script:SelP].Items.Count
            if ($script:SelI -ge $cnt) { $script:SelI = $cnt - 1 }
            $scrolled = Sync-Scroll
            W ("$ESC[?25l" + $ESC + '7')
            if ($scrolled -or $oldP -ne $script:SelP) {
                Draw-PanelFrame 0; Draw-PanelFrame 1; Draw-PanelItems 0; Draw-PanelItems 1
            } else { Draw-Item $oldP $oldI; Draw-Item $script:SelP $script:SelI }
            Draw-Desc
            W ($ESC + '8' + "$ESC[?25h" + $Theme.Reset + $Theme.White)
            continue
        }
        if ($k.Key -eq 'Enter') {
            W "$ESC[?25l"
            if ($buf.Trim()) { return $buf.Trim() }
            return $Panels[$script:SelP].Items[$script:SelI].Id
        }
        if ($k.Key -eq 'Escape') { W "$ESC[?25l"; return '00' }
        if ($k.Key -eq 'F11') { Switch-Fullscreen; continue }
        if ($k.Key -eq 'Backspace') { if ($buf.Length -gt 0) { $buf = $buf.Substring(0, $buf.Length - 1); W "`b `b" }; continue }
        if ($k.KeyChar -match '[\w ]' -and $buf.Length -lt 8) { $buf += $k.KeyChar; W ($Theme.White + $k.KeyChar) }
    }
}

# ═══════════════════════════════════════════════════════════════════════════
#  ÉCRANS DES OUTILS — tout ce qui s'affiche est mémorisé pour être redessiné
#  proprement si la fenêtre change de taille (F11, redimensionnement...)
# ═══════════════════════════════════════════════════════════════════════════
$script:ModLog = New-Object System.Collections.Generic.List[string]
$script:CurMod = $null
$UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'

function Draw-ModuleScreen {
    Clear-Screen; W "$ESC[?25l"
    $m = $script:CurMod
    W ((At 2 4) + $Theme.Bold + $Theme.Red + 'f' + $Theme.White + ' s o c i e t y' + $Theme.Reset + $Theme.Dark + '   ::   ' + $Theme.Red + '[' + $Theme.White + $m.Id + $Theme.Red + ']' + $Theme.Dark + '  //  ' + $Theme.White + $m.Name.ToUpper())
    W ((At 3 4) + $Theme.Red2 + ('─' * [Math]::Max(10, [Console]::WindowWidth - 8)) + $Theme.Reset)
    W (At 5 1)
    $max = [Math]::Max(3, [Console]::WindowHeight - 7)
    $start = [Math]::Max(0, $script:ModLog.Count - $max)
    $sb = New-Object System.Text.StringBuilder
    for ($i = $start; $i -lt $script:ModLog.Count; $i++) { [void]$sb.Append($script:ModLog[$i]).Append($Theme.Reset).Append("`n") }
    W $sb.ToString()
}

function Show-ModuleHeader($m) {
    $script:CurMod = $m; $script:ModLog.Clear()
    $script:LastW = [Console]::WindowWidth; $script:LastH = [Console]::WindowHeight
    Draw-ModuleScreen
    Out-Line ('   ' + $Theme.Red + '» ' + $Theme.Gray + $m.Desc)
}

function Out-Line([string]$s = '') {
    if (Test-Resized) { Draw-ModuleScreen }
    $script:ModLog.Add($s); W ($s + $Theme.Reset + "`n")
}
function Write-KV([string]$k, [string]$v) {
    $kk = $k; if ($kk.Length -gt 24) { $kk = $kk.Substring(0, 24) }
    Out-Line ('   ' + $Theme.Red + '› ' + $Theme.Gray + $kk.PadRight(25) + $Theme.White + $v); Start-Sleep -Milliseconds 25
}
function Write-Note([string]$s) { Out-Line ('   ' + $Theme.Dark + $s) }
function Write-Title([string]$s) { Out-Line ''; Out-Line ('   ' + $Theme.Bold + $Theme.Red + '■ ' + $Theme.White + $s) }
function Write-Good([string]$k, [string]$v) { Out-Line ('   ' + $Theme.Red + '› ' + $Theme.Gray + $k.PadRight(25) + (Fg 80 230 120) + '✔ ' + $v) }
function Write-Bad([string]$k, [string]$v)  { Out-Line ('   ' + $Theme.Red + '› ' + $Theme.Gray + $k.PadRight(25) + $Theme.Bad + '✘ ' + $v) }

# saisie maison : réagit au redimensionnement, Échap = annuler
function Read-Input([string]$label, [switch]$Secret) {
    Out-Line ''
    $prefix = '   ' + $Theme.Red + '› ' + $Theme.Gray + $label + ' ' + $Theme.White
    $buf = ''
    W ($prefix + "$ESC[?25h")
    while ($true) {
        while (-not [Console]::KeyAvailable) {
            Start-Sleep -Milliseconds 40
            if (Test-Resized) {
                Draw-ModuleScreen
                if ($Secret) { $shown = '*' * $buf.Length } else { $shown = $buf }
                W ($prefix + $shown + "$ESC[?25h")
            }
        }
        $k = [Console]::ReadKey($true)
        if ($k.Key -eq 'Enter') {
            if ($Secret) { $shown = '*' * $buf.Length } else { $shown = $buf }
            $script:ModLog.Add($prefix + $shown); W ($Theme.Reset + "`n$ESC[?25l")
            return $buf
        }
        if ($k.Key -eq 'Escape') { $script:ModLog.Add($prefix + $Theme.Dark + '(annulé)'); W ($Theme.Dark + ' (annulé)' + $Theme.Reset + "`n$ESC[?25l"); return $null }
        if ($k.Key -eq 'F11') { Switch-Fullscreen; continue }
        if ($k.Key -eq 'Backspace') { if ($buf.Length -gt 0) { $buf = $buf.Substring(0, $buf.Length - 1); W "`b `b" }; continue }
        $ch = $k.KeyChar
        if ([int]$ch -ge 32) { $buf += $ch; if ($Secret) { W '*' } else { W ([string]$ch) } }
    }
}

function Read-Menu([string[]]$options) {
    Out-Line ''
    for ($i = 0; $i -lt $options.Count; $i++) { Out-Line ('   ' + $Theme.Red + '[' + $Theme.White + ($i + 1) + $Theme.Red + '] ' + $Theme.Gray + $options[$i]) }
    $c = Read-Input 'Choix :'
    if ($null -eq $c) { return 0 }
    $n = 0; if ([int]::TryParse($c.Trim(), [ref]$n) -and $n -ge 1 -and $n -le $options.Count) { return $n }
    Write-Bad 'Choix' 'invalide'; return 0
}

function Wait-Back {
    Out-Line ''
    Out-Line ('   ' + $Theme.Red + '[' + $Theme.Gray + ' appuie sur une touche pour revenir ' + $Theme.Red + ']')
    W "$ESC[?25l"
    while ($true) {
        if ([Console]::KeyAvailable) {
            $k = [Console]::ReadKey($true)
            if ($k.Key -eq 'F11') { Switch-Fullscreen; continue }
            return
        }
        Start-Sleep -Milliseconds 50
        if (Test-Resized) { Draw-ModuleScreen }
    }
}

# barre de progression (non mémorisée, effacée à la fin)
function Show-Progress([int]$done, [int]$total, [string]$label) {
    $w = 30; if ($total -lt 1) { $total = 1 }
    $f = [int][Math]::Floor($w * $done / $total); if ($f -gt $w) { $f = $w }
    $hex = '{0:X8}' -f $Rnd.Next()
    W ("`r$ESC[2K   " + $Theme.Red + '› ' + $Theme.Gray + $label + ' ' + $Theme.Red + ('█' * $f) + $Theme.RedDim + ('░' * ($w - $f)) + ' ' + $Theme.White + ('{0,3}%' -f [int](100 * $done / $total)) + $Theme.Dark + "  0x$hex" + $Theme.Reset)
}
function Show-Busy([string]$label) { W ("`r$ESC[2K   " + $Theme.Dark + '[~] ' + $label + '...' + $Theme.Reset) }
function Clear-Progress { W "`r$ESC[2K" }

function Invoke-CryptoFx([string]$label) {
    for ($i = 0; $i -le 24; $i++) { Show-Progress $i 24 $label; Start-Sleep -Milliseconds 22 }
    Clear-Progress
}

# ═══════════════════════════════════════════════════════════════════════════
#  AIDES RÉSEAU
# ═══════════════════════════════════════════════════════════════════════════
function Get-Web([string]$Url, [switch]$NoRedirect, [string]$Method = 'GET', [string]$Proxy, [int]$Timeout = 10000) {
    $res = @{ Code = 0; Body = ''; Headers = $null; Location = ''; Error = ''; Ms = 0; Uri = $null }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $resp = $null
    try {
        $req = [System.Net.HttpWebRequest]::Create($Url)
        $req.Method = $Method; $req.UserAgent = $UA; $req.Timeout = $Timeout; $req.ReadWriteTimeout = $Timeout
        $req.AllowAutoRedirect = -not $NoRedirect
        $req.Accept = '*/*'
        $req.AutomaticDecompression = [System.Net.DecompressionMethods]::GZip -bor [System.Net.DecompressionMethods]::Deflate
        if ($Proxy) { $req.Proxy = New-Object System.Net.WebProxy($Proxy) }
        $resp = $req.GetResponse()
    } catch {
        $ex = $_.Exception
        while ($ex -and -not ($ex -is [System.Net.WebException])) { $ex = $ex.InnerException }
        if ($ex -and $ex.Response) { $resp = $ex.Response }
        else { if ($ex) { $res.Error = $ex.Message } else { $res.Error = $_.Exception.Message }; $res.Ms = $sw.ElapsedMilliseconds; return $res }
    }
    try {
        $res.Code = [int]$resp.StatusCode
        $res.Headers = $resp.Headers
        $res.Location = [string]$resp.Headers['Location']
        $res.Uri = $resp.ResponseUri
        if ($Method -ne 'HEAD') { $sr = New-Object System.IO.StreamReader($resp.GetResponseStream()); $res.Body = $sr.ReadToEnd(); $sr.Close() }
    } catch {} finally { try { $resp.Close() } catch {} }
    $res.Ms = $sw.ElapsedMilliseconds
    return $res
}

function Get-Json([string]$Url, [int]$Timeout = 15000) {
    $r = Get-Web $Url -Timeout $Timeout
    if ($r.Code -lt 200 -or $r.Code -ge 300) {
        if ($r.Error) { throw $r.Error }
        throw "le service a répondu $($r.Code)"
    }
    return ($r.Body | ConvertFrom-Json)
}

$DohTypes = @{ A = 1; NS = 2; CNAME = 5; SOA = 6; PTR = 12; MX = 15; TXT = 16; AAAA = 28; CAA = 257 }
function Resolve-Doh([string]$Name, [string]$Type) {
    $j = Get-Json ('https://dns.google/resolve?name=' + [Uri]::EscapeDataString($Name) + '&type=' + $Type)
    $out = @()
    foreach ($a in @($j.Answer)) { if ($a -and [int]$a.type -eq $DohTypes[$Type]) { $out += ([string]$a.data).Trim('"') } }
    return , $out
}

function Resolve-IPv4([string]$target) {
    $t = $target.Trim()
    $ip = $null
    if ([System.Net.IPAddress]::TryParse($t, [ref]$ip)) { return $ip }
    try { return ([System.Net.Dns]::GetHostAddresses($t) | Where-Object { $_.AddressFamily -eq 'InterNetwork' } | Select-Object -First 1) } catch { return $null }
}

function Get-CleanHost([string]$s) {
    if ($null -eq $s) { return '' }
    return ($s.Trim() -replace '^[a-zA-Z]+://', '' -replace '[/?#].*$', '').ToLower()
}

function Format-Num([double]$v, [string]$fmt = '0.000000') { $v.ToString($fmt, [Globalization.CultureInfo]::InvariantCulture) }

# ═══════════════════════════════════════════════════════════════════════════
#  OUTILS NETWORK
# ═══════════════════════════════════════════════════════════════════════════
$PortNames = @{ 20 = 'FTP-data'; 21 = 'FTP'; 22 = 'SSH'; 23 = 'Telnet'; 25 = 'SMTP'; 53 = 'DNS'; 80 = 'HTTP'; 110 = 'POP3'; 111 = 'RPCbind'
    135 = 'MS-RPC'; 139 = 'NetBIOS'; 143 = 'IMAP'; 443 = 'HTTPS'; 445 = 'SMB'; 465 = 'SMTPS'; 548 = 'AFP'; 554 = 'RTSP'; 587 = 'SMTP'
    631 = 'IPP'; 993 = 'IMAPS'; 995 = 'POP3S'; 1433 = 'MSSQL'; 1521 = 'Oracle'; 1723 = 'PPTP'; 1883 = 'MQTT'; 2049 = 'NFS'
    3000 = 'Dev-HTTP'; 3306 = 'MySQL'; 3389 = 'RDP'; 5000 = 'UPnP/Dev'; 5432 = 'PostgreSQL'; 5900 = 'VNC'; 6379 = 'Redis'
    8000 = 'HTTP-alt'; 8080 = 'HTTP-alt'; 8443 = 'HTTPS-alt'; 8888 = 'HTTP-alt'; 9100 = 'Imprimante'; 25565 = 'Minecraft'
    27017 = 'MongoDB'; 32400 = 'Plex'; 62078 = 'iPhone-sync' }

function Convert-PortList([string]$spec) {
    if (-not $spec -or -not $spec.Trim()) { return , @($PortNames.Keys | Sort-Object) }
    $list = New-Object System.Collections.Generic.List[int]
    foreach ($part in ($spec -split '[,; ]+')) {
        if ($part -match '^(\d+)-(\d+)$') {
            $a = [int]$Matches[1]; $b = [int]$Matches[2]
            if ($a -gt $b) { $t = $a; $a = $b; $b = $t }
            for ($p = [Math]::Max(1, $a); $p -le [Math]::Min(65535, $b); $p++) { $list.Add($p) }
        } elseif ($part -match '^\d+$') { $p = [int]$part; if ($p -ge 1 -and $p -le 65535) { $list.Add($p) } }
    }
    return , @($list | Sort-Object -Unique)
}

function Invoke-PortScan {
    Write-Note "À utiliser uniquement sur tes appareils ou ceux pour lesquels tu as l'autorisation."
    $target = Read-Input 'Hôte ou IP :'; if (-not $target) { return }
    $spec = Read-Input 'Ports (vide = ports courants, ex : 1-1024 ou 80,443) :'; if ($null -eq $spec) { return }
    $ip = Resolve-IPv4 $target; if (-not $ip) { Write-Bad 'Hôte' 'introuvable'; return }
    $ports = Convert-PortList $spec
    if ($ports.Count -eq 0) { Write-Bad 'Ports' 'liste invalide'; return }
    Write-KV 'Cible' "$target ($ip)"; Write-KV 'Ports à tester' $ports.Count
    Out-Line ''
    $open = 0; $batch = 300; $sw = [Diagnostics.Stopwatch]::StartNew()
    for ($i = 0; $i -lt $ports.Count; $i += $batch) {
        $end = [Math]::Min($ports.Count, $i + $batch) - 1
        $jobs = New-Object System.Collections.Generic.List[object]
        foreach ($p in $ports[$i..$end]) {
            $c = New-Object System.Net.Sockets.TcpClient
            try { $jobs.Add(@($c, $c.BeginConnect($ip, $p, $null, $null), $p)) } catch { $c.Close() }
        }
        $deadline = [DateTime]::Now.AddMilliseconds(900)
        foreach ($j in $jobs) {
            $left = [int]($deadline - [DateTime]::Now).TotalMilliseconds; if ($left -lt 0) { $left = 0 }
            if ($j[1].AsyncWaitHandle.WaitOne($left) -and $j[0].Connected) {
                Clear-Progress
                $svc = $PortNames[[int]$j[2]]; if (-not $svc) { $svc = '?' }
                Write-Good ("Port {0}" -f $j[2]) ("ouvert   $svc")
                $open++
            }
            try { $j[0].Close() } catch {}
        }
        Show-Progress ($end + 1) $ports.Count 'scan'
    }
    Clear-Progress
    Out-Line ''
    Write-KV 'Ports ouverts' "$open / $($ports.Count)   en $([int]$sw.Elapsed.TotalSeconds) s"
}

function Invoke-PingHost {
    $target = Read-Input 'Hôte ou IP :'; if (-not $target) { return }
    Out-Line ''
    $p = New-Object System.Net.NetworkInformation.Ping
    $ok = 0; $times = @()
    for ($i = 1; $i -le 4; $i++) {
        try {
            $r = $p.Send($target.Trim(), 1500)
            if ($r.Status -eq 'Success') { Write-KV "Réponse $i" ("$($r.Address)   $($r.RoundtripTime) ms   TTL=$($r.Options.Ttl)"); $ok++; $times += $r.RoundtripTime }
            else { Write-Bad "Réponse $i" $r.Status }
        } catch { Write-Bad "Réponse $i" 'hôte introuvable'; return }
        Start-Sleep -Milliseconds 400
    }
    Out-Line ''
    if ($ok) { Write-KV 'Bilan' ("$ok/4 reçues   moyenne {0} ms" -f [int](($times | Measure-Object -Average).Average)) } else { Write-KV 'Bilan' '0/4 reçues' }
}

function Invoke-Traceroute {
    $target = Read-Input 'Hôte ou IP :'; if (-not $target) { return }
    Out-Line ''
    $p = New-Object System.Net.NetworkInformation.Ping
    $data = New-Object byte[] 32
    for ($ttl = 1; $ttl -le 30; $ttl++) {
        $opt = New-Object System.Net.NetworkInformation.PingOptions($ttl, $true)
        $sw = [Diagnostics.Stopwatch]::StartNew()
        try { $r = $p.Send($target.Trim(), 2000, $data, $opt) } catch { Write-Bad 'Erreur' 'hôte introuvable'; return }
        $ms = $sw.ElapsedMilliseconds
        if ($r.Status -eq 'TtlExpired' -or $r.Status -eq 'Success') { Write-KV ('Saut {0:00}' -f $ttl) ('{0,-18} {1} ms' -f $r.Address, $ms) }
        else { Write-KV ('Saut {0:00}' -f $ttl) '*' }
        if ($r.Status -eq 'Success') { break }
    }
}

function Invoke-DnsLookup {
    $d = Get-CleanHost (Read-Input 'Nom de domaine :'); if (-not $d) { return }
    Out-Line ''
    try {
        $any = $false
        foreach ($t in 'A', 'AAAA', 'CNAME', 'MX', 'NS', 'TXT', 'SOA', 'CAA') {
            Show-Busy "requête $t"
            $vals = Resolve-Doh $d $t
            Clear-Progress
            foreach ($v in $vals) { if ($v.Length -gt 100) { $v = $v.Substring(0, 97) + '...' }; Write-KV $t $v; $any = $true }
        }
        if (-not $any) { Write-Bad 'Résultat' 'aucun enregistrement (domaine inexistant ?)' }
        Write-Note 'source : DNS public de Google (dns.google)'
    } catch {
        Clear-Progress
        Write-Note 'DNS public injoignable, résolution locale :'
        try { [Net.Dns]::GetHostAddresses($d) | ForEach-Object { if ($_.AddressFamily -eq 'InterNetworkV6') { Write-KV 'AAAA' $_.IPAddressToString } else { Write-KV 'A' $_.IPAddressToString } } }
        catch { Write-Bad 'Erreur' 'domaine introuvable' }
    }
}

function Invoke-ReverseDns {
    $t = Read-Input 'Adresse IP :'; if (-not $t) { return }
    $ip = $null
    if (-not [System.Net.IPAddress]::TryParse($t.Trim(), [ref]$ip)) { Write-Bad 'IP' 'adresse invalide'; return }
    Out-Line ''
    try { $e = [System.Net.Dns]::GetHostEntry($ip); Write-KV 'Nom (local)' $e.HostName; foreach ($a in $e.Aliases) { Write-KV 'Alias' $a } } catch { Write-KV 'Nom (local)' 'aucun' }
    if ($ip.AddressFamily -eq 'InterNetwork') {
        $oct = $ip.ToString().Split('.'); [array]::Reverse($oct)
        try { $ptr = Resolve-Doh (($oct -join '.') + '.in-addr.arpa') 'PTR'; foreach ($v in $ptr) { Write-KV 'PTR (public)' $v.TrimEnd('.') }; if (-not $ptr.Count) { Write-KV 'PTR (public)' 'aucun' } } catch {}
    }
}

function Invoke-MacLookup {
    Write-Note 'Laisse vide pour analyser les cartes réseau de ce PC.'
    $t = Read-Input 'Adresse MAC :'; if ($null -eq $t) { return }
    $macs = @()
    if ($t.Trim()) { $macs += , @('Recherche', $t.Trim()) }
    else {
        foreach ($ni in [System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
            if ($ni.NetworkInterfaceType -eq 'Loopback') { continue }
            $b = $ni.GetPhysicalAddress().GetAddressBytes(); if ($b.Length -ne 6) { continue }
            $macs += , @($ni.Name, (($b | ForEach-Object { $_.ToString('X2') }) -join '-'))
        }
    }
    Out-Line ''
    foreach ($m in $macs) {
        $hex = ($m[1] -replace '[^0-9A-Fa-f]', '').ToUpper()
        if ($hex.Length -lt 6) { Write-Bad $m[0] 'adresse MAC invalide'; continue }
        $fmt = (($hex.Substring(0, [Math]::Min(12, $hex.Length)) -split '(..)' | Where-Object { $_ }) -join ':')
        $r = Get-Web ('https://api.macvendors.com/' + $hex.Substring(0, 6))
        if ($r.Code -eq 200) { $vendor = $r.Body.Trim() } elseif ($r.Code -eq 404) { $vendor = 'fabricant inconnu' } else { $vendor = 'service indisponible' }
        $local = ''; if ([Convert]::ToInt32($hex.Substring(0, 2), 16) -band 2) { $local = '   (adresse aléatoire/locale)' }
        Write-KV $m[0] ("$fmt   $vendor$local")
        Start-Sleep -Milliseconds 1100   # le service limite à 1 requête / seconde
    }
}

function Invoke-SslCheck {
    $hostName = Get-CleanHost (Read-Input 'Domaine (ex : google.com) :'); if (-not $hostName) { return }
    $port = 443; if ($hostName -match '^(.+):(\d+)$') { $hostName = $Matches[1]; $port = [int]$Matches[2] }
    Out-Line ''
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient($hostName, $port)
        $script:SslErrors = 'None'
        $cb = [System.Net.Security.RemoteCertificateValidationCallback] { param($s, $cert, $chain, $err) $script:SslErrors = $err; return $true }
        $ssl = New-Object System.Net.Security.SslStream($tcp.GetStream(), $false, $cb)
        $ssl.AuthenticateAsClient($hostName)
        $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($ssl.RemoteCertificate)
        $days = [int]($cert.NotAfter - (Get-Date)).TotalDays
        Write-KV 'Sujet' $cert.Subject
        Write-KV 'Émetteur' $cert.Issuer
        Write-KV 'Valide du' $cert.NotBefore.ToString('dd/MM/yyyy')
        Write-KV 'Expire le' ("$($cert.NotAfter.ToString('dd/MM/yyyy'))   ($days jours restants)")
        Write-KV 'Protocole' $ssl.SslProtocol
        Write-KV 'Algorithme' $cert.SignatureAlgorithm.FriendlyName
        $san = $cert.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.17' }
        if ($san) {
            $names = @($san.Format($false) -split ',\s*' | ForEach-Object { ($_ -split '=', 2)[-1] })
            $shown = ($names | Select-Object -First 8) -join ', '; if ($names.Count -gt 8) { $shown += "  (+$($names.Count - 8))" }
            Write-KV 'Domaines couverts' $shown
        }
        if ("$($script:SslErrors)" -eq 'None') { Write-Good 'Statut' 'certificat valide' } else { Write-Bad 'Statut' "problème : $($script:SslErrors)" }
        $ssl.Dispose(); $tcp.Close()
    } catch { Write-Bad 'Erreur' $_.Exception.Message }
}

function Invoke-ProxyCheck {
    Write-Note 'Format ip:port  —  ou chemin d''un fichier .txt avec un proxy par ligne.'
    $t = Read-Input 'Proxy ou fichier :'; if (-not $t) { return }
    $t = $t.Trim().Trim('"')
    $list = @()
    if (Test-Path -LiteralPath $t -PathType Leaf) { $list = @(Get-Content -LiteralPath $t | ForEach-Object { $_.Trim() } | Where-Object { $_ -match '^[\w\.-]+:\d+$' } | Select-Object -First 100) }
    else { $list = @($t) }
    if (-not $list.Count) { Write-Bad 'Liste' 'aucun proxy valide'; return }
    Out-Line ''
    $ok = 0
    foreach ($px in $list) {
        Show-Busy "test de $px"
        $r = Get-Web 'http://api.ipify.org?format=json' -Proxy ("http://" + $px) -Timeout 8000
        Clear-Progress
        $exit = ''
        if ($r.Code -eq 200) { try { $exit = ($r.Body | ConvertFrom-Json).ip } catch {} }
        if ($r.Code -eq 200 -and $exit) { Write-Good $px ("en ligne   $($r.Ms) ms   IP de sortie : $exit"); $ok++ }
        else { Write-Bad $px 'hors ligne ou refusé' }
    }
    Out-Line ''; Write-KV 'Bilan' "$ok / $($list.Count) fonctionnels"
}

function Get-LocalNet {
    foreach ($ni in [System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
        if ($ni.OperationalStatus -ne 'Up' -or $ni.NetworkInterfaceType -eq 'Loopback') { continue }
        $props = $ni.GetIPProperties()
        $gw = $props.GatewayAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' -and $_.Address.ToString() -ne '0.0.0.0' } | Select-Object -First 1
        if (-not $gw) { continue }
        $ua = $props.UnicastAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' } | Select-Object -First 1
        if ($ua) { return [pscustomobject]@{ Ip = $ua.Address.ToString(); Gateway = $gw.Address.ToString(); Name = $ni.Name } }
    }
    return $null
}

function Invoke-NetworkScan {
    $net = Get-LocalNet
    if (-not $net) { Write-Bad 'Réseau' 'aucune connexion réseau active'; return }
    $base = $net.Ip.Substring(0, $net.Ip.LastIndexOf('.'))
    Write-KV 'Ton IP' $net.Ip; Write-KV 'Passerelle (box)' $net.Gateway; Write-KV 'Plage scannée' "$base.1 - $base.254"
    Out-Line ''
    Show-Busy 'ping de 254 adresses'
    $jobs = @()
    for ($i = 1; $i -le 254; $i++) {
        $ipS = "$base.$i"; $pg = New-Object System.Net.NetworkInformation.Ping
        try { $jobs += , @($ipS, $pg.SendPingAsync($ipS, 900)) } catch {}
    }
    try { [void][System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]]@($jobs | ForEach-Object { $_[1] }), 6000) } catch {}
    $alive = @()
    foreach ($j in $jobs) { if ($j[1].Status -eq 'RanToCompletion' -and $j[1].Result.Status -eq 'Success') { $alive += $j[0] } }
    if ($alive -notcontains $net.Ip) { $alive += $net.Ip }
    Show-Busy 'recherche des noms'
    $names = @{}
    $dns = @(); foreach ($a in $alive) { try { $dns += , @($a, [System.Net.Dns]::GetHostEntryAsync($a)) } catch {} }
    try { [void][System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]]@($dns | ForEach-Object { $_[1] }), 4000) } catch {}
    foreach ($d in $dns) { if ($d[1].Status -eq 'RanToCompletion') { $names[$d[0]] = $d[1].Result.HostName } }
    $macs = @{}
    try { Get-NetNeighbor -AddressFamily IPv4 -ErrorAction Stop | ForEach-Object { if ($_.LinkLayerAddress -and $_.LinkLayerAddress -notmatch '^(00-){5}00$|^(FF-){5}FF$') { $macs[$_.IPAddress] = $_.LinkLayerAddress } } } catch {}
    if (-not $macs.Count) { try { arp -a | ForEach-Object { if ($_ -match '(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F]{2}(-[0-9a-fA-F]{2}){5})') { $macs[$Matches[1]] = $Matches[2].ToUpper() } } } catch {} }
    Clear-Progress
    Out-Line ('   ' + $Theme.Dark + '{0,-18}{1,-20}{2}' -f 'IP', 'MAC', 'NOM')
    foreach ($a in ($alive | Sort-Object { [int]($_.Split('.')[3]) })) {
        $tag = ''; if ($a -eq $net.Ip) { $tag = '  (ce PC)' } elseif ($a -eq $net.Gateway) { $tag = '  (box / routeur)' }
        $mac = $macs[$a]; if (-not $mac) { $mac = '-' }
        $nm = $names[$a]; if (-not $nm) { $nm = '-' }
        Out-Line ('   ' + $Theme.Red + '› ' + $Theme.White + ('{0,-16}' -f $a) + $Theme.Gray + ('{0,-20}' -f $mac) + $Theme.White + $nm + $Theme.Red + $tag)
    }
    Out-Line ''; Write-KV 'Appareils trouvés' $alive.Count
    Write-Note 'certains appareils (téléphones en veille, PC avec pare-feu) ne répondent pas au ping.'
}

function Invoke-BannerGrab {
    $hostName = Get-CleanHost (Read-Input 'Hôte :'); if (-not $hostName) { return }
    $ps = Read-Input 'Port :'; $port = 0
    if (-not [int]::TryParse("$ps".Trim(), [ref]$port) -or $port -lt 1 -or $port -gt 65535) { Write-Bad 'Port' 'invalide'; return }
    Out-Line ''
    $c = New-Object System.Net.Sockets.TcpClient
    try {
        $ar = $c.BeginConnect($hostName, $port, $null, $null)
        if (-not $ar.AsyncWaitHandle.WaitOne(4000) -or -not $c.Connected) { Write-Bad 'Connexion' 'port fermé ou filtré'; return }
        $c.EndConnect($ar)
        $stream = $c.GetStream(); $stream.ReadTimeout = 4000
        if ($port -in 443, 8443, 993, 995, 465) {
            $ssl = New-Object System.Net.Security.SslStream($stream, $false, ([System.Net.Security.RemoteCertificateValidationCallback] { $true }))
            $ssl.AuthenticateAsClient($hostName); $ssl.ReadTimeout = 4000; $stream = $ssl
        }
        if ($port -in 80, 443, 8000, 8008, 8080, 8443, 8888) {
            $req = [Text.Encoding]::ASCII.GetBytes("HEAD / HTTP/1.0`r`nHost: $hostName`r`nUser-Agent: fsociety`r`n`r`n")
            $stream.Write($req, 0, $req.Length)
        }
        $buf = New-Object byte[] 4096; $n = 0
        try { $n = $stream.Read($buf, 0, $buf.Length) } catch {}
        if ($n -le 0) { Write-KV 'Bannière' '(le service ne dit rien en premier)'; return }
        $text = [Text.Encoding]::ASCII.GetString($buf, 0, $n) -replace '[^\x20-\x7E\r\n\t]', '.'
        Write-Good 'Connexion' "ouverte sur $hostName`:$port"
        Out-Line ''
        foreach ($l in (($text -split "`r?`n") | Where-Object { $_.Trim() } | Select-Object -First 25)) { Out-Line ('   ' + $Theme.Red + '│ ' + $Theme.White + $l) }
    } catch { Write-Bad 'Erreur' $_.Exception.Message } finally { $c.Close() }
}

function Get-HttpHeaders {
    $url = Read-Input 'URL (https://...) :'; if (-not $url) { return }
    $url = $url.Trim(); if ($url -notmatch '^https?://') { $url = 'https://' + $url }
    Out-Line ''
    $r = Get-Web $url
    if (-not $r.Code) { Write-Bad 'Erreur' $r.Error; return }
    Write-KV 'Statut' "$($r.Code)   ($($r.Ms) ms)"
    if ($r.Uri -and $r.Uri.AbsoluteUri -ne $url) { Write-KV 'URL finale' $r.Uri.AbsoluteUri }
    foreach ($k in $r.Headers.AllKeys) { $v = [string]$r.Headers[$k]; if ($v.Length -gt 90) { $v = $v.Substring(0, 87) + '...' }; Write-KV $k $v }
    Write-Title 'En-têtes de sécurité'
    $score = 0
    foreach ($h in 'Strict-Transport-Security', 'Content-Security-Policy', 'X-Frame-Options', 'X-Content-Type-Options', 'Referrer-Policy', 'Permissions-Policy') {
        if ($r.Headers[$h]) { Write-Good $h 'présent'; $score++ } else { Write-Bad $h 'absent' }
    }
    $grade = @('F', 'E', 'D', 'C', 'B', 'A', 'A+')[$score]
    Out-Line ''; Write-KV 'Note' "$grade   ($score/6)"
}

function Show-Network {
    $found = $false
    try { Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop | Where-Object { $_.IPAddress -ne '127.0.0.1' } | ForEach-Object { Write-KV $_.InterfaceAlias $_.IPAddress; $found = $true } } catch {}
    if (-not $found) { [Net.Dns]::GetHostAddresses([Net.Dns]::GetHostName()) | Where-Object { $_.AddressFamily -eq 'InterNetwork' } | ForEach-Object { Write-KV 'IPv4' $_.IPAddressToString } }
    $net = Get-LocalNet; if ($net) { Write-KV 'Passerelle' $net.Gateway }
    try { Get-DnsClientServerAddress -AddressFamily IPv4 -ErrorAction Stop | Where-Object { $_.ServerAddresses } | Select-Object -First 1 | ForEach-Object { Write-KV 'DNS' ($_.ServerAddresses -join ', ') } } catch {}
    Write-KV 'Nom du PC' ([Environment]::MachineName)
}

function Show-IpInfo([string]$ip) {
    $j = Get-Json ('https://ipwho.is/' + $ip)
    if (-not $j.success) { Write-Bad 'Erreur' $j.message; return }
    Write-KV 'IP' "$($j.ip)   ($($j.type))"
    Write-KV 'Pays' "$($j.country) ($($j.country_code))   $($j.continent)"
    Write-KV 'Région / ville' "$($j.region) / $($j.city)"
    if ($j.connection) { Write-KV 'Fournisseur (FAI)' $j.connection.isp; Write-KV 'Organisation' $j.connection.org; Write-KV 'ASN' ("AS$($j.connection.asn)") }
    if ($j.timezone) { Write-KV 'Fuseau horaire' $j.timezone.id }
    $lat = Format-Num ([double]$j.latitude) '0.0000'; $lon = Format-Num ([double]$j.longitude) '0.0000'
    Write-KV 'Coordonnées (approx.)' "$lat, $lon"
    Write-KV 'Carte' "https://www.google.com/maps?q=$lat,$lon"
    Write-Note 'position approximative (ville / opérateur), jamais une adresse exacte.'
}

function Show-PublicIp {
    try {
        Show-Busy 'récupération de ton IP publique'
        $ip = (Get-Json 'https://api.ipify.org?format=json').ip
        Clear-Progress
        Show-IpInfo $ip
    } catch { Clear-Progress; Write-Bad 'Erreur' $_.Exception.Message }
}

function Invoke-IpGeo {
    $t = Get-CleanHost (Read-Input 'IP ou domaine :'); if (-not $t) { return }
    $ip = Resolve-IPv4 $t; if (-not $ip) { Write-Bad 'Cible' 'introuvable'; return }
    Out-Line ''
    try { Show-IpInfo $ip.ToString() } catch { Write-Bad 'Erreur' $_.Exception.Message }
}

function Invoke-UrlExpand {
    $url = Read-Input 'Lien :'; if (-not $url) { return }
    $url = $url.Trim(); if ($url -notmatch '^https?://') { $url = 'https://' + $url }
    $startHost = ([Uri]$url).Host
    Out-Line ''
    for ($i = 1; $i -le 12; $i++) {
        $r = Get-Web $url -NoRedirect -Method 'HEAD'
        if ($r.Code -eq 405 -or $r.Code -eq 0) { $r = Get-Web $url -NoRedirect }
        if (-not $r.Code) { Write-Bad "Étape $i" $r.Error; break }
        Write-KV "Étape $i  [$($r.Code)]" $url
        if ($r.Code -ge 300 -and $r.Code -lt 400 -and $r.Location) {
            $url = (New-Object System.Uri((New-Object System.Uri($url)), $r.Location)).AbsoluteUri
        } else { break }
    }
    Out-Line ''
    Write-Good 'Destination finale' $url
    if (([Uri]$url).Host -ne $startHost) { Write-Note "le lien change de site : $startHost  →  $(([Uri]$url).Host)" }
}

function Show-WifiInfo {
    $out = @(netsh wlan show interfaces 2>$null)
    if (-not $out.Count -or ($out -join '') -notmatch ':') { Write-Bad 'Wi-Fi' 'aucune carte Wi-Fi active'; return }
    Write-Title 'Connexion actuelle'
    foreach ($l in $out) { if ($l -match '^\s+([^:]+?)\s+:\s(.+)$') { Write-KV $Matches[1].Trim() $Matches[2].Trim() } }
    Write-Title 'Réseaux à proximité'
    $nets = @(netsh wlan show networks mode=bssid 2>$null)
    $ssid = ''
    foreach ($l in $nets) {
        if ($l -match '^SSID \d+\s*:\s*(.*)$') { $ssid = $Matches[1].Trim(); if (-not $ssid) { $ssid = '(réseau masqué)' } }
        elseif ($ssid -and $l -match '^\s+Signal\s*:\s*(\d+)\s*%') { Write-KV $ssid ("signal $($Matches[1]) %"); $ssid = '' }
    }
}

# ═══════════════════════════════════════════════════════════════════════════
#  OUTILS OSINT  (uniquement des sources publiques)
# ═══════════════════════════════════════════════════════════════════════════
function Test-EmailSyntax([string]$e) { return ($e -match '^[A-Za-z0-9._%+\-]+@([A-Za-z0-9\-]+\.)+[A-Za-z]{2,}$') }

function Invoke-EmailBreach {
    $mail = Read-Input 'Adresse email :'; if (-not $mail) { return }
    $mail = $mail.Trim().ToLower()
    if (-not (Test-EmailSyntax $mail)) { Write-Bad 'Email' 'format invalide'; return }
    Out-Line ''
    Show-Busy 'recherche dans les fuites publiques'
    $r = Get-Web ('https://api.xposedornot.com/v1/check-email/' + [Uri]::EscapeDataString($mail)) -Timeout 20000
    Clear-Progress
    if ($r.Code -eq 404) { Write-Good 'Résultat' 'aucune fuite connue pour cette adresse'; return }
    if ($r.Code -ne 200) { Write-Bad 'Erreur' ("service indisponible ($($r.Code)) $($r.Error)"); return }
    try { $j = $r.Body | ConvertFrom-Json } catch { Write-Bad 'Erreur' 'réponse illisible'; return }
    $names = @($j.breaches | ForEach-Object { $_ } | Where-Object { $_ })
    if (-not $names.Count) { Write-Good 'Résultat' 'aucune fuite connue pour cette adresse'; return }
    Write-Bad 'Résultat' ("trouvée dans $($names.Count) fuite(s) de données")
    Out-Line ''
    $line = ''
    foreach ($n in ($names | Sort-Object)) {
        if (($line.Length + $n.Length + 3) -gt 90) { Out-Line ('   ' + $Theme.Red + '│ ' + $Theme.White + $line); $line = '' }
        if ($line) { $line += '  ·  ' }; $line += $n
    }
    if ($line) { Out-Line ('   ' + $Theme.Red + '│ ' + $Theme.White + $line) }
    Out-Line ''
    Write-Note 'conseil : change le mot de passe des comptes concernés et active la double authentification.'
    Write-Note 'source : XposedOrNot (base publique de fuites de données)'
}

function Invoke-PasswordLeak {
    Write-Note 'Seuls les 5 premiers caractères du hash SHA-1 sont envoyés (k-anonymat) : le mot de passe ne quitte pas ton PC.'
    $pass = Read-Input 'Mot de passe à tester :' -Secret; if (-not $pass) { return }
    $sha = [System.Security.Cryptography.SHA1]::Create()
    $hash = (($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($pass))) | ForEach-Object { $_.ToString('X2') }) -join ''
    $prefix = $hash.Substring(0, 5); $suffix = $hash.Substring(5)
    Out-Line ''
    Show-Busy 'interrogation de Have I Been Pwned'
    $r = Get-Web ('https://api.pwnedpasswords.com/range/' + $prefix)
    Clear-Progress
    if ($r.Code -ne 200) { Write-Bad 'Erreur' 'service indisponible'; return }
    $count = 0
    foreach ($l in ($r.Body -split "`r?`n")) { $parts = $l.Split(':'); if ($parts.Count -eq 2 -and $parts[0] -eq $suffix) { $count = [int]$parts[1]; break } }
    if ($count -gt 0) { Write-Bad 'Résultat' ("ce mot de passe apparaît {0:N0} fois dans des fuites — ne l'utilise plus !" -f $count) }
    else { Write-Good 'Résultat' 'aucune fuite connue pour ce mot de passe' }
    $score = 0
    if ($pass.Length -ge 12) { $score++ }; if ($pass.Length -ge 16) { $score++ }
    if ($pass -cmatch '[a-z]') { $score++ }; if ($pass -cmatch '[A-Z]') { $score++ }; if ($pass -match '\d') { $score++ }; if ($pass -match '[^A-Za-z0-9]') { $score++ }
    $lvl = @('très faible', 'très faible', 'faible', 'faible', 'moyen', 'bon', 'excellent')[$score]
    Write-KV 'Solidité' ("$lvl   (" + ('█' * $score) + ('░' * (6 - $score)) + ')')
}

$Disposable = @('yopmail.com', 'yopmail.fr', 'mailinator.com', '10minutemail.com', 'guerrillamail.com', 'temp-mail.org', 'tempmail.com', 'trashmail.com',
    'getnada.com', 'dispostable.com', 'sharklasers.com', 'maildrop.cc', 'throwawaymail.com', 'fakeinbox.com', 'mohmal.com', 'emailondeck.com',
    'mytemp.email', 'tempail.com', 'jetable.org', 'mailnesia.com', 'spamgourmet.com', 'mintemail.com', 'tempr.email', 'discard.email')

function Invoke-EmailCheck {
    $mail = Read-Input 'Adresse email :'; if (-not $mail) { return }
    $mail = $mail.Trim().ToLower()
    Out-Line ''
    if (Test-EmailSyntax $mail) { Write-Good 'Syntaxe' 'correcte' } else { Write-Bad 'Syntaxe' 'incorrecte'; return }
    $domain = $mail.Split('@')[1]
    Write-KV 'Domaine' $domain
    if ($Disposable -contains $domain) { Write-Bad 'Type' 'adresse jetable / temporaire' } else { Write-Good 'Type' 'pas une adresse jetable connue' }
    try {
        $mx = Resolve-Doh $domain 'MX'
        if ($mx.Count) {
            Write-Good 'Serveurs mail (MX)' "$($mx.Count) trouvé(s)"
            foreach ($m in $mx) { Write-KV '  MX' $m.TrimEnd('.') }
            $all = ($mx -join ' ').ToLower()
            $prov = ''
            if ($all -match 'google|gmail') { $prov = 'Google (Gmail / Workspace)' } elseif ($all -match 'outlook|microsoft|hotmail') { $prov = 'Microsoft (Outlook / 365)' }
            elseif ($all -match 'yahoo') { $prov = 'Yahoo' } elseif ($all -match 'ovh') { $prov = 'OVH' } elseif ($all -match 'orange|wanadoo') { $prov = 'Orange' }
            elseif ($all -match 'free\.fr') { $prov = 'Free' } elseif ($all -match 'sfr') { $prov = 'SFR' } elseif ($all -match 'proton') { $prov = 'Proton Mail' }
            elseif ($all -match 'icloud|apple') { $prov = 'Apple iCloud' } elseif ($all -match 'zoho') { $prov = 'Zoho' } elseif ($all -match 'gandi') { $prov = 'Gandi' }
            if ($prov) { Write-KV 'Hébergeur mail' $prov }
        } else { Write-Bad 'Serveurs mail (MX)' 'aucun : ce domaine ne peut pas recevoir d''emails' }
    } catch { Write-Bad 'DNS' 'vérification impossible (pas d''accès Internet ?)' }
    $md5 = [System.Security.Cryptography.MD5]::Create()
    $h = (($md5.ComputeHash([Text.Encoding]::UTF8.GetBytes($mail))) | ForEach-Object { $_.ToString('x2') }) -join ''
    $g = Get-Web ("https://www.gravatar.com/avatar/$h`?d=404") -Method 'HEAD'
    if ($g.Code -eq 200) { Write-Good 'Gravatar' "photo de profil publique : https://www.gravatar.com/avatar/$h`?s=400" } else { Write-KV 'Gravatar' 'aucun' }
}

$CountryCodes = @{
    '1' = 'États-Unis / Canada'; '7' = 'Russie / Kazakhstan'; '20' = 'Égypte'; '27' = 'Afrique du Sud'; '30' = 'Grèce'; '31' = 'Pays-Bas'; '32' = 'Belgique'
    '33' = 'France'; '34' = 'Espagne'; '36' = 'Hongrie'; '39' = 'Italie'; '40' = 'Roumanie'; '41' = 'Suisse'; '43' = 'Autriche'; '44' = 'Royaume-Uni'
    '45' = 'Danemark'; '46' = 'Suède'; '47' = 'Norvège'; '48' = 'Pologne'; '49' = 'Allemagne'; '51' = 'Pérou'; '52' = 'Mexique'; '53' = 'Cuba'
    '54' = 'Argentine'; '55' = 'Brésil'; '56' = 'Chili'; '57' = 'Colombie'; '58' = 'Venezuela'; '60' = 'Malaisie'; '61' = 'Australie'; '62' = 'Indonésie'
    '63' = 'Philippines'; '64' = 'Nouvelle-Zélande'; '65' = 'Singapour'; '66' = 'Thaïlande'; '81' = 'Japon'; '82' = 'Corée du Sud'; '84' = 'Vietnam'
    '86' = 'Chine'; '90' = 'Turquie'; '91' = 'Inde'; '92' = 'Pakistan'; '93' = 'Afghanistan'; '94' = 'Sri Lanka'; '98' = 'Iran'
    '212' = 'Maroc'; '213' = 'Algérie'; '216' = 'Tunisie'; '218' = 'Libye'; '220' = 'Gambie'; '221' = 'Sénégal'; '222' = 'Mauritanie'; '223' = 'Mali'
    '224' = 'Guinée'; '225' = "Côte d'Ivoire"; '226' = 'Burkina Faso'; '227' = 'Niger'; '228' = 'Togo'; '229' = 'Bénin'; '230' = 'Maurice'
    '231' = 'Liberia'; '233' = 'Ghana'; '234' = 'Nigeria'; '235' = 'Tchad'; '236' = 'Centrafrique'; '237' = 'Cameroun'; '241' = 'Gabon'
    '242' = 'Congo'; '243' = 'RD Congo'; '244' = 'Angola'; '250' = 'Rwanda'; '251' = 'Éthiopie'; '254' = 'Kenya'; '255' = 'Tanzanie'
    '257' = 'Burundi'; '261' = 'Madagascar'; '262' = 'La Réunion / Mayotte'; '269' = 'Comores'; '351' = 'Portugal'; '352' = 'Luxembourg'
    '353' = 'Irlande'; '354' = 'Islande'; '355' = 'Albanie'; '356' = 'Malte'; '357' = 'Chypre'; '358' = 'Finlande'; '359' = 'Bulgarie'
    '370' = 'Lituanie'; '371' = 'Lettonie'; '372' = 'Estonie'; '373' = 'Moldavie'; '374' = 'Arménie'; '375' = 'Biélorussie'; '376' = 'Andorre'
    '377' = 'Monaco'; '380' = 'Ukraine'; '381' = 'Serbie'; '382' = 'Monténégro'; '385' = 'Croatie'; '386' = 'Slovénie'; '387' = 'Bosnie'
    '389' = 'Macédoine du Nord'; '420' = 'Tchéquie'; '421' = 'Slovaquie'; '508' = 'Saint-Pierre-et-Miquelon'; '590' = 'Guadeloupe / St-Martin'
    '594' = 'Guyane'; '596' = 'Martinique'; '687' = 'Nouvelle-Calédonie'; '689' = 'Polynésie française'; '961' = 'Liban'; '962' = 'Jordanie'
    '964' = 'Irak'; '965' = 'Koweït'; '966' = 'Arabie saoudite'; '971' = 'Émirats arabes unis'; '972' = 'Israël'; '974' = 'Qatar'
}

function Invoke-PhoneLookup {
    Write-Note 'Analyse hors-ligne du numéro (aucune donnée envoyée). Format international conseillé : +33 6 12 34 56 78'
    $raw = Read-Input 'Numéro :'; if (-not $raw) { return }
    $n = $raw.Trim() -replace '[\s\.\-\(\)/]', ''
    if ($n.StartsWith('00')) { $n = '+' + $n.Substring(2) }
    if ($n -match '^0\d{9}$') { $n = '+33' + $n.Substring(1); Write-Note 'numéro à 10 chiffres sans indicatif : supposé français' }
    if ($n -notmatch '^\+\d{6,15}$') { Write-Bad 'Numéro' 'format non reconnu'; return }
    $digits = $n.Substring(1)
    $cc = ''; foreach ($len in 3, 2, 1) { if ($digits.Length -gt $len -and $CountryCodes.ContainsKey($digits.Substring(0, $len))) { $cc = $digits.Substring(0, $len); break } }
    Out-Line ''
    if (-not $cc) { Write-Bad 'Pays' 'indicatif inconnu'; Write-KV 'Format E.164' $n; return }
    $nat = $digits.Substring($cc.Length)
    Write-KV 'Pays' $CountryCodes[$cc]
    Write-KV 'Indicatif' "+$cc"
    Write-KV 'Numéro national' $nat
    Write-KV 'Format E.164' $n
    if ($cc -eq '33' -and $nat.Length -eq 9) {
        $types = @{ '1' = 'fixe — Île-de-France'; '2' = 'fixe — Nord-Ouest'; '3' = 'fixe — Nord-Est'; '4' = 'fixe — Sud-Est'; '5' = 'fixe — Sud-Ouest'
                    '6' = 'mobile'; '7' = 'mobile'; '8' = 'numéro spécial (08)'; '9' = 'box / VoIP (09)' }
        $t = $types[$nat.Substring(0, 1)]; if (-not $t) { $t = 'inconnu' }
        if ($nat.StartsWith('80')) { $t = 'numéro vert (gratuit)' }
        if ($nat -match '^(162|163|270|271|377|378|424|425|568|569|948|949|9475|9476|9477|9478|9479)') { $t += '  —  plage souvent utilisée pour le démarchage' }
        Write-KV 'Type de ligne' $t
        Write-KV 'Format national' ('0' + $nat.Substring(0, 1) + ' ' + (($nat.Substring(1) -split '(..)' | Where-Object { $_ }) -join ' '))
    } elseif ($cc -eq '32' -and $nat.StartsWith('4')) { Write-KV 'Type de ligne' 'mobile' }
    elseif ($cc -eq '41' -and $nat -match '^7[5-9]') { Write-KV 'Type de ligne' 'mobile' }
    elseif ($cc -in '212', '213' -and $nat -match '^[5-7]') { Write-KV 'Type de ligne' 'mobile' }
    elseif ($cc -eq '44' -and $nat.StartsWith('7')) { Write-KV 'Type de ligne' 'mobile' }
    Out-Line ''
    Write-KV 'Recherche web' ('https://www.google.com/search?q=%22' + [Uri]::EscapeDataString($n) + '%22')
}

# sites testés : nom, URL, méthode (s = code 404 si absent, j = "[]" si absent, n = "null" si absent, b:texte = texte présent si absent)
$UsernameSites = @(
    @('GitHub', 'https://github.com/{0}', 's'), @('GitLab', 'https://gitlab.com/api/v4/users?username={0}', 'j'),
    @('Reddit', 'https://www.reddit.com/user/{0}/about.json', 's'), @('Dev.to', 'https://dev.to/{0}', 's'),
    @('Medium', 'https://medium.com/@{0}', 's'), @('Chess.com', 'https://api.chess.com/pub/player/{0}', 's'),
    @('Lichess', 'https://lichess.org/api/user/{0}', 's'), @('Hacker News', 'https://hacker-news.firebaseio.com/v0/user/{0}.json', 'n'),
    @('Docker Hub', 'https://hub.docker.com/v2/users/{0}/', 's'), @('PyPI', 'https://pypi.org/user/{0}/', 's'),
    @('npm', 'https://www.npmjs.com/~{0}', 's'), @('SoundCloud', 'https://soundcloud.com/{0}', 's'),
    @('Vimeo', 'https://vimeo.com/{0}', 's'), @('Linktree', 'https://linktr.ee/{0}', 's'),
    @('Steam', 'https://steamcommunity.com/id/{0}', 'b:The specified profile could not be found'), @('Replit', 'https://replit.com/@{0}', 's'),
    @('Codeberg', 'https://codeberg.org/{0}', 's'), @('Bitbucket', 'https://bitbucket.org/{0}/', 's'),
    @('Gravatar', 'https://en.gravatar.com/{0}.json', 's'), @('Minecraft', 'https://api.mojang.com/users/profiles/minecraft/{0}', 's'),
    @('Pastebin', 'https://pastebin.com/u/{0}', 's'), @('Patreon', 'https://www.patreon.com/{0}', 's'),
    @('Keybase', 'https://keybase.io/{0}', 's'), @('Twitch (API)', 'https://passport.twitch.tv/usernames/{0}', 'r'),
    @('Behance', 'https://www.behance.net/{0}', 's'), @('Dribbble', 'https://dribbble.com/{0}', 's'),
    @('about.me', 'https://about.me/{0}', 's'), @('Last.fm', 'https://www.last.fm/user/{0}', 's'),
    @('Letterboxd', 'https://letterboxd.com/{0}/', 's'), @('Trakt', 'https://trakt.tv/users/{0}', 's'),
    @('Kaggle', 'https://www.kaggle.com/{0}', 's'), @('HackerOne', 'https://hackerone.com/{0}', 's'),
    @('Buy Me a Coffee', 'https://www.buymeacoffee.com/{0}', 's'), @('Ko-fi', 'https://ko-fi.com/{0}', 's'),
    @('Gumroad', 'https://{0}.gumroad.com', 's'), @('itch.io', 'https://{0}.itch.io', 's'),
    @('Tumblr', 'https://{0}.tumblr.com', 's'), @('Wattpad', 'https://www.wattpad.com/user/{0}', 's'),
    @('VSCO', 'https://vsco.co/{0}/gallery', 's'), @('Scratch', 'https://api.scratch.mit.edu/users/{0}', 's'),
    @('CodePen', 'https://codepen.io/{0}', 's'), @('Xbox Gamertag', 'https://xboxgamertag.com/search/{0}', 's'),
    @('Flickr', 'https://www.flickr.com/people/{0}', 's'), @('500px', 'https://500px.com/p/{0}', 's'),
    @('Giphy', 'https://giphy.com/{0}', 's'), @('Tenor', 'https://tenor.com/users/{0}', 's'),
    @('Newgrounds', 'https://{0}.newgrounds.com', 's'), @('SlideShare', 'https://www.slideshare.net/{0}', 's'),
    @('Speaker Deck', 'https://speakerdeck.com/{0}', 's'), @('Bandcamp', 'https://{0}.bandcamp.com', 's'),
    @('Mixcloud', 'https://www.mixcloud.com/{0}/', 's'), @('Audiomack', 'https://audiomack.com/{0}', 's'),
    @('Untappd', 'https://untappd.com/user/{0}', 's'), @('Codewars', 'https://www.codewars.com/users/{0}', 's'),
    @('Exercism', 'https://exercism.org/profiles/{0}', 's'), @('TryHackMe', 'https://tryhackme.com/p/{0}', 's'),
    @('SourceForge', 'https://sourceforge.net/u/{0}/profile', 's'), @('Launchpad', 'https://launchpad.net/~{0}', 's'),
    @('Freelancer', 'https://www.freelancer.com/u/{0}', 's'), @('Product Hunt', 'https://www.producthunt.com/@{0}', 's'),
    @('Polywork', 'https://www.polywork.com/{0}', 's'), @('Bento', 'https://bento.me/{0}', 's'),
    @('Mastodon (.social)', 'https://mastodon.social/@{0}', 's'), @('Telegram', 'https://t.me/{0}', 'b:tgme_page_title')
)

$script:OsintAccepte = $false
function Confirm-OsintEthique {
    if ($script:OsintAccepte) { return $true }
    Out-Line ''
    Write-Title 'Charte de confidentialite (a lire avant)'
    Write-Note 'Cet outil ne lit que des pages PUBLIQUES. Il ne force aucun compte, ne lit aucun'
    Write-Note 'message prive, et ne devine ni email, ni numero, ni adresse, ni famille.'
    Out-Line ''
    Write-Note 'Tu t''engages a l''utiliser SEULEMENT :'
    Write-Note '  - sur tes propres pseudos (verifier ta presence en ligne), ou'
    Write-Note '  - sur une personne qui t''a donne son accord.'
    Out-Line ''
    Write-Note 'Compiler des infos sur quelqu''un SANS son accord peut etre illegal (RGPD, et'
    Write-Note 'harcelement). Un meme pseudo peut appartenir a des personnes differentes.'
    Out-Line ''
    $r = Read-Input 'Tape OUI pour accepter (ou Echap pour annuler) :'
    if ($r -match '^\s*(oui|o|yes|y)\s*$') { $script:OsintAccepte = $true; return $true }
    Write-Bad 'Annule' 'charte non acceptee'
    return $false
}

function Invoke-UsernameSearch {
    if (-not (Confirm-OsintEthique)) { return }
    $u = Read-Input 'Pseudo :'; if (-not $u) { return }
    $u = $u.Trim().TrimStart('@')
    if ($u -notmatch '^[A-Za-z0-9._\-]{2,40}$') { Write-Bad 'Pseudo' 'caractères non valides'; return }
    $enc = [Uri]::EscapeDataString($u)
    Out-Line ''
    $found = 0; $i = 0
    foreach ($s in $UsernameSites) {
        $i++; Show-Progress $i $UsernameSites.Count "test de $($s[0])"
        $url = $s[1] -f $enc
        $r = Get-Web $url -Timeout 7000
        $method = $s[2]; $state = '?'
        if ($method -eq 'r') {                       # Twitch : 200 = pseudo pris, 204 = libre
            if ($r.Code -eq 200) { $state = 'oui' } elseif ($r.Code -eq 204) { $state = 'non' }
            $url = "https://www.twitch.tv/$enc"
        } elseif ($r.Code -eq 200) {
            $state = 'oui'
            if ($method -eq 'j' -and $r.Body.Trim() -eq '[]') { $state = 'non' }
            if ($method -eq 'n' -and $r.Body.Trim() -eq 'null') { $state = 'non' }
            if ($method.StartsWith('b:') -and $r.Body.Contains($method.Substring(2))) { $state = 'non' }
        } elseif ($r.Code -eq 404 -or $r.Code -eq 204 -or $r.Code -eq 410) { $state = 'non' }
        Clear-Progress
        if ($state -eq 'oui') { Write-Good $s[0] $url; $found++ }
        elseif ($state -eq 'non') { Out-Line ('   ' + $Theme.Dark + '· ' + $s[0].PadRight(25) + 'absent') }
        else { Out-Line ('   ' + $Theme.Dark + '? ' + $s[0].PadRight(25) + "indéterminé (code $($r.Code))") }
    }
    Out-Line ''
    Write-KV 'Profils trouvés' "$found / $($UsernameSites.Count)"
    Write-Note 'à vérifier à la main (ces sites bloquent les robots) :'
    foreach ($l in "https://www.instagram.com/$enc/", "https://www.tiktok.com/@$enc", "https://www.snapchat.com/add/$enc", "https://x.com/$enc", "https://www.youtube.com/@$enc", "https://www.facebook.com/$enc") {
        Out-Line ('   ' + $Theme.Red + '  → ' + $Theme.Gray + $l)
    }
    Write-Note 'un même pseudo peut appartenir à des personnes différentes selon les sites.'
}

function Invoke-DomainWhois {
    $d = Get-CleanHost (Read-Input 'Nom de domaine :'); if (-not $d) { return }
    Out-Line ''
    try {
        Show-Busy 'interrogation RDAP'
        $j = Get-Json ('https://rdap.org/domain/' + $d) 20000
        Clear-Progress
        Write-KV 'Domaine' ([string]$j.ldhName).ToLower()
        $reg = $null
        foreach ($e in @($j.events)) {
            if (-not $e) { continue }
            $dt = [datetime]$e.eventDate
            switch ($e.eventAction) {
                'registration'          { Write-KV 'Créé le' $dt.ToString('dd/MM/yyyy'); $reg = $dt }
                'expiration'            { Write-KV 'Expire le' $dt.ToString('dd/MM/yyyy') }
                'last changed'          { Write-KV 'Modifié le' $dt.ToString('dd/MM/yyyy') }
            }
        }
        if ($reg) {
            $age = (Get-Date) - $reg
            Write-KV 'Âge' ('{0} ans et {1} jours' -f [int][Math]::Floor($age.TotalDays / 365.25), [int]($age.TotalDays % 365.25))
            if ($age.TotalDays -lt 180) { Write-Bad 'Attention' 'domaine très récent (souvent le cas des sites d''arnaque)' }
        }
        foreach ($en in @($j.entities)) {
            if ($en -and @($en.roles) -contains 'registrar') {
                $fn = @($en.vcardArray[1]) | Where-Object { $_[0] -eq 'fn' } | Select-Object -First 1
                if ($fn) { Write-KV 'Registrar' $fn[3] }
            }
        }
        $ns = @($j.nameservers | ForEach-Object { ([string]$_.ldhName).ToLower() } | Where-Object { $_ })
        if ($ns.Count) { Write-KV 'Serveurs DNS' ($ns -join ', ') }
        if ($j.status) { Write-KV 'Statut' (@($j.status) -join ', ') }
        if ($j.secureDNS) { if ($j.secureDNS.delegationSigned) { Write-Good 'DNSSEC' 'activé' } else { Write-KV 'DNSSEC' 'non' } }
    } catch { Clear-Progress; Write-Bad 'Erreur' ("domaine introuvable ou registre sans RDAP ($($_.Exception.Message))") }
}

function Invoke-SubdomainFind {
    $d = Get-CleanHost (Read-Input 'Nom de domaine :'); if (-not $d) { return }
    Out-Line ''
    Show-Busy 'lecture des certificats publics (crt.sh, jusqu''à 30 s)'
    $r = Get-Web ('https://crt.sh/?q=%25.' + [Uri]::EscapeDataString($d) + '&output=json') -Timeout 45000
    Clear-Progress
    if ($r.Code -ne 200) { Write-Bad 'Erreur' 'crt.sh ne répond pas, réessaie dans un moment'; return }
    $set = New-Object 'System.Collections.Generic.SortedSet[string]'
    foreach ($m in [regex]::Matches($r.Body, '"name_value":"([^"]*)"')) {
        foreach ($n in ($m.Groups[1].Value -split '\\n')) {
            $n = $n.Trim().ToLower() -replace '^\*\.', ''
            if ($n -and ($n -eq $d -or $n.EndsWith('.' + $d))) { [void]$set.Add($n) }
        }
    }
    if (-not $set.Count) { Write-KV 'Résultat' 'aucun sous-domaine trouvé'; return }
    $shown = 0
    foreach ($n in $set) { if ($shown -ge 150) { break }; Out-Line ('   ' + $Theme.Red + '› ' + $Theme.White + $n); $shown++ }
    Out-Line ''
    Write-KV 'Sous-domaines' "$($set.Count) trouvé(s)$(if ($set.Count -gt 150) { ' (150 affichés)' })"
    Write-Note 'source : journaux publics Certificate Transparency'
}

function Invoke-Wayback {
    $u = Read-Input 'Site ou URL :'; if (-not $u) { return }
    $u = $u.Trim() -replace '^[a-zA-Z]+://', ''
    $e = [Uri]::EscapeDataString($u)
    Out-Line ''
    Show-Busy 'interrogation de la Wayback Machine'
    $rows = @()
    foreach ($lim in '1', '-1') {
        $r = Get-Web ("https://web.archive.org/cdx/search/cdx?url=$e&output=json&limit=$lim&fl=timestamp,original") -Timeout 30000
        $m = [regex]::Match($r.Body, '\["(\d{14})","([^"]+)"\]')
        if ($m.Success) { $rows += , @($m.Groups[1].Value, $m.Groups[2].Value) }
    }
    Clear-Progress
    if (-not $rows.Count) { Write-KV 'Résultat' 'aucune archive pour ce site (ou service indisponible)'; return }
    $labels = @('Première capture', 'Dernière capture')
    for ($k = 0; $k -lt $rows.Count; $k++) {
        $ts = $rows[$k][0]
        Write-KV $labels[$k] ([datetime]::ParseExact($ts, 'yyyyMMddHHmmss', $null).ToString('dd/MM/yyyy HH:mm'))
        Write-KV '  lien' ("https://web.archive.org/web/$ts/$($rows[$k][1])")
    }
    Write-KV 'Toutes les captures' "https://web.archive.org/web/*/$u"
}

function Read-FilePath([string]$label = 'Chemin (glisser-déposer possible) :') {
    $path = Read-Input $label; if (-not $path) { return $null }
    $path = $path.Trim().Trim('"').Trim("'")
    if (-not (Test-Path -LiteralPath $path)) { Write-Bad 'Erreur' 'introuvable'; return $null }
    return $path
}

function Convert-GpsCoord([byte[]]$v) {
    $parts = @()
    for ($i = 0; $i -lt 3; $i++) {
        $num = [BitConverter]::ToUInt32($v, $i * 8); $den = [BitConverter]::ToUInt32($v, $i * 8 + 4)
        if ($den -eq 0) { $parts += 0.0 } else { $parts += [double]$num / $den }
    }
    return $parts[0] + $parts[1] / 60 + $parts[2] / 3600
}

function Show-Exif([string]$path) {
    try { Add-Type -AssemblyName System.Drawing -ErrorAction Stop } catch { return }
    $img = $null
    try {
        $img = [System.Drawing.Image]::FromFile($path)
        Write-Title 'Image / EXIF'
        Write-KV 'Dimensions' ('{0} x {1} px' -f $img.Width, $img.Height)
        $tags = @{}; foreach ($pi in $img.PropertyItems) { $tags[[int]$pi.Id] = $pi }
        $txt = { param($id) if ($tags.ContainsKey($id)) { ([Text.Encoding]::UTF8.GetString($tags[$id].Value)).Trim([char]0).Trim() } else { '' } }
        foreach ($f in @(@(0x010F, 'Marque appareil'), @(0x0110, 'Modèle'), @(0x0131, 'Logiciel'), @(0x9003, 'Prise de vue'), @(0x0132, 'Modifiée le'), @(0x013B, 'Auteur'), @(0x8298, 'Copyright'))) {
            $v = & $txt $f[0]; if ($v) { Write-KV $f[1] $v }
        }
        if ($tags.ContainsKey(2) -and $tags.ContainsKey(4)) {
            $lat = Convert-GpsCoord $tags[2].Value; $lon = Convert-GpsCoord $tags[4].Value
            if ((& $txt 1) -eq 'S') { $lat = -$lat }; if ((& $txt 3) -eq 'W') { $lon = -$lon }
            $sl = Format-Num $lat; $so = Format-Num $lon
            Write-Bad 'Position GPS' "$sl, $so   (la photo révèle où elle a été prise !)"
            Write-KV 'Carte' "https://www.google.com/maps?q=$sl,$so"
        } else { Write-Good 'Position GPS' 'aucune' }
        if ($tags.Count -eq 0) { Write-KV 'EXIF' 'aucune métadonnée (déjà nettoyée ?)' }
    } catch { Write-KV 'EXIF' 'format non lisible' } finally { if ($img) { $img.Dispose() } }
}

function Show-FileMetadata {
    $path = Read-FilePath; if (-not $path) { return }
    Out-Line ''
    $f = Get-Item -LiteralPath $path -Force
    Write-KV 'Nom' $f.Name
    Write-KV 'Dossier' ([IO.Path]::GetDirectoryName($f.FullName))
    if (-not $f.PSIsContainer) { Write-KV 'Taille' ('{0:N0} octets' -f $f.Length) }
    Write-KV 'Créé le' $f.CreationTime.ToString('dd/MM/yyyy HH:mm:ss')
    Write-KV 'Modifié le' $f.LastWriteTime.ToString('dd/MM/yyyy HH:mm:ss')
    Write-KV 'Dernier accès' $f.LastAccessTime.ToString('dd/MM/yyyy HH:mm:ss')
    Write-KV 'Attributs' $f.Attributes.ToString()
    try { $acl = Get-Acl -LiteralPath $path; Write-KV 'Propriétaire' $acl.Owner } catch {}
    if (-not $f.PSIsContainer) {
        $vi = $f.VersionInfo
        if ($vi) {
            if ($vi.CompanyName) { Write-KV 'Éditeur' $vi.CompanyName }
            if ($vi.ProductName) { Write-KV 'Produit' $vi.ProductName }
            if ($vi.FileVersion) { Write-KV 'Version' $vi.FileVersion }
        }
        try { $sig = Get-AuthenticodeSignature -LiteralPath $path -ErrorAction Stop; if ($sig.SignerCertificate) { Write-KV 'Signé par' $sig.SignerCertificate.Subject; Write-KV 'Signature' $sig.Status } } catch {}
        if ($f.Extension -match '^\.(jpe?g|tiff?|png|bmp|gif)$') { Show-Exif $f.FullName }
    }
}

# ═══════════════════════════════════════════════════════════════════════════
#  OUTILS HASH / ENCODAGE / CHIFFREMENT
# ═══════════════════════════════════════════════════════════════════════════
function New-Passwords {
    $set = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%&*?-_+='.ToCharArray()
    $len = 20
    $l = Read-Input 'Longueur (vide = 20) :'; if ($null -eq $l) { return }
    $tmp = 0; if ([int]::TryParse($l.Trim(), [ref]$tmp) -and $tmp -ge 8 -and $tmp -le 64) { $len = $tmp }
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $limit = 256 - (256 % $set.Length); $buf = New-Object byte[] 1
    Out-Line ''
    for ($n = 0; $n -lt 5; $n++) {
        $pw = ''
        while ($pw.Length -lt $len) { $rng.GetBytes($buf); if ($buf[0] -lt $limit) { $pw += $set[$buf[0] % $set.Length] } }
        for ($f = 0; $f -le $len; $f += 2) {
            $junk = ''; for ($j = $f; $j -lt $len; $j++) { $junk += $NoiseChars[$Rnd.Next($NoiseChars.Length)] }
            W ("`r   " + $Theme.Red + '› ' + $Theme.White + $pw.Substring(0, $f) + $Theme.RedDim + $junk + $Theme.Reset)
            Start-Sleep -Milliseconds 18
        }
        Clear-Progress
        Out-Line ('   ' + $Theme.Red + '› ' + $Theme.White + $pw)
    }
    Write-Note "astuce : sélectionne un mot de passe à la souris pour le copier."
}

function Invoke-HashIdentifier {
    $h = Read-Input 'Hash :'; if (-not $h) { return }
    $h = $h.Trim(); Out-Line ''
    $types = @()
    if     ($h -match '^\$2[abxy]\$') { $types = @('bcrypt') }
    elseif ($h -match '^\$argon2')    { $types = @('Argon2') }
    elseif ($h -match '^\$6\$')       { $types = @('SHA-512 crypt (Linux)') }
    elseif ($h -match '^\$5\$')       { $types = @('SHA-256 crypt (Linux)') }
    elseif ($h -match '^\$1\$')       { $types = @('MD5 crypt') }
    elseif ($h -match '^\$y\$')       { $types = @('yescrypt (Linux)') }
    elseif ($h -match '^[0-9a-fA-F]+$') {
        switch ($h.Length) {
            8   { $types = @('CRC32', 'Adler32') }
            16  { $types = @('MySQL 3.x', 'Half MD5') }
            32  { $types = @('MD5', 'NTLM', 'MD4') }
            40  { $types = @('SHA-1', 'RIPEMD-160', 'MySQL 5 (sans *)') }
            56  { $types = @('SHA-224', 'SHA3-224') }
            64  { $types = @('SHA-256', 'SHA3-256', 'BLAKE2s') }
            96  { $types = @('SHA-384', 'SHA3-384') }
            128 { $types = @('SHA-512', 'SHA3-512', 'BLAKE2b', 'Whirlpool') }
        }
    } elseif ($h -match '^\*[0-9A-F]{40}$') { $types = @('MySQL 5') }
    elseif ($h -match '^[A-Za-z0-9+/]+=*$' -and $h.Length % 4 -eq 0) { $types = @('Base64 (pas un hash, juste un encodage)') }
    Write-KV 'Longueur' $h.Length
    if ($types.Count) { $i = 1; foreach ($t in $types) { Write-KV "Possible $i" $t; $i++ } } else { Write-Bad 'Résultat' 'format inconnu' }
}

function Get-HashAlg([string]$a) {
    switch ($a) {
        'MD5'    { return [System.Security.Cryptography.MD5]::Create() }
        'SHA1'   { return [System.Security.Cryptography.SHA1]::Create() }
        'SHA256' { return [System.Security.Cryptography.SHA256]::Create() }
        'SHA512' { return [System.Security.Cryptography.SHA512]::Create() }
    }
}
function ConvertTo-Hex([byte[]]$b) { return (($b | ForEach-Object { $_.ToString('x2') }) -join '') }

function Invoke-HashTool {
    $text = Read-Input 'Texte à hacher :'; if ($null -eq $text) { return }
    Out-Line ''
    $bytes = [Text.Encoding]::UTF8.GetBytes($text)
    foreach ($a in 'MD5', 'SHA1', 'SHA256', 'SHA512') { Write-KV $a (ConvertTo-Hex (Get-HashAlg $a).ComputeHash($bytes)) }
}

function Get-FileFingerprint {
    $path = Read-FilePath; if (-not $path) { return }
    if ((Get-Item -LiteralPath $path).PSIsContainer) { Write-Bad 'Erreur' "c'est un dossier"; return }
    Out-Line ''
    $f = Get-Item -LiteralPath $path
    Write-KV 'Fichier' $f.Name
    Write-KV 'Taille'  ('{0:N0} octets' -f $f.Length)
    foreach ($a in 'MD5', 'SHA1', 'SHA256') { Show-Busy "calcul $a"; $hv = (Get-FileHash -LiteralPath $path -Algorithm $a).Hash; Clear-Progress; Write-KV $a $hv }
    Write-Note 'compare le SHA-256 avec celui donné par le site officiel pour vérifier un téléchargement.'
}

$Morse = @{ 'A' = '.-'; 'B' = '-...'; 'C' = '-.-.'; 'D' = '-..'; 'E' = '.'; 'F' = '..-.'; 'G' = '--.'; 'H' = '....'; 'I' = '..'; 'J' = '.---'
    'K' = '-.-'; 'L' = '.-..'; 'M' = '--'; 'N' = '-.'; 'O' = '---'; 'P' = '.--.'; 'Q' = '--.-'; 'R' = '.-.'; 'S' = '...'; 'T' = '-'; 'U' = '..-'
    'V' = '...-'; 'W' = '.--'; 'X' = '-..-'; 'Y' = '-.--'; 'Z' = '--..'; '0' = '-----'; '1' = '.----'; '2' = '..---'; '3' = '...--'; '4' = '....-'
    '5' = '.....'; '6' = '-....'; '7' = '--...'; '8' = '---..'; '9' = '----.'; '.' = '.-.-.-'; ',' = '--..--'; '?' = '..--..'; "'" = '.----.'
    '!' = '-.-.--'; '/' = '-..-.'; '(' = '-.--.'; ')' = '-.--.-'; '&' = '.-...'; ':' = '---...'; ';' = '-.-.-.'; '=' = '-...-'; '+' = '.-.-.'
    '-' = '-....-'; '_' = '..--.-'; '"' = '.-..-.'; '@' = '.--.-.' }
$MorseRev = @{}; foreach ($mk in $Morse.Keys) { $MorseRev[$Morse[$mk]] = $mk }

function Invoke-TextCodec {
    $c = Read-Menu @('Base64 encoder', 'Base64 décoder', 'URL encoder', 'URL décoder', 'Hex encoder', 'Hex décoder', 'Binaire encoder', 'Binaire décoder', 'Morse encoder', 'Morse décoder')
    if (-not $c) { return }
    $text = Read-Input 'Texte :'; if ($null -eq $text) { return }
    Out-Line ''
    try {
        switch ($c) {
            1 { $res = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($text)) }
            2 { $res = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($text.Trim())) }
            3 { $res = [Uri]::EscapeDataString($text) }
            4 { $res = [Uri]::UnescapeDataString($text) }
            5 { $res = ConvertTo-Hex ([Text.Encoding]::UTF8.GetBytes($text)) }
            6 {
                $hex = $text.Trim() -replace '[^0-9a-fA-F]', ''
                $b = New-Object byte[] ([int][Math]::Floor($hex.Length / 2))
                for ($i = 0; $i -lt $b.Length; $i++) { $b[$i] = [Convert]::ToByte($hex.Substring($i * 2, 2), 16) }
                $res = [Text.Encoding]::UTF8.GetString($b)
            }
            7 { $res = (([Text.Encoding]::UTF8.GetBytes($text)) | ForEach-Object { [Convert]::ToString($_, 2).PadLeft(8, '0') }) -join ' ' }
            8 { $res = [Text.Encoding]::UTF8.GetString([byte[]]@(($text.Trim() -split '\s+') | Where-Object { $_ } | ForEach-Object { [Convert]::ToByte($_, 2) })) }
            9 { $res = (($text.ToUpper().ToCharArray()) | ForEach-Object { if ($_ -eq ' ') { '/' } elseif ($Morse.ContainsKey([string]$_)) { $Morse[[string]$_] } }) -join ' ' }
            10 { $res = (($text.Trim() -split '\s+') | ForEach-Object { if ($_ -eq '/') { ' ' } elseif ($MorseRev.ContainsKey($_)) { $MorseRev[$_] } else { '?' } }) -join '' }
        }
        Write-KV 'Résultat' $res
        try { Set-Clipboard -Value $res; Write-Note 'copié dans le presse-papiers.' } catch {}
    } catch { Write-Bad 'Erreur' 'texte invalide pour ce mode' }
}

# ── AES-256 (CBC + HMAC-SHA256, clé dérivée du mot de passe par PBKDF2-SHA256 200 000 itérations) ──
function Get-CryptoKeys([string]$Pass, [byte[]]$Salt) {
    $kdf = [System.Security.Cryptography.Rfc2898DeriveBytes]::new($Pass, $Salt, 200000, [System.Security.Cryptography.HashAlgorithmName]::SHA256)
    $k = $kdf.GetBytes(64)
    $encKey = New-Object byte[] 32; $macKey = New-Object byte[] 32
    [Array]::Copy($k, 0, $encKey, 0, 32); [Array]::Copy($k, 32, $macKey, 0, 32)
    return , @($encKey, $macKey)
}

function Protect-Data([byte[]]$Data, [string]$Pass) {
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $salt = New-Object byte[] 16; $iv = New-Object byte[] 16
    $rng.GetBytes($salt); $rng.GetBytes($iv)
    $keys = Get-CryptoKeys $Pass $salt
    $aes = [System.Security.Cryptography.Aes]::Create()
    $aes.Mode = [System.Security.Cryptography.CipherMode]::CBC; $aes.Padding = [System.Security.Cryptography.PaddingMode]::PKCS7
    $aes.Key = $keys[0]; $aes.IV = $iv
    $ct = $aes.CreateEncryptor().TransformFinalBlock($Data, 0, $Data.Length)
    $ms = New-Object System.IO.MemoryStream
    $magic = [Text.Encoding]::ASCII.GetBytes('FSOC1')
    $ms.Write($magic, 0, 5); $ms.Write($salt, 0, 16); $ms.Write($iv, 0, 16); $ms.Write($ct, 0, $ct.Length)
    $tag = [System.Security.Cryptography.HMACSHA256]::new($keys[1]).ComputeHash($ms.ToArray())
    $ms.Write($tag, 0, 32)
    return , $ms.ToArray()
}

function Unprotect-Data([byte[]]$Blob, [string]$Pass) {
    # même extension .fsoc, autre outil : le Coffre du menu fsociety (signature FSOCV1)
    if ($Blob.Length -ge 6 -and [Text.Encoding]::ASCII.GetString($Blob, 0, 6) -eq 'FSOCV1') { throw 'ce fichier vient du Coffre (menu 7 du menu fsociety) : déchiffre-le là-bas' }
    if ($Blob.Length -lt 85) { throw 'données trop courtes ou incomplètes' }
    if ([Text.Encoding]::ASCII.GetString($Blob, 0, 5) -ne 'FSOC1') { throw "ce n'est pas un contenu chiffré avec fsociety" }
    $salt = New-Object byte[] 16; [Array]::Copy($Blob, 5, $salt, 0, 16)
    $iv = New-Object byte[] 16; [Array]::Copy($Blob, 21, $iv, 0, 16)
    $bodyLen = $Blob.Length - 32
    $keys = Get-CryptoKeys $Pass $salt
    $tag = [System.Security.Cryptography.HMACSHA256]::new($keys[1]).ComputeHash($Blob, 0, $bodyLen)
    $diff = 0; for ($i = 0; $i -lt 32; $i++) { $diff = $diff -bor ($tag[$i] -bxor $Blob[$bodyLen + $i]) }
    if ($diff -ne 0) { throw 'mot de passe incorrect ou données modifiées' }
    $aes = [System.Security.Cryptography.Aes]::Create()
    $aes.Mode = [System.Security.Cryptography.CipherMode]::CBC; $aes.Padding = [System.Security.Cryptography.PaddingMode]::PKCS7
    $aes.Key = $keys[0]; $aes.IV = $iv
    return , $aes.CreateDecryptor().TransformFinalBlock($Blob, 37, $bodyLen - 37)
}

function Read-NewPassword {
    $p1 = Read-Input 'Mot de passe :' -Secret; if (-not $p1) { return $null }
    if ($p1.Length -lt 6) { Write-Bad 'Mot de passe' 'trop court (6 caractères minimum)'; return $null }
    $p2 = Read-Input 'Confirme le mot de passe :' -Secret; if ($null -eq $p2) { return $null }
    if ($p1 -cne $p2) { Write-Bad 'Mot de passe' 'les deux saisies sont différentes'; return $null }
    return $p1
}

function Get-FreePath([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return $path }
    $dir = [IO.Path]::GetDirectoryName($path); $name = [IO.Path]::GetFileNameWithoutExtension($path); $ext = [IO.Path]::GetExtension($path)
    for ($i = 1; $i -lt 1000; $i++) { $c = Join-Path $dir ("$name (déchiffré $i)$ext"); if (-not (Test-Path -LiteralPath $c)) { return $c } }
    return $null
}

function Invoke-Crypter {
    Write-Note 'AES-256 + HMAC-SHA256, clé dérivée de ton mot de passe (PBKDF2, 200 000 tours). Sans le mot de passe, impossible de récupérer les données.'
    $c = Read-Menu @('Chiffrer un texte', 'Déchiffrer un texte', 'Chiffrer un fichier', 'Déchiffrer un fichier (.fsoc)')
    if (-not $c) { return }
    try {
        switch ($c) {
            1 {
                $text = Read-Input 'Texte à chiffrer :'; if (-not $text) { return }
                $pass = Read-NewPassword; if (-not $pass) { return }
                Out-Line ''; Invoke-CryptoFx 'chiffrement AES-256'
                $out = [Convert]::ToBase64String((Protect-Data ([Text.Encoding]::UTF8.GetBytes($text)) $pass))
                Write-Good 'Texte chiffré' "$($out.Length) caractères"
                for ($i = 0; $i -lt $out.Length; $i += 76) { Out-Line ('   ' + $Theme.Red + '│ ' + $Theme.White + $out.Substring($i, [Math]::Min(76, $out.Length - $i))) }
                try { Set-Clipboard -Value $out; Write-Note 'copié dans le presse-papiers : colle-le où tu veux.' } catch {}
            }
            2 {
                $b64 = Read-Input 'Texte chiffré (colle-le ici) :'; if (-not $b64) { return }
                $pass = Read-Input 'Mot de passe :' -Secret; if (-not $pass) { return }
                Out-Line ''; Invoke-CryptoFx 'déchiffrement AES-256'
                $blob = [Convert]::FromBase64String(($b64 -replace '\s', ''))
                $plain = [Text.Encoding]::UTF8.GetString((Unprotect-Data $blob $pass))
                Write-Good 'Texte déchiffré' ''
                foreach ($l in ($plain -split "`r?`n")) { Out-Line ('   ' + $Theme.Red + '│ ' + $Theme.White + $l) }
            }
            3 {
                $path = Read-FilePath 'Fichier à chiffrer (glisser-déposer possible) :'; if (-not $path) { return }
                if ((Get-Item -LiteralPath $path).PSIsContainer) { Write-Bad 'Erreur' 'choisis un fichier (pour un dossier : Archive Tool puis chiffre le .zip)'; return }
                $dest = $path + '.fsoc'
                if (Test-Path -LiteralPath $dest) { Write-Bad 'Erreur' "$dest existe déjà"; return }
                $pass = Read-NewPassword; if (-not $pass) { return }
                Out-Line ''; Invoke-CryptoFx 'chiffrement AES-256'
                [IO.File]::WriteAllBytes($dest, (Protect-Data ([IO.File]::ReadAllBytes($path)) $pass))
                Write-Good 'Fichier chiffré' $dest
                Write-Note "l'original n'a pas été supprimé : efface-le toi-même si besoin."
            }
            4 {
                $path = Read-FilePath 'Fichier .fsoc (glisser-déposer possible) :'; if (-not $path) { return }
                $pass = Read-Input 'Mot de passe :' -Secret; if (-not $pass) { return }
                Out-Line ''; Invoke-CryptoFx 'déchiffrement AES-256'
                $plainBytes = Unprotect-Data ([IO.File]::ReadAllBytes($path)) $pass
                $target = $path; if ($target -match '\.fsoc$') { $target = $target.Substring(0, $target.Length - 5) } else { $target += '.dechiffre' }
                $target = Get-FreePath $target; if (-not $target) { Write-Bad 'Erreur' 'impossible de trouver un nom libre'; return }
                [IO.File]::WriteAllBytes($target, $plainBytes)
                Write-Good 'Fichier déchiffré' $target
            }
        }
    } catch {
        Clear-Progress
        $msg = $_.Exception.Message; if ($_.Exception.InnerException) { $msg = $_.Exception.InnerException.Message }
        Write-Bad 'Échec' $msg
    }
}

function Convert-Caesar([string]$t, [int]$k) {
    $k = (($k % 26) + 26) % 26
    $sb = New-Object System.Text.StringBuilder
    foreach ($ch in $t.ToCharArray()) {
        $n = [int]$ch
        if ($n -ge 65 -and $n -le 90) { [void]$sb.Append([char](65 + (($n - 65 + $k) % 26))) }
        elseif ($n -ge 97 -and $n -le 122) { [void]$sb.Append([char](97 + (($n - 97 + $k) % 26))) }
        else { [void]$sb.Append($ch) }
    }
    return $sb.ToString()
}
function Convert-Vigenere([string]$t, [string]$key, [int]$dir) {
    $kk = @($key.ToUpper().ToCharArray() | Where-Object { [int]$_ -ge 65 -and [int]$_ -le 90 } | ForEach-Object { [int]$_ - 65 })
    if (-not $kk.Count) { return $t }
    $sb = New-Object System.Text.StringBuilder; $j = 0
    foreach ($ch in $t.ToCharArray()) {
        $n = [int]$ch
        if (($n -ge 65 -and $n -le 90) -or ($n -ge 97 -and $n -le 122)) {
            $shift = $kk[$j % $kk.Count]; if ($dir -lt 0) { $shift = 26 - $shift }
            [void]$sb.Append((Convert-Caesar ([string]$ch) $shift)); $j++
        } else { [void]$sb.Append($ch) }
    }
    return $sb.ToString()
}
function Convert-Atbash([string]$t) {
    $sb = New-Object System.Text.StringBuilder
    foreach ($ch in $t.ToCharArray()) {
        $n = [int]$ch
        if ($n -ge 65 -and $n -le 90) { [void]$sb.Append([char](155 - $n)) } elseif ($n -ge 97 -and $n -le 122) { [void]$sb.Append([char](219 - $n)) } else { [void]$sb.Append($ch) }
    }
    return $sb.ToString()
}

function Invoke-ClassicCipher {
    $c = Read-Menu @('César : chiffrer', 'César : déchiffrer', 'César : force brute (les 25 décalages)', 'ROT13', 'Vigenère : chiffrer', 'Vigenère : déchiffrer', 'Atbash')
    if (-not $c) { return }
    $text = Read-Input 'Texte :'; if ($null -eq $text) { return }
    $shift = 3; $key = ''
    if ($c -in 1, 2) { $s = Read-Input 'Décalage (vide = 3) :'; if ($null -eq $s) { return }; $tmp = 0; if ([int]::TryParse($s.Trim(), [ref]$tmp)) { $shift = $tmp } }
    if ($c -in 5, 6) { $key = Read-Input 'Clé (un mot) :'; if (-not $key) { return } }
    Out-Line ''
    switch ($c) {
        1 { $res = Convert-Caesar $text $shift }
        2 { $res = Convert-Caesar $text (-$shift) }
        3 { for ($k = 1; $k -le 25; $k++) { Write-KV ('Décalage {0:00}' -f $k) (Convert-Caesar $text (-$k)) }; return }
        4 { $res = Convert-Caesar $text 13 }
        5 { $res = Convert-Vigenere $text $key 1 }
        6 { $res = Convert-Vigenere $text $key -1 }
        7 { $res = Convert-Atbash $text }
    }
    Write-KV 'Résultat' $res
    try { Set-Clipboard -Value $res; Write-Note 'copié dans le presse-papiers.' } catch {}
    Write-Note 'chiffrements historiques : amusants pour les énigmes / CTF, mais pas sûrs. Pour protéger des données : outil 31.'
}

function Invoke-ReconComplete {
    Write-Note 'Reconnaissance d''un SITE / DOMAINE (infos publiques : DNS, certificat, hebergeur, archives).'
    Write-Note 'A utiliser sur un site ou une entreprise, pas pour pister une personne.'
    $d = Get-CleanHost (Read-Input 'Nom de domaine (ex : exemple.fr) :'); if (-not $d) { return }
    $ip = $null

    Write-Title ('Cible : ' + $d)

    # --- DNS ---
    try {
        foreach ($t in 'A', 'AAAA', 'MX', 'NS', 'TXT') {
            Show-Busy "DNS $t"
            $vals = Resolve-Doh $d $t
            Clear-Progress
            $i = 0
            foreach ($v in $vals) {
                if ($i -ge 4) { Write-KV $t ('... (+' + ($vals.Count - 4) + ')'); break }
                if ($v.Length -gt 90) { $v = $v.Substring(0, 87) + '...' }
                Write-KV $t $v; $i++
                if ($t -eq 'A' -and -not $ip) { $ip = $v }
            }
        }
    } catch { Clear-Progress; Write-Bad 'DNS' 'resolution impossible' }

    # --- Hebergeur / geolocalisation de l'IP ---
    if ($ip) {
        Write-Title 'Hebergeur (geolocalisation de l''IP)'
        try { Show-Busy 'ipwho.is'; $info = Get-Json ('https://ipwho.is/' + $ip); Clear-Progress
            if ($info.success) {
                Write-KV 'IP principale' $ip
                Write-KV 'Pays / ville' "$($info.country) / $($info.city)"
                if ($info.connection) { Write-KV 'Hebergeur' $info.connection.isp; Write-KV 'ASN' ("AS$($info.connection.asn)") }
            }
        } catch { Clear-Progress; Write-Bad 'Hebergeur' 'indisponible' }
    }

    # --- WHOIS / age du domaine (RDAP) ---
    Write-Title 'Enregistrement du domaine (RDAP)'
    try {
        Show-Busy 'rdap.org'
        $j = Get-Json ('https://rdap.org/domain/' + $d) 20000
        Clear-Progress
        $reg = $null
        foreach ($e in @($j.events)) {
            if (-not $e) { continue }
            $dt = [datetime]$e.eventDate
            if ($e.eventAction -eq 'registration') { $reg = $dt; Write-KV 'Cree le' $dt.ToString('dd/MM/yyyy') }
            elseif ($e.eventAction -eq 'expiration') { Write-KV 'Expire le' $dt.ToString('dd/MM/yyyy') }
        }
        if ($reg) {
            $age = (Get-Date) - $reg
            Write-KV 'Age' ('{0} ans' -f [int][Math]::Floor($age.TotalDays / 365.25))
            if ($age.TotalDays -lt 180) { Write-Bad 'Attention' 'domaine tres recent (frequent sur les sites d''arnaque)' }
        }
        foreach ($en in @($j.entities)) {
            if ($en -and @($en.roles) -contains 'registrar') {
                $fn = @($en.vcardArray[1]) | Where-Object { $_[0] -eq 'fn' } | Select-Object -First 1
                if ($fn) { Write-KV 'Registrar' $fn[3] }
            }
        }
        if ($j.secureDNS) { if ($j.secureDNS.delegationSigned) { Write-Good 'DNSSEC' 'active' } else { Write-KV 'DNSSEC' 'non' } }
    } catch { Clear-Progress; Write-Bad 'RDAP' 'domaine introuvable ou registre sans RDAP' }

    # --- Certificat HTTPS ---
    Write-Title 'Certificat HTTPS'
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient($d, 443)
        $script:ReconSsl = 'None'
        $cb = [System.Net.Security.RemoteCertificateValidationCallback] { param($s, $cert, $chain, $err) $script:ReconSsl = $err; return $true }
        $ssl = New-Object System.Net.Security.SslStream($tcp.GetStream(), $false, $cb)
        $ssl.AuthenticateAsClient($d)
        $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($ssl.RemoteCertificate)
        $days = [int]($cert.NotAfter - (Get-Date)).TotalDays
        Write-KV 'Emetteur' $cert.Issuer
        Write-KV 'Expire le' ("$($cert.NotAfter.ToString('dd/MM/yyyy'))   ($days jours restants)")
        Write-KV 'Protocole' $ssl.SslProtocol
        if ("$($script:ReconSsl)" -eq 'None') { Write-Good 'Statut' 'certificat valide' } else { Write-Bad 'Statut' "probleme : $($script:ReconSsl)" }
        $ssl.Dispose(); $tcp.Close()
    } catch { Write-Bad 'Certificat' 'pas de HTTPS ou connexion refusee' }

    # --- En-tetes de securite HTTP ---
    Write-Title 'En-tetes de securite HTTP'
    try {
        Show-Busy 'requete HTTPS'
        $r = Get-Web ('https://' + $d)
        Clear-Progress
        if ($r.Code) {
            $score = 0
            foreach ($h in 'Strict-Transport-Security', 'Content-Security-Policy', 'X-Frame-Options', 'X-Content-Type-Options', 'Referrer-Policy', 'Permissions-Policy') {
                if ($r.Headers[$h]) { $score++ }
            }
            $grade = @('F', 'E', 'D', 'C', 'B', 'A', 'A+')[$score]
            Write-KV 'Statut HTTP' $r.Code
            if ($score -ge 4) { Write-Good 'Note securite' "$grade   ($score/6 en-tetes)" } else { Write-Bad 'Note securite' "$grade   ($score/6 en-tetes)" }
            if ($r.Headers['Server']) { Write-KV 'Serveur' ([string]$r.Headers['Server']) }
        } else { Write-Bad 'HTTP' 'pas de reponse' }
    } catch { Clear-Progress; Write-Bad 'HTTP' 'indisponible' }

    # --- Sous-domaines (Certificate Transparency) ---
    Write-Title 'Sous-domaines connus (certificats publics)'
    try {
        Show-Busy 'crt.sh (jusqu''a 30 s)'
        $r = Get-Web ('https://crt.sh/?q=%25.' + [Uri]::EscapeDataString($d) + '&output=json') -Timeout 45000
        Clear-Progress
        if ($r.Code -eq 200) {
            $set = New-Object 'System.Collections.Generic.SortedSet[string]'
            foreach ($m in [regex]::Matches($r.Body, '"name_value":"([^"]*)"')) {
                foreach ($n in ($m.Groups[1].Value -split '\\n')) {
                    $n = $n.Trim().ToLower() -replace '^\*\.', ''
                    if ($n -and ($n -eq $d -or $n.EndsWith('.' + $d))) { [void]$set.Add($n) }
                }
            }
            Write-KV 'Sous-domaines' "$($set.Count) trouve(s)"
            $shown = 0
            foreach ($n in $set) { if ($shown -ge 20) { Out-Line ('   ' + $Theme.Dark + '   ... (' + ($set.Count - 20) + ' de plus ; outil 23 pour la liste complete)'); break }; Out-Line ('   ' + $Theme.Red + '> ' + $Theme.White + $n); $shown++ }
        } else { Write-Bad 'crt.sh' 'ne repond pas' }
    } catch { Clear-Progress; Write-Bad 'Sous-domaines' 'indisponible' }

    # --- Archives (Wayback) ---
    Write-Title 'Archives (Wayback Machine)'
    try {
        $e = [Uri]::EscapeDataString($d)
        foreach ($lim in @(@('1', 'Premiere capture'), @('-1', 'Derniere capture'))) {
            Show-Busy 'web.archive.org'
            $r = Get-Web ("https://web.archive.org/cdx/search/cdx?url=$e&output=json&limit=$($lim[0])&fl=timestamp,original") -Timeout 30000
            Clear-Progress
            $m = [regex]::Match($r.Body, '\["(\d{14})","([^"]+)"\]')
            if ($m.Success) { Write-KV $lim[1] ([datetime]::ParseExact($m.Groups[1].Value, 'yyyyMMddHHmmss', $null).ToString('dd/MM/yyyy')) }
        }
    } catch { Clear-Progress; Write-Bad 'Wayback' 'indisponible' }

    Out-Line ''
    Write-Note 'Sources publiques uniquement. Pour le detail d''un point, utilise l''outil dedie (22, 23, 24, 11...).'
}

function Invoke-ArchiveTool {
    $path = Read-FilePath; if (-not $path) { return }
    Out-Line ''
    try {
        if ($path -match '\.zip$') {
            $dest = [IO.Path]::Combine([IO.Path]::GetDirectoryName($path), [IO.Path]::GetFileNameWithoutExtension($path))
            if (Test-Path -LiteralPath $dest) { Write-Bad 'Erreur' "le dossier $dest existe déjà"; return }
            Show-Busy 'extraction'; Expand-Archive -LiteralPath $path -DestinationPath $dest -ErrorAction Stop; Clear-Progress
            Write-Good 'Extrait dans' $dest
        } else {
            $dest = $path.TrimEnd('\') + '.zip'
            if (Test-Path -LiteralPath $dest) { Write-Bad 'Erreur' "$dest existe déjà"; return }
            Show-Busy 'compression'; Compress-Archive -LiteralPath $path -DestinationPath $dest -ErrorAction Stop; Clear-Progress
            Write-Good 'Archive créée' ("$dest   ({0:N0} octets)" -f (Get-Item -LiteralPath $dest).Length)
        }
    } catch { Clear-Progress; Write-Bad 'Erreur' $_.Exception.Message }
}

function Invoke-Goodbye {
    Clear-Screen; W "$ESC[?25l"
    $msg = 'goodbye, friend.'; $row = [int]([Console]::WindowHeight / 2); $col = CenterCol $msg.Length
    W (At $row $col); W $Theme.Red; foreach ($ch in $msg.ToCharArray()) { W ([string]$ch); Start-Sleep -Milliseconds 70 }
    Start-Sleep -Milliseconds 900
    for ($i = 0; $i -lt 4; $i++) { W ((At $row $col) + $Theme.RedDim + $msg); Start-Sleep -Milliseconds 70; W ((At $row $col) + $Theme.White + $msg); Start-Sleep -Milliseconds 50 }
}

# ═══════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════
try {
    Initialize-Console
    if (-not $SkipIntro) { Invoke-Rain 7; Invoke-MadeBy }
    $animate = -not $SkipIntro; $redraw = $true
    while ($true) {
        if ($redraw) {
            if (-not (Show-Main -Animate:$animate)) {
                if (Wait-ForBigger) { $animate = $false; continue } else { break }
            }
            $animate = $false; $redraw = $false
        }
        $choice = Read-Choice
        if ($choice -eq '__resize') { $redraw = $true; continue }
        if ($choice -in @('0', '00', 'q', 'exit', 'quit')) { break }
        if ($choice -match '^\d$') { $choice = '0' + $choice }
        $m = $Modules | Where-Object { $_.Id -eq $choice } | Select-Object -First 1
        if (-not $m) { Show-PromptMessage "commande inconnue : '$choice'"; continue }
        # l'outil lancé devient la sélection courante
        for ($p = 0; $p -lt 2; $p++) { for ($i = 0; $i -lt $Panels[$p].Items.Count; $i++) { if ($Panels[$p].Items[$i].Id -eq $m.Id) { $script:SelP = $p; $script:SelI = $i } } }
        Show-ModuleHeader $m
        try { & $m.Action } catch { Clear-Progress; Write-Bad 'Erreur' $_.Exception.Message }
        Wait-Back
        $redraw = $true
    }
    Invoke-Goodbye
}
finally { Restore-Console }
