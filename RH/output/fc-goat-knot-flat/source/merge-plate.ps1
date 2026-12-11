$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
public static class KnotPlateBlend {
    public static void Apply(byte[] original, byte[] edit, int height, int stride, int fullEdit, int fullOriginal) {
        for (int y = 0; y < height; y++) {
            int row = y*stride;
            for (int x = 0; x < fullOriginal; x++) {
                double t = Math.Clamp((double)(x-fullEdit)/(fullOriginal-fullEdit), 0, 1);
                double alpha = 1 - t*t*(3 - 2*t);
                int p = row+x*4;
                for (int channel = 0; channel < 3; channel++) {
                    original[p+channel] = (byte)(edit[p+channel]*alpha + original[p+channel]*(1-alpha) + 0.5);
                }
            }
        }
    }
}
'@

$src = $PSScriptRoot
$original = [Drawing.Bitmap]::new("$src/original-plate.png")
$edit = [Drawing.Image]::FromFile("$src/flat-knot-edit.png")
$w = $original.Width
$h = $original.Height
$rect = [Drawing.Rectangle]::new(0,0,$w,$h)
$format = [Drawing.Imaging.PixelFormat]::Format32bppArgb
$scaled = [Drawing.Bitmap]::new($w,$h,$format)
$g = [Drawing.Graphics]::FromImage($scaled)
$g.InterpolationMode = 'HighQualityBicubic'
$g.DrawImage($edit,$rect)
$g.Dispose()
$edit.Dispose()

$originalPixels = $original.LockBits($rect,'ReadWrite',$format)
$editPixels = $scaled.LockBits($rect,'ReadOnly',$format)
$length = $originalPixels.Stride*$h
$a = [byte[]]::new($length)
$b = [byte[]]::new($length)
[Runtime.InteropServices.Marshal]::Copy($originalPixels.Scan0,$a,0,$length)
[Runtime.InteropServices.Marshal]::Copy($editPixels.Scan0,$b,0,$length)
[KnotPlateBlend]::Apply($a,$b,$h,$originalPixels.Stride,[int]($w*.405),[int]($w*.454))
[Runtime.InteropServices.Marshal]::Copy($a,0,$originalPixels.Scan0,$length)
$original.UnlockBits($originalPixels)
$scaled.UnlockBits($editPixels)
$scaled.Dispose()
$original.Save("$src/knot-plate.png",[Drawing.Imaging.ImageFormat]::Png)
$original.Dispose()
