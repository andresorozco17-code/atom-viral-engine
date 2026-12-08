"""Render one Reel from an ordered list of images and video clips.
All inputs are local files. No paid services, publishing, or network calls.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

FPS=30
W,H=1080,1920
IMAGES={".jpg",".jpeg",".png",".webp"}

def run(*args):
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y",*map(str,args)],check=True)

def duration(path):
    raw=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],text=True)
    value=float(raw)
    if not math.isfinite(value) or value<=0:
        raise ValueError("Invalid audio/video duration")
    return value

def render(manifest, output):
    scenes=[Path(s).resolve(strict=True) for s in manifest["scenes"]]
    if not 1<=len(scenes)<=30:
        raise ValueError("Provide 1-30 visual sources")
    voice=Path(manifest["voice"]).resolve(strict=True)
    captions=Path(manifest["captions"]).resolve(strict=True)
    music=Path(manifest["music"]).resolve(strict=True) if manifest.get("music") else None
    total=duration(voice)
    if not 3<=total<=90:
        raise ValueError("Narration must be 3-90 seconds")
    frames=math.ceil(total*FPS)
    if frames<len(scenes):
        raise ValueError("Too many scenes")
    output=Path(output).resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    crop=f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        files=[]
        for i,source in enumerate(scenes):
            count=round((i+1)*frames/len(scenes))-round(i*frames/len(scenes))
            dest=temp/f"scene{i:03}.mp4"
            if source.suffix.lower() in IMAGES:
                zoom="1.03+0.10*on/"+str(max(1,count-1)) if i%2==0 else "1.13-0.10*on/"+str(max(1,count-1))
                vf=f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={count}:s={W}x{H}:fps={FPS},setsar=1"
                inputs=["-i",source]
            else:
                vf=crop+f",fps={FPS}"
                inputs=["-stream_loop","-1","-i",source]
            if i>0:
                vf+=",fade=t=in:st=0:d=0.10:color=black"
            if i<len(scenes)-1:
                vf+=f",fade=t=out:st={max(0,count/FPS-0.10):.3f}:d=0.10:color=black"
            vf+=",eq=contrast=1.04:saturation=0.92"
            run(*inputs,"-an","-vf",vf,"-frames:v",count,"-c:v","libx264","-threads","2","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",dest)
            files.append(dest)
        listing=temp/"concat.txt"
        listing.write_text("".join(f"file '{p.name}'\n" for p in files))
        joined=temp/"joined.mp4"
        run("-f","concat","-safe","0","-i",listing,"-c","copy",joined)
        shutil.copyfile(captions,temp/"captions.srt")
        style="FontName=DejaVu Sans,FontSize=12,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=1.4,Shadow=0.6,Alignment=2,MarginV=54,MarginL=24,MarginR=24"
        vf=f"subtitles={temp}/captions.srt:force_style='{style}'"
        inputs=["-i",joined,"-i",voice]
        if music:
            inputs+=["-stream_loop","-1","-i",music]
            af="[1:a]aresample=48000,volume=1.0[v];[2:a]aresample=48000,volume=0.55[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]"
            mapping=["-filter_complex",af,"-map","0:v","-map","[a]"]
        else:
            mapping=["-map","0:v","-map","1:a","-af","aresample=48000,alimiter=limit=0.95"]
        run(*inputs,*mapping,"-vf",vf,"-c:v","libx264","-threads","2","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-ar","48000","-t",f"{total:.3f}","-movflags","+faststart",output)
    print(f"Rendered {output.name}: {duration(output):.2f}s")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("manifest")
    parser.add_argument("output")
    args=parser.parse_args()
    render(json.loads(Path(args.manifest).read_text(encoding="utf-8")),args.output)
