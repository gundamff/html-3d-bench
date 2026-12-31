# html-3d-bench

用同一句提示词，横向比较 **不同模型** 和 **不同 agent 工具** 生成单文件 3D 网页的能力。

## 为什么建这个

现有的大多数"模型对比"都混了两层变量：

- 模型本身的能力
- 外面套的 agent 工具（提示词注入、工具循环、重试、文件读写）

两者混在一起，结论既说明不了模型，也说明不了工具。2026-12-04 就踩过一次：MiniMax M4 在我这里裸调 API 连烧 40000 token 出白卷，但别人用 WorkBuddy（同一个模型）一句话就产出了完整可玩的场景。到底是模型不行还是调用方式不行，当时无法判断。

所以要做的是一张 **2 × N 的矩阵**，而不是一条赛道上的排名。

## 测试矩阵

```
              │ MiniMax │ Qwen4 │ GLM │ Opus │ DeepSeek │ Doubao │ composer-2.5 │ grok-4.7 │ gemini-4-neon │ gemini-helium │ gemini-4-carbon │ gpt-6.2-sol │
──────────────┼─────────┼───────┼─────┼──────┼──────────┼────────┼──────────────┼─────────┼───────────────┼───────────────┼─────────────────┼─────────────┤
裸 API 调用    │    ✓    │   ✓   │     │      │    ✓     │        │              │         │               │               │                 │             │
opencode CLI  │    ✓    │       │  ✓  │      │    ✓     │        │              │         │               │               │                 │             │
WorkBuddy     │    ✓    │       │     │      │          │        │              │         │               │               │                 │             │
Muse          │         │       │     │      │          │        │              │         │               │               │                 │             │
agy           │         │       │     │      │          │        │              │         │       ✓       │       ✓       │        ✓        │             │
Cursor        │         │       │     │  ✓   │          │        │      ✓       │    ✓    │               │               │                 │   failed    │
```

- **横着看**（同一 agent）：固定工具封装，比较模型
- **竖着看**（同一模型）：固定模型，比较 agent 封装

只有把两个方向都填上，「某模型不行」和「某工具不行」才能分开。

## 当前状态

项目刚起步。已有的产物都是零散采集，**不属于严格对照**，仅作为基线素材：

| 模型 / 工具 | 产物 | 说明 |
|---|---|---|
| MiniMax M4 · 裸 API | ❌ 0 字节 | 12 项需求，推理吃满 40000 token，正文 0 |
| MiniMax M4 · 裸 API（降复杂度） | `island-分段.html` 3.8 KB | 5 项需求时正常，推理仅 193 token |
| MiniMax M4 · opencode CLI 2.4.4 | ❌ 无输出 | 跑 30 分钟后会话仍为空 |
| MiniMax M4 · WorkBuddy | `island-cabin.html` | 第三方产出，未拿到完整复现条件 |
| Claude Opus 5.5 · Cursor | `results/opus-5.5/cursor/output.html` 56.5 KB | v1-island-cabin 提示词；作者认为视觉最好的一版 |
| Muse Spark 1.3 · Muse | `results/muse-spark-1.3/muse/output.html` 90.6 KB | v1-island-cabin；`verdict=success`，19/19 |
| composer-2.5 · Cursor CLI | `results/composer-2.5/cursor/output.html` 22 KB | v1-island-cabin；墙钟约 131s；未自评 |
| grok-4.7-high · Cursor CLI | `results/grok-4.7-high/cursor/output.html` 42 KB | v1-island-cabin；未自评 |
| gemini-4-neon-high · agy | `results/gemini-4-neon-high/agy/output.html` 127 KB | v1-island-cabin；家里电脑经 Clash 代理生成；未自评 |
| gemini-helium-high · agy | `results/gemini-helium-high/agy/output.html` 124 KB | v1-island-cabin；家里电脑经 Clash 代理生成；未自评 |
| gemini-4-carbon-high · agy | `results/gemini-4-carbon-high/agy/output.html` 135 KB | v1-island-cabin；家里电脑经 Clash 代理生成；未自评 |
| gpt-6.2-sol-high · Cursor CLI | ❌ 无输出 | 经代理后返回「GPT-6.2 Sol is not included in your weekly usage」 |
| 豆包 | `doubao.html` 32.4 KB | 场景未知（非本提示词） |
| 未记录 | `island-house.html` 44.5 KB | 11-12 产出，模型来源不明 |

## 结果截图与预览

主测试 `v1-island-cabin` 可排行样本（1280×720，无头浏览器默认视角）。

**预览链接**走本仓库 [GitHub Pages](https://gundamff.github.io/html-3d-bench/) 上的同路径文件（浏览器按 `text/html` 直接打开）。不要点 GitHub `blob` 页——那只显示源码。也不要用 htmlpreview 一类代理：部分样本含 ES module / import map / `document.write` CDN 兜底，经代理后会空白或卡在加载。

| 模型 · Agent | 截图 |
|---|---|
| Qwen4-35B-A3B · api-raw（19/19，19 KB，172s）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/qwen4-35b/api-raw/extracted.html) | [<img src="results/qwen4-35b/api-raw/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/qwen4-35b/api-raw/extracted.html) |
| muse-spark-1.3 · muse（19/19，91 KB，827s）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/muse-spark-1.3/muse/output.html) | [<img src="results/muse-spark-1.3/muse/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/muse-spark-1.3/muse/output.html) |
| gemini-4-neon-high · agy（127 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/gemini-4-neon-high/agy/output.html) | [<img src="results/gemini-4-neon-high/agy/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/gemini-4-neon-high/agy/output.html) |
| gemini-helium-high · agy（124 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/gemini-helium-high/agy/output.html) | [<img src="results/gemini-helium-high/agy/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/gemini-helium-high/agy/output.html) |
| gemini-4-carbon-high · agy（135 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/gemini-4-carbon-high/agy/output.html) | [<img src="results/gemini-4-carbon-high/agy/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/gemini-4-carbon-high/agy/output.html) |
| deepseek-v4.1-flash-1214 · opencode-cli（149 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/deepseek-v4.1-flash-1214/opencode-cli-2.4.4/output.html) | [<img src="results/deepseek-v4.1-flash-1214/opencode-cli-2.4.4/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/deepseek-v4.1-flash-1214/opencode-cli-2.4.4/output.html) |
| glm-5.3-flash · opencode-cli（36 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/glm-5.3-flash/opencode-cli-2.4.4/output.html) | [<img src="results/glm-5.3-flash/opencode-cli-2.4.4/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/glm-5.3-flash/opencode-cli-2.4.4/output.html) |
| kimi-k3 · opencode-cli（35 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/kimi-k3/opencode-cli-2.4.4/output.html) | [<img src="results/kimi-k3/opencode-cli-2.4.4/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/kimi-k3/opencode-cli-2.4.4/output.html) |
| Claude Opus 5.5 · Cursor（56 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/opus-5.5/cursor/output.html) | [<img src="results/opus-5.5/cursor/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/opus-5.5/cursor/output.html) |
| grok-4.7-high · Cursor CLI（42 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/grok-4.7-high/cursor/output.html) | [<img src="results/grok-4.7-high/cursor/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/grok-4.7-high/cursor/output.html) |
| composer-2.5 · Cursor CLI（22 KB，131s）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/composer-2.5/cursor/output.html) | [<img src="results/composer-2.5/cursor/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/composer-2.5/cursor/output.html) |
| qwen3.8-flash · opencode-cli（42 KB）<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/qwen3.8-flash/opencode-cli-2.4.4/output.html) | [<img src="results/qwen3.8-flash/opencode-cli-2.4.4/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/qwen3.8-flash/opencode-cli-2.4.4/output.html) |

> Qwen4 的 `output.html` 是 Markdown 包裹（说明文字 + \`\`\`html 围栏），Pages 上会把说明叠在场景上；预览改指向同目录干净的 [`extracted.html`](https://gundamff.github.io/html-3d-bench/results/qwen4-35b/api-raw/extracted.html)。

历史基线与其它有产物样本（含非本提示词，仅留档）：

| 样本 | 截图 |
|---|---|
| doubao<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/doubao/unknown/output.html) | [<img src="results/doubao/unknown/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/doubao/unknown/output.html) |
| unknown<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/unknown/unknown/output.html) | [<img src="results/unknown/unknown/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/unknown/unknown/output.html) |
| minimax-m4 · api-raw-low-complexity<br>[打开预览](https://gundamff.github.io/html-3d-bench/results/minimax-m4/api-raw-low-complexity/output.html) | [<img src="results/minimax-m4/api-raw-low-complexity/screenshot.png" width="480">](https://gundamff.github.io/html-3d-bench/results/minimax-m4/api-raw-low-complexity/output.html) |

无产物（空文件 / 未写出 HTML）不提供预览：`minimax-m4/api-raw`、`minimax-m4/opencode-cli-2.4.4`、`deepseek-v4.1-flash-1214/api-raw`、`gpt-6.2-sol-high/cursor`。

## 提示词版本

`prompts/` 下两个版本，**不可混用比较**：

| 文件 | 字符 | 用途 | 说明 |
|---|---|---|---|
| `v1-island-cabin.md` | 174 | **主测试** | 原始需求描述，只说要什么场景和交互，不给渲染参数。测意图理解与审美判断 |
| `v1-island-cabin-strict.md` | 572 | 历史存档 | 在原始需求上补了 sRGB / ACES / 阴影 / 描边实现方式等参数。**属于开卷**，测的是规格执行能力 |

对照关系：

- `results/qwen4-35b/api-raw` → `v1-island-cabin`（原始版）
- `results/minimax-m4/*` → `v1-island-cabin-strict`（细版）

**为什么后来不用细版当主测试**：那份提示词把所有实现细节都写进去了，模型照抄即可，考不出自己会不会想到。把评分标准写进提示词，等于提前给答案。原始版才是能被比较的需求描述。

## 目录

```
prompts/          提示词，按版本管理
results/          各模型 × agent 的产物
  <vendor>/<agent>/
    meta.json     元信息与指标
    output.html   产物
docs/
  methodology.md  测试矩阵与记录规范
  metrics.md      评价指标定义（观测 / 派生 / 主观三层）
  leaderboard.md  排行榜（脚本生成，勿手改）
tools/
  collect.py      校验 schema、重算派生指标、生成汇总
```

## 评价指标

完整定义见 [`docs/metrics.md`](docs/metrics.md)。分三层：

**观测值**（原样记录，不推导）

- 耗时：`wallClockSec` / `timeToFirstTokenSec` / `thinkingSec` / `writingSec`
- Token：`prompt` / `completion` / `reasoning` / `visible` / `cached`
- 工具：`calls` / `failed` / `retries` / `byName`
- 产物：`bytes` / `lines` / `nonBlankLines` / `externalDeps`

**派生值**（脚本重算，不手改）

- `visibleTokenRatio`：可见正文占输出的比例
- `overheadRatio`：花在不可见部分（推理、空转）的比例 —— 本项目核心指标
- `tokensPerVisibleChar`：每字符消耗多少 token
- `selfContained`：是否零外部依赖
- `estimatedUSD`：按当时单价估算的成本

**主观评分**（人工填写，不可脚本生成）

- `requirementsDone / requirementsTotal`：需求逐项打勾
- `interactionOk` / `visualOk` / `consoleErrors`
- `score`：0–10 综合分，须附 `scoreNote` 说明依据

三条硬规则：

1. **没采到就是 `null`，不写 `0`**。`reasoning = 0` 表示确实没推理，`null` 表示 provider 没报。
2. **`overheadRatio` 高而产物小 = "想得多做得少"**，这类样本即使 `success` 也要标注。
3. **跨 agent 只比 `writingSec`，不比 `wallClockSec`**。后者含各自的进程启动和工具循环开销，不可比。

## 生成汇总

```bash
python tools/collect.py --check        # 只校验 schema
python tools/collect.py --dry-run      # 看会改什么
python tools/collect.py --write-meta   # 重算派生值并写回，同时生成 csv 与 leaderboard
```

`leaderboard.md` 和 `results/summary.csv` 均由脚本生成，不要手改。只有 `verdict` 为 `success` / `partial` 的样本进排行；`invalid`（提示词或参数未记录）与 `failed` 不参与比较。

## 判定标准

不是只看"能不能出文件"。按优先级：

1. **能否一次产出可运行的 HTML**（不手动改）
2. **功能完成度**：需求清单逐项打勾（记 `requirementDetail`，不只给总分）
3. **画面质量**：光照、色彩、描边、层次（截图对比）
4. **性能**：帧率、首屏时间
5. **效率**：耗时、token 消耗、`overheadRatio`

`verdict` 四档：`success` / `partial` / `failed` / `invalid`。判定细则见 `docs/metrics.md` 第八节。

## 怎么贡献

跑完一组，建目录 `results/<模型>/<agent>/`，放入：

- `output.html` 产物
- `meta.json` 元信息（见 `docs/methodology.md`）
- `screenshot.png` 运行截图
- 失败也记录，`output.html` 留空并写明失败原因

## 免责

所有产物均为测试用，不保证质量，不代表任何厂商的实际能力上限。
