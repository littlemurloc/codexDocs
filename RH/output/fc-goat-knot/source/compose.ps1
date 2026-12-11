$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'players.ps1')

$bg = [Drawing.Image]::FromFile("$src/knot-plate.png")
$final = [Drawing.Bitmap]::new(2048,1152,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [Drawing.Graphics]::FromImage($final)
$g.SmoothingMode = 'AntiAlias'
$g.InterpolationMode = 'HighQualityBicubic'
$g.TextRenderingHint = 'AntiAliasGridFit'
$g.DrawImage($bg,[Drawing.Rectangle]::new(0,0,2048,1152))
$bg.Dispose()

# All four figures share one transform, preserving the photo montage's poses and composition.
$clusterX = 789
$clusterY = 89
$scale = 1.04
Add-Player $cruyff 490 586 0 0 $clusterX $clusterY $scale
Add-Player $maradona 520 644 0 0 $clusterX $clusterY $scale
Add-Player $pele 546 611 0 0 $clusterX $clusterY $scale
Add-Player $beckenbauer 559 647 0 0 $clusterX $clusterY $scale

# The empty letter interiors show both the photographic montage and the red backdrop.
$outline = [Drawing.Drawing2D.GraphicsPath]::new()
$impact = [Drawing.FontFamily]::new('Impact')
$outline.AddString('GOAT',$impact,0,200,[Drawing.PointF]::Empty,[Drawing.StringFormat]::GenericTypographic)
$bounds = $outline.GetBounds()
$sx = 1090/$bounds.Width
$sy = 266/$bounds.Height
$shear = -.21*$sy
$tx = 714 - $sx*$bounds.Left - $shear*$bounds.Bottom
$ty = 754 - $sy*$bounds.Top
$matrix = [Drawing.Drawing2D.Matrix]::new([single]$sx,0,[single]$shear,[single]$sy,[single]$tx,[single]$ty)
$outline.Transform($matrix)
$matrix.Dispose()
$impact.Dispose()

$shadow = [Drawing.Pen]::new([Drawing.Color]::FromArgb(130,55,4,12),14)
$shadow.LineJoin = 'Round'
$g.DrawPath($shadow,$outline)
$shadow.Dispose()
$letterBounds = $outline.GetBounds()
$foil = [Drawing.Drawing2D.LinearGradientBrush]::new(
    $letterBounds,[Drawing.Color]::FromArgb(255,255,220,152),[Drawing.Color]::FromArgb(255,197,117,59),[single]88
)
$pen = [Drawing.Pen]::new($foil,6)
$pen.LineJoin = 'Round'
$g.DrawPath($pen,$outline)
$pen.Dispose()
$foil.Dispose()
$outline.Dispose()

Set-Type 'FC 足球' 'Microsoft YaHei' 31 '#f0cc97' 1580 47 402 60 'Far'
Set-Type '2027 · 羊年活动' 'Microsoft YaHei' 24 '#efca91' 1574 1082 403 44 'Far'

$final.Save("$out/fc-goat-knot-hero.png",[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$final.Dispose()
$image.Dispose()
