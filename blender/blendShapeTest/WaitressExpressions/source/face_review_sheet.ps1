param([string]$Folder)
Add-Type -AssemblyName System.Drawing
function Sheet($items,[int]$cols,[int]$size,$out){
 $bmp=New-Object Drawing.Bitmap ($cols*$size),([int][math]::Ceiling($items.Count/$cols)*$size)
 $g=[Drawing.Graphics]::FromImage($bmp);$g.InterpolationMode='HighQualityBicubic'
 for($i=0;$i -lt $items.Count;$i++){ $im=[Drawing.Image]::FromFile($items[$i]);$g.DrawImage($im,[int](($i%$cols)*$size),[int]([Math]::Floor($i/$cols)*$size),$size,$size);$im.Dispose()}
 $bmp.Save($out,[Drawing.Imaging.ImageFormat]::Jpeg);$g.Dispose();$bmp.Dispose()
}
$dir=Join-Path $Folder 'checks/face_review'
foreach($pair in @(@('first',@(15,47,86,124,162,196,224)),@('second',@(256,288,316,347,373,406,436)))){
 $items=@(foreach($f in $pair[1]){foreach($view in @('front','L45','R45','L85','R85','low')){Join-Path $dir "after/${f}_$view.jpg"}})
 Sheet $items 6 150 (Join-Path $dir ($pair[0]+'.jpg'))
}
$items=@(foreach($ver in @('before','after')){foreach($entry in @('347_front','373_R45','373_low')){Join-Path $dir "$ver/$entry.jpg"}})
Sheet $items 3 240 (Join-Path $dir 'comparison.jpg')
