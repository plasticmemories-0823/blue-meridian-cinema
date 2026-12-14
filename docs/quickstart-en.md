# Blue Meridian

A 66-second, 24 fps unofficial RX-0 Unicorn Gundam Perfectibility fan film. The [silent H.264 film](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/Blue-Meridian-silent.mp4) is 3168 × 1440. Expect bursts of light and a white-out before the final fade to black.

## Open in Blender

Download the files you want from [Release v1.0.0](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/tag/v1.0.0). Use Blender 5.3. Each scene is self-contained and works with script auto-execution disabled.

| File | Use |
| --- | --- |
| `Dawn_Hangar.blend` | Frames 0–826. Opens on frame 496. Scrub to 769 for the launch pose. |
| `Dawn_Orbit.blend` | Frames 827–1583. Opens on frame 1164. The armor opens from 1021 to 1155. The continuous final shot starts at 1498. |
| `PG60_Blue.blend` | Standalone assembly. Use the pinned modifier panel on the NT-D control. The `变身` slider goes from 0 through 1 to 2. Use `拆分` to separate the assemblies. |

Numpad 0 toggles camera view. The two animation files contain baked curves for inspection and editing. Some effects, the grade and the final fade are produced by the Python pipeline. Edits to the baked curves do not feed back into that pipeline.

## Render from source

Tested on Windows with Blender 5.3.0 and Python 3.10.11. Use a clean checkout, make `blender` available on PATH or set `BLENDER_EXE`, and put the downloaded model in `model/PG60_Blue.blend`. Alternatively build the model from source with the following command in the repository root.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python model/python/build.py -- model/PG60_Blue.blend
```

In a Python 3.10 virtual environment, run the following commands.

```sh
python -m pip install -r requirements.txt
python run.py check
python run.py frames 1038 1558 --cpu
```

Look in `check/proof/`. Run `python run.py render --start 1048 --end 1048` for a full-resolution frame or `python run.py full` for the complete silent film at `transfer/Blue-Meridian-silent.mp4`. These use GPU Cycles by default. Add `--cpu` when needed. Allow tens of gigabytes for the full render. For custom installations, set `BM_OCIO` to Blender's `config.ocio` file and `FFMPEG_EXE` to an FFmpeg build with libx264. The production passes are split at frames 651 and 970, while the two editable scenes split at 827.

Original code uses [MIT](../LICENSE). The standalone model, scenes, animation, footage, documentation and other licensable non-code material use [CC BY 4.0](../LICENSE-ASSETS.md), including v1.0.0 downloads. You may remix and redistribute this material commercially with attribution, source and license links, and a note of changes. [Third-party rights](../NOTICE.md) remain separate. The release contains no music or reference footage.

[Project home](../README.md) · [Chinese shot guide](shots.md) · [Camera trajectory tools](../work/camera/README.md)
