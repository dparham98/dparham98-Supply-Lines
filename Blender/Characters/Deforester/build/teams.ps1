param([Parameter(Mandatory)][string]$Frames)
Add-Type -AssemblyName System.Drawing
$destination = Join-Path (Split-Path $PSScriptRoot) 'previews/Teams.png'
$canvas = [Drawing.Bitmap]::new(1312,960)
$g = [Drawing.Graphics]::FromImage($canvas)
$g.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode = [Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$g.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
function ConvertTo-BoardColor($h) { [Drawing.ColorTranslator]::FromHtml('#'+$h) }
function Add-BoardLabel($label,$x,$y,$size,$color,$font='Segoe UI Semibold') {
    $f = [Drawing.Font]::new($font,$size,[Drawing.GraphicsUnit]::Pixel)
    $b = [Drawing.SolidBrush]::new((ConvertTo-BoardColor $color))
    $g.DrawString($label,$f,$b,$x,$y)
    $b.Dispose()
    $f.Dispose()
}
$g.Clear((ConvertTo-BoardColor 'd6d3c9'))
$bar = [Drawing.SolidBrush]::new((ConvertTo-BoardColor '29302f'))
$g.FillRectangle($bar,0,0,1312,109)
Add-BoardLabel 'DEFORESTER' 40 23 42 f7f5ed 'Segoe UI Bold'
Add-BoardLabel 'TWO LAKES    /    TEAM COLORS' 383 39 20 c7c9be
Add-BoardLabel '50°   ORTHOGRAPHIC' 1064 42 18 e2ded3
$g.FillRectangle($bar,40,757,1232,2)
Add-BoardLabel '1080p camera scale' 39 787 24 '2b2d2a'
Add-BoardLabel 'Default   /   72 m' 40 830 17 '474945'
Add-BoardLabel 'Close      /   20 m' 40 888 17 '474945'
foreach($team in 'Blue','Red'){
    $row = [int]($team -eq 'Red')
    foreach($j in 0..3){
        $img = [Drawing.Image]::FromFile((Join-Path $Frames "$team$j.png"))
        $x = 200+306*$j
        $g.DrawImage($img, [Drawing.Rectangle]::new(($x-143),(72+310*$row),286,381))
        $x2 = 322+122*$j+503*$row
        $g.DrawImage($img, [Drawing.Rectangle]::new(($x2-11),826,22,30))
        $g.DrawImage($img, [Drawing.Rectangle]::new(($x2-40),841,81,108))
        $img.Dispose()
    }
}
Add-BoardLabel 'BLUE' 292 785 18 '254776'
Add-BoardLabel 'RED' 798 785 18 '803329'
$canvas.Save($destination,[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$canvas.Dispose()
