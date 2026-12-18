from pathlib import Path
import sys,subprocess,imageio_ffmpeg
d=Path(__file__).resolve().parents[1]/'docs/demo'
work=Path(sys.argv[1])
def mux(v,a,out,web=False):
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-i',str(v),'-i',str(a),'-i',str(d/'stars/chapters.txt'),'-map','0:v','-map','1:a','-map_chapters','2']
    opts=['-c:v','libx264','-threads','7','-preset','medium','-crf','21','-vf','hqdn3d=1.2:1.2:2:2'] if web else ['-c:v','copy']
    subprocess.run(cmd+opts+['-af','aresample=48000,volume=1.18','-c:a','aac','-b:a','192k','-movflags','faststart',str(out)],check=True)
    print(out,out.stat().st_size,flush=True)
if __name__=='__main__':
    if any(f.suffix.lower() in (".srt",".ass",".vtt",".sub",".ssa") for f in work.iterdir()):
        raise ValueError("成片已带字幕，请先将外挂字幕移到独立目录。")
    for s,label in [('wet','配乐版'),('dry','无配乐版')]:
        mux(work/'film.mp4',work/(s+'.wav'),work/f'繁星若尘_许愿台_{label}.mp4')
    mux(work/'film.mp4',work/'wet.wav',d/'wishboard-live.mp4',True)
