# Waitress · Maya 编辑交接

在 Maya 新场景中使用 File > Import 选择 Waitress_Expressions.fbx。FBX 导入选项启用 Animation 和 Deformed Models > Blend Shapes；若界面提供 Animation Take，选择 Waitress_Expressions。工作时间单位为 Film（24 fps），播放范围设为 1–453。FBX 使用 Y 向上轴。身材比例沿用输入角色。角色和全部动作放在一条时间线上，便于挑选区间。

| 动作 | 帧区间 | 建议检查帧 |
| --- | --- | --- |
| 露齿坏笑，回到中性 | 1–33 | 15 |
| 夸张大哭，回到中性 | 33–69 | 47 |
| 半闭眼 | 70–107 | 86 |
| 半张嘴 | 108–145 | 124 |
| 单侧提嘴角 | 146–183 | 162 |
| 闭眼大笑 | 184–213 | 196 |
| 瞪眼吃惊 | 214–243 | 224 |
| 咬牙发火 | 244–273 | 256 |
| 挑眉得意 | 274–303 | 288 |
| 嚎啕大哭 | 304–333 | 316 |
| 侧目怀疑 | 334–363 | 347 |
| 惊恐尖叫 | 364–393 | 373 |
| 晕头转向 | 394–423 | 406 |
| 眨眼吐舌 | 424–453 | 436 |

包含一个 Waitress 组及 20 个网格对象。独立眼球、两侧眉毛与睫毛、上/下牙弓和两条泪带分别保留。共有 113 个可编辑形态目标，分布在 Body、Brow_L/R、Lashes_L/R、Teeth_Lower、Tear_L/R、眼球、两侧螺旋眼和舌头上。这套绑定用于面部表情，源工程没有全身骨骼。修正眉尾时使用的平滑细分已写入两条眉毛的基础网格及各自目标。

要调整笑容，可以跳到第 15 帧，选 Body，在 Shape Editor 中找 Grin_MouthCheek，调嘴角与脸颊，Grin_Eyelids 调眯眼。眉毛和睫毛的 Grin、Sob 权重在各自对象上；在 Graph Editor 中调关键帧的时间和强度。第 162 帧的 SingleCorner 单独控制单侧嘴角。导出权重从角色工程按 24 fps 采样；曲线可编辑，关键帧密度与 Blender 的手工曲线可能不同。

泪带使用独立的形态目标表示下落；将泪带所有权重归零时，它会收在头部内部。哭脸以外的动作不会显示泪带。纹理已嵌入 FBX，同时附带 textures/Body.png、textures/Eyes.png 和 textures/DizzySpirals.png，可在 Maya 的 File Path Editor 中重新指定。FBX 包含角色几何和材质；灯光与 Cycles 成片的眼部高光可在 Maya 中另行调整。

验证使用 Blender 4.2.3 的空场景重新导入交付 FBX（导入动画偏移设为 0），核对 20 网格、113 个通道的 453 帧权重、338 组网格与帧的顶点位置，检查中性时泪带收起并实渲染第 196、406 和 436 帧。本机未找到 Maya，本次未做 Maya 内实机验收。

[Autodesk FBX 导入选项](https://help.autodesk.com/cloudhelp/2026/ENU/Maya-Interoperability/files/GUID-0CD41066-4C27-48AE-9776-366DB11B4FDF.htm)

当前 FBX 已同步本轮侧目限位、上唇鼻翼联动及口角折叠修正。时间范围仍为 1–453。
