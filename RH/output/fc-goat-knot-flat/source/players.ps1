$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
public static class PortraitAlpha {
    public static void Apply(byte[] original, byte[] mask, int width, int height, int stride, int fadeStart, int fadeEnd, double left, double scale, double inner, double outer) {
        for (int y = 0; y < height; y++) {
            double t = Math.Clamp((double)(y - fadeStart) / (fadeEnd - fadeStart), 0, 1);
            double opacity = 1 - t*t*(3 - 2*t);
            for (int x = 0; x < width; x++) {
                int pixel = y*stride + x*4;
                double horizontal = inner == outer ? 1 : Math.Clamp((left + x*scale - outer) / (inner - outer), 0, 1);
                horizontal = horizontal*horizontal*(3 - 2*horizontal);
                original[pixel + 3] = (byte)(mask[pixel] * opacity * horizontal + 0.5);
            }
        }
    }
}
'@

$src = $PSScriptRoot
$out = Split-Path $src
$original = [Drawing.Image]::FromFile("$src/players-reference.png")
$image = [Drawing.Bitmap]::new(1250,750,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
$ig = [Drawing.Graphics]::FromImage($image)
$ig.CompositingMode = 'SourceCopy'
$ig.DrawImage($original,[Drawing.Rectangle]::new(0,0,1250,750),[Drawing.Rectangle]::new(560,120,1250,750),[Drawing.GraphicsUnit]::Pixel)
$ig.Dispose()
$original.Dispose()

function Get-Mask([float[]]$points) {
    $mask = [Drawing.Bitmap]::new(1250,750,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $mg = [Drawing.Graphics]::FromImage($mask)
    $mg.Clear([Drawing.Color]::Black)
    $mg.SmoothingMode = 'AntiAlias'
    $vertices = [System.Collections.Generic.List[Drawing.PointF]]::new()
    for($i=0;$i -lt $points.Length;$i+=2) {
        $vertices.Add([Drawing.PointF]::new($points[$i],$points[$i+1]))
    }
    $mg.FillClosedCurve([Drawing.Brushes]::White,$vertices.ToArray(),[Drawing.Drawing2D.FillMode]::Winding,[single].20)
    $mg.Dispose()
    $mask
}

function Add-Player($points,$fadeStart,$fadeEnd,$sx,$sy,$dx,$dy,$scale,$inner=0,$outer=0) {
    $mask = Get-Mask $points
    $cut = [Drawing.Bitmap]$image.Clone()
    $rect = [Drawing.Rectangle]::new(0,0,1250,750)
    $pixelFormat = [Drawing.Imaging.PixelFormat]::Format32bppArgb
    $srcLock = $cut.LockBits($rect,'ReadWrite',$pixelFormat)
    $maskLock = $mask.LockBits($rect,'ReadOnly',$pixelFormat)
    $bytes = [byte[]]::new($srcLock.Stride * 750)
    $maskBytes = [byte[]]::new($maskLock.Stride * 750)
    [Runtime.InteropServices.Marshal]::Copy($srcLock.Scan0,$bytes,0,$bytes.Length)
    [Runtime.InteropServices.Marshal]::Copy($maskLock.Scan0,$maskBytes,0,$maskBytes.Length)
    $left = $dx - $sx*$scale
    [PortraitAlpha]::Apply($bytes,$maskBytes,1250,750,$srcLock.Stride,$fadeStart,$fadeEnd,$left,$scale,$inner,$outer)
    [Runtime.InteropServices.Marshal]::Copy($bytes,0,$srcLock.Scan0,$bytes.Length)
    $cut.UnlockBits($srcLock)
    $mask.UnlockBits($maskLock)
    $mask.Dispose()
    $g.DrawImage($cut,[Drawing.RectangleF]::new($left,($dy-$sy*$scale),(1250*$scale),(750*$scale)))
    $cut.Dispose()
}

function Set-Type($label,$family,$size,$color,$x,$y,$w,$h,$align='Near',$style='Bold') {
    $font = [Drawing.Font]::new($family,[single]$size,[Drawing.FontStyle]$style,[Drawing.GraphicsUnit]::Pixel)
    $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($color))
    $format = [Drawing.StringFormat]::new()
    $format.Alignment = [Drawing.StringAlignment]$align
    $format.LineAlignment = 'Center'
    $g.DrawString($label,$font,$brush,[Drawing.RectangleF]::new($x,$y,$w,$h),$format)
    $format.Dispose()
    $brush.Dispose()
    $font.Dispose()
}

$maradona = @(
    408,323, 413,278, 424,251, 425,223, 423,184, 418,158, 429,128, 439,111,
    438,100, 457,78, 490,72, 509,70, 519,58, 532,58, 555,60, 581,54, 607,57,
    628,52, 653,68, 678,79, 690,98, 715,111, 743,128, 769,151, 786,183, 794,203,
    773,207, 748,220, 728,234, 708,256, 694,282, 687,316, 690,352, 701,376,
    702,400, 699,429, 713,448, 688,464, 668,481, 645,510, 606,544, 582,575,
    562,599, 550,618, 533,638, 519,630, 502,601, 477,574, 453,535, 428,506, 416,478,
    407,451, 403,423, 405,390, 405,350
)
$pele = @(
    687,303, 694,270, 711,246, 733,225, 761,212, 793,205, 818,210,
    847,220, 869,244, 884,270, 894,298, 899,332, 906,350, 914,374, 911,396,
    906,419, 904,442, 903,467, 898,488, 901,502, 924,520, 963,536, 1006,547,
    1060,562, 1082,574, 1094,591, 1066,594, 981,594, 914,591, 853,591, 796,594,
    743,603, 671,620, 609,637, 548,648, 550,615, 567,582, 587,560, 631,537,
    668,513, 699,493, 718,479, 708,454, 699,432, 692,407, 688,370, 686,336
)
$beckenbauer = @(
    266,396, 268,384, 279,372, 295,358, 317,353, 337,351, 353,356, 370,363,
    384,377, 389,391, 394,402, 393,418, 392,432, 395,446, 388,458, 377,471,
    366,480, 369,495, 387,503, 403,516, 428,525, 451,537, 472,566, 490,598,
    512,632, 510,650, 476,662, 431,674, 377,676, 314,664, 233,660, 129,644,
    95,638, 54,656, 53,634, 62,607, 84,592, 114,577, 151,552, 192,532, 227,522,
    252,511, 270,498, 285,489, 283,474, 277,461, 273,441, 273,426, 270,416
)
$cruyff = @(
    938,118, 946,96, 961,80, 970,65, 979,48, 994,37, 1011,38, 1024,48, 1033,63,
    1048,76, 1054,93, 1062,113, 1065,130, 1062,148, 1073,162, 1106,171, 1129,184,
    1149,202, 1166,233, 1178,264, 1185,300, 1188,335, 1186,369, 1189,399, 1195,425,
    1189,459, 1177,488, 1157,516, 1133,537, 1122,562, 1104,593, 1090,583,
    1076,569, 1042,561, 1040,548, 1037,528, 1003,521, 978,503, 968,527, 949,528,
    917,523, 901,507, 905,483, 924,460, 946,438, 954,416, 964,393, 973,372,
    986,360, 972,348, 954,354, 934,356, 915,350, 907,344, 910,330, 936,320,
    952,306, 974,284, 983,271, 984,260, 968,247, 958,229, 955,213,
    954,197, 966,194, 980,205, 976,189, 968,170, 950,159, 939,143
)


