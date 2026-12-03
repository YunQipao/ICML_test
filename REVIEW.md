# 独立审查

批 1 等待独立候选筛选。单个创意作者无审批权，执行者无假设裁决权。报告和裁决将标注审查人、快照、证据、意见与处置。

- B 组 [独立查新稿](handoffs/novelty-b.md) 初筛 10 项，对 B07、B04、B02 各深入对照至少三篇。B07 和 B04 仅批准 CPU 证伪闸门。B02 REVISE，需自然到达时延；B05 和 B09 NO-GO。B07 [独立预审](protocols/B07-v1-review.md) 已批准固定面板诊断，附录接受异常冻结和区间有效性约束。
- A 组 [独立查新稿](handoffs/novelty-a.md) 初筛 10 项，对 A06、A10、A02 深度复核。A06 获最小验证 GO。Director 记录 3 个限范围 CPU 候选、8 个 REVISE、1 个 INCONCLUSIVE、8 个文献 NO-GO。
- B07 **有限面板 NO-GO，外推 INCONCLUSIVE**。Analyst 与 Reliability Reviewer 在新上下文先查看原始快照。76 题中 3 题可影响 k=3 同键协方差，达不到 5 题区间判定要求。本面板最有利上界低于固定的 25%。停止本版本扩大与 GPU 核验。
- [B07 事后创新性独审](handoffs/novelty-b07-post.md) **NO-GO**，本结果不足以作为高水平论文。当前可报告的是有限面板的机制诊断，真实共享随机性的外推未定。
- A06 v1 [独立预审](protocols/A06-L0-v1-review.md) 在运行前确认冻结脚本及保护。首次运行结果达不到跨库成本门槛。v2 作为原样本开发修订独立预审，原始记录保留。
- B04 [独立预审](protocols/B04-L0-v1-review.md) 批准盲态先导。8/8 三类一致，严格 Q 为 0/8，未达到 2 个双阳性开发门槛，标为 INCONCLUSIVE。原始标注 [A](handoffs/b04-annotation-a.json) 和 [B](handoffs/b04-annotation-b.json) 分开保存。
- A06 一次 [修订预审](protocols/A06-L0-v2-review.md) 使用原全量直接核对两种局部且量测粒度相同。公平且更强的全量对照使四题均低于主预算，修订仍达不到 L0 门槛。停止进入 L1，不以原慢全量提升相对收益。

## 第 2 批

- C 组 [独立查新](handoffs/novelty-c.md) 覆盖 10 项，C07 和 C08 的首轮建议限公开制品和 CPU。C08 同期论文直接复核后决定是否继续。C03 仅在能查到自然错误且已有方法确不能判时再考虑。
- D 组 [独立查新](handoffs/novelty-d.md) 覆盖 10 项，D10 [有条件预审](protocols/D10-L0-v1-review.md) 批准台架机制证伪。AgentReplay、Gretz 及存储反馈重放覆盖通用方法。本试验只问策略误选在指定本地共享工具形态下是否出现。
- A06 事后 [可靠性独审](handoffs/reliability-a06.md) 核验了 22 个快照文件及两轮裁决。原两轮均停止，F02 采用冻结的 95%/105% 解释，额外全量灰带仅作复测触发。
- C08 根据 [同期工作和独立设计复核](handoffs/design-c08.md) 停止原案。C07 数据闸门已执行，严格计数 0，但不推断真实同步次数。
- C07 [结果独审](handoffs/reliability-c07.md) 核实七包与 13 项快照哈希，明确严格计数依据是证据释放结构，实际生产动作未观察。C07 原路线 **NO-GO**。
- D10 [可靠性复算](handoffs/reliability-d10.md) 独立从原始事件校对 192 次试验和 64 组种子效应。SQLite 主单元同策略漂移超过冻结噪声门槛，测量 **INCONCLUSIVE**，四类回放均未出现预设策略方向误选。[创新性独审](handoffs/novelty-d10-post.md) 基于已有回放/工具执行文献及实际效应裁决 **NO-GO**。两项意见兼容，保存未定性，停止扩大。
