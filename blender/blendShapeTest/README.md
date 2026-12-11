# 美卡头像表情试验

用用户提供的 FBX 和两张表情图做了一段可编辑的 Blender 动画。打开 `index.html` 可对照参考、正面和四分之三视角。所有成果图和视频均为对应 Blender 工程实际渲染。

- `expressions_realtime.blend`：EEVEE 浏览版，关闭视口叠加和 Gizmos。打开后按空格播放。当前帧是坏笑峰值。
- `expressions_cycles.blend`：Cycles 成片版，几何、镜头、关键帧与浏览版相同。EEVEE 的阴影与材质细节略有差别。
- `renders/expression_preview.mp4`：从 EEVEE 版导出，540 × 540，24 fps，70 帧，无声。

| 时间轴 | 内容 |
|---|---|
| 1–33 帧 | 中性 → 压眉和眯眼 → 歪嘴露齿 → 回中性；第 12 帧为峰值 |
| 37–70 帧 | 憋哭 → 闭眼抬眉 → 张口落泪 → 三次抽噎、收回；第 47 帧为首次峰值 |

头像对象 `Avatar \| face and hair` 的对象数据面板包含 `Grin`、`Cry` 各三个 Shape Keys，分别控制嘴、眼睑和眉毛。动画曲线分布在该网格的 Shape Key 数据、`Head performance` 和泪水材质节点树。牙列和口腔会跟随对应的嘴部权重。泪水材质的两个 Value 节点控制展开位置和可见程度。

## 协作标注

在浏览器打开 [面部锚点标注](research/face_anchor_editor.html)。选区域后拖动锚点，或选好锚点再点击图上位置。拖过的点会标为已确认，初始位置正确的点可以直接点击「确认此点」。优先看内外眼角、上下睑缘、嘴角和唇缝，可以留空被头发遮挡或不确定的部位。备注适合记录轮廓偏好与期望的动画效果。

点「导出 JSON」，把 `face_anchors_user.json` 放进 `research/`，或直接交回聊天。页面支持重新导入，也会尽量记住本机草稿。导出记录对应中性正面图的像素和角色自身左右。制作端用 `source/project_face_anchors.py` 将已确认点投射到导入检查点的可见表面，再检查遮挡和侧面深度；眼球与下颌旋转轴需要从侧面另行确认。

## 参考图与视觉自评

| 可见表演 | 转到头像上的实现 | 最终检查 |
|---|---|---|
| 图 1：两道眉向内压、露齿弧形笑、眼神集中 | 压低内眉、收眼、提嘴角并做轻微不对称；保留输入角色的头发与脸型 | 12 帧正面和斜视可辨。融合眼部只能随网格压缩，虹膜也会稍压扁；表情偏狡黠 |
| 图 2：哭眉内端上抬、眼睛闭合、口腔张开、两道宽蓝泪 | 上提内眉，闭眼，拉动下颌，增加可见牙列与暗口腔，两片曲面泪带随角色动 | 45/47/51 帧显示泪水展开、峰值和回弹；泪是有造型的水带，斜视看得到边缘。嘴部仍比参考多一点三角形，下唇和下巴有可见拉伸 |
| 动作时序 | 2D 图片只用作目标峰值。压眉先于露齿；憋哭先于张口，泪水滞后；用头部小幅俯仰与拉伸增强节奏 | 两段可在时间轴编辑，首尾同为中性。动作节奏是为本实验设计 |

这是对指定角色的表情转译。图上的牌、帽、锁链与雨景属于参考叙事；验证集中在脸和泪水。使用用户原始 FBX 的造型、底色与法线。该网格原本把头发、脸、嘴唇与眼睛融合为一个连续表面，修唇缝后可以开口但牙列和口腔只覆盖本次表现的范围。此过程为根据参考图手工定目标，再用局部形变脚本制作。它可复用于该头像，任意新图的自动识别与新的角色自动绑定尚未实现。

## 重建与复验

使用 Blender 4.2.3 LTS，在本目录内从新的后台进程启动；第一条命令会清空该进程里的场景。

```powershell
$blender = 'D:\Program Files\Blender Foundation\Blender 4.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 --python source/inspect_head.py
& $blender -b checkpoints/01_import.blend --python-exit-code 1 --python source/build_expressions.py -- poses
& $blender -b checkpoints/03_pose_rig.blend --python-exit-code 1 --python source/build_expressions.py -- animate
& $blender -b expressions_cycles.blend --python-exit-code 1 --python source/verify_and_render.py -- verify
& $blender -b expressions_realtime.blend --python-exit-code 1 --python source/verify_and_render.py -- verify
& $blender -b expressions_realtime.blend --python-exit-code 1 --python source/verify_and_render.py -- video
```

`expression_targets.json` 保存面部形变参数。两份 `validation_*.json` 记录独立重开后检查过的贴图、变形和关键帧。源阶段、迭代差异和恢复位置见 `work_state.md`。附图只留作本地表情参考。
