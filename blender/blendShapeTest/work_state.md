# 美卡头像表情试验

素材：原始 `blendshapeTest.fbx` 与用户附图 1（露齿坏笑）、2（夸张大哭）。只用图片的面部动作和泪水表现，保留 FBX 角色身份。卡牌、帽、链条、雨景等属于参考剧情道具。单图只约束峰值，动作节奏和侧面变形由本试验设计。

范围：同一个头像、两个可编辑表情、同一工程正面和四分之三视角验证。目标是 Blender 动画原型。

已读：根目录 AGENTS、README、PIPELINE、CASE_LESSONS、VISIBLE_CONTENT_GATE，《Blender Agent 场景制作与视觉验收指南》及资料页；TeddyRoom_Study 与 SakuraLane_Study 的 README、分析、布局、相机、校验及室内实建记录；看过两案例的原图、成片、白模、反向或俯视图；检查两案例构建脚本的初始化、相机、阶段保存、材质保留与复验段。

落实：① 固定主镜头和检查镜头，先看入模和峰值造型再做曲线。② 改动写到独立工程，保留可重开基线和用户原件。③ 对照可见轮廓及部件逐项看图，技术校验独立记录。④ 发布项目内相对路径素材，并通过独立进程重开两种引擎版本。

完成检查点：

1. `checkpoints/01_import.blend`：导入单个连通的贴图网格。原始 499,484 顶点、999,076 三角面，无骨骼、无 Shape Keys。四张 4K 图像已打包。已看过正、侧、背和近景标准照。
2. `checkpoints/pose_review_v1/`：首轮峰值，保留验证图。坏笑口角有折痕，蓝色眼泪在外侧相交，哭脸下巴局部鼓起。
3. `checkpoints/03_pose_rig.blend`：独立重开导入检查点后重建。沿闭合嘴缝加入局部边界，保留表面 UV，增加口腔与两条牙列。扩大口角过渡，平滑下颌，重新投射泪带至哭脸表面。六个面部变形完成并实际渲染。材质沿用 FBX 底色与法线，肤质的金属度与粗糙度改用演示值。
4. `expressions_cycles.blend` 与 `expressions_realtime.blend`：由同一形变检查点生成。口腔、牙列和泪带使用对应 Shape Key 驱动，与头像同步。增加眉眼与嘴的错帧、收缩和回弹，眼泪用可编辑材质曲线生长及退去。

技术检查：独立后台进程重开两个最终工程并实际渲染。验证 6 个 Shape Keys 有非零有效几何、70 帧 / 24 fps、12 个采样点、口腔及泪带驱动、中性首尾、两相机和打包贴图。FBX 导入器出现一条图层索引不足提示，原始文件保留，已看过贴图渲染。没有发现影响本次表情原型的缺图。

自评与下一步见 `README.md`。如要扩充表情库，先重开 `checkpoints/03_pose_rig.blend` 并在新版本试验；若需要独立转眼、眨眼或细致唇形，优先重拓扑或分离眼球、眼睑与嘴部。

## 2026-12-07｜面部绑定调研与下一轮验收

用户评审：坏笑与大哭的意思到了，局部变形粗糙。重新对照两张参考、中性近景及峰值渲染。坏笑时融为一体的眼球与眼睑一起压扁，笑主要来自整段嘴线拉伸，颊部和单侧嘴角动作缺少层次。哭脸的口腔偏尖三角；上唇弧顶、两个下垂口角、下唇肉感及下巴轮廓应分别塑形。两道蓝泪在下一轮应等闭睑接触稳定后再复核贴合。

参考证据：

- [Apple ARKit 通道定义](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation.md) 与 [ICT-FaceKit 动作表](https://github.com/USC-ICT/ICT-FaceKit#expression-shapes)：捕捉通道描述动作语义；ICT 将内眉等部位拆成左右，说明同一动作词汇可以有不同的角色控制粒度。
- [Lewis 等：Blendshape 理论与实践](https://graphics.cs.uh.edu/wp-content/papers/2014/2014-EG-blendshape_STAR.pdf#page=5)：基础目标、组合修正和中间形状；下颌旋转和眼睑可采用混合绑定。文中数量是复杂写实制作的经验尺度。
- [Disney：A Hybrid Approach to Facial Rigging](https://media.disneyanimation.com/uploads/production/publication_asset/52/asset/hybridFacialTalk.pdf)：`Bolt` 等用基本动作表映射角色定位点，再分层组合变形与修正。
- [Pixar：《头脑特工队 2》绑定报告](https://research.pixar.com/docs/2024.SiggraphTalks.HNSZ.pdf#page=2)：Anxiety 的嘴角分三层，每条唇有九段控制，牙齿可独立调节。这个数字描述该角色的区域控件，不能当作 Shape Key 标准数量。
- [Blender Rigify 官方定位图](https://docs.blender.org/manual/en/5.3/addons/rigify/bone_positioning.html#face-bones) 与 [Storm 口角修正课](https://studio.blender.org/training/facial-rigging/mouth-open-corrective-shape-keys/)：沿眼、唇等轮廓定位，眼球转轴在三维中校正，张嘴和嘴角的组合需要单独检查。Storm 课程使用 5.0+，本实验继续以 4.2.3 为目标，借鉴其分层方法。

拟制：`research/face_anchors.svg` 在中性近景渲染上标注眉头/峰/尾、上下睑缘、眼球、脸颊、嘴角、唇峰/中央、下颌轮廓。标注是可见二维定位参考，眼球和下颌的深度轴待侧视建模时确认。

预算：24 个基础局部目标 = 眉 6（内抬、外抬、压低，各左右）+ 眼睑 6（闭、眯、撑开，各左右）+ 提颊 2 + 嘴角 6（上、下、外拉，各左右）+ 上唇抬和下唇降 4（各左右）。这个数字只为现有两段及附近的表演设计，眼球瞄准和下颌旋转另用控件。先以 4–6 个修正或专用造型为预算，优先检查左右露齿笑叠张嘴、左右眯眼叠提颊、大开颌叠唇厚；大哭需要时再加峰值唇线。Basis、中间形、后续口型与眼泪材质不计入 24。

下一检查点：用 FBX 保留角色外观，优先局部重建眼部与口部的可变形拓扑。独立眼球和睑缘，补口腔、上/下牙列和下颌支点。先做半闭/全闭、单边闭眼、左右单边笑、半开/全开与两张峰值姿势。正面与四分之三视角分别看睑缘弧线与厚度、露齿弧、唇厚、口角和下巴轮廓。组合通过后再翻新动画；调研与定位图阶段不代表新绑定已完成。

协作标注使用 `research/face_anchor_editor.html`。中性正面图保留原探针相机，预填 32 个锚点（8 眼睑、11 嘴唇/嘴角、6 眉、2 虹膜、2 脸颊、3 下颌），初始均待确认。输入和输出见 README。用户 JSON 到达后，从 `checkpoints/01_import.blend` 用 `source/project_face_anchors.py` 投射已确认点，复核被发丝挡住或缺失的点，再作为下一版面部网格的定位依据。

## 2026-12-08｜Waitress 候选模型

已在 Blender 4.2.3 检查资源包的 BLEND 与 FBX，见 `research/waitress_review/README.md`。左右眼球、眉毛、睫毛独立，眼球转动实渲染通过。头身主网格为四边面，闭嘴内部已有内折口腔几何；已查两份文件未发现牙列和舌头，无骨骼或形状键。原工程作为只读输入。从结构看适合作下一轮绑定底模，半闭眼、单侧笑和半张嘴仍需制作并验收。旧头像的面部定位图坐标仅适用于旧模型。
