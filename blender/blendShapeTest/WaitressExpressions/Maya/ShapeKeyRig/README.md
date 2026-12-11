# Waitress Maya · 动作 / 区域 / Shape Key 版

**查看动作树**。在已安装的 Maya 场景中，打开 Windows > Outliner（大纲视图），清空搜索框并展开 Waitress_ShapeKeyControls。其下直接列出 14 项动作，每项再展开区域与 Shape Key。选中任一项后，在 Channel Box 调整 Strength 或 MinWeight / MaxWeight。

**如果画面显示变形器和 Weight/Drivers 滑块**，当前窗口是 Shape Editor（形状编辑器）。它按 Blend Shape 变形器列出底层目标。动作跨 Body、眉毛、睫毛、眼球等多个变形器，整套调节入口放在 Outliner。

**如果 Outliner 中没有 Waitress_ShapeKeyControls**，先确认打开的是已经搭好控制树并保存的 .ma / .mb 场景。单独导入包内 FBX 时可以播放原动画；首次创建控制树需要以下安装步骤。已有控制树的场景可以直接使用。

解压整包，在 Maya 新场景中把 install_shape_key_rig.py 拖入视口。也可以在 Script Editor 的 Python 页运行下面的代码，换成解压后的实际路径。

```python
import runpy
runpy.run_path(r'D:/your-folder/ShapeKeyRig/install_shape_key_rig.py', run_name='__main__')
```

脚本导入 FBX，创建 Waitress_ShapeKeyControls，设定 24 fps、1–453 帧，跳到第 15 帧并自动显示 Outliner。运行后可直接另存为 .ma 或 .mb。保留随包的贴图。包内 FBX 也支持从 File > Import 单独导入；安装脚本负责生成 Outliner 中的控制树。

## 14 项动作的分层清单

下表的数字是该动作在各区域可单独限幅的 Shape Key 数量。每行都是 Maya Outliner 中可以展开的动作父级。

| Maya 节点 | 动作 | 峰值帧 | 参与区域及 Shape Key 数量 |
| --- | --- | ---: | --- |
| Action_01_Grin | 露齿坏笑 | 15 | 眉毛 2、眼睛 3、嘴部 2 |
| Action_02_Sob | 夸张大哭 | 47 | 眉毛 2、眼睛 3、嘴部 2、泪带 12 |
| Action_03_HalfBlink | 半闭眼 | 86 | 眼睛 3 |
| Action_04_HalfJaw | 半张嘴 | 124 | 嘴部 2 |
| Action_05_SingleCorner | 单侧提嘴角 | 162 | 嘴部 1 |
| Action_06_Laugh | 闭眼大笑 | 196 | 眉毛 2、眼睛 3、嘴部 3 |
| Action_07_Surprise | 瞪眼吃惊 | 224 | 眉毛 2、眼睛 5、嘴部 3 |
| Action_08_Fury | 咬牙发火 | 256 | 眉毛 2、眼睛 5、嘴部 1 |
| Action_09_Smug | 挑眉得意 | 288 | 眉毛 2、眼睛 5、嘴部 2 |
| Action_10_Wail | 嚎啕大哭 | 316 | 眉毛 2、眼睛 5、嘴部 3、泪带 12 |
| Action_11_Doubt | 侧目怀疑 | 347 | 眉毛 2、眼睛 5、嘴部 1 |
| Action_12_Panic | 惊恐尖叫 | 373 | 眉毛 2、眼睛 5、嘴部 3 |
| Action_13_Dizzy | 晕头转向 | 406 | 眉毛 2、眼睛 9、嘴部 2 |
| Action_14_Wink | 眨眼吐舌 | 436 | 眉毛 2、眼睛 5、嘴部 3 |

区域只收录该动作已有的形态。眼球、睫毛和眼睑归入眼睛，牙齿与舌头归入嘴部。原目标中已绑定在一起的口周、鼻唇和脸颊联动保留在同一个目标内。

## 愤怒示例（第 8 项）

在 Outliner 展开 Action_08_Fury（咬牙发火），第 256 帧是峰值。

```text
Waitress_ShapeKeyControls
└── Action_08_Fury
    ├── Brows                    眉毛
    │   ├── Brow_L__Fury         左眉的 Fury 形态
    │   └── Brow_R__Fury         右眉的 Fury 形态
    ├── Eyes                     眼睛
    │   ├── Body__Fury_Eyes
    │   ├── Eye_L__Fury
    │   ├── Eye_R__Fury
    │   ├── Lashes_L__Fury
    │   └── Lashes_R__Fury
    └── Mouth                    嘴部
        └── Body__Fury_Mouth
```

每个末层节点都对应一个导入的 Blend Shape 权重，名称是「网格名__Shape Key 名」。例如嘴部的 Fury_Mouth 本身包含口周、鼻唇和脸颊的联动。不同动作共用同一个目标时，各动作仍有独立的阈值设置。

| 选中层级 | Channel Box 属性 | 功能 |
| --- | --- | --- |
| 动作 | Strength | 整体强度，默认 1 |
| 动作 | ActionWeight | 原动作的时间曲线，可在 Graph Editor 中修改 |
| 区域 | Strength | 统一缩放该区域所有参与形态，默认 1 |
| Shape Key | MinWeight / MaxWeight | 该键活跃时的最终权重下限 / 上限，默认 0 / 1 |
| Shape Key | AppliedWeight | 此动作对该键的实时贡献，供查看 |

例如将左眉 MaxWeight 设为 0.65，左眉的愤怒峰值就限制为 0.65。需要调整整个眉毛区域时，直接选择 Brows 调 Strength。

阈值是限幅，区间内的权重保留原值。原曲线为零、区域强度为零或动作结束时，该键的贡献为零。MinWeight 高于 MaxWeight 时以上限为准。需要自然的起止过渡时，可给下限打关键帧。现有 14 项动画的 453 个整帧权重在默认设置下保持一致。

技术验证包括对 113 个原始 FBX 通道的 Blender 回读、逐帧比对默认权重，以及愤怒左右眉独立限幅、区域整体缩放、共用形态跨动作隔离。当前机器无 Maya，安装脚本会进入 Maya 后自检 14 个峰值的连接权重。
