# 太空段摄影机轨迹

[rail_builder.py](rail_builder.py) 从空间中的关节、甲片测量点和手工设计的机位生成轨迹。第 969 帧用于与前段衔接，第 1584 帧用于末端插值。正片末帧仍为 1583。

## 运行

在仓库根目录使用独立的 Python 环境。编译轨迹只需 NumPy 和 SciPy。正常渲染使用随仓库提供的轨迹表，无需安装 SciPy。

```sh
python -m pip install numpy==2.2.6 scipy==1.15.3
python work/camera/rail_builder.py --verify
```

脚本读取 [关节轨迹](../../src/marks3d.json)、[表面测量点](../../src/surface.json) 和 [衔接机位](handoff.json)。最后一份只保留追拍镜头延续至第 981 帧的 13 组相机矩阵、焦距、对焦距离和光圈。第 970 至 977 帧用这组数据平滑过渡到近景。

| 输出到 `check/camera/` | 内容 |
| --- | --- |
| `shotrail.json` | 616 组相机参数，依次为世界位置 XYZ、旋转四元数 WXYZ、焦距、对焦距离和光圈 |
| `landmarks.json` | 39 个关键时刻的取景检查点，包含归一化画面坐标、俯仰角、可见高度和焦点偏差 |
| `screenmap.json` | 加 `--survey` 才生成，记录第 969 至 1580 帧全部跟踪点的画面位置 |

`--verify` 在计算完成后才读取 [成片轨迹](../../src/shotrail.json)，逐项比较 6,160 个数。任一绝对误差超过 `1e-8` 时返回非零状态并报告差异最大的帧和列。在 Windows、Python 3.10.11 和上述依赖下验证，所有数值的最大绝对误差为 0。

## 修改运镜

- `wind`、`descent`、`reveal` 依次负责面部蓄力、仰拍下移和展翼后拉远。修改 `LANDS` 会改变甲片经过画面中线的时机，横向构图和镜头角度由 `descent` 中的曲线控制。
- `tail`、`hand`、`wings`、`silence` 负责长尾、手部、翼背与全身。参数表中每行给出帧号、目标、画面坐标、取景高度、焦距、三个旋转角、焦点偏移量和光圈。
- `gesture` 从第 1498 帧处理举臂动作，`send` 在同一镜头中延续摄影机运动。第 1555 帧后焦距保持不变，画面通过摄影机后移拉开。

修改后运行 `python work/camera/rail_builder.py` 可生成候选轨迹。运行时只会更新 `check/camera/` 下的输出。要在影片中使用新轨迹，可在独立副本中用候选文件替换 `src/shotrail.json`，再运行 `python run.py frames 1038 1101 1155 1558 --cpu` 比较画面。已有 Blender 时间轴中的烘焙关键帧不会自动更新。
