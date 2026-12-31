# 排行榜

由 `tools/collect.py` 生成，请勿手改。

**按提示词分组**。不同提示词要求的场景与参数不同，跨组数据不可比较。

组内只收 `verdict` 为 `success` / `partial` 的样本；`invalid`（提示词或参数未记录）与 `failed` 不参与。

## v1-island-cabin

| # | 模型 | Agent | 需求 | 墙钟(秒) | 产出字节 | 可见占比 | 冗余占比 | 自包含 |
|---|---|---|---|---|---|---|---|---|
| 1 | Qwen4-35B-A3B | api-raw | 19/19 | 172.0 | 19384 | — | — | 否 |
| 2 | muse-spark-1.3 | muse | 19/19 | 827 | 90577 | — | — | 否 |
| 3 | composer-2.5 | cursor | —/19 | 131 | 22425 | — | — | 是 |
| 4 | deepseek-v4.1-flash-1214 | opencode-cli | —/19 | — | 149024 | — | — | 否 |
| 5 | gemini-4-carbon-high | agy | —/19 | — | 134653 | — | — | 否 |
| 6 | gemini-4-neon-high | agy | —/19 | — | 126972 | — | — | 否 |
| 7 | gemini-helium-high | agy | —/19 | — | 124491 | — | — | 否 |
| 8 | glm-5.3-flash | opencode-cli | —/19 | — | 36773 | — | — | 是 |
| 9 | grok-4.7-high | cursor | —/19 | — | 42285 | — | — | 否 |
| 10 | kimi-k3 | opencode-cli | —/19 | — | 35121 | — | — | 是 |
| 11 | opus-5.5 | cursor | —/— | — | 56495 | — | — | 是 |
| 12 | qwen3.8-flash | opencode-cli | —/19 | — | 42260 | — | — | 是 |

## v1-island-cabin-strict (降复杂度变体：只保留 5 项需求)

| # | 模型 | Agent | 需求 | 墙钟(秒) | 产出字节 | 可见占比 | 冗余占比 | 自包含 |
|---|---|---|---|---|---|---|---|---|
| 1 | minimax-m4 | none (raw API) | —/— | 10.7 | 3934 | 0.86 | 0.14 | 是 |

## 未参与排行

| 样本 | 提示词 | 结论 | 原因 |
|---|---|---|---|
| deepseek-v4.1-flash-1214/api-raw | v1-island-cabin | failed | finish=length, content_len=0 |
| doubao/unknown | 非本项目提示词（历史产物） | invalid | 11-12 采集的基线素材，场景与提示词均未记录，不能用于对照 |
| gpt-6.2-sol-high/cursor | v1-island-cabin | failed | 经代理后不再是地区错误，而是返回「GPT-6.2 Sol is not included in your weekly usage」；无 HTML 产物 |
| minimax-m4/api-raw | v1-island-cabin-strict | failed | 推理吃满全部预算，finish_reason=length，正文 0 字符 |
| minimax-m4/opencode-cli-2.4.4 | v1-island-cabin-strict | failed | 运行 30 分钟无输出，会话文件为空的 JSON 数组 [] |
| unknown/unknown | 非本项目提示词（历史产物） | invalid | island-house.html，来源不明，仅作基线留存 |
