param([string]$Folder)
Add-Type -AssemblyName System.Drawing
$clips=Get-Content -Raw -Encoding utf8 "$Folder/source/nine_clips.json" | ConvertFrom-Json
$bmp=New-Object Drawing.Bitmap 864,864
$g=[Drawing.Graphics]::FromImage($bmp)
$g.InterpolationMode='HighQualityBicubic'
for($i=0;$i -lt $clips.Count;$i++){
 $f=Join-Path $Folder ('checks/preview_frames/pose_{0:d4}.jpg' -f [int]$clips[$i].peak)
 $im=[Drawing.Image]::FromFile($f)
 $g.DrawImage($im,[int](288*($i%3)),[int](288*[Math]::Floor($i/3)),288,288)
 $im.Dispose()
}
$bmp.Save((Join-Path $Folder 'nine_expressions.jpg'),[Drawing.Imaging.ImageFormat]::Jpeg)
$g.Dispose()
$bmp.Dispose()
