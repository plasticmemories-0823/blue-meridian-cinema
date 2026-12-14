"""Entry point for the 66-second Blue Meridian picture pipeline."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "model" / "PG60_Blue.blend"
RELEASE = "https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/tag/v1.0.0"
# Endpoints are exclusive. These are the three production takes, not the two edit reels.
TAKES = ((0, 651, "base"), (651, 970, "pursuit"), (970, 1584, ""))
FIRST, STOP = 21, 1581
FRAMES = 1584
SMOKE = (618, 769, 1038, 1558)


def slices(start, stop):
    """Yield a disjoint, chronological cover of the requested half-open range."""
    for lo, hi, take in TAKES:
        if lo < stop and hi > start:
            yield max(lo, start), min(hi, stop), take


def find_blender():
    override = os.environ.get("BLENDER_EXE", "").strip('"')
    if override:
        candidates = [Path(override)]
    else:
        candidates = []
        if shutil.which("blender"):
            candidates.append(Path(shutil.which("blender")))
        if os.name == "nt":
            pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
            candidates.append(pf / "Blender Foundation/Blender 5.3/blender.exe")
        elif sys.platform == "darwin":
            candidates.append(Path("/Applications/Blender.app/Contents/MacOS/Blender"))
    for exe in candidates:
        if exe.is_file():
            report = subprocess.check_output([str(exe), "--version"], text=True, errors="replace")
            if any(line.startswith("Blender 5.3.") for line in report.splitlines()):
                return exe.resolve()
    raise RuntimeError("Blender 5.3.x required. Add blender to PATH or set BLENDER_EXE.")


def find_color(exe):
    config = os.environ.get("BM_OCIO", "").strip('"')
    if config:
        paths = [Path(config)]
    else:
        dirs = [exe.parent, exe.parent.parent / "Resources",
                exe.parent.parent / "share/blender", Path("/usr/share/blender")]
        paths = [base / "5.3/datafiles/colormanagement/config.ocio" for base in dirs]
    for path in paths:
        if path.is_file():
            return path.resolve()
    raise RuntimeError("Set BM_OCIO to Blender 5.3's datafiles/colormanagement/config.ocio.")


def invoke(*args, take=""):
    env = dict(os.environ, BM_TAKE=take)
    subprocess.run(list(map(str, args)), cwd=ROOT, env=env, check=True)


def py(script, *args, take=""):
    invoke(sys.executable, "-u", script, *args, take=take)


def check_model():
    if not MODEL.is_file():
        raise FileNotFoundError("Place PG60_Blue.blend in model/ or build it from source. See " + RELEASE)
    for name in ("model/python/build.py", "space/eclipse.png", "space/interstellar.png",
                 "src/shotrail.json", "src/surface.json", "src/marks3d.json"):
        if not (ROOT / name).is_file():
            raise FileNotFoundError(name)


def check_post():
    # Imports with identical names must stay in separate processes for each take.
    for _, _, take in TAKES:
        folder = Path(take) / "src"
        invoke(sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
               "import develop; develop.process()", folder, take=take)
    print("All three grading pipelines and the AgX transform are ready.", flush=True)


def check_encoder():
    from work.join import ffmpeg
    output = subprocess.check_output([ffmpeg(), "-hide_banner", "-encoders"], stderr=subprocess.STDOUT)
    if b"libx264 " not in output:
        raise RuntimeError("Use an FFmpeg build with libx264. Set FFMPEG_EXE to select one.")
    print("FFmpeg with libx264 is ready.", flush=True)


def preview(exe, ids, cpu):
    linear, proof = Path("check/linear"), Path("check/proof")
    for lo, hi, take in TAKES:
        wanted = sorted(i for i in set(ids) if lo <= i < hi)
        if not wanted:
            continue
        src = Path(take) / "src"
        print(f"Preview {take or 'orbit'}: {wanted}", flush=True)
        invoke(exe, "-b", "-t", "3", "--factory-startup", "--disable-autoexec", MODEL,
               "--python-exit-code", "1", "-P", src / "stage.py", "--", "--out", linear,
               "--height", "318", "--spp", "6", "--mb", ".315", "--force",
               *(["--cpu"] if cpu else []), "--frames", *wanted, take=take)
        py(src / "develop.py", linear, proof, "--force", "--frames", *wanted, take=take)
        for i in wanted:
            path = ROOT / proof / f"{i:05d}.png"
            with path.open("rb") as stream:
                if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                    raise RuntimeError(f"Invalid preview: {path}")
    print("Preview PNGs are in check/proof/.")


def verify_frame(i):
    path = ROOT / "finish" / f"{i:05d}.png"
    record = ROOT / "log" / "frames" / f"{i:05d}.json"
    if not path.is_file() or not record.is_file():
        raise FileNotFoundError(f"Missing final image or log for frame {i}.")
    info = json.loads(record.read_text(encoding="utf-8"))
    if info["index"] != i or hashlib.sha256(path.read_bytes()).hexdigest() != info["png_sha256"]:
        raise RuntimeError(f"Frame {i} failed its PNG checksum.")


def produce(start, stop, post_only=False, force_grade=False):
    for lo, hi, take in slices(start, stop):
        if not post_only and max(lo, FIRST) < min(hi, STOP):
            py("work/renderqueue.py", max(lo, FIRST), min(hi, STOP), take=take)
        py("work/conform.py", lo, hi, *(["--force"] if force_grade else []), take=take)
        for i in range(lo, hi):
            verify_frame(i)
    print(f"Verified final PNGs {start}–{stop-1}.", flush=True)


def parse(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="job", required=True)
    commands.add_parser("check", help="Check Blender, model, AgX, Python dependencies and FFmpeg")
    render = commands.add_parser("render", help="Render final PNGs in an inclusive range")
    post = commands.add_parser("post", help="Grade existing EXRs without launching Blender")
    for p in (render, post):
        p.add_argument("--start", type=int, default=0, help="First frame, inclusive")
        p.add_argument("--end", type=int, default=FRAMES-1, help="Last frame, inclusive")
    post.add_argument("--force", action="store_true", help="Re-grade existing PNGs")
    frames = commands.add_parser("frames", help="Re-render selected preview frames")
    frames.add_argument("indices", type=int, nargs="+", help="Frame numbers, 21 through 1580")
    smoke = commands.add_parser("smoke", help=f"Render preview frames {SMOKE}")
    half_a = commands.add_parser("a", help="Render and encode the hangar reel, 0–826")
    half_b = commands.add_parser("b", help="Render and encode the orbit reel, 827–1583")
    commands.add_parser("merge", help="Join both encoded reels without re-encoding")
    commands.add_parser("encode", help="Encode and join a completed set of 1584 PNGs")
    full = commands.add_parser("full", help="Render, grade, encode and join the entire silent film")
    for p in (frames, smoke, render, half_a, half_b, full):
        p.add_argument("--cpu", action="store_true", help="Use CPU Cycles instead of GPU")
    result = parser.parse_args(args if args is not None else sys.argv[1:] or ["check"])
    if result.job in ("render", "post") and not 0 <= result.start <= result.end < FRAMES:
        parser.error("Use 0 <= start <= end <= 1583. Both endpoints are included.")
    if result.job == "frames" and not all(FIRST <= i < STOP for i in result.indices):
        parser.error("Previews use frames 21–1580. Use render for the black leader and tail.")
    return result


def main():
    args = parse()
    job = args.job
    os.chdir(ROOT)
    os.environ.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", OMP_NUM_THREADS="3",
                      OPENBLAS_NUM_THREADS="1", BM_CPU="1" if getattr(args, "cpu", False) else "0")
    if job not in ("encode", "merge"):
        exe = None
        if job != "post":
            check_model()
            exe = find_blender()
            os.environ["BLENDER_EXE"] = str(exe)
            print("Blender:", exe, flush=True)
        elif not os.environ.get("BM_OCIO"):
            exe = find_blender()
        os.environ["BM_OCIO"] = str(find_color(exe))
        check_post()
    if job in ("check", "merge", "encode", "a", "b", "full"):
        check_encoder()
    if job == "check":
        print("Ready. Use python run.py smoke --cpu for a picture check.")
        return
    for folder in ("temp", "render", "check", "finish", "proxy", "log/frames", "transfer"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    os.environ.update(TEMP=str(ROOT / "temp"), TMP=str(ROOT / "temp"))
    if job in ("frames", "smoke"):
        return preview(exe, SMOKE if job == "smoke" else args.indices, args.cpu)
    if job in ("render", "post"):
        return produce(args.start, args.end+1, job == "post", getattr(args, "force", False))
    if job in ("a", "b", "full"):
        produce(827 if job == "b" else 0, 827 if job == "a" else FRAMES)
    if job in ("a", "encode", "full"):
        py("work/join.py", "A")
    if job in ("b", "encode", "full"):
        py("work/join.py", "B")
    if job in ("merge", "encode", "full"):
        py("work/join.py", "merge")
        print("Silent MP4: transfer/Blue-Meridian-silent.mp4")


if __name__ == "__main__":
    keep_awake = os.name == "nt" and len(sys.argv) > 1 and sys.argv[1] not in ("check", "-h", "--help")
    if keep_awake:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Error: {error}")
    finally:
        if keep_awake:
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
