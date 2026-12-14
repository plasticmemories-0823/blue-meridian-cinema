"""Encode two silent, frame-exact reels. Concatenate without re-encoding."""
import argparse, hashlib, json, os, shutil, struct, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZE = (3168, 1440)
PARTS = {"A": (0, 827, "A_0000-0826.mp4"), "B": (827, 1584, "B_0827-1583.mp4")}
MASTER = "Blue-Meridian-silent.mp4"
KEYS = (90,156,216,288,330,381,441,525,573,618,827,970,1021,1101,1155,1201,1264,1336,1408,1498,1542,1558,1567)
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
def ffmpeg():
    cmd = (os.environ.get("FFMPEG_EXE") or os.environ.get("IMAGEIO_FFMPEG_EXE") or "").strip('"')
    if not cmd:
        try:
            import imageio_ffmpeg
            cmd = imageio_ffmpeg.get_ffmpeg_exe()
        except (ImportError, RuntimeError):
            cmd = shutil.which("ffmpeg")
    if not cmd:
        raise RuntimeError("Install imageio-ffmpeg or set FFMPEG_EXE to the FFmpeg executable.")
    return cmd
def digest(file):
    h = hashlib.sha256()
    with file.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()
def require(ok, why):
    if not ok:
        raise RuntimeError(str(why))
def movie_info(file, frames, merged=False):
    # Read track tables, not rounded container duration text. No ffprobe needed.
    with file.open("rb") as f:
        def u(buf): return int.from_bytes(buf, "big")
        def atoms(lo, hi):
            while lo + 8 <= hi:
                f.seek(lo)
                n = u(f.read(4))
                tag = f.read(4)
                header = 8
                if n == 1:
                    n = u(f.read(8)); header = 16
                elif not n:
                    n = hi-lo
                require(header <= n <= hi-lo, "Invalid MP4 box in " + str(file))
                yield tag, (lo+header, lo+n)
                lo += n
        def box(span, tag):
            obj = next((s for k,s in atoms(*span) if k == tag), None)
            require(obj, "Missing MP4 box %r in %s" % (tag, file))
            return obj
        def read(span, limit=262144):
            a,b = span
            require(b-a <= limit, "Unusually large metadata table")
            f.seek(a)
            return f.read(b-a)
        moov = box((0, file.stat().st_size), b"moov")
        tracks = []
        for kind, span in atoms(*moov):
            if kind != b"trak": continue
            mdia = box(span,b"mdia")
            track = read(box(mdia,b"hdlr"))[8:12]
            tracks.append(track)
            head = read(box(mdia,b"mdhd"))
            p = 20 if head[0] == 1 else 12
            timescale = u(head[p:p+4])
            length = u(head[p+4:p+(12 if p==20 else 8)])
            stbl = box(box(mdia,b"minf"),b"stbl")
            desc = read(box(stbl,b"stsd"))
            if track == b"vide":
                require(desc[12:16]==b"avc1" and struct.unpack(">HH",desc[40:44])==SIZE,
                        "Expected H.264 %sx%s in %s" % (*SIZE,file))
                count = u(read(box(stbl,b"stsz"))[8:12])
                require(count==frames and timescale==24000 and length==frames*1000, "Wrong video length, rate or time base: "+str(file))
                sample_time = read(box(stbl,b"stts"))
                require(sample_time[4:]==struct.pack(">III",1,frames,1000),"Expected constant 24 fps: "+str(file))
                sync = read(box(stbl,b"stss"))
                indices = {i[0] for i in struct.iter_unpack(">I", sync[8:])}
                require(1 in indices and (not merged or 828 in indices), "Missing IDR at split")
        require(tracks==[b"vide"], "Expected a single video track in "+str(file))
    report = subprocess.run([ffmpeg(),"-nostdin","-hide_banner","-i",str(file)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=FLAGS).stdout.decode("utf-8","replace")
    for tag in ("start: 0.000000","Video: h264","24 fps","yuv420p(tv, bt709"):
        require(tag in report, "Unexpected media parameters ("+tag+"): "+str(file))
    # Require the decoder to output exactly the declared samples, with no skipped packets.
    run = subprocess.run([ffmpeg(),"-nostdin","-loglevel","error","-xerror","-threads","3","-i",str(file),
            "-an","-vf","scale=16:8","-filter_threads","2","-fps_mode","passthrough","-pix_fmt","gray",
            "-f","rawvideo","pipe:1"],stdout=subprocess.PIPE,check=True,creationflags=FLAGS)
    require(len(run.stdout)==frames*16*8, "Incomplete decode: "+str(file))
    return digest(file)

def preflight(root, start, stop):
    sources = hashlib.sha256()
    for i in range(start,stop):
        file = root/"finish"/("%05d.png"%i)
        if not file.is_file():raise FileNotFoundError("Missing finished frame: "+str(file))
        with file.open("rb") as f: header=f.read(26)
        require(header[:8]==b"\x89PNG\r\n\x1a\n" and header[16:26]==struct.pack(">IIBB",*SIZE,8,2), "Invalid RGB8 PNG: "+str(file))
        hashed = digest(file)
        note=root/"log"/"frames"/("%05d.json"%i)
        if note.exists():
            data=json.loads(note.read_text(encoding="utf-8-sig"))
            require(data.get("index",i)==i and data.get("png_sha256",hashed)==hashed, "Incorrect frame or changed source: "+str(file))
        sources.update(hashed.encode("ascii"))
    return sources.hexdigest()
def run(args,cwd):
    subprocess.run([ffmpeg(),"-nostdin","-n","-hide_banner","-loglevel","warning","-xerror","-stats","-stats_period","10",*args],
                   cwd=str(cwd),check=True,creationflags=FLAGS)
def checked(file,frames,merged=False,source=None):
    sha=movie_info(file,frames,merged)
    info=file.with_suffix(".sha256.json")
    if info.is_file():
        record=json.loads(info.read_text(encoding="utf-8-sig"))
        require(record["sha256"]==sha,"Transfer checksum mismatch: "+str(file))
        if source is not None:
            require(record["source"]==source, "Inputs changed. Move the pre-existing MP4 and checksum aside before regenerating.")
    return sha
def main(mode,root=ROOT,threads=None):
    transfer=root/"transfer"
    transfer.mkdir(exist_ok=True)
    if mode in PARTS:
        start,stop,name=PARTS[mode]
        frames=stop-start
        target=transfer/name
        # A transferred part can be verified without carrying its original image sequence.
        have_frames = (root/"finish"/("%05d.png"%start)).is_file()
        source = preflight(root,start,stop) if not target.exists() or have_frames else None
    else:
        target=transfer/MASTER
        frames=1584
        shas=[checked(transfer/filename,j-i) for i,j,filename in PARTS.values()]
        source=hashlib.sha256("".join(shas).encode("ascii")).hexdigest()
    if target.exists():
        sha=checked(target,frames,mode=="merge",source)
        print("EXISTING FILE VERIFIED",target,sha,flush=True)
        return target
    note=target.with_suffix(".sha256.json")
    require(not note.exists(),"Orphaned checksum. Preserve it elsewhere before encoding: "+str(note))
    # Work beside the destination, publishing only a verified MP4. No pre-existing files are overwritten.
    with tempfile.TemporaryDirectory(prefix=".encode-", dir=transfer) as td:
        temp=Path(td)/target.name
        if mode in PARTS:
            count=str(threads or 7)  # The reference reels were encoded with seven x264 threads.
            keys=",".join("%.9f"%((i-start)/24) for i in KEYS if start<i<stop)
            args=["-threads","3","-framerate","24","-start_number",str(start),"-start_number_range","1",
                "-i",str(root/"finish"/"%05d.png"),"-map","0:v:0","-an","-frames:v",str(frames),
                "-filter_threads","3","-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                "-c:v","libx264","-threads:v",count,"-crf","14.5","-tune","film","-preset","slow","-profile:v","high","-level:v","5.1",
                "-pix_fmt","yuv420p","-color_range","tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
                "-x264-params","aq-mode=3:aq-strength=0.90:rc-lookahead=48:ref=4:bframes=4:b-adapt=2:keyint=120:min-keyint=1:colorprim=bt709:transfer=bt709:colormatrix=bt709",
                "-fps_mode","passthrough","-force_key_frames",keys]
        else:
            # Explicit duration avoids millisecond rounding at the boundary.
            concat="ffconcat version 1.0\n"+"".join("file '../%s'\nduration %.9f\n"%(n,(j-i)/24) for i,j,n in PARTS.values())
            playlist=Path(td)/"parts.ffconcat"
            playlist.write_text(concat,encoding="ascii")
            args=["-f","concat","-safe","0","-i",str(playlist),"-map","0:v:0",
                  "-c:v","copy","-an","-sn","-dn","-map_chapters","-1","-t","66.000"]
        print("ENCODING",mode,frames,"frames",flush=True)
        run(args+["-map_metadata","-1","-video_track_timescale","24000","-movie_timescale","24000","-movflags","+faststart",str(temp)],root)
        sha=movie_info(temp,frames,mode=="merge")
        require(not target.exists(), "Concurrent output exists, keeping previous version")
        if os.name=="nt":
            temp.rename(target)
        else:
            os.link(temp,target)
        with note.open("x",encoding="utf-8") as f:
            json.dump({"name":target.name,"sha256":sha,"source":source,"frames":frames,"rate":24,"size":list(SIZE)},f,indent=2)
    print("VERIFIED",target,frames,sha,flush=True)
    return target
if __name__=="__main__":
    p=argparse.ArgumentParser(description="Frame-exact H.264 reels and silent final assembly.")
    p.add_argument("mode",choices=("A","B","merge"))
    p.add_argument("--threads",type=int,help="x264 worker threads (default 7)")
    a=p.parse_args()
    main(a.mode,threads=a.threads)
