param([string]$FFmpeg = 'C:/Tools/FFmpeg/bin/ffmpeg.exe')
$ErrorActionPreference='Stop'
$frames = '.godot/ubermech_master'
$dest = 'assets/ui/portraits'
$anchor = (Get-FileHash "$frames/idle_00.png").Hash
foreach($clip in 'idle','talking','scan'){
    foreach ($i in 0..29){
        $file = "$frames/{0}_{1:d2}.png" -f $clip,$i
        if (!(Test-Path -LiteralPath $file)) {throw "Missing $file"}
        if ($i -in 0,29 -and (Get-FileHash $file).Hash -ne $anchor){ throw "Loop mismatch in $clip" }
    }
    & $FFmpeg -v error -y -framerate 10 -i "$frames/${clip}_%02d.png" -vf 'scale=360:427:flags=lanczos,format=bgra,tile=6x5' -frames:v 1 -lossless 1 -pix_fmt bgra "$dest/clips/ubermech_$clip.webp"
    if ($LASTEXITCODE -ne 0){throw "Packing $clip failed"}
}
& $FFmpeg -v error -y -i "$frames/idle_00.png" -vf 'scale=360:427:flags=lanczos,format=bgra' -frames:v 1 "$dest/ubermech.png"
if ($LASTEXITCODE -ne 0){throw 'Portrait still failed'}
Copy-Item -LiteralPath "$frames/idle_00.png" -Destination "$PSScriptRoot/../preview/Mask.png" -Force
& $FFmpeg -v error -y -framerate 10 -i "$frames/idle_%02d.png" -framerate 10 -i "$frames/talking_%02d.png" -framerate 10 -i "$frames/scan_%02d.png" -filter_complex '[0:v][1:v][2:v]concat=n=3:v=1:a=0,pad=1080:1282:0:0,format=yuv420p' -r 30 -crf 16 -movflags +faststart "$PSScriptRoot/../preview/HUD.mp4"
if ($LASTEXITCODE -ne 0){throw 'Portrait reel failed'}
