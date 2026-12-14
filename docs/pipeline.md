# 从源码渲染

## 先选工作方式

- **编辑时间轴**　下载 [Dawn_Hangar.blend 和 Dawn_Orbit.blend](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/tag/v1.0.0)，使用 Blender 5.3 打开。两份文件都已内嵌模型和贴图。按[分镜表](shots.md)定位动作。
- **调整机构**　打开 [PG60_Blue.blend](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/PG60_Blue.blend)，或[从模型源码重建](../model/README.md)。装配模型用控制器切换形态，动画工程保存逐帧曲线。
- **重新生成画面**　准备本仓库和 `model/PG60_Blue.blend`。制作程序读取装配模型和下面的三段动作脚本。修改动画工程里的曲线不会同步到脚本，修改脚本也不会改写这两份工程。

## 环境

实测系统为 Windows，Blender 5.3.0，外部 Python 3.10.11。Cycles 渲染在 Blender 自带的 Python 中运行，合成和编码在独立的 Python 虚拟环境中运行。其他系统和 Blender 版本未作完整验证。

若刚从[首页](../README.md)完成安装，可跳到下一节。以下命令在仓库根目录的 PowerShell 中运行。

```powershell
py -3.10 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
$env:BLENDER_EXE = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
```

如使用 Steam 版，将 `BLENDER_EXE` 改为自己的可执行文件完整路径。若 Blender 5.3 已在 `PATH` 中，可以省去最后一行。将下载的模型放入 `model/`，文件名保留为 `PG60_Blue.blend`。

| 可选环境变量 | 何时设置 |
| --- | --- |
| `BM_OCIO` | 安装目录特殊时，指定 Blender 5.3 的 `5.3/datafiles/colormanagement/config.ocio` 完整文件路径。保留同目录的色彩查找表 |
| `FFMPEG_EXE` | 指定支持 libx264 的 FFmpeg。默认通过 imageio-ffmpeg 获取已安装的可执行文件 |
| `BM_FONT_DIR` | 发射井排版使用本机可用的字体。找不到对应字体时回退到 Blender 默认字体，字形可能有差异 |

完整渲染会同时保留线性 EXR、终剪 PNG、低分辨率预览和日志，建议预留 60 GiB 以上空间。切换镜头批次时，剩余空间低于 9 GiB 会中止队列。首次建议只渲染一张图。

## 预览和出片

以下命令均使用刚才创建的虚拟环境。在新的 PowerShell 窗口中需重新设置 `$python` 以及自定义的环境变量。

```powershell
& $python run.py check
& $python run.py smoke --cpu
& $python run.py frames 768 769 881 1021 1038 1155 1528 1542 1558 --cpu
```

`check` 检查基础文件、Blender 版本、三套调色模块、AgX 与 FFmpeg。`smoke` 实际渲染四帧。`frames` 接受 21–1580 之间的帧号，生成 700 × 318 的低采样图，方便检查动作。结果在 `check/proof/`。开场和片尾的纯黑帧由正式合成生成。

正式出图默认选择可用的 Cycles GPU。本项目实际测试了 NVIDIA OptiX 和 CPU。若未找到支持的 GPU，可在渲染命令末尾加 `--cpu`。

| 命令 | 结果 |
| --- | --- |
| `& $python run.py render --start 1048 --end 1048` | 生成一张 3168 × 1440 正式画面，含调色。首尾帧号都包含在内 |
| `& $python run.py post --start 1048 --end 1048 --force` | 从已有 EXR 和元数据重新合成这一帧 |
| `& $python run.py full` | 依次渲染、合成、编码并拼接全部 1,584 帧 |
| `& $python run.py a` 和 `& $python run.py b` | 分别制作第 0–826 和 827–1583 帧，可分机执行 |
| `& $python run.py merge` | 在两个已编码片段和校验文件就位后，直接拼接视频流，无需 Blender |
| `& $python run.py encode` | 从完整的 `finish/00000.png` 到 `finish/01583.png` 编码两段并合并 |

分机时，把两台机器 `transfer/` 下的 `A_0000-0826.mp4`、`B_0827-1583.mp4` 及同名 `.sha256.json` 文件放入同一个 `transfer/`，再运行 `merge`。最终输出为 `transfer/Blue-Meridian-silent.mp4`。每一段均在发布到目标路径前检查帧数、时间基、单视频轨、色彩标记和完整解码。

程序复用已完成的帧和分段文件，适合中断后续跑。调整模型、镜头或光照后请在独立的工作目录重新出图，避免旧缓存混入。仅调色时可用 `post --force`。已有 MP4 与新输入不匹配时，编码器会停止，需先另存旧的 MP4 和对应校验记录。

## 制作流程

| 路径 | 用途 |
| --- | --- |
| [model/python](../model/python/) | 按总成生成网格、材质、形态控制和驱动，载入装配模型 |
| [env](../env/) · [space](../space/) | 发射井、闸门、检修结构、星空和地球晨昏线 |
| [base](../base/) | 第 0–650 帧的动作、摄影、推进和后期 |
| [pursuit](../pursuit/) | 第 651–969 帧的出舱、追拍和闪避 |
| [anim](../anim/) · [src](../src/) · [thrust](../thrust/) | 第 970–1583 帧的表演、摄影、变身、推进和后期 |
| [work/camera](../work/camera/README.md) | 从实测关节与甲片坐标重新生成太空段摄影机轨迹。仅此工具需额外安装 SciPy |
| [work](../work/) | 分批渲染、EXR 校验、调色、分段编码与静音合片 |

每个时段独立启动 Blender 后台进程和后期进程，避免混用同名模块。`render/` 保存 Cycles 线性画面和同名 JSON。`work/conform.py` 读取颜色与深度通道，在核对数据完整性后移除冗余噪声层，再调用对应时段的 `develop.py` 处理光学效果和 AgX 显示变换。`finish/` 保存 RGB PNG，`proxy/` 保存预览，`log/frames/` 记录每帧 SHA-256。

天空贴图已放在 `space/`。用 `& $python space/forge.py` 可在该目录重建两张查找表，会替换已有 PNG，建议在副本中运行。RGB 存储立方根编码的辐射度，透明度通道单独携带数据。

## 校验与复现

[SHA256SUMS.txt](../SHA256SUMS.txt) 对应四个原样下载的 Release 文件。在同一目录中可用 `sha256sum -c SHA256SUMS.txt`，或在 PowerShell 中运行 `Get-FileHash -Algorithm SHA256 -LiteralPath .\PG60_Blue.blend` 核对单个文件。摄影场景内的 `board_sha256` 记录制作时的模型，公开副本清除了本机文件浏览记录，下载校验请以发布清单为准。

从零重建的 Blender 文件包含新的存储信息，不要求二进制相同。渲染器、硬件、字体和驱动版本也会影响少数像素。使用 `python -m unittest discover -s tests` 可在不启动 Blender 的情况下检查帧段边界、摄影机表、导出参数及清单。

[回到首页](../README.md) · [分镜与帧号](shots.md)
