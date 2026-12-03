# C08 · 12 月近邻复核与 L0 数据闸门

**原案 NO-GO，窄化方案 L0 未通过。** 2026-12-03 核对冻结 C08、`novelty_c.md` 尾部与 Tan 等 v1 的 §3–§6、附录 A–C。C08 原案的中心问题是公开榜单能否归因于模型，以及最少需补几格。Tan 等已冻结同样两张榜单，区分无环与有环、四格交互和任务配对不确定性，并在供应商兼容性约束下用整数规划分别求复用既有格和同协议重跑的最少补格。直接重复榜单审计、配对校正或覆盖目标格的最少补格已缺乏独立贡献。停在元数据筛查，未启动实验。 [Tan 等 §3–§6](https://arxiv.org/html/2612.00693v1#S3) [最少运行求解与供应商约束](https://arxiv.org/html/2612.00693v1#A2)

仍可表述的差异是预先固定脚手架权重，目标为两个模型的任务总体加权分差，在交互界和未观察的任务级协方差界下，按预算自适应挑选使最坏排序不确定性下降最多的下一格。Tan 等已经使用观测到的任务跨格协方差做四格差分的配对估计，Hardy 等也已用贝叶斯方差分解研究稀疏榜单上的模型排序可靠性和脚手架覆盖。因此普通任务配对或比较排名稳定性已有直接近邻。窄化方案需要清楚区分可识别区间和采样区间，并证明顺序设计相对最少闭环与目标对齐的 c-optimal 具有实质增量。本记录只裁决数据可行性。 [Tan 等 §5 与附录 C](https://arxiv.org/html/2612.00693v1#A3) [Hardy 等正文](https://arxiv.org/html/2610.00651v1)

## 公开元数据核验

| 来源和固定版本 | 可确认的支持 | 闸门结论 |
|---|---|---|
| Terminal-Bench 2.0。官方提交档案最新提交变动的固定候选为 `2dbacaf44160f92a76ad13918e23e0621ae23967`。 | 主分支文件树定位到 Droid、Mux 的 Claude Opus 4.6 / GPT-5.3-Codex 目录及 Terminus 2 的 Opus 目录。Tan 等附录 C 确认三脚手架 × 两模型的档案子块可按 89 个共同任务配对。官方提交有 trial 级 `config.json`、`result.json` 与 verifier 文件。 | 固定版本的六个 job、构建配置及任务清单未全部独立复核。Tan 等记录档案抽取缺少稳定脚手架版本字段、Terminus 2 的 Codex job 无日期且观测格混协议。助手目录名和模型展示名不足以核准脚手架构建、模型快照、推理设置或预算。该六格只记档案候选。 |
| SWE-bench Verified。官方 `experiments` 固定在可访问的 `40f164d5b8f1d249bf95a6df8b74b577fd8e519d`。 | 固定文件树有 SWE-agent 与 EPAM AI/Run 的若干同型号目录，逐题证据入口为 `per_instance_details.json` 或有等价任务 ID 的官方产物。 | 已发表的逐题方格有配置混杂。附录 C 记录 live-SWE 对照中 mini-SWE-agent 跨模型换版本，Lingxi/OpenHands 的 Kimi K2 快照不同，EPAM/SWE-agent 的 Sonnet 方格跨度逾一年。固定文件树的元数据浏览未证实同协议六格及完整任务清单。 |

[Harbor 档案固定提交](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/commit/2dbacaf44160f92a76ad13918e23e0621ae23967) [Harbor 目录](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/tree/main/submissions/terminal-bench/2.0) [SWE-bench 固定文件树](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified) [Tan 等任务档案及运行来源](https://arxiv.org/html/2612.00693v1#A3)

## 冻结条件和停止规则

- L0 单位为一次来源可查的 `模型快照 × 脚手架构建 × 协议`。每格要有固定提交和 job/产物路径、可验证的模型快照或权重哈希及服务商、脚手架 commit/tag 或完整配置哈希、推理 effort 与预算、runner/镜像、测试器与基准版本、trial 与失败/重试纳入规则。模型配置沿行固定，脚手架构建沿列固定，其他协议全格固定。仅有标签或浮动别名的格标记 `unknown`。
- 任务集合先从协议清单固定，再对六格逐项匹配 `task_id` 与任务修订，核对 trial 数、重复 ID 和缺档。逐题 artifact 仅核验路径、任务 ID 与结构。六格共同分母须可从协议恢复，且逐题档案须能追到每个应纳入 trial。缺格、缺 trial 和未知字段保留明确状态。避免由榜单分数、最佳一次提交或相交后删题倒推支持。
- 只在确认一个满的 ≥2 模型 ×3 脚手架真实网格、共六格、同题协议后，才把 L0 判为数据可用。若以后考虑排序策略验证，另需一个独立网格及至少两个可竞争的候选待补格，并先冻结目标权重、成本、交互界与协方差界。BFCL 接口模式和汇总榜单最多用作受控流程验算。
- 本次短时浏览可认证满网格 **0 个**，仅表示公开元数据未通过本次核验。没有下载逐题结果或读取其判定字段，没有运行模型、补格、结果回放或服务器操作。原案收口，窄化方案停在 L0。
