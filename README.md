# 破晓出舱 · Blue Meridian

[![蓝色精神骨架展开，摄影机从肩甲下方向上取景](docs/stills/meridian.jpg)](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/Blue-Meridian-silent.mp4)

一座密闭发射井，一线晨光。蓝色版完美独角兽从冷启动到水平出舱，在轨道上展开双翼。最后一个镜头从眼部特写一路退到蓝光铺满画面。

**[下载 66 秒静音短片](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/Blue-Meridian-silent.mp4)**　·　[全部工程与校验文件](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/tag/v1.0.0)　·　[按帧查看分镜](docs/shots.md)　·　[制作流程](docs/pipeline.md)　·　[重建摄影机轨迹](work/camera/README.md)

An unofficial RX-0 Unicorn Gundam Perfectibility fan film made with Blender 5.3 and Cycles. [Download the film and editable scenes](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/tag/v1.0.0) or follow the [English quick start](docs/quickstart-en.md).

[欢迎精修与“三创”](LICENSE-ASSETS.md) · 代码 MIT · 模型、工程与画面等原创素材 CC BY 4.0

## 直接观看或编辑

下表文件可单独下载。两份动画工程均已内嵌环境贴图，在 Blender 5.3 打开就能拖动时间轴，无需安装插件或启用脚本自动运行。按数字键盘 `0` 可切换摄影机与自由视角。

| 下载 | 内容 | 大小 |
| --- | --- | ---: |
| [Blue-Meridian-silent.mp4](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/Blue-Meridian-silent.mp4) | 3168 × 1440，24 fps，H.264，BT.709，无音轨 | 276.0 MiB |
| [Dawn_Hangar.blend](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/Dawn_Hangar.blend) | 第 0–826 帧。闸门、主缆、预喷、前倾与出舱。打开停在第 496 帧 | 163.2 MiB |
| [Dawn_Orbit.blend](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/Dawn_Orbit.blend) | 第 827–1583 帧。闪避、变身、展翼与最后的连续运镜。打开停在第 1164 帧 | 16.1 MiB |
| [PG60_Blue.blend](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/PG60_Blue.blend) | 独立装配模型。可调形态、总成拆分和附件 | 4.4 MiB |
| [SHA256SUMS.txt](https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/SHA256SUMS.txt) | 上述四个文件的 SHA-256 校验值 | < 1 KiB |

**想看变身机构**，打开 `PG60_Blue.blend`，在右侧扳手面板拖动「变身」。`0`、`1`、`2` 依次对应独角兽、毁灭和解放。`0.5` 附近可以看到面罩收纳。[模型控制与从零重建](model/README.md)

**想改动作和镜头**，打开对应的动画工程，在曲线编辑器里调整已烘焙的关键帧。制作脚本另行计算推进焰、来光、冰尘、光束和调色。单独按 `F12` 不会得到全部合成效果。手改的关键帧也不会自动写回脚本。

| 发射井 · 第 496 帧 | 脱离舱门 · 第 810 帧 |
| --- | --- |
| ![晨光穿过闸门](docs/stills/bay.jpg) | ![蓝色尾焰与地球弧线](docs/stills/orbit.jpg) |
| **双翼 · 第 1163 帧** | **拉远 · 第 1563 帧** |
| ![双翼展开的机体](docs/stills/wings.jpg) | ![沿蓝色光束连续后退](docs/stills/beam.jpg) |

<details>
<summary>展开观看变身长镜头节选 · 6.5 秒，含亮光变化</summary>

![从头部沿机身下行至足部，再回到双翼的连续变身](docs/stills/deployment.webp)

片段从第 1014 帧开始，网页预览为每秒 12 帧。完整版保留每秒 24 帧。

</details>

## 用源码出第一张图

以 Windows PowerShell、Python 3.10 和 Blender 5.3 为例。先让 `blender` 命令指向 Blender 5.3，或按[安装说明](docs/pipeline.md)设置 `BLENDER_EXE`。

```powershell
git clone https://github.com/plasticmemories-0823/blue-meridian-cinema.git
cd blue-meridian-cinema
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Invoke-WebRequest -Uri "https://github.com/plasticmemories-0823/blue-meridian-cinema/releases/download/v1.0.0/PG60_Blue.blend" -OutFile "model/PG60_Blue.blend"
.\.venv\Scripts\python.exe run.py check
.\.venv\Scripts\python.exe run.py frames 1038 --cpu
```

打开 `check/proof/01038.png`。同一入口的 `smoke --cpu` 会检查舱内、点火、变身与发射四帧。`full` 会依次渲染、调色和编码，输出 `transfer/Blue-Meridian-silent.mp4`。完整渲染需要较长时间和数十 GB 的工作空间。

Git 源码包包含模型生成器、分时段动作与运镜、舱室、程序化天空、特效和后期工具。运行制作流程只需一份装配模型，可以下载，也可以[用源码构建](model/README.md)。两个动画工程可独立编辑，制作流程无需读取这两个文件。

## 许可与“三创”

欢迎精修独角兽模型、重做变身镜头，或把发射井改成自己的场景。仓库与 Release（含 v1.0.0）中我们有权授权的内容均可修改、再发布和商用。

- **原创代码**采用 [MIT](LICENSE)，请保留版权和许可声明。
- **独立模型、Blender 工程、动画、画面、纹理、数据、文档等全部非代码内容**采用 [CC BY 4.0](LICENSE-ASSETS.md)。分享时请署名、附原作与许可链接，并注明改动。[复制署名示例](LICENSE-ASSETS.md#署名示例)

本作为非官方同人创作。高达角色、原有机体设计、徽记、商标及音乐等第三方权利不在授权范围内。详见[素材与权利说明](NOTICE.md)。

发布版没有音轨，不含配乐、拟音素材或参考视频。影片中有短时闪光和全白画面。
