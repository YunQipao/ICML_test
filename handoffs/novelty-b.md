# 批 1｜B 组独立创新性审稿

2026-12-03。仅据冻结的 B.md、LITERATURE.md 和公开原始论文。十题均做了按机制检索，排在前列的三题另核对正文或官方 PDF 可见方法。评分为 1–5，前五列越高越好，撞车越高越严重。GO 只批准最小证伪，未运行实验，也未验证公开轨迹逐条字段。预印本的结论按作者报告记载。

| 题目 | 创新 | 重要 | 最小可行 | 完整可行 | ICML | 撞车 | 独立判断与检索证据 |
|---|---:|---:|---:|---:|---:|---:|---|
| B01 截止时间感知 KV 保留 | 2 | 4 | 3 | 2 | 2 | 4 | **REVISE**。CacheScout 已按在线学习的执行转移做 KV 淘汰与预取，HexAGenT 已面向端到端 SLO 调度，11 月 Contexture 已做 SLO 下的全局缓存管理。剩余是固定单卡资源时，截止松弛如何改变保留价值。须先核对前缀重用及流量字段，合成 deadline 只能支持条件结论。[CacheScout](https://arxiv.org/abs/2608.14624) · [HexAGenT](https://arxiv.org/abs/2605.16637) · [Contexture](https://arxiv.org/abs/2611.26980) |
| B02 异步证据何时收尾 | 2 | 4 | 4 | 3 | 4 | 5 | **REVISE**。10 月 CEA 已用同池重排证明异步早承诺造成证据选择偏差，SIGIR 已在部分返回时优化质量约束下的尾延迟。可争取的差异是固定全部获取动作后，利用迟到携带的证据质量信息直接决定最终作答。[CEA](https://arxiv.org/html/2610.26310) · [SIGIR 最优聚合](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/samehe-2015sigir.optimalaggregation.pdf) · [CIKM 部分答案效用](https://arxiv.org/html/2609.16453) |
| B03 非原子超时后的序贯状态读 | 2 | 4 | 5 | 3 | 3 | 4 | **REVISE**。Agent 侧已有延迟可见、后置条件和校验后重试，经典主动故障诊断已有带噪检查选择；可辨差异是提交状态随时钟转移与观测陈旧性，以及在错误写入约束下是否有实际读成本优势。[Verified Tool Calls](https://arxiv.org/html/2608.02645) · [Loud Failures](https://arxiv.org/abs/2610.10062) · [有噪主动诊断](https://web.eecs.umich.edu/~cscott/pubs/active_diagnosis_PAMI.pdf) |
| B04 双时间歧义的行动价值 | 3 | 4 | 3 | 2 | 4 | 3 | **GO**，仅做 CPU 天然歧义审计和动作上限。固定有效时间与记录时间、模糊日期区间和安全取证各已有先例。观察对同一记录可成立的多种有效期解释，检验动作相关的保留价值。[双时间记忆](https://arxiv.org/html/2607.26520) · [DeFuzzRAG](https://ojs.aaai.org/index.php/AAAI/article/download/40276/44237) · [Time-Consistent Evidence Assembly](https://arxiv.org/abs/2612.01400) |
| B05 压缩后按需恢复动作证据 | 2 | 4 | 2 | 2 | 3 | 5 | **NO-GO**。FOCUS 已用防御性验证恢复易误删单元，11 月 SCH 直接实现状态和原始证据分离及后续按需恢复。当前区别剩下用真实分支终态监督门控，先要证明较 SCH 的规则基线仍有可学习收益。[FOCUS](https://arxiv.org/html/2609.37590) · [SCH](https://arxiv.org/html/2611.24357) |
| B06 有限预算的组合修复 | 2 | 5 | 2 | 1 | 3 | 5 | **INCONCLUSIVE**。CAR 已在有界回放预算内估计干预交互，VoS 已按真实回放收益学习介入决策，SecondChance 已提供真实故障接续与状态保持指标。要先证明天然故障中存在可复现的互补修复，才能分辨预算分配的贡献。[CAR](https://arxiv.org/abs/2606.08275) · [VoS](https://arxiv.org/abs/2610.09115) · [SecondChance](https://arxiv.org/abs/2611.31586) |
| B07 低成本可靠性退化检验 | 3 | 5 | 5 | 3 | 4 | 4 | **GO**，仅做 CPU 配对矩阵/功效检查。PACE 已有同题成对任意时推断，Efficient Sequential Evaluation 已有主动选题置信序列，11 月层级统计已有 pass^k 精确方差。机会在重复束内耦合、预算和退化效应的实质性联动。[PACE](https://arxiv.org/html/2611.37108) · [ESE](https://arxiv.org/html/2607.17409) · [层级可靠性](https://arxiv.org/html/2611.19614) |
| B08 通过终态的中间违规 | 2 | 4 | 4 | 3 | 3 | 5 | **REVISE**。TraceProbe 已在真实执行轨迹检测终态安全但中间动作违规，AgentS4D 已在生命周期检查点取证。可辨差异在严格同终态的合法绕路对照，以及只做少量验证时的漏检代价。[TraceProbe](https://aclanthology.org/2026.emnlp-main.1233/) · [AgentS4D](https://arxiv.org/abs/2607.27294) |
| B09 查工具或问用户 | 2 | 4 | 4 | 3 | 3 | 5 | **NO-GO**。10 月工作已统一搜索、询问、继续的动态决策，MCB 11 月修订直接区分外部验证世界事实与用户澄清私有意图，DiscoBench 已评估交互式深搜。只有实际工具陈旧性与真实反馈成本下的闭环增益仍可争取。[Limited Human Attention](https://arxiv.org/html/2610.41129) · [MCB](https://arxiv.org/html/2608.19564) · [DiscoBench](https://arxiv.org/abs/2606.27669) |
| B10 接力前重验前提 | 2 | 4 | 2 | 2 | 3 | 5 | **REVISE**。Handoff Tax 已固定同一工作状态并比较同一接任者的不同轨迹接口，SCH 已支持证据按需恢复。可辨差异须限定为已有证据失效后的实时再观察，并区分删去错误锚定与新增事实。[Handoff Tax 方法](https://arxiv.org/html/2608.24358) · [SCH](https://arxiv.org/html/2611.24357) · [Handoff Curves](https://arxiv.org/abs/2610.15993) |

## B07｜第一顺位，GO

- **PACE，11 月。** 在同题新得分上做差，以减少共同题目效应，允许同题模型分数任意相关，并给出有限样本任意时错误控制。把一束三次全通过视作一个有界题目分数即可移植。其选择动作主要是下一道题要问哪些模型，本题要证实的是共享环境因素、题目选择和每束实际计算量能否额外降成本。[PACE，第 2–4 节](https://arxiv.org/html/2611.37108)
- **Efficient Sequential Evaluation，7 月。** 固定题池，用历史正确率预测来主动选题，结合 RIPr 或 betting 构造置信序列。已明确处理最低抽样概率及预测误差，并发现均匀选题有时很强。直接将收益换成两版本差值是强基线。[ESE，第 2–4 节](https://arxiv.org/html/2607.17409)
- **A Hierarchical Statistical Framework，11 月。** 推导 pass^k 无偏估计量的有限样本方差，拆分条件内重复波动与情境间差异。其层级估计可作为固定预算对照，差异在跨版本耦合及何时停。[层级可靠性](https://arxiv.org/html/2611.19614)
- **Efficient Benchmarking in Production，9 月。** 用按时间切分的 574 次版本评估比较固定分层、缓存和 IRT 自适应抽题。目标是恢复一次整榜 pass 率和排名。现有证据不足以支持其记录具备同版本、同题、重复且可配对的环境种子。[Production Benchmarking](https://arxiv.org/html/2609.21267)
- **CPU 闸门。** 固定版本对、任务分布和 k=3，先从 On Randomness 作者发布的重复轨迹核对 task/model/scaffold/重复次数/资源和是否真有跨版本环境种子。保留同一任务的自然配对，并仅在种子实际可联结时估计种子增益。若各束内把同一随机故障脚本重复三次，指标变为按故障脚本条件化的成功率三次方再平均。默认设定应在三对运行间独立抽环境种子，只在同一对的版本间共享，版本内独立采样。对照用均匀配对、PACE 式等权配对、ESE 改成有界配对差、成本感知固定分层，并对所有条件给同等的在首次失败后结束该版本当前束的机会。无可联结种子时，仅做按任务配对、公开数据功效与合成环境相关性敏感性。40–60 项只够估方差，无法承诺检出 3–5pp。区间校准及相对节约 ≥25% 的判据须在冻结的留出版本对检验，数据短缺应记为未定。[公开重复轨迹入口与功效依据](https://arxiv.org/html/2602.07150)

## B04｜第二顺位，GO

- **Time-Consistent Evidence Assembly，12 月 1 日。** 已用有效时间、知识时间、来源和完整性做带拒答约束的定向取证，保留无法观测的候选并估计更少读取。B04 必须以同一句文本引出的多个有效期解释和候选解释改变目标动作的成本为核心，不能只证明双时间和选择读取有益。[Time-Consistent Evidence Assembly](https://arxiv.org/abs/2612.01400)
- **StateGraph，11 月。** 以反事实验证建立支持依赖，并在支持消失时选择性撤销行动或派生状态。其主要机制是上游已发生变化后的传播，B04 的独立问题是更新语句的有效期尚不确定时，哪些动作值得延迟。[StateGraph](https://arxiv.org/html/2611.02912)
- **Graph-Native Bitemporal Memory，7 月。** 每条事实版本持一对确定闭开时间区间，并在 LongMemEval 上量测时点检索。因此点估计、两时间索引和时点检索应共用。Supersede 也已在同数据集上训练事实更新，与歧义保留不同。[双时间记忆](https://arxiv.org/html/2607.26520) · [Supersede](https://arxiv.org/html/2606.27472)
- **DeFuzzRAG，AAAI 2026。** 已处理检索中的模糊时间表达。用其区间化作对照，再检验保留多个互斥解释及其概率、使用动作损失做选择，是否优于单个宽区间与熵阈值。概率时态知识图已有先例，概率表示本身的创新空间有限。[DeFuzzRAG](https://ojs.aaai.org/index.php/AAAI/article/download/40276/44237) · [Time-Aware Probabilistic Knowledge Graphs](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.TIME.2019.8)
- **CPU 闸门。** 先人工双标 LongMemEval 更新/时间题的可证实歧义、后续可消解证据及不同解释下动作是否改变。用 oracle 候选与真实后续证据给上限，比较点估计、宽区间、同预算熵阈值和固定覆盖率的最坏损失规则。天然子集过小或全是日期抽取错误，结论记为未定；合成最小对用来定位机制。在 80% 覆盖与等检索预算下，真值候选若无法做到约 20% 相对错误下降，停止学习方案。[LongMemEval](https://arxiv.org/abs/2410.10813)

## B02｜第三顺位，REVISE

- **The Scheduler Is a Hidden Retriever，10 月。** 在三套基准、两个模型家族用同一初始证据的受控重放，已展示到达顺序会改变随后搜索，进而影响准确率。CEA 按子问题证据完整性放行局部推理，并将后续取证分配与返回顺序脱钩。其理论要求固定计划及稳定的条件响应规律。B02 剩余空间是冻结后续取证动作，在不同迟到同证据相关性下估计直接作答的条件风险，并和 CEA 的子问题完整性规则对照。[CEA，第 2–4 节](https://arxiv.org/html/2610.26310)
- **Predicting Partial Answer Quality and Utility，CIKM 2026。** 强制每轮作答并估计新增轮次的收益。作者称预测剩余效用比当前质量更难。需适配其质量/效用模型为对照。B02 的候选文档固定，进一步观察的是尚未返回的并行通道及时间经过本身。[CIKM，尤其第 3–4 节](https://arxiv.org/html/2609.16453)
- **Predictive Prefetching，ICML 2026。** 异步预测未来生成需要何种检索、何时触发，从而并行检索与生成。B02 把请求发出过程固定，随机化返回过程后研究何时作答。请求触发的贡献已经被覆盖。[Predictive Prefetching](https://arxiv.org/abs/2605.17989)
- **Stop-RAG，2025。** 对已完成的多跳检索轨迹做价值学习，控制是否再启动一轮。共享已有的停止价值思想。比较时应专门评估“未到的通道数及已等时间”相对于仅看内容的剩余价值。[Stop-RAG](https://arxiv.org/abs/2510.14337)
- **Yun 等，SIGIR 2015。** 从早已派发的分片中异步聚合，在质量约束下优化尾延迟，并与知道未来的上界比较。其业务效用基于搜索结果和分片返回。B02 要测的是语义上缺一条跳或证据冲突时，回答正确性如何随来源和非随机迟到变化。[原论文](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/samehe-2015sigir.optimalaggregation.pdf)
- **CPU 闸门。** 以相同固定池测自然延时，再同题重排，区分自然、独立、关键证据偏慢、偏快。以 HotpotQA 支持事实覆盖做上界筛选代理，正式准确率仍需从锁定答案器的成对输出测定。给固定超时、按来源的条件超时、缺跳规则、无计时效用模型和合并模型同样的质量约束。150 题的 p95 主要由约八个极慢样本决定，仅用作可行性闸门。若自然时延代理无 ≥15% p95 空间，或效应来自人为指定答案相关延迟，停。[HotpotQA](https://aclanthology.org/D18-1259/)
