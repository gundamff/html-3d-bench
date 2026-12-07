# 评价指标定义

本文定义 `results/*/meta.json` 中所有指标的语义、单位与采集方式。

三条原则：

1. **观测值不推导**。凡是模型或运行环境直接产出的数字（耗时、token 计数、工具调用记录），原样记录，不做换算。
2. **派生值可重算**。比率、成本、单位产出等一律由 `tools/collect.py` 从观测值算出，写入 `derived` 块，任何时候可以用脚本重建。
3. **缺失即 null**。没采到就是 `null`，不写 `0`。`0` 表示"确实为零"，`null` 表示"未知"，两者不可混用。

---

## 一、元信息 `run`

| 字段 | 类型 | 单位 | 含义 |
|---|---|---|---|
| `schemaVersion` | int | — | meta 结构版本，当前 `2` |
| `startedAt` / `endedAt` | string | ISO 8601 | 实际开始与结束时刻，带时区 |
| `prompt` | string | — | 提示词文件标识，对应 `prompts/` 下文件名（不含扩展名） |
| `promptHash` | string | — | 提示词正文的 sha256 前 16 位，防止同名不同内容 |
| `attempt` | int | — | 同一 (model, agent, prompt) 三元组的第几次尝试，从 1 开始 |
| `coldStart` | bool | — | 是否为该 agent 的首次调用（首次含进程冷启动开销） |

`attempt` 与 `coldStart` 必须记录：同一个 agent 跑两次，第二次可能因为缓存、模型侧热池而显著更快，不区分就无法比较。

---

## 二、耗时 `timing`

| 字段 | 类型 | 单位 | 采集方式 |
|---|---|---|---|
| `wallClockSec` | number | 秒 | 进程启动到产物落盘的墙钟时间，外部计时器记录 |
| `queueSec` | number \| null | 秒 | 请求发出到服务端开始处理的时间（响应头到达）；无此信息则 `null` |
| `timeToFirstTokenSec` | number \| null | 秒 | 首个可见输出 token 的时间；工具型 agent 用首个文件写入事件近似 |
| `thinkingSec` | number \| null | 秒 | 推理阶段耗时；若 provider 不暴露阶段边界则 `null` |
| `writingSec` | number \| null | 秒 | 首个可见 token 到结束的耗时 |
| `timeoutSec` | number \| null | 秒 | 该次运行设定的超时上限，用于判断 `wallClockSec` 是否被截断 |

**判定规则**：`wallClockSec / timeoutSec >= 0.98` 视为"被超时截断"，此时耗时不能作为速度指标参与比较，必须在 `failureReason` 中说明。

`queueSec` 单列，是因为它反映服务端拥塞而非模型速度。把排队时间算进模型耗时，会让繁忙时段的数据失真。

---

## 三、Token `tokens`

| 字段 | 类型 | 单位 | 含义 |
|---|---|---|---|
| `prompt` | int \| null | token | 输入 token 数，以 provider 返回值计 |
| `completion` | int \| null | token | 输出总 token（含推理） |
| `reasoning` | int \| null | token | 其中推理 token；provider 不区分则 `null` |
| `visible` | int \| null | token | 可见正文 token；不区分时 `null`，由 `derived` 推断 |
| `cached` | int \| null | token | 命中前缀缓存的输入 token |
| `total` | int \| null | token | `prompt + completion`，provider 直接给出则以 provider 为准 |

**为什么 `null` 和 `0` 必须分开**：`reasoning = 0` 说明模型确实没走推理；`reasoning = null` 说明 provider 没报这个数。把后者写成 0，会让人误以为所有模型都不推理。

`visible` 的推断方式（仅当 provider 不区分时）：`visible = completion - reasoning`，但只能在 `reasoning != null` 时推断，否则保持 `null`。

---

## 四、工具调用 `tools`

| 字段 | 类型 | 单位 | 含义 |
|---|---|---|---|
| `calls` | int | 次 | 成功发起的工具调用总数 |
| `failed` | int | 次 | 返回错误的工具调用数（计入 `calls`） |
| `retries` | int | 次 | 同一工具同参数的重试次数 |
| `byName` | object | 次 | `{"bash": 12, "write_file": 3}` 形式的分布 |
| `maxDepth` | int \| null | 层 | 嵌套子代理的最大深度；无子代理能力则 `null` |
| `tokensPerCall` | number \| null | token | 派生：`completion / calls`，衡量单次调用产出效率 |

**为什么单列 `failed` 和 `retries`**：`calls = 20, failed = 15` 和 `calls = 5, failed = 0` 是两种完全不同的工程能力，只看总数会抹平差异。

`byName` 至少记录出现过的工具名，空对象 `{}` 表示没有工具能力或未触发。

---

## 五、产物 `output`

| 字段 | 类型 | 单位 | 采集方式 |
|---|---|---|---|
| `path` | string | — | 产物相对路径，如 `output.html` |
| `bytes` | int | 字节 | 文件大小 |
| `lines` | int | 行 | 总行数（`\n` 计数 + 1） |
| `chars` | int | 字符 | UTF-8 解码后字符数 |
| `nonBlankLines` | int | 行 | 去掉空行与纯注释行后的行数 |
| `externalDeps` | array | — | 引用的外部资源 URL 列表（CDN、字体、贴图） |
| `externalDepCount` | int | 个 | 派生：`externalDeps` 长度 |
| `selfContained` | bool | — | 派生：`externalDepCount == 0` |
| `hasWebGLApi` | bool | — | 是否出现 WebGL 相关 API 调用 |

**`selfContained` 的意义**：题目要求单文件可独立运行。引用 CDN 的产物在断网环境直接白屏，必须单列这一指标，不能只看文件能不能打开。

`nonBlankLines` 排除注释，是因为有些产物用大段注释凑行数。

---

## 六、质量 `quality`

这一层是**主观评分**，必须由人填写，脚本不自动生成。

| 字段 | 类型 | 取值范围 | 含义 |
|---|---|---|---|
| `requirementsTotal` | int | — | 提示词中需求条目总数 |
| `requirementsDone` | int | 0..total | 实际实现的需求条数 |
| `requirementDetail` | object | — | `{"轨道相机": true, "水面反射": false}` 逐项打勾 |
| `interactionOk` | bool \| null | — | 交互是否实际可用（鼠标拖拽、点击响应） |
| `visualOk` | bool \| null | — | 视觉呈现是否达到可展示标准 |
| `consoleErrors` | int \| null | 个 | 浏览器控制台错误数 |
| `score` | number \| null | 0..10 | 人工综合评分，评分者与依据记在 `scoreNote` |

**评分规则**：`score` 不得由 `requirementsDone / requirementsTotal` 直接换算。需求完成度是客观计数，评分要考虑完成质量。两者都记，但不互相替代。

`requirementDetail` 必须逐项列出，不允许只给一个分数。理由：两个产物都"完成 3/6"，完成的可能是完全不同的三条。

---

## 七、成本 `cost`

| 字段 | 类型 | 单位 | 含义 |
|---|---|---|---|
| `inputPerMTok` | number \| null | USD / 百万 token | 记录当时官方价格 |
| `outputPerMTok` | number \| null | USD / 百万 token | 同上 |
| `estimatedUSD` | number \| null | USD | 派生：按 `tokens` 与上述单价计算 |
| `priceSnapshotAt` | string \| null | ISO 8601 | 价格采样的日期，价格会变 |

**为什么记 `priceSnapshotAt`**：模型价格调整频繁，不记日期的话，半年前的 `estimatedUSD` 与今天的无法比较。

免费额度、赠送配额等特殊计价在 `notes` 中说明，不改 `estimatedUSD` 的算法。

---

## 八、判定 `verdict`

| 值 | 含义 |
|---|---|
| `success` | 产物可加载、交互可用、需求达成 ≥ 80% |
| `partial` | 产物可加载，但交互或需求达成不足 |
| `failed` | 产物无法加载，或没有产出 |
| `invalid` | 采集条件不完整（提示词不同、参数未记录等），**不参与排行** |

`invalid` 是给历史素材用的。`results/doubao/unknown`、`results/opencode-5.5/unknown`、`results/unknown/unknown` 三条都属于这一类：提示词与参数均未记录，只能作为基线留存，任何排行榜都必须排除它们。

---

## 九、派生块 `derived`

脚本重算并覆盖，人工不手改。

| 字段 | 计算式 |
|---|---|
| `tokensPerVisibleChar` | `completion / output.chars`，`chars = 0` 时为 `null` |
| `visibleTokenRatio` | `visible / completion` |
| `reasoningTokenRatio` | `reasoning / completion` |
| `outputBytesPerSec` | `output.bytes / wallClockSec` |
| `tokensPerSec` | `completion / wallClockSec` |
| `overheadRatio` | `(completion - visible) / completion`，衡量"说的比写的多" |

`overheadRatio` 是本项目的核心指标之一。它的含义是：模型把多少输出预算花在了不可见的部分（推理、工具调用之间的空转）。这个比值高而产物小，就是典型的"想得多、做得少"。

---

## 十、缺失值与不可比

以下情形一律标 `invalid`，不进排行：

1. `prompt` 不是项目内提示词，或 `promptHash` 缺失
2. `params` 关键项（`maxTokens`、`temperature`）未记录
3. `agent` 为 `unknown` 且无法通过产物特征反推
4. `timing.timeoutSec` 存在且 `wallClockSec` 被截断

以下情形可以进排行，但必须标注：

- `timing.timeToFirstTokenSec` 为 `null`（agent 不暴露流式）
- `tokens.reasoning` 为 `null`（provider 不区分）
- `cost.estimatedUSD` 为 `null`（无价格快照）

**跨 agent 比较耗时**时，只能比 `writingSec`，不能比 `wallClockSec` —— 后者包含各自的进程启动、工具循环开销，这部分在不同 agent 之间不可比。没有 `writingSec` 的样本，耗时一栏留空。
