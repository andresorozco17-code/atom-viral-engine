"""Local Spanish subtitles for ATOM. No remote speech API or uploads."""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

def run(*args):
    subprocess.run([str(a) for a in args], check=True)

def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],text=True))

def validate_srt(path, duration):
    blocks=re.split(r"\n\s*\n",path.read_text(encoding="utf-8-sig").strip())
    previous=0
    count=0
    for block in blocks:
        lines=block.splitlines()
        if len(lines)<3 or not lines[0].strip().isdigit():
            raise ValueError("Invalid SRT cue")
        m=re.fullmatch(r"(\d{2}):(\d{2}):(\d{2}),(\d{3}) --> (\d{2}):(\d{2}):(\d{2}),(\d{3})",lines[1].strip())
        if not m or not " ".join(lines[2:]).strip():
            raise ValueError("Invalid SRT time or text")
        a=list(map(int,m.groups()))
        start=a[0]*3600+a[1]*60+a[2]+a[3]/1000
        end=a[4]*3600+a[5]*60+a[6]+a[7]/1000
        if start<previous-.01 or end<=start or end>duration+.5:
            raise ValueError("Invalid/overlapping SRT timestamp")
        previous=end
        count+=1
    if not count:
        raise ValueError("No speech recognized")
    return count

def main():
    p=argparse.ArgumentParser()
    p.add_argument("video",type=Path)
    p.add_argument("output",type=Path,help="Output MP4, or basename for SRT with --transcribe-only")
    p.add_argument("--audio-source",type=Path,help="Original video before background music; must be time-aligned")
    p.add_argument("--whisper",default="whisper-cli")
    p.add_argument("--model",type=Path)
    p.add_argument("--language",default="es")
    p.add_argument("--threads",type=int,default=min(4,os.cpu_count() or 1))
    p.add_argument("--cpu",action="store_true")
    p.add_argument("--srt",type=Path,help="Use existing reviewed SRT instead of transcribing")
    p.add_argument("--transcribe-only",action="store_true")
    p.add_argument("--target-mb",type=float,help="Approximate size budget in decimal MB")
    a=p.parse_args()
    source=a.video.resolve(strict=True)
    dest=a.output.resolve()
    if source==dest:
        raise ValueError("Cannot overwrite input")
    if not a.transcribe_only and dest.suffix.lower()!=".mp4":
        raise ValueError("Output must be MP4")
    audio=(a.audio_source or source).resolve(strict=True)
    meta=probe(source)
    duration=float(meta["format"]["duration"])
    if abs(float(probe(audio)["format"]["duration"])-duration)>.5:
        raise ValueError("Audio source and edit are not time-aligned")
    dest.parent.mkdir(parents=True,exist_ok=True)
    sidecar=dest.with_suffix(".srt")
    with tempfile.TemporaryDirectory(prefix="atom-sub-") as folder:
        tmp=Path(folder)
        srt=tmp/"captions.srt"
        if a.srt:
            shutil.copyfile(a.srt,srt)
        else:
            if not a.model or not a.model.is_file():
                raise ValueError("Supply a downloaded multilingual Whisper model via --model")
            wave=tmp/"audio.wav"
            run("ffmpeg","-v","error","-y","-i",audio,"-map","0:a:0","-vn","-ar","16000","-ac","1","-c:a","pcm_s16le",wave)
            cmd=[a.whisper,"-m",a.model.resolve(),"-f",wave,"-l",a.language,"-t",a.threads,"-ml","48","-sow","-osrt","-of",tmp/"captions"]
            if a.cpu: cmd.append("-ng")
            run(*cmd)
        count=validate_srt(srt,duration)
        shutil.copyfile(srt,sidecar)
        if a.transcribe_only:
            print(f"{count} cues: {sidecar}")
            return
        v=next(s for s in meta["streams"] if s["codec_type"]=="video")
        vertical=v["height"]>v["width"]
        # Preserve original framing, scale only if larger than mobile HD.
        scale="scale='min(iw,720)':'min(ih,1280)':force_original_aspect_ratio=decrease:force_divisible_by=2" if vertical else "scale='min(iw,1280)':'min(ih,720)':force_original_aspect_ratio=decrease:force_divisible_by=2"
        style="FontName=DejaVu Sans,FontSize=13,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=1.6,Shadow=0.5,Alignment=2,MarginL=18,MarginR=18,MarginV="+("64" if vertical else "22")
        vf=scale+",subtitles=captions.srt:force_style='"+style+"'"
        budget=a.target_mb or duration*.115
        bitrate=max(250,int(budget*8000/duration*.96-128))
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(source),"-map","0:v:0","-map","0:a:0","-vf",vf,"-c:v","libx264","-preset","fast","-b:v",f"{bitrate}k","-maxrate",f"{int(bitrate*1.5)}k","-bufsize",f"{bitrate*3}k","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart",str(dest)]
        subprocess.run(cmd,cwd=tmp,check=True)
    out=probe(dest)
    if abs(float(out["format"]["duration"])-duration)>.5:
        raise ValueError("Output duration changed")
    print(json.dumps({"video":str(dest),"srt":str(sidecar),"cues":count,"size_mb":round(dest.stat().st_size/1e6,2),"duration":duration}))

if __name__=="__main__":
    main()
