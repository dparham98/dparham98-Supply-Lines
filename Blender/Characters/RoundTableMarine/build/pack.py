"""Encode the 24 fps Blender frames and update the Marine's portrait assets."""
from pathlib import Path
from shutil import copyfile
import sys
import subprocess
from tempfile import TemporaryDirectory

unit=Path(__file__).resolve().parents[1]
repo=unit.parents[2]
frames=Path(sys.argv[1]).resolve()
portrait=Path('assets/ui/portraits')
name='round_table_marine'
source=portrait/'source/clips'/name
clips=['idle','talking','rifle']

def run(*args):
    subprocess.run(args,check=True,cwd=repo)

for clip in clips:
    for i in range(72):
        path=frames/f'{clip}_{i:04}.png'
        if not path.is_file() or not path.stat().st_size:
            raise FileNotFoundError(path)

with TemporaryDirectory(dir=frames) as staging:
    d=Path(staging)
    outputs=[]
    for tag in clips:
        mp4=d/f'{name}_{tag}.mp4'
        run('ffmpeg','-v','error','-framerate','24','-i',frames/(tag+'_%04d.png'),
            '-frames:v','72','-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',mp4)
        outputs.append(mp4)
    concat=d/'take.txt'
    concat.write_text(''.join(f"file '{p.name}'\n" for p in outputs),encoding='ascii')
    run('ffmpeg','-v','error','-f','concat','-i',concat,'-c','copy','-movflags','+faststart',d/'Portraits.mp4')
    copyfile(d/'Portraits.mp4',unit/'previews/Portraits.mp4')
    if '--preview' in sys.argv[2:]:
        print('Saved',unit/'previews/Portraits.mp4')
        sys.exit(0)
    for p in outputs:copyfile(p,repo/source/p.name)
    copyfile(unit/'previews/Portrait.png',repo/source/'anchor.png')
    copyfile(unit/'previews/Portrait.png',repo/portrait/(name+'.png'))
    run(sys.executable,'scripts/tools/pack_portrait_clips.py','--id',name,
        '--idle',source/outputs[0].name,'--special','talking='+str(source/outputs[1].name),
        '--special','rifle='+str(source/outputs[2].name),'--crop-y-frac','0','--blend','0.1')
    resource=repo/portrait/(name+'_clips.tres')
    resource.write_bytes(resource.read_bytes().replace(b'\r\n',b'\n'))

