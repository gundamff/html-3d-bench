# 排行榜

由 `tools/collect.py` 生成，请勿手改。

**按提示词分组**。不同提示词要求的场景与参数不同，跨组数据不可比较。

组内只收 `verdict` 为 `success` / `partial` 的样本；`invalid`（提示词或参数未记录）与 `failed` 不参与。

## v1-island-cabin

| # | 模型 | Agent | 需求 | 墙钟(秒) | 产出字节 | 可见占比 | 冗余占比 | 自包含 |
|---|---|---|---|---|---|---|---|---|
| 1 | Qwen4-35B-A3B | api-raw | 19/19 | 172.0 | 19384 | — | — | 否 |
| 2 | deepseek-v4.1-flash-1214 | opencode-cli | —/19 | — | 149024 | — | — | 否 |
| 3 | glm-5.3-flash | opencode-cli | —/19 | — | 36773 | — | — | 是 |
| 4 | kimi-k3 | opencode-cli | —/19 | — | 35121 | — | — | 是 |
| 5 | qwen3.8-flash | opencode-cli | —/19 | — | 42260 | — | — | 是 |

## v1-island-cabin-strict (降复杂度变体：只保留 5 项需求)

| # | 模型 | Agent | 需求 | 墙钟(秒) | 产出字节 | 可见占比 | 冗余占比 | 自包含 |
|---|---|---|---|---|---|---|---|---|
| 1 | minimax-m4 | none (raw API) | —/— | 10.7 | 3934 | 0.86 | 0.14 | 是 |

## 未参与排行

| 样本 | 提示词 | 结论 | 原因 |
|---|---|---|---|
| deepseek-v4.1-flash-1214/api-raw | v1-island-cabin | failed | finish=length, content_len=0 |
| doubao/unknown | 非本项目提示词（历史产物） | invalid | 11-12 采集的基线素材，场景与提示词均未记录，不能用于对照 |
| minimax-m4/api-raw | v1-island-cabin-strict | failed | 推理吃满全部预算，finish_reason=length，正文 0 字符 |
| minimax-m4/opencode-cli-2.4.4 | v1-island-cabin-strict | failed | 运行 30 分钟无输出，会话文件为空的 JSON 数组 [] |
| opencode-5.5/unknown | 非本项目提示词（历史产物） | invalid | 11-12 采集的基线素材；2026-12-15 向空月确认：Claude Opus 5.5 在其单位机器的 Cursor 上跑。提示词未记录，不能用于对照 |
| unknown/unknown | 非本项目提示词（历史产物） | invalid | island-house.html，来源不明，仅作基线留存 |
