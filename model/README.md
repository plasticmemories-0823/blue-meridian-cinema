# 蓝色版可变形展示模型

需要 Blender 5.3。模型使用 Blender 自带的 Python、NumPy、Cycles 和原生驱动器。单独使用模型无需安装仓库根目录的 Python 依赖，也无需启用脚本自动运行。

## 打开现成模型

从本仓库的 Releases 下载 `PG60_Blue.blend`，直接用 Blender 打开。运行[影片制作流程](../README.md)时，把它放在仓库的 `model/PG60_Blue.blend`。

在右侧修改器面板拖动“变身”，或在大纲视图搜索 `NT-D`，选中“变身控制”。数值 `0` 为独角兽，`1` 为毁灭，`2` 为解放。拖到 `0.5` 附近可以观察面罩收纳。要检查全部展开行程，先把“手持”设回 `0`。“拆分”从 `0` 调到 `1` 可分开主要总成。更多控制见[模型内置说明](python/readme_zh.txt)。

这里提供可调节的静态装配模型。影片时间轴和运镜由影片工程控制。部分内部关节与间隙经过简化，模型适用于展示和动画。

## 从源代码重建

在仓库根目录运行下列命令。`blender` 需要能从终端启动。在 PowerShell 中也可将它替换成 `& "Blender 可执行文件的完整路径"`。

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python model/python/build.py -- model/PG60_Blue.blend
```

脚本只在空白的后台会话中构建，拒绝覆盖已有模型。若已经下载过模型，可将末尾的输出路径改为 `model/rebuilt.blend`。输出目录下会自动创建 `log/`，每次构建在独立子目录保存建模诊断和相机构图数据。

## 检查模型

下面的命令重新打开模型，检查网格、驱动器、尺寸、附件组合和 41 个变身采样点。若改过模型文件名，记得同步替换命令中的输入路径。报告需使用新的文件名。

```sh
blender --background --factory-startup --disable-autoexec model/PG60_Blue.blend --python-exit-code 1 --python model/python/audit.py -- model/log/audit.json static size options motion
```

查看报告的 `assets.flaws` 各项、`controllers.issues` 和 `motion.faults`，正常时均为空。`motion.residual` 表示总成回到起点后的最大矩阵误差。Blender 5.3.0 下的基准结果为 6,690 个模型网格、1,720 条驱动器，回位误差为 0。模型网格统计包含 01 至 07 号集合，不含摄影布景。

## 代码入口

| 文件 | 用途 |
| --- | --- |
| `build.py`、`atelier.py` | 构建模型、创建控制器，使用 `build.link()` 接入已打开的模型 |
| `head.py`、`torso.py`、`arms.py`、`legs.py`、`wings.py` | 头、胸腰、四肢、背翼及对应的开合动作 |
| `gear.py`、`dock.py`、`explode.py` | 附件、底座和总成拆分 |
| `finish.py`、`studio.py`、`photography.py`、`framing.py`、`bay_lens.py`、`preview.py` | 材质、灯光、相机、构图和局部预览 |
| `audit.py` | 重新载入后的结构与运动检查 |

## 模型授权

欢迎精修和“三创”。独立模型 `PG60_Blue.blend`（含 v1.0.0）及其网格、绑定、材质等非代码内容中，发布者有权授权的部分采用 [CC BY 4.0](../LICENSE-ASSETS.md)。允许修改、再发布和商用，公开分享时请署名、附原作与许可链接并注明改动。建模代码采用 [MIT](../LICENSE)。高达角色、原有机体设计和商标等[第三方权利](../NOTICE.md)另计。
