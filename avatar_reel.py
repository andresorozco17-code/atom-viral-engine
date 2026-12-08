"""Local talking-avatar renderer. SadTalker must already be installed in its own Python environment.
The source portrait must be synthetic, owned, or appropriately authorized.
No external generation API. The same script supports CPU and CUDA.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

def run(args, cwd=None):
    subprocess.run([str(a) for a in args], cwd=cwd, check=True)

def render(args):
    source=Path(args.portrait).resolve(strict=True)
    audio=Path(args.voice).resolve(strict=True)
    captions=Path(args.captions).resolve(strict=True)
    music=Path(args.music).resolve(strict=True) if args.music else None
    model=Path(args.sadtalker).resolve(strict=True)
    python=Path(os.path.abspath(args.python))
    if not python.is_file():
        raise FileNotFoundError(python)
    # Preserve the venv executable path: resolving symlinks bypasses its environment.
    run([python, '-c', 'import torch; print(torch.__version__)'])
    output=Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="atom-avatar-") as tmp:
        temp=Path(tmp)
        cmd=[python,"inference.py","--driven_audio",audio,"--source_image",source,
             "--result_dir",temp/"face","--size",str(args.size),"--preprocess","full",
             "--batch_size",str(args.batch_size),"--expression_scale","0.9"]
        if args.cpu:
            cmd.append("--cpu")
        run(cmd,cwd=model)
        candidates=list((temp/"face").glob("*.mp4"))
        if len(candidates)!=1:
            raise RuntimeError("SadTalker did not produce exactly one video")
        (temp/"captions.srt").write_bytes(captions.read_bytes())
        style="FontName=DejaVu Sans,FontSize=11,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=1.4,Shadow=0.5,Alignment=2,MarginV=72,MarginL=25,MarginR=25"
        vf="scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1,fps=30"
        vf+=f",subtitles={temp}/captions.srt:force_style='{style}'"
        if args.test:
            vf+=",drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='PRUEBA TECNICA - AVATAR DE EJEMPLO':fontsize=21:fontcolor=white:box=1:boxcolor=black@0.6:x=(w-tw)/2:y=90"
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-i",candidates[0],"-i",audio]
        if music:
            cmd+=["-stream_loop","-1","-i",music,"-filter_complex","[1:a]aresample=48000,volume=1.0[v];[2:a]aresample=48000,volume=0.2[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]","-map","0:v","-map","[a]"]
        else:
            cmd+=["-map","0:v","-map","1:a"]
        cmd+=["-vf",vf,"-c:v","libx264","-threads","2","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",output]
        run(cmd)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",output],text=True))
    assert any(s["codec_type"]=="video" for s in probe["streams"])
    assert any(s["codec_type"]=="audio" for s in probe["streams"])
    seconds=float(probe["format"]["duration"])
    expected=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(audio)],text=True))
    if abs(seconds-expected)>0.5 or seconds<args.min_seconds:
        raise RuntimeError(f"Output duration {seconds:.2f}s does not match narration {expected:.2f}s / minimum {args.min_seconds}s")
    print(json.dumps({"file":str(output),"seconds":seconds}))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for field in ["portrait","voice","captions","sadtalker","python","output"]:
        p.add_argument("--"+field,required=True)
    p.add_argument("--music")
    p.add_argument("--cpu",action="store_true")
    p.add_argument("--test",action="store_true",help="Mark output as internal technical fixture, not publication material")
    p.add_argument("--size",type=int,choices=[256,512],default=256)
    p.add_argument("--batch-size",type=int,default=1)
    p.add_argument("--min-seconds",type=float,default=0)
    render(p.parse_args())
