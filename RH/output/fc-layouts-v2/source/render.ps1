$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Remove-Alias r -Scope Local -ErrorAction SilentlyContinue
$source = $PSScriptRoot
$output = Split-Path $source
$W = 1600
$H = 900

function C($hex) { [Drawing.ColorTranslator]::FromHtml($hex) }
function A($alpha,$hex) { [Drawing.Color]::FromArgb($alpha,(C $hex)) }
function R($x,$y,$w,$h) { [Drawing.RectangleF]::new($x,$y,$w,$h) }
function B($color) { [Drawing.SolidBrush]::new($color) }
function Rect($x,$y,$w,$h,$color) {
    $brush = B $color
    $g.FillRectangle($brush,(R $x $y $w $h))
    $brush.Dispose()
}
function Gradient($x,$y,$w,$h,$first,$last,$angle=90) {
    $r = R $x $y $w $h
    $brush = [Drawing.Drawing2D.LinearGradientBrush]::new($r,$first,$last,[single]$angle)
    $g.FillRectangle($brush,$r)
    $brush.Dispose()
}
function Line($x1,$y1,$x2,$y2,$color,$width=1) {
    $pen = [Drawing.Pen]::new($color,[single]$width)
    $g.DrawLine($pen,[single]$x1,[single]$y1,[single]$x2,[single]$y2)
    $pen.Dispose()
}
function Oval($x,$y,$w,$h,$color,$width=1) {
    $pen = [Drawing.Pen]::new($color,[single]$width)
    $g.DrawEllipse($pen,(R $x $y $w $h))
    $pen.Dispose()
}
function PathPolygon([single[]]$coords) {
    $pts = [System.Collections.Generic.List[Drawing.PointF]]::new()
    for ($i=0;$i -lt $coords.Length;$i+=2) {
        $pts.Add([Drawing.PointF]::new($coords[$i],$coords[$i+1]))
    }
    $p = [Drawing.Drawing2D.GraphicsPath]::new()
    $p.AddPolygon($pts.ToArray())
    $p
}
function Poly($coords,$fill) {
    $path = PathPolygon $coords
    $brush = B $fill
    $g.FillPath($brush,$path)
    $brush.Dispose()
    $path.Dispose()
}
function Text($value,$x,$y,$w,$h,$size,$color,$font='Microsoft YaHei',$align='Near',$style='Bold') {
    $brush = B $color
    $face = [Drawing.Font]::new($font,[single]$size,[Drawing.FontStyle]$style,[Drawing.GraphicsUnit]::Pixel)
    $format = [Drawing.StringFormat]::new()
    $format.Alignment = [Drawing.StringAlignment]$align
    $format.LineAlignment = [Drawing.StringAlignment]::Center
    $format.FormatFlags = [Drawing.StringFormatFlags]::NoWrap
    $g.DrawString($value,$face,$brush,(R $x $y $w $h),$format)
    $format.Dispose()
    $face.Dispose()
    $brush.Dispose()
}
function Horn($x,$y,$scale,$color) {
    $pen = [Drawing.Pen]::new($color,[single](3.5*$scale))
    $pen.StartCap = 'Round'
    $pen.EndCap = 'Round'
    $state = $g.Save()
    $g.TranslateTransform([single]$x,[single]$y)
    $g.ScaleTransform([single]$scale,[single]$scale)
    foreach($s in @(-1,1)) {
        $g.DrawBezier($pen,[single]0,[single]25,[single]($s*29),[single]-27,[single]($s*68),[single]-28,[single]($s*60),[single]4)
        $g.DrawBezier($pen,[single]($s*60),[single]4,[single]($s*57),[single]20,[single]($s*36),[single]18,[single]($s*40),[single]6)
    }
    $g.Restore($state)
    $pen.Dispose()
}
function Grain($seed,$count) {
    $rng = [Random]::new($seed)
    $light = B (A 16 '#ffe9ce')
    $dark = B (A 35 '#020706')
    for($i=0;$i -lt $count;$i++) {
        $brush = if($i%3 -eq 0){$light}else{$dark}
        $d = 1 + $rng.NextDouble()*2
        $g.FillEllipse($brush,[single]$rng.Next($W),[single]$rng.Next($H),[single]$d,[single]$d)
    }
    $light.Dispose()
    $dark.Dispose()
}

$players = @{
    maradona = @{ label='MARADONA'; faceX=.66; faceY=.55; faceH=.235 }
    pele = @{ label='PELÉ'; faceX=.326; faceY=.321; faceH=.25 }
    beckenbauer = @{ label='BECKENBAUER'; faceX=.565; faceY=.326; faceH=.48 }
    cruyff = @{ label='CRUYFF'; faceX=.47; faceY=.327; faceH=.45 }
}
foreach($key in $players.Keys) {
    $players[$key].photo = [Drawing.Image]::FromFile("$source/$key.jpg")
}
function Photo($key,$x,$y,$w,$h,$faceFraction,$targetY,$targetX=.5,$path=$null) {
    $person = $players[$key]
    $pic = $person.photo
    $zoom = [Math]::Max([Math]::Max($w/$pic.Width,$h/$pic.Height),$h*$faceFraction/($pic.Height*$person.faceH))
    $pw = $pic.Width*$zoom
    $ph = $pic.Height*$zoom
    $left = [Math]::Max($x+$w-$pw,[Math]::Min($x,$x+$w*$targetX-$pw*$person.faceX))
    $top = [Math]::Max($y+$h-$ph,[Math]::Min($y,$y+$h*$targetY-$ph*$person.faceY))
    $state = $g.Save()
    $g.SetClip((R $x $y $w $h))
    if($path) { $g.SetClip($path,[Drawing.Drawing2D.CombineMode]::Intersect) }
    $g.DrawImage($pic,(R $left $top $pw $ph))
    $g.Restore($state)
}
function StartCanvas {
    $script:canvas = [Drawing.Bitmap]::new($W,$H)
    $script:g = [Drawing.Graphics]::FromImage($canvas)
    $g.SmoothingMode = 'AntiAlias'
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.TextRenderingHint = 'AntiAliasGridFit'
    $g.PixelOffsetMode = 'HighQuality'
}
function SaveCanvas($file) {
    $canvas.Save("$output/$file.png",[Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $canvas.Dispose()
}

# 01. Two teams on opposite sides of a central tunnel.
StartCanvas
Gradient 0 0 $W $H (C '#192a2b') (C '#070c11') 64
Grain 11 5300
$gold=C '#f5cb85'
$white=C '#f9f4e8'
$mint=C '#bff36c'
Line 800 0 800 900 (A 95 '#d1edaa')
foreach($k in 0..13) {
    $x = ($k-6)*195
    Line 800 467 $x 900 (A 29 '#b9f483')
}
foreach($y in @(533,588,660,749,861)){ Line 10 $y 1590 $y (A 21 '#b9f483') }
Poly @(0,0,322,0,289,11,0,11) $mint
Poly @(1600,900,1278,900,1311,889,1600,889) $mint
$cards = @(
    @{ who='pele'; x=47; y=90; w=486; h=336; skew=57; q=.58; fy=.43; fx=.52; edge='#f0c77b' },
    @{ who='maradona'; x=85; y=457; w=510; h=380; skew=58; q=.50; fy=.52; fx=.53; edge='#b9d9e6' },
    @{ who='cruyff'; x=1067; y=90; w=486; h=336; skew=57; q=.55; fy=.43; fx=.52; edge='#f1a072' },
    @{ who='beckenbauer'; x=1005; y=457; w=510; h=380; skew=58; q=.54; fy=.55; fx=.50; edge='#dbe7c8' }
)
foreach($c in $cards) {
    $x=$c.x; $y=$c.y; $r=$x+$c.w; $b=$y+$c.h; $s=$c.skew
    $points = if($x -lt 800){ @($x,$y,$r,$y,($r-$s),$b,$x,$b) } else { @($x,$y,$r,$y,$r,$b,($x+$s),$b) }
    $path = PathPolygon $points
    Photo $c.who $x $y $c.w $c.h $c.q $c.fy $c.fx $path
    $state=$g.Save()
    $g.SetClip($path)
    Gradient $x ($b-48) $c.w 48 (A 0 '#0b1016') (A 96 '#0b1016')
    $g.Restore($state)
    $pen=[Drawing.Pen]::new((A 170 $c.edge),1.5)
    $g.DrawPath($pen,$path)
    $pen.Dispose()
    $path.Dispose()
    Text $players[$c.who].label ($x+4) ($b+1) ($c.w-8) 30 23 $white 'Bahnschrift' $(if($x -lt 800){'Near'}else{'Far'})
}
Text 'FC 足球' 620 85 360 48 27 $white 'Microsoft YaHei' Center
Horn 800 253 .72 $gold
Text '新春' 590 295 420 116 112 $white 'Microsoft YaHei' Center
Text '传奇' 590 410 420 122 112 $mint 'Microsoft YaHei' Center
Line 722 576 878 576 $mint 2
Text '羊年球星阵容' 645 595 310 42 25 $gold 'Microsoft YaHei' Center
SaveCanvas '01-tunnel'

# 02. Four portraits at the cardinal points of a football pitch.
StartCanvas
Gradient 0 0 $W $H (C '#30181f') (C '#080c15') 44
Grain 8 7000
$white=C '#fff4df'
$gold=C '#eec37e'
$dim=A 75 '#eec37e'
foreach($radius in @(100,225,352,438)) {
    Oval (800-$radius) (450-$radius) (2*$radius) (2*$radius) (A 44 '#f0bf75')
}
foreach($i in 0..35) {
    $angle=$i*[Math]::PI/18
    $dist=415; $outer=if($i%3 -eq 0){432}else{423}
    Line (800+$dist*[Math]::Cos($angle)) (450+$dist*[Math]::Sin($angle)) (800+$outer*[Math]::Cos($angle)) (450+$outer*[Math]::Sin($angle)) $dim
}
Line 48 450 1552 450 $dim
Line 800 28 800 872 (A 53 '#eec37e')
foreach($xx in @(42,1558)) {
    Line $xx 92 $xx 808 $dim
    Line $xx 92 $(if($xx -eq 42){260}else{1340}) 92 $dim
    Line $xx 808 $(if($xx -eq 42){260}else{1340}) 808 $dim
}
$discs = @(
    @{ who='maradona'; x=689; y=46;  q=.48; fy=.54 },
    @{ who='pele'; x=236; y=322;       q=.58; fy=.45 },
    @{ who='beckenbauer'; x=1142; y=322; q=.61; fy=.44 },
    @{ who='cruyff'; x=689; y=622; q=.60; fy=.46 }
)
foreach($d in $discs) {
    $x=$d.x; $y=$d.y; $z=222
    $p=[Drawing.Drawing2D.GraphicsPath]::new()
    $p.AddEllipse((R $x $y $z $z))
    Oval ($x-9) ($y-9) ($z+18) ($z+18) $dim
    Photo $d.who $x $y $z $z $d.q $d.fy .50 $p
    Oval $x $y $z $z $gold 2.8
    $p.Dispose()
    $offset=if($d.who -eq 'cruyff'){-39}else{225}
    Rect ($x-38) ($y+$offset) 298 36 (C '#1c131d')
    Text $players[$d.who].label ($x-38) ($y+$offset) 298 36 23 $white 'Bahnschrift' Center
}
Horn 800 349 .64 $gold
Text '新春传奇' 463 390 674 103 88 $white 'Microsoft YaHei' Center
Text 'FC 足球' 590 505 420 46 25 $gold 'Microsoft YaHei' Center
Text '羊年球星阵容' 75 45 360 39 22 $gold
SaveCanvas '02-center-circle'

# 03. Tall photo lanes sized as an archival player strip.
StartCanvas
$paper=C '#eee8d7'
$ink=C '#161a1b'
$red=C '#c22f29'
$gold=C '#ba823d'
$g.Clear($paper)
Grain 55 9500
Rect 0 0 22 $H $red
Rect 1578 0 22 $H $red
Text '新春传奇' 47 25 870 149 117 $ink 'Microsoft YaHei'
Horn 1342 91 .82 $red
Text 'FC 足球' 1090 104 417 50 30 $ink 'Microsoft YaHei' Far
Line 58 171 1542 171 $ink 2
$lanes = @(
    @{ who='maradona'; display='马拉多纳';    x=58; y=192; w=352; h=590; q=.43; fy=.47; edge='#83afc4' },
    @{ who='pele'; display='贝利';            x=435; y=224; w=352; h=558; q=.47; fy=.35; edge='#cba856' },
    @{ who='beckenbauer'; display='贝肯鲍尔'; x=812; y=192; w=352; h=590; q=.45; fy=.37; edge='#9cae97' },
    @{ who='cruyff'; display='克鲁伊夫';      x=1189; y=224; w=352; h=558; q=.46; fy=.35; edge='#c6623b' }
)
foreach($c in $lanes) {
    $x=$c.x; $y=$c.y; $w=$c.w; $h=$c.h
    Photo $c.who $x $y $w $h $c.q $c.fy
    Gradient $x 642 $w 140 (A 0 '#121414') (A 220 '#121414')
    Rect $x 774 $w 8 (C $c.edge)
    Text $c.display ($x+17) 694 ($w-34) 57 44 (C '#fff5e3')
    Text $players[$c.who].label ($x+21) 750 ($w-42) 21 17 (C '#fff5e3') 'Bahnschrift'
}
Line 58 815 1542 815 $ink 1
Text '羊年球星阵容' 48 826 550 47 25 $red
foreach($i in 0..26){
    $x=1244+11*$i
    Line $x 849 ($x+6) 838 $ink $(if($i%5 -eq 0){3}else{1})
}
SaveCanvas '03-player-strips'
foreach($p in $players.Values) { $p.photo.Dispose() }
