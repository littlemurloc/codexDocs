# PowerShell 7 on Windows. No input images. The shader emits BGR scanlines.
param([switch]$Preview)
$ErrorActionPreference='Stop'
Add-Type -Path (Join-Path $PSScriptRoot 'Loess.cs') -CompilerOptions '/optimize'
$fires=Get-Content -Raw -Encoding utf8 (Join-Path $PSScriptRoot '../../v8/fires.json') | ConvertFrom-Json
foreach($f in $fires){[Loess]::Fire($f.pos[0],-$f.pos[2],$f.scale[0])}
$rgb=[Loess]::Bake()
$b=[Drawing.Bitmap]::new(4096,4096,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
$r=[Drawing.Rectangle]::new(0,0,4096,4096)
$d=$b.LockBits($r,[Drawing.Imaging.ImageLockMode]::WriteOnly,$b.PixelFormat)
[Runtime.InteropServices.Marshal]::Copy($rgb,0,$d.Scan0,$rgb.Length)
$b.UnlockBits($d)
$b.Save((Join-Path $PSScriptRoot 'Field9.png'),[Drawing.Imaging.ImageFormat]::Png)
if($Preview){
 $p=[Drawing.Bitmap]::new(1240,1240)
 $g=[Drawing.Graphics]::FromImage($p)
 $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
 $g.DrawImage($b,0,0,1240,1240)
 $g.Dispose()
 $p.Save((Join-Path $PSScriptRoot 'overview.png'),[Drawing.Imaging.ImageFormat]::Png)
 $p.Dispose()
 foreach($xy in @(@(2260,1380),@(950,1910))){
   $p=$b.Clone([Drawing.Rectangle]::new($xy[0],$xy[1],800,610),$b.PixelFormat)
   $p.Save((Join-Path $PSScriptRoot "detail$($xy[0]).png"),[Drawing.Imaging.ImageFormat]::Png)
   $p.Dispose()
 }
}
$b.Dispose()
