# Waitress Maya 动作分层版

解压整包，保留安装脚本、FBX、action_controls.json 和 textures 在同一个目录结构内。建议在 Maya 新场景中，把 install_action_rig.py 拖进视口一次。也可以在 Script Editor 的 Python 页执行下方代码，换成解压后的实际路径。

```python
import runpy
runpy.run_path(r'D:/your-folder/ActionRig/install_action_rig.py', run_name='__main__')
```

安装会导入角色、设为 Film（24 fps）、设置 1–453 帧播放范围，跳到第 15 帧，并在 Outliner 中选择 Waitress_ActionControls。完成后，可另存为 Maya ASCII 或 Maya Binary。保存后的控制层使用 Maya 原生节点和曲线，贴图应随资产保存。

## 如何改动作

例如在第 15 帧依次展开下列节点，选中对应层级，在 Channel Box 中调数值。

```text
Waitress_ActionControls
└─ Action_01_Grin
   ├─ Mouth
   │  ├─ UpperLip
   │  ├─ LowerLipChin
   │  ├─ Corner_L
   │  └─ Corner_R
   ├─ Nose
   │  └─ NosePhiltrum
   ├─ Cheeks
   │  ├─ Cheek_L
   │  └─ Cheek_R
   ├─ Eyelids
   │  ├─ UpperLid_L / UpperLid_R
   │  ├─ LowerLid_L / LowerLid_R
   │  └─ Lashes_L / Lashes_R
   ├─ Brows
   └─ Oral
```

| 层级 | 属性 | 可调范围 | 用途 |
| --- | --- | --- | --- |
| 动作 | ActionWeight | 0–1 | 原动作关键帧，可在 Graph Editor 调时机和强度 |
| 动作 | Strength | 0–1.5 | 整个表情的强度，默认 1 |
| 区域 | Strength | 0–1.5 | 仅缩放这个动作的指定区域，默认 1 |
| 部件 | Strength | 0–1.5 | 只调该部件，默认 1 |
| 部件 | MaxWeight | 0–1.5 | 限制该部件下每个底层通道的最高权重，默认 1.5 |

例如将 Action_01_Grin > Mouth > UpperLip 的 Strength 调到 0.7，坏笑的上唇就会减弱。该设置只作用于这个动作，其他动作各有自己的控制值。眼球、眉毛、牙齿、舌头和特效只在用到它们的动作下出现。泪带和螺旋眼保留原动画的出现节奏与内部通道曲线。Strength 和 MaxWeight 都可打关键帧；编辑表演时优先在控制树调整，底层 Blend Shape 可用于修改目标形状。

| 动作节点 | 动作 | 检查帧 |
| --- | --- | ---: |
| Action_01_Grin | 露齿坏笑 | 15 |
| Action_02_Sob | 夸张大哭 | 47 |
| Action_03_HalfBlink | 半闭眼 | 86 |
| Action_04_HalfJaw | 半张嘴 | 124 |
| Action_05_SingleCorner | 单侧提嘴角 | 162 |
| Action_06_Laugh | 闭眼大笑 | 196 |
| Action_07_Surprise | 瞪眼吃惊 | 224 |
| Action_08_Fury | 咬牙发火 | 256 |
| Action_09_Smug | 挑眉得意 | 288 |
| Action_10_Wail | 嚎啕大哭 | 316 |
| Action_11_Doubt | 侧目怀疑 | 347 |
| Action_12_Panic | 惊恐尖叫 | 373 |
| Action_13_Dizzy | 晕头转向 | 406 |
| Action_14_Wink | 眨眼吐舌 | 436 |

单独用 File > Import 导入本包 FBX 时，也可以播放原动作和编辑 Blend Shape。Outliner 的动作控制树由安装脚本在 Maya 内创建。此 FBX 共有 20 个网格对象和 216 个形态通道，嘴部与眼睑的原形态按区域加权分布而成。已在 Blender 空场景回读，对 338 组网格帧核对顶点位置，并用脚本模拟控制连接、逐帧比对 453 帧权重。当前机器无 Maya，安装脚本会在你的 Maya 中检查 14 个动作的峰值通道，再显示安装完成。
