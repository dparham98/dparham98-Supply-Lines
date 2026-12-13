param([Parameter(Mandatory)][string]$Frames)
$ErrorActionPreference = 'Stop'
$dest = Join-Path (Split-Path $PSScriptRoot) 'previews/Actions.mp4'
$names = @('Rest','Shoot','Rev','Build','Hack','Run','Die')
$titles = @('Rest','Shoot','Rev','Build','Hack','Run','Die')
$copies = @(1,3,2,1,2,3,1)
$inputArgs = @('-v','error','-y')
$filters = @()
$refs = ''
for ($i=0; $i -lt $names.Count; $i++){
    $clip=$names[$i]
    $num=($i+1).ToString('00')
    $title = $titles[$i]
    $path = Join-Path $Frames ($clip+'_%03d.png')
    $inputArgs+=@('-stream_loop',($copies[$i]-1).ToString(),'-framerate','24','-i',$path)
    $filters += "[$i`:v]setpts=PTS-STARTPTS,pad=864:1040:0:0:color=0x1b211f,drawtext=fontfile='C\:/Windows/Fonts/seguisb.ttf':text='DEFORESTER':x=32:y=989:fontsize=24:fontcolor=0xf2ece0,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='$num  /  $title':x=w-tw-36:y=989:fontsize=24:fontcolor=0xead4a9,setsar=1[v$i]"
    $refs += "[v$i]"
}
$filters+=$refs+'concat=n=7:v=1:a=0,format=yuv420p[out]'
& ffmpeg @inputArgs -filter_complex ($filters -join ';') -map '[out]' -c:v libx264 -crf 16 -preset fast -r 24 -movflags +faststart $dest
if ($LASTEXITCODE -ne 0){ throw "FFmpeg failed with exit code $LASTEXITCODE" }
& ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames $dest
