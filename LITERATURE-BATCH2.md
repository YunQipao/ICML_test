# 第 2 批独立文献检索｜2026-12-03

**优先方向**

用公开 agent DAG 回放时，扁平化请求到达时序是否会改变单 GPU 调度器的选择？11 月已有强近邻分别覆盖尾部预算、依赖感知重放和 cache cliff。可区分的贡献是配对操纵一种时序结构，测量评估协议是否给出不同的调度选择，并用真实 GPU 验证。多 agent 方向优先试局部通过与联合通过的差距。下文是文献与制品核对，实验尚未运行。

## 11 月最接近工作的边界

- **VelServe，11/13**。混合 prefill/decode 时按迭代耗时尾部分配余量，等待队列按最短未缓存 prefill 排序。Appendix J 已启用 prefix cache，在 Mooncake agent trace 上和 SGLang-CA 等比较，也在多轮合成负载报告尾延迟。单卡实测是 H100。Appendix C 承诺发布完整实现和结果，目前未核实可下载仓库。单做 cache-aware chunking 或在 agent trace 报 goodput 容易撞车。[论文与附录](https://arxiv.org/html/2611.18392v1)
- **Gretz 等，11/19**。已有依赖感知 OTel DAG 重放、可调分支的合成生成、10,056 sessions/241,674 LLM calls。已量化重放对 token load 的保真度、重放与 live/synthetic 的代码覆盖互补，以及真实采集与公有 traces 的容量差异。主要还可追的是同一批资产下调度器选择对特定时序破坏的敏感性。[论文](https://arxiv.org/html/2611.25905v1) · [公开数据](https://huggingface.co/datasets/Exgentic/agent-llm-traces-v2/tree/main/data/train) · [重放工具](https://github.com/kubernetes-sigs/inference-perf/blob/main/docs/otel_trace_replay.md)
- **Basin，11/2 版本**。已构造 session/cache 正反馈、缓存压力阈值和迟滞，提出 session priority、分层借用与 admission。靠新增 session-aware admission 立项重复度高。**Reducing Batch Makespan，11/12** 已联合调 agent admission、环境并发和 prefix-aware inference 调度。**AgentReplay，9 月** 已说明 tool gap、token 身份及 MoE 路由会影响 serving 对照，并比较 token-wise 与 length-wise。优先避开通用 replay 工具和通用 cache policy。[Basin](https://arxiv.org/abs/2611.02543) · [Makespan](https://arxiv.org/abs/2611.16661) · [AgentReplay](https://arxiv.org/abs/2609.32283)
- **ParallACT，10/30 提交**。155 个互补/矛盾双任务，已比较给单 agent 两规范的 oracle、顺序/并行、可见性、沟通和合并。数据有分别的测试及联合/集成测试。**When the Plan Changes，11 月** 已展示通知收到、计划采用、保留约束及最终完成的区别，还对 held-out 情形测试了执行 guard。提案若复做“互相沟通能否帮助”或“ack 是否等于执行”，应停止。[ParallACT 论文](https://arxiv.org/abs/2611.00314) · [代码/数据](https://github.com/rm206/ParallACT_data_and_code) · [Strategic World](https://arxiv.org/html/2611.10011v1)

## 三个可快速验证的细题

### 1. 时序保持是否左右调度器排名（优先）

CPU 先从 Exgentic 选约 200 个带可辨依赖的完整 sessions，覆盖至少两个任务域，按 task/session 分开发与持出。Exgentic 的图由消息、输出匹配和时间回退推断，未直接标注 agent 层级。先用原轨迹固化图，对工具、fork/join 与用户停顿做分层抽样核对，主要结论限制在内容支持的边。重放 A 按原 DAG 和边等待，B 在同 harness、边类型和长度桶内置换等待值，保持 DAG、每类边等待的边际分布、session 首次到达、每请求内容与长度不变。逐次置换并检查相关性实际下降。在线事件由父节点结束再加边等待触发，避免提前释放。压力不足单独报告。对比强固定 chunk 的 decode-first/FCFS、按 uncached 长度排队的 SPF、按公开式实现的 VelServe 式尾部余量；后者是近似对照，Medha 是其论文在 Mixed 的最强已报对照。调参仅用开发 traces。先关闭 APC，再开启真实 block-cache 单独归因。SPF 在关闭 APC 时依据完整输入长度，开启时使用可见的未缓存长度。主要读数是预先定 SLO 的请求/s、逐请求 P99 TBT 与 session 完成尾部，配对估计“调度方法 × 时序”交互，保留 timeout。

CPU 门槛是严格配对下持出组至少两个负载区间有同向差异，或一次有实际用途的误选（候选调度器优劣反转且配对 bootstrap CI 排除零）。负对照将所有边等待设为常数并重新置换。CPU 的时间模型只做筛选。通过后在单 A100 40GB 跑同一 Dense GQA 模型（Qwen3-4B/8B，按可容纳上下文选择），用固定输出 token IDs 的重放或服务端强制长度/一致 token 路径来隔离 GPU 执行变化。能做请求级回放、还没做到按 workflow 结束触发时，仅声称 open-loop 结论。FreeInference 可验证自然的 burst/恢复比例。Copilot 生产元数据可检验锚点，缺少原文 token 路径和端到端任务结果，无法支持相同粒度的反事实。

### 2. 硬合约能否改善局部正确的组合失败

从 ParallACT 中分层选 24 个 **complementary** 实例，优先 Python、已有模型补丁和合并产物；先检查仓库是否发布 `run_outputs`，README 的路径示例只说明 runner 的输出位置。固定 A/B 补丁，不需要模型重跑先测两个局部测试与联合测试，再比较同仓库基线的 Git merge 与联合测试驱动的修补、同 1 次修补预算的“跨补丁生产/消费接口检查后只给最小证据”。若制品只有 gold 或重建指令，CPU 仅做结构普查和阳性/阴性对照，禁止用 gold 当模型输出。主要读数为两侧各自通过时联合失败比例，以及误判定位会否浪费唯一修补；报告接口检查耗时，按 repo 留出。已有 gold reconciliation 和给两规范的单 agent 是上界。若普通联合失败输出已提供同等信号，或分层 held-out 几乎没有富集，停。这个问题属于**事后组合诊断**，比运行时并行多 agent 更便宜。

### 3. 事后冗余标签能否用于行动前门控（备用）

RedundancyBench 的 200 条成功轨迹有步骤级重复、异常等标注。先在 Retail/Telecom 的无副作用读取中给同一规则或本地 4B judge 分别提供截止提议动作的前缀以及作者的 all-to-all 全轨迹判断。对照规范化 exact-repeat、依赖失效（自上次同读以来有写入/用户更改则保留）、始终执行；按 task 分组，报告“可省调用比例—误删必要步骤”的曲线。作者全轨迹标签只适用第一阶段代理端点。若前缀在 ≥95% 冗余预测精度时有实际覆盖，再用 τ²-bench 仿真环境的固定用户/任务和唯一工具代理，对同一前缀做工具真实执行 vs 状态版本一致时复用前次结果并继续生成，验证终态/政策得分。只测虚拟读取工具，限制同一个业务时点和状态的缓存范围。若规则已经接近上界或标签错把有用重查当冗余，停在测量结果。

## 直接原始工作与制品入口

| 工作 | 对本批的约束或用途 | 公开入口 |
| --- | --- | --- |
| VelServe，2026-11 | 最强同卡线上方向，需复刻尾部余量，Appendix J 已做 agent trace | [论文/可下载 PDF](https://arxiv.org/abs/2611.18392) |
| Basin，2026-11 | 多轮 session cache 压力、迟滞与 admission | [论文/可下载 PDF](https://arxiv.org/abs/2611.02543) |
| Validation-driven Deployment，2026-11 | DAG 级回放及真实 workload | [论文](https://arxiv.org/abs/2611.25905) · [Parquet，首分片 2.28 MB](https://huggingface.co/datasets/Exgentic/agent-llm-traces-v2/blob/main/data/train/0000.parquet) · [Graph replay](https://github.com/kubernetes-sigs/inference-perf/blob/main/docs/otel_trace_replay.md) |
| AgentReplay，2026-09 | 明确打断默认 length-wise replay 的架构条件 | [论文/技术细节](https://arxiv.org/html/2609.32283v1) |
| Efficient Multi-round LLM Inference over Disaggregated Serving，ICML 2026 | AMPD，多轮和 prefill-decode 分离近邻 | [PMLR 与 PDF](https://proceedings.mlr.press/v306/he26r.html) |
| Sarathi-Serve，OSDI 2024 | 固定 chunk 和 decode-first 的公开强基线 | [论文](https://arxiv.org/abs/2403.02310) · [实现](https://github.com/microsoft/sarathi-serve) |
| Vidur，MLSys 2024 | CPU 事件模拟底座，时序注入需补，GPU 预测需校准 | [论文](https://arxiv.org/abs/2405.05465) · [模拟器](https://github.com/microsoft/vidur) |
| ServeGen，NSDI 2026 | 生产 workload 特性与生成器，用作开放环控制 | [USENIX](https://www.usenix.org/conference/nsdi26/presentation/xiang-servegen) · [生成器](https://github.com/alibaba/ServeGen) |
| From Requests to Sessions，2026 公开稿 | 来自真人使用的 session/step/tool 时间线，分周 parquet | [稿件](https://data.freeinference.org/pdf/paper/from-requests-to-sessions) · [数据](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/main/release) · [复现](https://github.com/HarvardMadSys/freeinference_agentic_trace) |
| Agentic Coding in the Wild，2026 | GitHub Copilot 生产元数据对照，七个逐日分片 | [论文](https://arxiv.org/abs/2608.00101) · [GitHub release](https://github.com/Azure/AzurePublicDataset/releases/tag/ghcp-coding-agent-2026) |
| RADAR，ICML 2026 | Query-adaptive 拓扑与通信冗余，约束泛化的减少消息主张 | [PMLR](https://proceedings.mlr.press/v306/zhang26ji.html) · [代码/数据](https://github.com/cszhangzhen/RADAR) |
| ParallACT，2026-10-30 | 两侧局部通过与联合通过，以及修补对照 | [论文](https://arxiv.org/abs/2611.00314) · [数据/runner](https://github.com/rm206/ParallACT_data_and_code) |
| Capable language models can outgrow the benefits of collaboration，Nature Machine Intelligence 2026 | 260 个配置，同预算强单 agent 对照 | [论文](https://www.nature.com/articles/s42256-026-01268-y) · [代码与 Source Data](https://github.com/ybkim95/agent-scaling/releases/tag/v2.2.3) |
| RedundancyBench，2026 | 200 成功轨迹和步骤标签，官方三种 LLM judge 方式 | [论文](https://arxiv.org/abs/2605.29893) · [数据/脚本](https://github.com/hu-my/RedundancyBench) · [τ² 环境](https://github.com/sierra-research/tau2-bench) |
| TraceElephant，ACL 2026 | 更完整的决策上下文与可复现环境，备用归因数据 | [论文](https://arxiv.org/abs/2604.22708) · [数据](https://huggingface.co/datasets/TraceElephant/TraceElephant) · [代码](https://github.com/TraceElephant/TraceElephant) |

## 公开报告已经回答的问题

VelServe 已回答“可否按迭代尾部动态留余量，并按未缓存长度排队”“在 Mooncake agent trace 上还能否改善”。Gretz 等已回答“DAG 重放是否比重跑更稳定地复现每 session token load”“live / replay / synthetic 会走同一批 serving 路径吗”。AgentReplay 已回答“仅重放长度时，prefix reuse / MoE routing 是否可能失真”。Basin 已回答“在其负载和拓扑下，agent cache 压力有没有迟滞及可缓解的 admission 耦合”。Copilot、FreeInference 已公开回答部分生产 session 分布、长度、时间和缓存行为。ParallACT 已回答“并行 agent 的局部工作能否顺利组成联合工作”“只告诉 agent 对方存在或开放沟通可到什么水平”。RADAR 已回答其基准上能否通过生成拓扑减少通信开销。RedundancyBench 已比较 all-to-all、window-to-one、one-to-one 的事后判断。以上检索尚未发现同一批 workflow 在保留内容、DAG、起始时刻和边际分布条件下，对**打破等待结构导致的调度选择误差**做配对估计的报告。
