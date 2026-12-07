# 测试方法论

## 核心问题

「某模型做不了」这个结论，在什么条件下成立？

如果不控制变量，答案永远含糊。因此所有测试都必须在矩阵里定位：

```
变量 A：模型
变量 B：agent 工具（提示词注入、工具循环、重试策略、文件系统访问、上下文管理）
```

**同 agent 多模型** → 得出 A 的结论
**同模型多 agent** → 得出 B 的结论
两者都不固定 → 什么都得不出

## 测试任务：单文件 3D 海岛场景

选择理由：

- 需求可枚举、可逐项判定
- 需要较长的结构化代码输出（考验输出长度控制）
- 有明确的视觉质量门槛（不容易糊弄）
- 依赖单一，容易复现

提示词见 `prompts/`，版本化管理，不随意修改。改提示词等于换题目，旧结果作废。

## 记录规范

每份结果放在 `results/<模型>/<agent>/`，至少包含：

### meta.json

结构定义见 [`metrics.md`](metrics.md)，字段含义、单位、缺失语义都在那里。最简可用示例：

```json
{
  "schemaVersion": 2,
  "model": "minimax-m4",
  "vendor": "MiniMax",
  "agent": "opencode-cli",
  "agentVersion": "2.4.4",
  "date": "2026-12-04",
  "prompt": "v1-island-cabin",
  "promptHash": "9616367934861f7e",
  "attempt": 1,
  "coldStart": false,
  "params": {
    "maxTokens": 24000,
    "temperature": 0.7,
    "reasoningEffort": "low"
  },
  "success": false,
  "timing": {
    "wallClockSec": 1800,
    "timeToFirstTokenSec": null,
    "thinkingSec": null,
    "writingSec": null,
    "timeoutSec": 1800
  },
  "tokens": {
    "prompt": 573,
    "completion": 24000,
    "reasoning": 24000,
    "visible": 0,
    "cached": null
  },
  "tools": {
    "calls": null,
    "failed": null,
    "retries": null,
    "byName": null
  },
  "output": {},
  "quality": {},
  "cost": {},
  "failureReason": "推理吃满全部预算，finish_reason=length，正文 0 字符",
  "notes": "session 文件为空数组，未处理任何消息"
}
```

三条必守规则：

1. **`null` 不等于 `0`**。没采到写 `null`，确实为零才写 `0`。
2. **`output` 留空对象自动填充**。`tools/collect.py` 会扫描 `output.html` 补 `bytes` / `lines` / `nonBlankLines` / `externalDeps` / `hasWebGLApi`。
3. **`quality` 不自动生成**。需求逐项打勾和评分必须人工填，脚本只读不算。

`promptHash` 用提示词文件的 sha256 前 16 位：

```bash
python -c "import hashlib;print(hashlib.sha256(open('prompts/v1-island-cabin.md','rb').read()).hexdigest()[:16])"
```

### output.html

产物原文。失败时保留空文件，不要删。

### screenshot.png

浏览器运行截图。失败则不放。

## 判定细则

### 1. 可运行性（硬门槛）

打开 HTML 后 5 秒内渲染出画面，控制台无致命报错。

| 结果 | 记法 |
|---|---|
| 直接能跑 | PASS |
| 有报错但改一行能跑 | PARTIAL，注明改了什么 |
| 白屏 / 语法错误 | FAIL |

### 2. 功能完成度

按提示词里的需求逐项打勾，不做主观加减：

- [ ] 三渲二卡通风格 + 描边
- [ ] 拖拽旋转
- [ ] 滚轮缩放
- [ ] 点击门打开
- [ ] 烟囱冒烟
- [ ] 昼夜切换
- [ ] 夜间发光
- [ ] 海面波光
- [ ] 小屋
- [ ] 椰子树
- [ ] 岩石
- [ ] 沙滩
- [ ] 码头
- [ ] 小船

计分：完成项 / 总项。

### 3. 画面质量

只做排序，不做绝对评分。判据：

- 光照是否过曝（画面发白、高光糊成一片）
- 是否有明暗层次（不是全部纯色平涂）
- 描边是否清晰（不被过曝吃掉）
- 构图是否合理

**实践教训**：之前的 qwen4-max 版本没设 `outputColorSpace` 和 `toneMapping`，整个画面发白，描边被冲淡——这类问题必须写进提示词约束，否则测的是"模型是否知道要设"，不是"模型能不能做好"。

### 4. 性能

- 首屏时间
- 稳定帧率（Chrome DevTools Performance 面板，采样 10 秒）

低于 30fps 记警告。

### 5. 成本

记录三项：耗时、completion tokens、reasoning tokens。

**重点观察项**：推理 token 占比。如果 reasoning 接近 max_tokens，说明模型陷入循环，加大预算只会延长烧钱时间。

## 已知陷阱

### 推理型模型的预算陷阱

MiniMax M4 实测：

| 需求项 | max_tokens | reasoning | 正文 | 结果 |
|---|---|---|---|---|
| 1 | 8000 | 155 | 1859 | OK |
| 5 | 16000 | 193 | 3763 | OK |
| 6 | 16000 | 16000 | 0 | FAIL |
| 12 | 24000 | 24000 | 0 | FAIL |
| 12 | 40000 | 40000 | 0 | FAIL |

**存在复杂度阈值**，跨过去后推理不收敛。测试时必须记录需求项数和 token 消耗，否则会误判成"模型太慢"。

### agent 封装差异

同一个模型在不同 agent 里表现可能完全不同，原因包括：

- 系统提示词是否约束了输出格式
- 是否有工具循环（生成 → 读文件 → 自检 → 修复）
- 是否把大需求拆成多轮
- 上下文窗口管理策略

**记录时必须写清 agent 版本号和关键配置**，否则结果无法复现。

## 待办

- [ ] 补齐 2×N 矩阵空缺格
- [ ] 统一提示词版本，废弃非本提示词的历史产物
- [ ] 加自动化跑测脚本
- [ ] 截图对比页（把各模型产物并排部署到 GitHub Pages）
