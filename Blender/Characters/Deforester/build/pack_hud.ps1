param([string]$FFmpeg = 'C:/Tools/FFmpeg/bin/ffmpeg.exe')
$ErrorActionPreference='Stop'
$frames = '.godot/deforester_frames'
$dest = 'assets/ui/portraits'
$anchor = (Get-FileHash "$frames/idle_00.png").Hash
foreach($clip in 'idle','talking','revving'){
    foreach ($i in '00','29'){
        if ((Get-FileHash "$frames/${clip}_$i.png").Hash -ne $anchor){ throw "Loop mismatch in $clip" }
    }
    & $FFmpeg -v error -y -framerate 10 -i "$frames/${clip}_%02d.png" -vf 'tile=6x5' -frames:v 1 -lossless 1 -pix_fmt bgra "$dest/clips/infantry_$clip.webp"
    if ($LASTEXITCODE -ne 0){throw "Packing $clip failed"}
}
Copy-Item -LiteralPath "$frames/idle_00.png" -Destination "$dest/infantry.png" -Force
& $FFmpeg -v error -y -framerate 10 -i "$frames/idle_%02d.png" -framerate 10 -i "$frames/talking_%02d.png" -framerate 10 -i "$frames/revving_%02d.png" -filter_complex '[0:v][1:v][2:v]concat=n=3:v=1:a=0,pad=360:428:0:0,format=yuv420p' -r 30 -crf 15 -movflags +faststart "$PSScriptRoot/../previews/HUD.mp4"
if ($LASTEXITCODE -ne 0){throw 'Portrait reel failed'}
