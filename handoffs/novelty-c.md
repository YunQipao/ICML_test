# 第二批 C 组独立创新性审稿

依据 C 组冻结稿与公开一手资料，截至 2026-11-30。已审查公开数据卡、仓库说明、样本预览和论文方法；没有运行代码或服务器实验，也没有将承诺公开等同于逐题数据实际可用。下表前五项 1–5 分越高越好，撞车风险 1–5 分越高越严重。推荐试验严格限于 C08 和 C07 的 CPU 数据／方法闸门，每项先限 2 小时，GPU 0，满规模研究需再审。C03 是替补，仅做范围明确的预检。

## 六维评分

| 题号 | 创新性 | 重要性 | 最小验证可行性 | 完整实验可行性 | ICML 适配性 | 撞车风险 | 结论 |
|---|---:|---:|---:|---:|---:|---:|---|
| C01 残差互补委任 | 2 | 4 | 4 | 3 | 2 | 5 | 停止原案 |
| C02 委任信息缺失和利用 | 2 | 4 | 4 | 3 | 3 | 5 | 停止原案 |
| C03 执行等价评分 | 3 | 4 | 3 | 3 | 3 | 5 | 替补，先验证自然误分 |
| C04 单标／双标增量 PPI | 2 | 4 | 4 | 3 | 3 | 5 | 暂停 |
| C05 无覆盖委任 OPE | 3 | 4 | 4 | 2 | 4 | 4 | 保留方法性种子 |
| C06 等义格式下的排名 | 2 | 3 | 4 | 3 | 2 | 5 | 停止原案 |
| C07 并发尾延迟加速归因 | 4 | 4 | 3 | 2 | 3 | 4 | 优先小闸门 |
| C08 稀疏交叉榜单排名 | 4 | 5 | 4 | 3 | 5 | 4 | 优先小闸门 |
| C09 成功轨迹的可约写入 | 2 | 4 | 3 | 2 | 3 | 5 | 暂停 |
| C10 局部验收与全局约束 | 3 | 4 | 4 | 2 | 3 | 5 | 保留合同优化种子 |

## C08 · 优先核验有界交互下的主动补格

- **直接近邻 1。** Stop Comparing LLM Agents Without Disclosing the Harness 已在相同的 SWE-bench Verified 100 子集做 3 个模型×3 个 harness，对 9 个模型对／harness 对观察到 6 个名次反转，给出模型主效应、harness 主效应和交互方差。榜单混淆和交叉设计本身已经得到直接验证。 [原文和受控网格表](https://openreview.net/pdf/8ee893eeebade004a09df53eef6d7ad289135999.pdf#page=7)
- **直接近邻 2。** Exgentic 已在统一协议中比较 Agent×Model×Benchmark，做同任务的统计分析和模型／脚手架方差分解，报告模型×agent 交互效应 5.0%。官方发布的 parquet 每行是 agent×model×benchmark，字段有 `agent`、`model`、`benchmark`、`benchmark_score`、`planned_sessions`、成功／完成计数，网页 SWE 子集为 100 题。已核实汇总表可用于补格单元测试，未核实可从公开发布取得同任务 ID、逐题通过和重复运行，发表论文做过配对检验不等于文件含配对数据。 [论文](https://arxiv.org/html/2602.22953v1) [公开结果字段](https://huggingface.co/datasets/open-agent-leaderboard/results) [运行框架](https://github.com/Exgentic/exgentic)
- **直接近邻 3。** Rethinking Verification in Agent Harnesses 已交叉比较 17 种设计、7 个前沿 coding 模型，并报告模型依赖的核验收益，在 Terminal-Bench 与 SWE-bench Verified 提供相当近的实验对照。它改变核验条件估计干预收益，C08 仍可针对缺格且不拟定真实交互的排名识别。 [原文](https://arxiv.org/abs/2610.34577)
- **方法近邻。** ICML 2021 Du 等从稀疏收益矩阵估计 α-rank，低秩假设下恢复博弈排序。C08 的目标可固定为给定 harness 目标分布加权的模型两两胜负，目标和交互约束不同，但必须比较低秩补全以及面向这个对比的 c-optimal／直接方差设计。只赢 A-optimal 容易把目标对齐本身误判为算法创新。 [ICML 原文](https://proceedings.mlr.press/v139/du21e.html)
- **数据闸门。** 先固定 SWE-bench Verified 仓库提交，取 `per_instance_details.json` 中的题级判定，逐个核实模型快照、推理设置、harness 版本、任务 ID 和 runner，校验分母与缺失。公开仓库确有逐实例评分、轨迹和执行产物。一条 11 月官方仓库 issue 已列出 53/60 个取 metadata 分数的条目有逐题文件、7 个缺档、2 个严重不一致，因此不能从 leaderboard 百分比反推格。首个 ≥2×3 真实网格限作配对数据闸门，仍须确认至少第二个独立网格和 ≥2 个待补格才能评估排序策略。BFCL prompt/FC 是接口模式对照，仅支持受控代理结论。 [评分仓库](https://github.com/SWE-bench/experiments/tree/main/evaluation/verified) [逐实例文件审计 issue](https://github.com/SWE-bench/experiments/issues/524) [BFCL 结果库](https://github.com/HuanzhiMao/BFCL-Result)
- **仅批准的小实验。** 2 小时 CPU，先公开锁定 harness 权重、模型对、全有界和训练集校准交互半径两种假设。给定名次对用 LP 求最窄可行区间；无交互时用设计矩阵秩，有界交互下以最坏排序区间缩减选补格。同预算比较随机桥、c-optimal、A-optimal、低秩与简单直接重测。预留目标任务族外验证，用同题 paired bootstrap。要求区间覆盖 ≥90% 且比目标对齐的最强基线减少 ≥20% 排序歧义，否则不推进；若凑不出真实网格，止于汇总格可识别性演示。有限预算下最坏排名后悔界或近似保证，才是 ICML 的候选贡献。

## C07 · 优先核验部分观察下的 p95 加速排序

- **直接近邻 1。** Harvard 11 月的 From Requests to Sessions 已经做同类组件加速反事实：工具延时减半估计 1.38× 加速，prefill 1.10×、decode 1.16×，同时量化工具批量调用和同步子代理 straggler。因此组件缩放、改善排序、追踪 straggler 都有重叠。论文报告只有 6.8% 会话调用子代理，子代理调用 66.8% 同步，通常单子代理，不能据此推断会有足够的明确并发 join。 [Harvard 原论文 §5](https://juncheng.seas.harvard.edu/publication/arxiv/agentWorkload.pdf) [研究组发布](https://systems.seas.harvard.edu/blog/agentic-traces-freeinference/)
- **直接近邻 2。** AgentSysBench 比较真实 workload 与受控多应用部署，已经证实 5/10 应用非 LLM 组件主导、不同资源瓶颈差 32×、瓶颈随部署或请求迁移。研究新增量需是 p95 决策在依赖和队列部分可见时仍能区分或明确拒判。 [AgentSysBench 原文](https://arxiv.org/abs/2608.15127)
- **直接近邻 3。** Coz 通过虚拟加速与进度点做性能因果剖析，已明确“慢处”与“加速收益”的区别，可用作有完整事件且可干预时的对照。Tail-Aware Scheduling 用真实软件工程轨迹和共享 LLM 执行器验证排队与 P95，包含现实 replay 及高争用时最高 3.50× 改善，但目标是在线释放次序，公开缺边下的资源加速排名仍可研究。Parrot 按语义变量依赖优化 LLM 工作流，也应比较固定关键路径。 [Coz](https://arxiv.org/abs/1608.03676) [Tail-Aware Scheduling 称量与实现](https://arxiv.org/html/2609.10964v1) [Parrot](https://www.usenix.org/conference/osdi24/presentation/lin-chaofan)
- **已核实的数据字段。** 12,002 会话、1,186,582 次 LLM 请求、1,213,347 工具调用，16 周。原始记录是每日 `jsonl.zst`，请求含 `step`、`turn_index`、`step_trigger`、`link_reason`、`start_ms`、`end_ms`、`ttft_ms`、`model`、匿名 `provider`、`tool_calls`。工具项有 `call_index`、`category`、`outcome`、`latency_ms`、嵌套 `subagent` 会话。数据卡明文定义 `latency_ms` 是到下一个 LLM request 的 gap，不能把同批工具各自的该字段当独立服务时间相加，也不能把 provider 请求余量当网络时间。已核字段表未给工具独立 start/end、网络／排队分解或显式 join，`link_reason` 解释前后连接，嵌套证明父子归属但不能自动证明何时被等候。会话全程另含用户空闲，主指标应定为 active turn p95。 [Harvard 数据卡字段及样本](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace) [官方 replay 仓库](https://github.com/HarvardMadSys/freeinference_agentic_trace)
- **仅批准的小实验。** 2 小时 CPU 从一周样本计数具有可论证同步 join 的会话，以 harness 和 user 分组，原提案 ≥100 和未缩放 p95 相对误差 ≤10% 保留；另在两个本机可控小 DAG 注入延时，比较仅使用显式约束与若干可列举补边的上下界和真实匀速干预。相同 20% 只施加于可识别资源，不对同一 gap 重复计时；按留出 harness 验证区间覆盖和相对静态关键路径的 ≥5% p95 选择收益。未达真实 join 闸门就停止生产因果结论；无完整队列信号时仅能发表为固定服务区间和受控图的反事实，不能推至生产多资源排队。

## C03 · 替补预检，重点是中间观察和写入约束

- **直接近邻 1。** ToolSandbox 原版已经用 milestone DAG 的任意拓扑序列匹配状态轨迹，支持状态增删改、来自前一里程碑工具轨迹的值依赖和数据库不变 guardrail。两个不相交实体的交换是已有机制能处理的情形，新的诊断必须量出动态中间读返回、失败前提或既有 guardrail 没声明的外部副作用。官方 README 描述本机运行完成后生成 `result_summary.json` 和每任务 `conversation.json`，此路径举例本身不确认 60 条公开成功轨迹。 [原论文](https://arxiv.org/abs/2408.04682) [评分实现与数据路径](https://github.com/apple-aiml-research/ToolSandbox)
- **直接近邻 2。** 11 月 CAREFUL-Bench 已在 BFCL 原执行模拟器通过状态差分推导 128 函数 effect、检查 surplus calls 和不要求的破坏性写入，11 个模型的排名相关 0.99 但头部扣 14 pp。普通副作用补罚和“终态遗漏动作”不足以立题。其关于 BFCL checker 的文字与冻结稿概括有张力，应以锁定版本的 BFCL checker 源码为准。 [CAREFUL-Bench 原文](https://arxiv.org/abs/2611.02978) [BFCL ICML 原论文](https://proceedings.mlr.press/v267/patil25a.html)
- **直接近邻 3。** 11 月 28 日 TAE-Bench 对 191 个任务用 evidence graph 描述事实、中间结果和所需状态，执行谓词跨序列识别；27 个模型自然轨迹用于论文分析。论文 release 明列 task packages、checkers、evidence graphs 和 execution environment，官方仓库结果段明确为汇总 CSV，未确认所有 5,157 个自然运行逐条公开。 [TAE-Bench 原文](https://arxiv.org/html/2611.38972v1) [公开数据](https://huggingface.co/datasets/SeerRay-Lab/TAE-Bench) [官方代码](https://github.com/SeerRay-Lab/TAE-Bench)
- **替补闸门。** 先锁对应 simulator、状态快照、动作／参数、返回值、task goal 和 guardrail，用两个域各 10 对验证：交换保持定义域、后继可观察状态及逐动作可见返回才等价。相同最终状态但中间读值不同只是最小反例，需再证明后续确实读取或使用差异。与完整 ToolSandbox、CAREFUL effect 以及 TAE 风格可执行谓词逐个比较。冻结稿要求 ≥15 条自然争议轨迹经双人独立复核，应继续保留；合成交换只用于验算。自然争议不足或已有基线同样能分辨则停止。

## 其余七题查新

- **C01。** Which Models Work Well Together 已从离线画像学习能力和共错去相关，用质量与互补组合选模型；When Does Combining Language Models Help 已给 co-failure 上界及质量匹配的共错比较；Opportunity Is Not Realizability 已区分 oracle 与部署收益、提供 selection-valid 区间和互补覆盖选池。家族留出加残差不是足够差异，且 BFCL 隐藏参考验证不能在真实部署中自动实现任一正确选择。若回收，须明确部署可获得的执行验收与其误收率。 [Teng 等](https://arxiv.org/abs/2609.38274) [Chen](https://arxiv.org/abs/2606.27288) [selection-valid routing](https://arxiv.org/abs/2608.08265)
- **C02。** MAST 已区分 information withholding 和 ignored other agent's input；SPLICE 2026 年 10 月已插入有来源的缺失事实，跟踪“接收但未用、使用但并非修正原因、下游吸收”的不同结果，并区分事实证据与错误答案传播。窄差异是结构编码×信息有无等长随机实验下，状态变更和事实使用误判的联合因果测量。60 条以每题四条件配对只适合估数量级；若全部是可控合成任务，独立论文证据偏弱。 [MAST](https://arxiv.org/abs/2503.13657) [SPLICE §1/§3](https://arxiv.org/html/2610.40186v1)
- **C04。** StratPPI 已对模型评估做分层，Active Statistical Inference 已按样本条件的预测不确定性决定标注，MultiPPI 在 ICLR 2026 明确估计任意均值线性组合、任意子集联合观察、非可加成本与协方差，直接覆盖双标、单标和不标的设计基础。唯一狭窄剩余是上下文条件的协方差在线漂移与几种 cost 模式的可证最优性，需先比较分层 MultiPPI。BFCL 仓库有逐题响应与评分，代理需重新从输出建语法特征并屏蔽原评分错误诊断；模拟标签成本和双标折扣不能冒充已计量真实人审成本。 [StratPPI](https://proceedings.neurips.cc/paper_files/paper/2024/hash/c9fcd02e6445c7dfbad6986abee53d0d-Abstract.html) [Active Statistical Inference](https://proceedings.mlr.press/v235/zrnic24a.html) [MultiPPI §2](https://arxiv.org/html/2603.27414v1)
- **C05。** Khan 等已做缺重叠时 Lipschitz 条件下的锐识别区间，Jiang–Li 已作序列 DR，Switchcraft 已用工具调用专用语义特征路由。接口签名只换距离函数会退回已有 Lipschitz OPE；若能用具体工具语义推导签名失配率对覆盖退化的外部可测试上界，可重启。BFCL 全格人工遮掩只能核准受控 contextual bandit，确定性日志的零概率位置无法通过权重识别，也不能用重叠区证明缺重叠区可迁移。 [ICML 无重叠 OPE](https://proceedings.mlr.press/v235/khan24b.html) [ICML 序列 DR](https://proceedings.mlr.press/v48/jiang16.html) [Switchcraft](https://arxiv.org/abs/2605.07112)
- **C06。** FormatSpread 已研究等义格式和稳健性；On the Robustness of Agentic Function Calling 已定位函数调用对输入扰动的敏感性；10 月 CIPR 更直接研究保持语义的动作改名和表示变更，持出扰动使微调模型准确率降近 25%。拆开 parser 和执行适合作附录方法检查，但需要真正的跨模型排序反转或保持定理支撑主稿。 [FormatSpread](https://arxiv.org/abs/2310.11324) [Agentic FC Robustness](https://aclanthology.org/2025.trustnlp-main.20/) [CIPR](https://arxiv.org/abs/2610.20576)
- **C09。** RedundancyBench §3 已精确定义从成功轨迹删一步保持其余固定且通过，则该步冗余，并做逐步级标注。TAE-Bench 和 CAREFUL-Bench 已度量成功轨迹的无效或超量工作；Agent Lightning 已有轨迹信用分配。唯一剩余是可信动态切片、重新执行后续并核对观察对训练迁移的增益，应把固定后续操作与重新生成策略在实验上区分；分别可删的两个步骤未必可同时删。须检查公开成功轨迹、初态及确定性执行器。 [RedundancyBench §3](https://arxiv.org/html/2605.29893v1) [TAE-Bench](https://arxiv.org/abs/2611.38972) [CAREFUL-Bench](https://arxiv.org/abs/2611.02978) [Agent Lightning](https://arxiv.org/abs/2508.03680)
- **C10。** Decentralized Observation Problems 已定义局部部分观察、中央或布尔融合的可识别边界；When Local Monitors Miss Compositional Harm 已在多 agent 场景证明在可见投影上不可区分则局部检测无解；Thinkingbox 有 507 个有状态业务约束任务、完整执行追踪机制与终态校验。最低差异是优化可传输字段的成本和泄露约束，并在非合成真实交付上证较手写合同更紧。最小区分字段在有限反例中可化为 hitting set，只有已知 PDDL 预算相加和两份构造工作流时理论门槛不足。 [Decentralized Observation Problems](https://skoge.folk.ntnu.no/prost/proceedings/cdc-ecc05/pdffiles/papers/1947.pdf) [局部监控不可区分性](https://arxiv.org/abs/2607.11751) [Thinkingbox](https://arxiv.org/abs/2608.19741) [PlanBench](https://arxiv.org/abs/2206.10498)

### C08 补充原始资料

- Han 和 Sun 的 ICML 2026 CTB workshop 已对 Terminal-Bench 2.0 的稀疏排行榜拟合加性 logit，并检验 OpenHands 与 Terminus 2 在 9 个模型上的异质交互。这比只做满网格的研究更接近 C08。C08 的剩余只限未知交互下、最小新增测量换取可认证排序。Terminal-Bench 2.0 的官方 Hugging Face submissions 有到 trial 层的公开产物，可优先与 SWE-bench 一起盘点；独立审核 issue 提醒 leaderboard 的纳入／剔除／重计分口径可能无法从原始产物完整复现，需固定原始 trial 数据和可解释分母。12 月 3 日新增题为 *Can Coding-Agent Leaderboards Tell Whether a Harness Advantage Is Model-Specific?* 的预印本应作为截至今日额外查重，未把它计入 11 月截点评分。 [Han–Sun 原稿](https://openreview.net/pdf/99eabc2ce65fd2871a253a0a57954c934ea9e6b0.pdf#page=2) [官方 submissions](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard) [官方仓库审计 issue](https://github.com/harbor-framework/terminal-bench-1/issues/1460) [12 月预印本](https://arxiv.org/abs/2612.00693)
