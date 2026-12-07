用 Three.js 写一个 3D 海岛小屋场景，单个 HTML 文件，代码全部内联，写到 island.html。

必须实现：
- 三渲二（cel shading）卡通风格，有描边
- 鼠标拖拽旋转、滚轮缩放
- 点小屋的门能打开（转动动画）
- 烟囱冒烟，烟有上升消散动画
- 昼夜交替（按钮切换），夜晚窗户和灯笼发光
- 海面波光粼粼（顶点波动 + 高光）
- 场景包含：小屋、椰子树、岩石、沙滩、码头、小船

渲染质量要求（这是重点）：
- renderer.outputColorSpace = THREE.SRGBColorSpace
- renderer.toneMapping = THREE.ACESFilmicToneMapping，exposure 在 1.0~1.2，不要超过 1.3
- 光照用 DirectionalLight + AmbientLight + HemisphereLight，主光强度不超过 2.0
- 开启阴影，PCFSoftShadowMap，贴图 2048
- 描边用 BackSide 放大 MeshBasicMaterial 实现，不用后处理
- 材质颜色要有明暗层次，不要纯高饱和色

画面质量优先级最高，宁可少一个功能，也要保证好看和流畅。
