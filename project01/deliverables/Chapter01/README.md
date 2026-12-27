# 第一章 · 黄巾余烬 | 战场美术第一版

当前正式版本请看 [第一章 V9 维护记录](v9/README.md) 和 [Y3 关卡场景规范](../../docs/y3-level-scene-standard.md)。下文及 V2–V8 是历史美术和测试记录。试验工程已清理。

直接用 Blender 5.2.3 打开 Chapter01.blend，纹理已内嵌。场景中有 15 组静态网格和 4 台相机。默认相机为「交战全景」。Chapter01.png 是全景，Autumn.png 是低角度视图。另附的黄巾余烬氛围图是早期概念参考。

Formation.png 叠加了 EntryMap 原生矩形，左侧青色为我方，右侧橙色为敌方。参考曲线位于默认关闭的 05 集合。formation.json 按资源 ID 保留 18 个原始矩形，包括原工程中重名的敌方阵位。世界坐标以米计，Blender 的 X、Y、Z 转为 Y3 的 X、负 Z 方向及高度。交战面在 Blender 高度 0，预排布局抬高 0.035 米，需在测试副本核对原地表。

assets 目录包含 15 份三角化 FBX、地表贴图、环境色板、混合贴图和 catalog.json。FBX 采用局部原点，场景位置见 layout.json。profile.json 和 layout.json 中的模型编号 1 只作占位，使用 v7 插件时需由 catalog.json 解析本地编号。解压后保持 assets 与 blend 同级。插件工程目录留空，关卡名 EntryMap，资源目录 //assets/。本版只提供视觉层，不新增寻路阻挡、原生水体、阵型、触发器或单位。正式工程未改动，不含安全区。原地图遗留模型、地面高度、灯光与运行性能尚未在 Y3 副本中检查。

verified.json 为离线验证摘要。网格共 271311 个三角面，单独回导 Blender 并还原位置后检查包围盒、材质槽和 UV。溪水、火焰和旗帜是静态造型，Blender 灯光及发光节点不会随 FBX 自动还原。
