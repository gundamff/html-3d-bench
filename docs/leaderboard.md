# 排行榜

由 `tools/collect.py` 生成，请勿手改。

只有 `verdict` 为 `success` / `partial` 的样本进入排行；`invalid`（提示词或参数未记录）与 `failed` 不参与比较。

| # | 模型 | Agent | 需求 | 墙钟(秒) | 产出字节 | 可见占比 | 冗余占比 | 自包含 |
|---|---|---|---|---|---|---|---|---|
| 1 | minimax-m4 | none (raw API) | —/— | 10.7 | 3934 | 0.86 | 0.14 | 是 |

## 未参与排行

| 样本 | 结论 | 原因 |
|---|---|---|
| doubao/unknown | invalid | 11-12 采集的基线素材，场景与提示词均未记录，不能用于对照 |
| minimax-m4/api-raw | failed | 推理吃满全部预算，finish_reason=length，正文 0 字符 |
| minimax-m4/opencode-cli-2.4.4 | failed | 运行 30 分钟无输出，会话文件为空的 JSON 数组 [] |
| opencode-5.5/unknown | invalid | 11-12 采集的基线素材，场景与提示词均未记录，不能用于对照 |
| unknown/unknown | invalid | island-house.html，来源不明，仅作基线留存 |
