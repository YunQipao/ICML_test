# 第二批 D 组独立创新性核查

审查对象为 D 组最终快照 D01–D10。以下是查新、实验设计审查与手算，未运行 CPU 或 GPU 策略对照。沿首批口径，各维 1–5 分，**撞车风险高分表示原始近邻重合更大**。最小验证分评估是否可迅速证伪独立主张，完整实验分计入跨场景、代表性及外推限制。

| 编号 | 创新性 | 重要性 | 最小验证可行性 | 完整实验可行性 | ICML 适配性 | 撞车风险 | 决定及主要重合 |
|---|---:|---:|---:|---:|---:|---:|---|
| D01 观察顺序 | 3 | 4 | 5 | 4 | 4 | 4 | 只保留真实工具协议的全量单次决策中，位置与实际时间的正交检验。已有检索重排、异步证据和典范汇合。 |
| D02 进行中调用去重 | 3 | 4 | 5 | 3 | 3 | 4 | CPU 候补。缓存/共因 hedging 均成熟，剩同键迟到加入、独立复制与系统工作量的联合界。 |
| D03 共因故障隔离 | 2 | 4 | 5 | 3 | 2 | 4 | 搁置。主动探针与依赖图定位已成熟，AgentChaosBench 的故障输入适合局部复现实验。 |
| D04 预算遥测 | 3 | 4 | 4 | 2 | 4 | 4 | 有新站点真实可选字段时再进。主动诊断与事后取证成熟，合成字段和标签泄漏可使结果虚高。 |
| D05 冷 grammar 编译 | 2 | 4 | 4 | 3 | 3 | 4 | 条件晋级。默认引擎已部分分池，须碰到超出静态隔离的真实混部干扰，并证实可归因于 grammar。 |
| D06 动作级确定性 | 2 | 4 | 2 | 2 | 4 | 5 | 搁置。严格后端成本已被 Detent 压缩，CPU 扰动不能确定实际 GPU 漂移率。 |
| D07 外部配额预约 | 2 | 3 | 5 | 2 | 3 | 4 | 搁置。CP-SAT/TAO 加配额安全余量后才是强基线，轨迹缺真实共用额度关系。 |
| D08 证据分块 | 2 | 3 | 5 | 3 | 2 | 4 | 搁置。字段级启动是通用数据流手法，需证明常见证据结构及其在真实 Agent 中的占比。 |
| D09 反事实公平 | 2 | 4 | 4 | 2 | 4 | 5 | 不单独推进。Duru 已排除工具间隔，剩外部服务的政策相关性、部分辨识和审计，可并入 D10。 |
| D10 回放排序有效性 | 3 | 5 | 5 | 3 | 4 | 4 | 批准最小 CPU 证伪。近邻已指出单纯工具时长回放的限制，贡献收窄到调度决策误判率、可辨识界和真实执行对照。 |

D10 先做最小证伪，D01 和 D02 作为余下优先候选，D05 可先查默认引擎并测一个真实冷编译压力单元。原始近邻详审覆盖这四题。D10 先做的理由是验证平台上的决策风险可以跨策略量化。D01 的直接论文碰撞限制了独立方法稿空间。

## D10 回放排序有效性

- Gretz 等 §4.2 已从完整 OTel 输入/输出推断模型调用依赖，用消息匹配及时间回退构图，等待全部前驱后叠加录制延迟，支持 fan-out/fan-in。它执行模型并传播生成结果，重用录制工具观察。§4.3 衡量同次轨迹的工作量、调用序列和重复性。强基线应按此使用逻辑边和录制的相对等待。它的工作量保真度无权替代工具队列反事实排序。 [Gretz 等，§4.2](https://arxiv.org/html/2611.25905v1#S4.SS2)
- AgentReplay §3.1–3.2 从编排器记录真依赖，以独立控制项固定 token、逻辑 MoE 选路和工具时长。§3.2 **明确指出时长回放无法复现工具 CPU、I/O 竞争和负载相关时延，并已经建议联合优化场景关闭时长回放、执行真实工具**。D10 可贡献定量决策误差、校准和证明，不能声称首次发现局限或提出实跑解决方案。需要同一冻结语义工作、同一策略对、同一并发，录制等待、实时争用和可选模拟构成实验因子。 [AgentReplay，§3](https://arxiv.org/html/2609.32283v1#S3)
- 《Decoupling Readiness from Release》用前驱模型完成加工具 gap 计算下一轮 readiness，随后让调度器独立控制 release。其实证是 matched-work、closed-loop Agent 轨迹上的调度比较，适用于主张 D10 的模型部分已有强先例。抽样或固定工具 gap 并没有加入由共享工具排队引起的政策反馈。 [Decoupling Readiness from Release](https://arxiv.org/html/2609.10964v1)
- //TRACE 已用近似因果边在替代实际存储设备上执行真实 I/O，FAST'17 hfplayer 区分固定时间/尽早提交/依赖相对时间，并按实际父请求完成推进真实 I/O。HPC Replay with Feedback 进一步研究反馈模型是否改变原记录上的调度/等待解释。D10 跨系统层的一般性主张已经有成熟先例，保留 Agent 的两种可执行工具负载、同批策略排序误判率及其边界。 [//TRACE](https://www.usenix.org/conference/fast-07/trace-parallel-trace-replay-approximate-causal-events) [hfplayer，§3](https://www.usenix.org/system/files/conference/fast17/fast17-haghdoost.pdf) [Replay with Feedback](https://www.sciencedirect.com/science/article/pii/S0167739X24000219)
- TraceLab 的真实 Codex / Claude Code 时长可用于选择工具族及尾部压力档，Copilot 的官方追踪可支持呼叫间隙、到达、会话结构的体制，Azure 2023 支持单/多轮模型请求输入的负载形状校准。只观察基准政策数据，无法判断某个工具等待来自服务需求还是先前排队，也无法恢复改政策时的共享队列顺序。 [TraceLab](https://arxiv.org/abs/2606.30560) [Copilot 生产轨迹论文](https://arxiv.org/abs/2608.00101)

**辨识与判决。** 给 CPU 实跑记录 A（外生到达）、每级 enqueue/start/finish、池 ID、依赖边和执行策略。两种本地真实工具如固定快照上的 SQLite 查询与全文索引检索，通过隔离池/共享池、并发及到达做配对和随机交换执行顺序，以相同工作与种子冻结逻辑轨迹。记录 P95、均值、策略对符号、选择错误率及错误选择的延迟损失，并按工作负载/种子做配对区间。原稿手算可复核，A 先时完成 5/15，B 先时真实完成 12/14，复用旧相对等待则完成 6/13。它只证明存在性。可尝试证明：资源执行次序固定时，加入资源序列边的 max-plus 完成时误差由临界路径时延误差上界控制，两策略的回放差超过各自误差界之和才可保证排序。次序变化时给部分辨识或主动弃权，不能沿用固定次序的界。若秩反转只在人工饱和发生，或两种真实工具中相对回放均稳定选对，终止。CPU 本地闭环只证明被测 CPU 环境的因果关系。固定长度 trace 回放只证明该回放模型下的结果。GPU 实际服务的可迁移性须在 GPU 路径上对照。

## D01 全证据汇合后的响应顺序

- 《The Scheduler Is a Hidden Retriever》§2.2、§3.1 已跨模型和 QA 任务控制时间/顺序，设早释放、全到后释放和典范顺序/到达顺序处理。它的完整输入组是 canonical batch 或逐条到达更新 notes，并报告 first decision excess 小。CEA Batch 已在每个依赖子问题全到后以典范顺序一次交付，最后按域顺序合并。因此“确定性汇合”的机制已有。D01 仅剩满集统一屏障后，将交付时间和同一最终提示中的工具消费位置正交交叉的触发范围，须跨工具协议和实质决策。 [The Scheduler Is a Hidden Retriever，§2–4](https://arxiv.org/html/2610.26310v1)
- Stable-RAG 已证明同一 Top-5 文档排列可改变答案，即使金文档固定首位，并用多次排列推理缓解。D01 需显示 tool-role message、ID 绑定、多个工具彼此冲突或实际异步返回机制带来普通 RAG 排列不足以说明的新增效应。 [Stable-RAG](https://arxiv.org/abs/2601.02993)
- 《Conflicting Needles》在受控冲突上下文下考察内容位置等因素，工具证据冲突及位置交互只能是可验证诊断，需比较等上下文的文档角色、工具角色与真实工具协议。Action-Space Shaping 干预 schema 表示，保持动作空间；《How Consistent》测同条件重复时的行为噪声；《Auditing Action Settlement》测试共享快照上并发动作次序与结算语义，需固定只读工具内容和状态来分离。 [Conflicting Needles](https://aclanthology.org/2025.emnlp-main.1742/) [Action-Space Shaping](https://arxiv.org/abs/2609.34971) [How Consistent Are LLM Agents?](https://arxiv.org/abs/2605.28840) [Auditing Action Settlement](https://arxiv.org/abs/2610.01138)

**判决。** 到齐才放行，模型输入固定条件下的时延阴性对照，位置干预条件下的快慢交叉。校验 SDK 实际序列化的 role、tool_call_id 绑定、内容和快照一致，避免所谓排列导致协议非法。在真实 CPU 模型计算上出现跨模型和任务族至少 3pp 效应是杀题预筛，若同内容的 RAG 对照完全解释效应，结束普通顺序论文。公开轨迹只支撑频率可行性，不能给这个干预的因果效应。

## D02 进行中合并与预算化冗余

- TwinHash 管理带输入 key 与输出 fingerprint 的工具结果/KV/响应对象，确定性操作有已产生工具结果的缓存收益。AgentSysBench 利用生产查询冗余做工具结果缓存，证明现实中可出现重复键，但原始重复量与「在服务完成前到达」的有效可合并量不同。 [TwinHash](https://arxiv.org/abs/2611.09254) [AgentSysBench](https://arxiv.org/abs/2608.15127)
- The Tail at Scale 的延迟 hedging、跨副本取消与 tied requests 已涵盖多后端复制和节制额外工作。Gardner 的相关冗余模型及 Delta-probing 已给出共因相关性与服务器负载导致冗余反转/稳定性风险予以建模及检验。单独学习相关系数或按服务时间启动复制的原创空间有限。 [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) [Correlation in redundancy systems](https://kgardner.people.amherst.edu/papers/gardner_questa_100views.pdf) [Delta probing policies for redundancy](https://doi.org/10.1016/j.peva.2018.09.002)
- Go singleflight / Fastly 请求折叠的基本条件为同键共享正在执行的请求。还应加入「无条件合并+按年龄阈值全组共享 hedge」和「仅独立池且有动态负载 cap 的 hedge」；相对现稿只用单一固定延迟会误判效果。再把 Ask the Tool 的运行中进展信号作为服务剩余时间基线；如果有工具计数或阶段信号，生存分布的估计价值需再证明。 [singleflight](https://pkg.go.dev/golang.org/x/sync/singleflight) [Fastly 请求折叠](https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/) [Ask the Tool](https://arxiv.org/abs/2609.18849)

**判决。** 条件固定同租户/快照/内容，同时记录调用键、后端排队与服务开始、运行中进展、取消的真实工作。只读 CPU 工具真实同时执行才能台架验证尾延迟/工作量外部性，纯离散事件模拟只能阐明其假设下的阈值。若两个不同负载对上述组合基线无法在等资源或等尾延迟下超过 10%，终止。

## D05 结构化解码冷编译

- XGrammar-2 §4.1–4.3 已在 BFCL 动态多工具集合上研究跨请求编译复用和单线程掩码，实测 5090 上端到端 function calling；TagDispatch、Cross-Grammar Cache、JIT 直接削减冷工作。仍可能遗漏成簇的缓存失配及热请求跨租户影响。保持真实 BFCL schema 原语和跨语法缓存完整。 [XGrammar-2，§4](https://arxiv.org/html/2601.04426v4#S4)
- 当前 vLLM 官方源码文档已经展示异步编译 executor 与按条件启用的独立 fillmask executor，低并发可直接填 mask。TensorRT-LLM 已在 forward 与 CPU grammar compilation/advance、mask generation 间重叠。D05 原稿的「拆两队列」作为创新不成立，完整默认引擎和静态 CPU 绑定均为必测，并记录默认实现、是否准入及填掩码路径。 [vLLM StructuredOutputManager](https://docs.vllm.ai/en/stable/api/vllm/v1/structured_output/index.html) [TensorRT-LLM 原始实现说明](https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/blogs/tech_blog/blog12_Combining_Guided_Decoding_and_Speculative_Decoding.md)
- VelServe §II-D/II-F 与 §III-C 实测 GPU iteration 中，主机 stall 和 prefill 误差可使全批 decode 抖动，其在线 residual tail margin、短 prompt 优先和 disaggregated admission spacing 已覆盖通用 TBT 保护。在其框架里 stall 是未分解 residual。D05 的保留差异是结构化 grammar 冷编译引起具体主机资源干扰的鉴别，必要时对照通用 headroom 解决方案。无 GPU 验证时只汇报 CPU mask 关键路径等待和资源干扰。 [VelServe，§II–III](https://arxiv.org/html/2611.18392v1)

**判决。** 固定 token/输出语法/缓存热度和总 CPU 配额。比较真实冷编译争用、预暖编译、同等 CPU 压力以及单独提高 mask 负载，区分 compile、mask、序列化、一般 CPU 饱和。若默认引擎或固定分池达到策略效果，或两种可解释 schema 到达模型下没有可归因交叉干扰，取消 GPU。CPU 手写 FIFO 可当干预复现工具，不可宣称默认引擎存在该故障。

## D03、D04、D06–D09 的额外核查

- **D03**：AgentChaosBench 有五个真实应用、275 个经清洗对照/注入 trace，任务是从遥测辨识单运行类型及位置；Cordon 维护语义事务及效果边界。更直接的 Rish 等已通过结构化依赖图与主动信息探针缩短大系统定位，必须证明跨会话 Agent 工作流的调度和容量控制带来独有可量化增益。静态 bulkhead+分片 CUSUM 和主动探针都是最低基线。 [AgentChaosBench](https://arxiv.org/abs/2608.14680) [Cordon](https://arxiv.org/abs/2606.17573) [Rish 等，主动探针](https://users.ece.cmu.edu/~spertet/papers/rish2004_active_probing.pdf)
- **D04**：BLADE 已在可见证据中按依赖选择审计交接；Hindsight 实现事后按触发保存本机及相关节点遥测；Pivot Tracing 可动态部署跨组件因果 join 和选取数据。Rish 等的预算化主动诊断重合更直接。开放轨迹字段遮蔽只能测试「给定完整收集日志」的离线观测机制，线上需测字段生成成本和合法可决策时点。未见故障/站点的可辨识覆盖率才是目标。 [BLADE](https://arxiv.org/abs/2610.18780) [Hindsight](https://www.usenix.org/conference/nsdi23/presentation/zhang-lei) [Pivot Tracing](https://www.microsoft.com/en-us/research/publication/pivot-tracing-dynamic-causal-monitoring-for-distributed-systems-2/) [Rish 等](https://users.ece.cmu.edu/~spertet/papers/rish2004_active_probing.pdf)
- **D06**：Vosti 给 bitwise-equal logits 的规范和验证，Detent 已在多个多 GPU 系统接近 stock 速度，AgentReplay 显示相同 greedy 设置下实际行动流程仍可分岔。CPU 上 AST 等价和人为 logit 扰动可建立上限/反例的逻辑，无力估计目标 GPU/引擎自然漂移和部署收益。缺兼容的严格后端即停。 [Vosti](https://arxiv.org/abs/2609.38981) [Detent](https://arxiv.org/abs/2611.10611) [AgentReplay](https://arxiv.org/abs/2609.32283)
- **D07**：滚动 CP-SAT 已建 RPM/TPM、任务先后、并发和预算，且本文报告不重规划在其模拟中反而更快。TAO 已做工具就绪预测及带容量的联合选择，Hidden Retriever 也直接讨论多个分支争用限额的完成顺序效应。联合分位与固定 slack 做同一 CP-SAT 对照，公开日志缺共享池映射时仅能声明合成/本地发生器结果。 [Rolling-Horizon CP-SAT](https://arxiv.org/abs/2611.40366) [TAO](https://arxiv.org/abs/2610.37230) [Hidden Retriever](https://arxiv.org/abs/2610.26310)
- **D08**：What Must LLM Agents Communicate 已研究信息充分性/过滤/消费，E2-Explainer 学可去除的通信边；Naiad 早有通过数据流上粒度更细的进度信号/通知减少全局同步的机制。在 CPU CSV 流水线仅测到 P95 改善，是这一执行结构的局部工程观察。 [What Must LLM Agents Communicate?](https://arxiv.org/abs/2611.33318) [E2-Explainer](https://arxiv.org/abs/2608.12921) [Naiad](https://www.microsoft.com/en-us/research/publication/naiad-a-timely-dataflow-system-2/)
- **D09**：Duru §3.1 令活跃区间 I_j 排除工具执行间隙，明确计入 queue+shared，且用时变的 fair share 对理想独占比较。仅将总 slowdown 改为活跃归一化会重做 Duru。FairInference 给 token 生成独占基准的加性差值，VTC 给 token 资源差界。剩余可检验点是本地控制改变外部等待时，工具服务和排队的反事实是否可识别、最差租户排名何时翻转。实际 Duru 活跃版是必需对照，原稿 90s 例子可保留来说明传统总 slowdown，不能作为针对 Duru 的反例。 [Duru，§3](https://arxiv.org/html/2611.23558v1#S3) [FairInference](https://arxiv.org/abs/2609.18112) [VTC](https://arxiv.org/abs/2401.00588)

已有 **2026-06-06 Copilot 样本与两支 Azure 2023 官方轨迹**，可用于导入核验、按声明字段描述到达/会话/token/工具间隔、初步选择负载档位。不能单凭它们观察未执行策略下的工具返回、策略排序、公平 oracle、真实工具 CPU 竞争、隐瞒字段的采集成本或 GPU kernel 漂移。只有在真实工具接收同一逻辑需求并由不同策略分别执行时才产生台架反事实对照，结论仍受所选工具、池映射与系统实现限定。
