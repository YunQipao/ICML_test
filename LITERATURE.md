# LLM Agent 可靠性、工具故障和预算控制文献地图

检索截至 2026-12-03。目标是在 CPU 上先验伪，后续仅在必要时用一张 40 GB A100 和不超过 24 GPU 小时补最小闭环。研究对象限于合成的零售、客服、预订和通用函数环境。表中数字均为作者报告，本文献调研未复跑论文实验。文中“缺口”是针对已查论文和数据的可检验推断。

## 结论

优先做**工具调用故障后，用同任务重复轨迹检验提前停止或继续的价值**。问题足够窄，可以先用 Sierra 四次重复试验，在工具错误发生后比较固定预算和轻量监控器，按任务聚类估计漏掉的成功和节省的实际观测步数。先回答任务内可预测性和样本支持的范围。若故障太少或只有任务难度信号，停止训练预测器，转向评分审计与预算结论稳定性，或者证明日志对替代恢复动作价值的识别区间太宽。普通 Agent 失败预测或通用 early stop 与 2026 年工作高度重合。

## 可下载的轨迹与验证入口

| 来源 | 精确入口 | 适用范围和数据检查 |
|---|---|---|
| Sierra τ²-bench 作者原始重复试验 | [final 目录](https://github.com/sierra-research/tau2-bench/tree/main/data/tau2/results/final)；[GPT-4.1-mini telecom，4 trials，raw JSON](https://raw.githubusercontent.com/sierra-research/tau2-bench/main/data/tau2/results/final/gpt-4.1-mini-2025-04-14_telecom_base_gpt-4.1-2025-04-14_4trials.json)；[GPT-4.1 retail，4 trials，raw JSON](https://raw.githubusercontent.com/sierra-research/tau2-bench/main/data/tau2/results/final/gpt-4.1-2025-04-14_retail_default_gpt-4.1-2025-04-14_4trials.json) | 两份文件已由 GitHub 连接器读取片段，确认各有 4 次试验，最高 200 步、10 次错误。telecom 文件片段包括任务 ID、初始动作、终态 `ENV_ASSERTION`。四次环境采样支持任务内比较。整文件未解析，实际故障覆盖量须先检查。 |
| AgentSuite τ²-bench | [文件和下载命令，9.55 MB](https://huggingface.co/datasets/AgentSuite/tau2-bench-trajectories/blob/main/gpt-4.1-mini.jsonl)；[JSONL 直链](https://huggingface.co/datasets/AgentSuite/tau2-bench-trajectories/resolve/main/gpt-4.1-mini.jsonl) | 下载页确实公开。多模型的外部验证来源；先检查同一模型任务重复次数以及用户模拟器和评分字段。 |
| AgentSuite ACEBench | [文件和下载命令，1.78 MB](https://huggingface.co/datasets/AgentSuite/ACEBench-trajectories/blob/main/gpt-4.1-nano.jsonl)；[JSONL 直链](https://huggingface.co/datasets/AgentSuite/ACEBench-trajectories/resolve/main/gpt-4.1-nano.jsonl) | 下载页确实公开。可以做调用、澄清及拒绝类别审计。先检查配置和字段，勿把单轮结果视为故障恢复轨迹。 |
| AgentSuite BFCL 和 τ-bench | [BFCL 目录](https://huggingface.co/datasets/AgentSuite/BFCL-trajectories/tree/main)；[BFCL GPT-4.1-mini JSONL](https://huggingface.co/datasets/AgentSuite/BFCL-trajectories/resolve/main/gpt-4.1-mini.jsonl)；[τ-bench 目录](https://huggingface.co/datasets/AgentSuite/tau-bench-trajectories/tree/main)；[τ-bench GPT-4.1-mini JSONL](https://huggingface.co/datasets/AgentSuite/tau-bench-trajectories/resolve/main/gpt-4.1-mini.jsonl) | 目录明确列有相应文件。无模型 logprob 时只对日志中可观测特征估计风险。BFCL 和 τ-bench 可分别查决策错误与工作流结局，分开汇报口径。 |
| AgentSuite COBA 和看板 | [公开轨迹下载脚本](https://github.com/Agent-Suite/AgentSuite/blob/main/pipeline/src/download_model_trajectory.py)；[审计数据与说明](https://github.com/Agent-Suite/AgentSuite/tree/main/pipeline)；[轨迹提交格式](https://github.com/Agent-Suite/AgentSuite/tree/main/leaderboard) | 已读脚本，确认八个 benchmark 的 HF repo 映射。比较前先查原始/审计版本的任务 ID 和审计标记能否联结。 |
| BAGEN 预算轨迹及 StreamStop 前缀动作标签 | [BAGEN 数据](https://huggingface.co/datasets/MLL-Lab/BAGEN)；[BAGEN 下载和解析代码](https://github.com/mll-lab-nu/BAGEN)；[StreamStop 文件和 manifest](https://huggingface.co/datasets/jh2525/StreamStop/tree/main)；[StreamStop manifest 直链](https://huggingface.co/datasets/jh2525/StreamStop/resolve/main/manifest.json) | 发布方的数据入口确实存在。StreamStop 按 WebShop/ScienceWorld 和模型分目录，固定每次决策的环境上下文再提供前缀动作标签，可以检验一个前缀能否预测下一动作。Sierra 的故障后停机研究可用作外部类别或机制对照。 |
| ToolBench-X | [HF 数据卡](https://huggingface.co/datasets/Foreverskyou/ToolBench-X)；[作者仓库](https://github.com/Foreverskyou/ToolBench-X) | 已有公开 benchmark、故障环境和标签入口。未在仓库主页确认逐步作者 rollouts 下载，首轮只把它作为故障环境或标注规则来源。 |
| When2Call | [NVIDIA 数据](https://huggingface.co/datasets/nvidia/When2Call)；[脚本](https://github.com/NVIDIA/When2Call) | 多选决策样例与标签，覆盖调用、澄清及不可答，可做离线判别外部测试。数据标签本身无法验证澄清后的成功和成本。 |
| BFCL 发布方 | [官方评估器、格式和结果目录说明](https://github.com/ShishirPatil/gorilla/tree/main/berkeley-function-call-leaderboard)；[官方看板](https://gorilla.cs.berkeley.edu/leaderboard.html) | 能从保存的调用输出重评分。先固定 V3/V4、子集和 evaluator commit，保存实际交集。 |

## 五个可直接证伪的问题

| 问题 | 文献已确定与可检验缺口 | 强基线、数据和止损 |
|---|---|---|
| 1. 观察到工具错误后，前缀能否预测**同任务**本次运行终将失败？ | Disentangling Task Difficulty 已建立任务难度混淆；AgentNoiseBench 和 ToolBench-X 已证明故障重要。待证：在同模型、同任务、同预算、同错误类别中，恢复信号能否为停机提供额外价值。 | Sierra 四次重复。固定步数/调用次数，第一错误触发，连续重复同工具触发，交叉拟合任务难度和前缀逻辑回归，适用时对照 GainCtrl。比较任务内 AUC 与固定成功损失下的调用节省。若错误信号只有任务差异或混合成功/失败组不足，作负结果诊断。 |
| 2. 评分审计会改变故障条件下的预算曲线和最优阈值吗？ | AgentSuite 已证明基准瑕疵会改排名。待证：将审计标签用于同轨迹重分时，低预算停止器的秩序、错误成本和最优阈值是否特别敏感。 | 原评分、审计过滤、成对可重评分子集、与保留规模相同的随机删样、任务/故障分层；至少给出两个预算及两种评分口径。若无法可靠连接审计与轨迹 ID，降为原始结果定义和基础设施异常两种评分口径。 |
| 3. 只看到旧策略动作时，替代恢复动作价值有多不可识别？ | Verified Tool Calls、IEEE MCR 和 VoS 已报告验证后重试、分类恢复和主动干预。待证：现成日志有多少相同故障前缀的替代动作支持，何时连恢复策略的排序也无法确定。 | 观察到的简单重试/读取/停止策略；对日志外分支给最坏/最好边界。仅在记录动作概率或预先声明条件独立与重叠后使用 IPS/DR；离散仿真可做小规模 CPU 闭环。界过宽是数据结论；避免把成功轨迹前缀换成未发生的恢复然后沿用原结局。 |
| 4. 已观察调用出错的情况下，拒绝、澄清与尝试的阈值能跨工具接口迁移吗？ | When2Call 已有三类决策；Ye 等已做函数调用置信度和风险覆盖，Switchcraft 已做成本路由；SchemaShield-Lite 已用等义改写和结构化修复。待证：按未见工具/领域分组，接口改动与澄清的交互是否导致有方向的误判。 | BFCL/When2Call/ACEBench 重叠可见特征；同风险上的始终调用、仅拒绝、置信阈值、在可用时的 AST 聚类和结构化修复。仅通过日志可以比较已记录行为或重评分，标签改写无法回答新政策输出。只在需要时安排小模型推理。 |
| 5. 固定预算内，紧缩应针对工具响应、重复恢复还是工具菜单？ | Agent-Omit、ParaTool、State-Path、LLMCompiler 和 Agent JIT 已提供省上下文或缩短关键路径方法。待证：首次故障以后观测是否更有价值，以及同 token/步数预算时简单保留最近错误是否改善成功/成本曲线。 | CPU 由日志做删减候选、损失代理、关键路径重放和时长敏感性。对比 last-k、固定工具菜单、错误保留、名义长度相同的随机保留；最终成功效果须用新闭环判断。若无每步 token/时长，先报告调用/步数及统一 tokenizer 的估计，两者都须注明。 |

CPU 实验共同口径：训练/验证/测试按任务或接口家族切分，重复试验始终同组。报告成功率、首次观测错误时间、错误发生后资源消耗、误停原会成功的任务比例，以及成对聚类 bootstrap 区间。对不同工具错误先做抽样核对，将消息中的用户/模型文字与结构化工具失败字段分开。精确 token 仅使用日志明确记录的计数，墙钟缺失时报告步数或工具调用数。短路后的任务终态只有在每步奖励或已完成动作可见时直接识别；否则明确计算“把提前结束计失败”的策略结果或界。支持分支缺失时，CPU 回放适合描述和证伪。

## 29 篇原始论文

数字为论文或作者页面所报。方法论文的实验结果适用于其模型、任务和执行环境。每行末尾注明入口及本文判断的局限。

| # | 原始论文与出处 | 问题、方法、设置及作者结论 | 公开工件与局限 |
|---|---|---|---|
| 1 | Kim 等，An LLM Compiler for Parallel Function Calling，ICML 2024 | 规划工具 DAG，异步执行无依赖调用；对 ReAct，作者报告最高 3.7× 延迟加速、6.7× 成本节省，准确率最高约增 9%。 | 依赖能正确前置预测，不衡量故障后选择价值。[论文](https://proceedings.mlr.press/v235/kim24y.html) [代码](https://github.com/SqueezeAILab/LLMCompiler) |
| 2 | Du 等，AnyTool，ICML 2024 | GPT-4 支持的分层 API 查找和自反思控制，在大规模 ToolBench 系列环境评估；证明层级组织对工具探索有用。 | 远程模型与工具服务依赖，未确认官方独立代码仓库；其层级选择可作候选菜单对照。[论文](https://proceedings.mlr.press/v235/du24h.html) |
| 3 | Patil 等，Berkeley Function Calling Leaderboard，ICML 2025 | 单轮、社区征集、多轮和 Agent 任务，包含 AST 评分及可执行项。发现单轮表现与长期交互、动态决策及记忆能力不同。 | AST 对未知等价成功方式、真实故障和闭环成本的覆盖有限；版本需固定。[论文](https://proceedings.mlr.press/v267/patil25a.html) [代码与数据](https://github.com/ShishirPatil/gorilla/tree/main/berkeley-function-call-leaderboard) |
| 4 | Park 等，Flexible and Efficient Grammar-Constrained Decoding，ICML 2025 | 预处理语法和词表兼容性，动态约束掩码；实验聚焦结构化解码效率与支持的语法。 | 限制结构错误，本身不给出真实意图、正确参数或恢复策略；本文未逐项验证实现可运行性。[论文](https://proceedings.mlr.press/v267/park25l.html) [预印本](https://arxiv.org/abs/2502.05111) |
| 5 | Qin 等，ToolLLM，ICLR 2024 | ToolBench 整合 16,464 个 REST API，搭配数据构造、工具检索、搜索式执行和评估；作者报告工具监督训练可改善开源模型调用。 | 在线 API 会改版且可能需密钥；CPU 优先选择本地模拟版和固定工件。[会议 PDF](https://proceedings.iclr.cc/paper_files/paper/2024/file/28e50ee5b72e90b50e7196fde8ea260e-Paper-Conference.pdf) [代码、模型和数据](https://github.com/OpenBMB/ToolBench) |
| 6 | Guo 等，StableToolBench，Findings of ACL 2024 | 使用工具响应缓存和模拟 API 服务稳定 ToolBench，比较模型调用结果；作者展示稳定性改善。 | 模拟输出的真实程度和 LLM 评判限制故障结论。[论文](https://aclanthology.org/2024.findings-acl.664/) [代码](https://github.com/THUNLP-MT/StableToolBench) |
| 7 | Lu 等，ToolSandbox，Findings of NAACL 2025 | 有状态交互、用户模拟器和里程碑匹配；难例涉及澄清、保持状态和隐式工具依赖。 | 匹配函数与模拟用户影响结果。仓库说明提供示例评估文件，本文未核定每个原论文模型是否公开完整轨迹。[论文](https://aclanthology.org/2025.findings-naacl.65/) [代码](https://github.com/apple/ToolSandbox) |
| 8 | Yao 等，τ-bench，ICLR 2025 | 零售和航空中以模拟用户、多轮工具和终态数据库评估，使用 pass^k 衡量重复可靠性；作者报告同一任务重复运行的一致性显著逊于单次成功率。 | 同任务不同试验是重复采样；不能代替同状态下的随机恢复分支。[论文](https://proceedings.iclr.cc/paper_files/paper/2025/hash/1b126cc38b8638e07bef37e7b2bb72bf-Abstract-Conference.html) [AgentSuite 轨迹](https://huggingface.co/datasets/AgentSuite/tau-bench-trajectories) |
| 9 | Barres 等，τ²-Bench，ICML 2026 | 在 telecom 中引入用户和 Agent 都能操作的共享状态，以双控制和更多实验变体展示协作难度。 | 用户模拟器和自然语言断言可能改变结果；固定版本及配置。[正式论文](https://proceedings.mlr.press/v306/barres26a.html) [作者代码和数据](https://github.com/sierra-research/tau2-bench) |
| 10 | Ross 等，When2Call，NAACL 2025 | 以调用、请求信息及不可答决策评价工具使用；作者构造多选评价及偏好训练数据。 | 离线多选不量化真实用户回复的成本/收益。[论文](https://aclanthology.org/2025.naacl-long.174/) [代码和数据](https://github.com/NVIDIA/When2Call) |
| 11 | Wang 等，AgentNoiseBench，ICML 2026 | 在现有 agent benchmark 注入可控用户/工具噪声并保留可解性；不同规模模型下观察到对噪声敏感。 | 评估扰动效应。作者在会议稿中链接代码，仓库明确给出生成轨迹的运行输出目录，本文未确认逐模型原轨迹直接下载。[论文](https://proceedings.mlr.press/v306/wang26ab.html) [代码](https://github.com/keven-cyber/agentnoisebench) |
| 12 | Suh 等，AgentSuite，ICML 2026 | COBA 在用户、环境、ground truth 和评估器四层审计；六套 benchmark 与专家对齐 F1 0.791–0.874，并发现可改动评价结果的瑕疵。 | 审计标签不直接衡量换政策的收益；代码与多模型逐轨迹公开。[论文](https://proceedings.mlr.press/v306/suh26a.html) [代码](https://github.com/Agent-Suite/AgentSuite) [轨迹](https://huggingface.co/AgentSuite) |
| 13 | Ning 等，Agent-Omit，ICML 2026 | 学习按步骤省略思考和工具观测，报告折中上下文使用和任务表现。 | 训练过的省略模型有较高复现成本；CPU 只能描绘删减和代理结果。[论文](https://proceedings.mlr.press/v306/ning26a.html) [代码、数据](https://github.com/usail-hkust/Agent-Omit) |
| 14 | Winston 等，Agent JIT Compilation，ICML 2026 | 受工具契约验证的代码计划及基于时延的调度；五种应用，JIT-Planner 对 Browser-Use 报告 10.4× 和准确率高 28%，JIT-Scheduler 对 OpenAI CUA 为 2.4× 和高 9%。 | Web 环境和对照架构不同，不能将其倍数外推到本任务。[论文](https://proceedings.mlr.press/v306/winston26b.html) [项目与工件](https://agent-jit-compilation.github.io/) |
| 15 | Yu 等，ParaTool，ICML 2026 | 把工具表示从上下文移入参数；StableToolBench、BFCL，论文称较强 ICL 基线准确、开销更小。 | 依赖学习后的工具表示，未知工具及环境故障的外推待检；本文未独立核实仓库可用性。[论文](https://proceedings.mlr.press/v306/yu26aj.html) |
| 16 | Beyond Function Calling / ToolBench-X，arXiv 2026 | 将工具环境不可靠性作为工具执行后的任务成功因素；作者发现诊断/恢复弱点比调用量或推理预算更能解释失败。 | 已有公开故障环境；论文训练/评估策略下的诊断不自动给出现有日志的反事实价值，未确认作者轨迹下载。[论文](https://arxiv.org/abs/2606.25819) [代码](https://github.com/Foreverskyou/ToolBench-X) |
| 17 | Kalappurackal Mansoor 等，Verified Tool Calls Improve LLM Agent Reliability Under Non-Atomic Failures，arXiv 2026 | 在受控工作流模拟超时后提交、延迟可见、部分成功、陈旧冲突，用后置条件校验后重试，报告减少重复副作用。 | 工作流与后置条件由实验提供，外推不同工具需验证。未核实独立代码或完整轨迹。[论文](https://arxiv.org/abs/2608.02645) |
| 18 | ChaosLLM，IEEE ISSRE Workshops 2025 | 中间层注入崩溃和超时，LangChain ReAct 初步评估；给出失败和恢复率指标。 | 仅公开摘要层核验；作者称结果初步，未核实代码/轨迹。[IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11262344) |
| 19 | Tool-Use Failure Analysis and Recovery Framework for LLM Agents，IEEE ICAACE 2026 | 故障注入和失败分类，Monitor–Classifier–Recovery 使用轻量规则、可学习分类器、成本敏感策略库；另有多 Agent 优化。 | 摘要足以确认与故障分类后恢复直接重合；具体数据、改进数值与代码本文未核实。[IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11508644) |
| 20 | Ye 等，Uncertainty Quantification for LLM Function-Calling，arXiv 2026 v2 | BFCL 上比较单样本分数和多采样 UQ；AST 聚类改善多采样，语义 token 评分改善校准，直接评估选择性预测。 | 避免把这一设定又写成新方法；公开轨迹常不含 logprob 和多个采样，正文的强基线需满足同输入、同采样预算。未核实独立仓库。[论文](https://arxiv.org/abs/2604.22985) [作者研究页](https://machinelearning.apple.com/research/uncertainty-quantification-function-calling) |
| 21 | Disentangling Task Difficulty from Run-Level Failure in Agent Failure Prediction，arXiv 2026 | 同模型/任务的重复试验拆开任务难度和本次执行失败。作者报告早期任务内 AUROC 约 0.50–0.55，模拟收益所需约 0.84–0.93。 | 阈值与其预算/分布有关。与本项目的最强重叠，追加条件必须是已观测的工具故障、独立评分或可识别性。未核实公开附属仓库。[论文](https://arxiv.org/abs/2610.05572) |
| 22 | BAGEN: Are LLM Agents Budget-Aware?，arXiv 2026；有 OpenReview 版本 | 跨 Sokoban、Warehouse、SWE-bench 等比较内部/外部预算估计、超预算预警和早停。作者在其设定报告失败轨迹减少 28–64% token，成功率低 1.6–4.2 点。 | 失败轨迹上的省 token 与总预算不同；模型对成本的估计依赖提示。[论文](https://arxiv.org/abs/2606.00198) [项目、数据和代码](https://ragen-ai.github.io/bagen/) [OpenReview PDF](https://openreview.net/pdf?id=27CuUBRFXR) |
| 23 | Adaptive Stopping of Streamed Reasoning / StreamStop，arXiv 2026 | 前缀动作一致性监督加轻量停止头，WebShop 和 ScienceWorld 有闭环结果；作者报告某 WebShop 大模型设置节省 42% 推理 token、观察成功率相近。 | 动作推理流截断与执行前缀停机不同。[论文](https://arxiv.org/abs/2610.27981) [带前缀动作标签的轨迹](https://huggingface.co/datasets/jh2525/StreamStop) |
| 24 | GainCtrl，arXiv 2026 | 预测继续执行带来的剩余收益，在 WebShop、ScienceWorld、ALFWorld 用完整轨迹重放匹配 best-of-N 质量；单 CPU 线程毫秒级监控。 | 直接覆盖通用 CPU 停机方向。模型主要利用已观测完整轨迹，无法由此估计另一恢复动作实际价值；代码未独立核实。[论文](https://arxiv.org/abs/2611.20736) |
| 25 | The Menu Is an Execution Prior，EMNLP 2026 | 以工具角色的状态路径学习固定预算有序工具菜单；作者与工具检索、重排基线比较在线执行结果。 | 直接覆盖普通菜单压缩。若用作 CPU 外部检验，需要额外确认发布轨迹是否包含每轮工具子集。[正式论文](https://aclanthology.org/2026.emnlp-main.1577/) [代码](https://github.com/Met2348/State-Path) |
| 26 | Li 等，Efficient Grammar-Constrained Decoding via Parser Stack Classification，ACM ISSTA 2026 | 用有限状态自动机分类解析器栈。在复杂编程语法和 JSON Schema 上分别报告最高 700× 和 30× 掩码计算加速。 | 这些数字指掩码计算且预处理成本可能较高。ACM DOI HTML 受访问限制，索引 PDF 及作者单位资料可核对；未确认开源代码。[ACM PDF](https://dl.acm.org/doi/pdf/10.1145/3832172?download=true#page=1) [作者单位列表](https://pkuseke.com/en/members/liyongmin) |
| 27 | Failing Tools: Benchmarking LLM Agent Recovery Under Runtime Tool Failures，OpenReview ACL 匿名稿，2026 | 控制注入不可用、数据变旧、静默无效果、状态损坏及复合故障，以检测、恢复策略和轨迹评分区分失效原因。基础评估中缺少验证/恢复行为比选错工具更常见。 | 与全面故障 benchmark 重合很高。公开 PDF 可读，论坛触发访问验证，未确认正式发表或公开轨迹。[OpenReview PDF](https://openreview.net/pdf?id=j7YsSnA64D) |
| 28 | From Uncertainty to Action: Learning to Steer LLM Agents / VoS，arXiv 2026 | 对每个非终止步骤和四类干预实际重跑续程。学习各阶段的干预价值，在控制扰动既有成功轨迹比例的同时，比未干预平均高 7.8 个百分点。 | 有主动干预标签的监督数据与 Sierra 固定政策不同；湿跑恢复越多越昂贵，未验证作者训练轨迹可直接下载。[论文](https://arxiv.org/abs/2610.09115) |
| 29 | Luo 等，Agentic Abstention: Do Agents Know When to Stop Instead of Act?，NeurIPS 2026，作者项目和代码标注录用 | 两种脚手架下比较 13 个 Agent，研究多轮决策中知道任务不可完成后能否及时停止。作者发现扩大回合预算可增加召回，但困难仍在尽早识别。 | 重点是不可行性和停止时机。代码与数据官方公开，若换成运行时可恢复故障需新定义及评估。[论文](https://arxiv.org/abs/2606.28733) [项目](https://lhannnn.github.io/agentic-abstention/) [代码与数据](https://github.com/lhannnn/agentic-abstention) |

选题 4 另有两项直接撞题：语义保持接口漂移、工具名单修复和约束重试已有 SchemaShield-Lite，带拒绝的成本敏感函数调用路由已有 Switchcraft。[SchemaShield-Lite](https://arxiv.org/abs/2610.23342) [Switchcraft](https://arxiv.org/abs/2605.07112)

## 检索与核验边界

- arXiv 分别检索了工具故障、接口漂移、调用 UQ、早停、预算、推测式执行；列有 arXiv 的预印本按已查原始出处记载。OpenReview 检索和论文链接交叉用于核对归属。ICML 2024、2025、2026 以 PMLR v235、v267、v306 判定。EMNLP、NAACL、ICLR 优先用正式会议原始版本。
- IEEE Xplore 找到 ChaosLLM 及 MCR 的摘要和元数据，未据此补写全文数值。ACM DL 返回解析栈分类论文的 PDF 索引，DOI HTML 正文未能打开；涉及推理服务的其它 ACM 搜索多为间接命中。
- 访问了项目页、作者 GitHub、Hugging Face 文件目录。Sierra 源文件目录、文件名、试验数和任务初态/评分条件已用 GitHub 连接器读取片段核实；浏览工具不能直接读大型 raw 文件，整文件连接器传输关闭，本地下载亦有代理连接错误。AgentSuite 的两个下载页明确显示路径和大小。逐行解析、日志缺失率、任务内样本数及模型输出与评分 ID 的可联结性仍待第一轮 CPU 验证。

## Director 数据制品核对

已下载 Sierra 固定提交 `989d3285ae669e49503324bdb9981bf14fccedeb` 下的三份原始 JSON，文件链接及哈希见 [input_provenance.json](research/input_provenance.json)。两份 retail 制品共有 114 个相同任务定义和 456 个配对键。第三份 telecom 固定归档可用于校验独立域与故障工具结构。此项只核对制品及结构。

顺序推断的硬基线另包括 [Off-Policy Confidence Sequences，ICML 2021](https://proceedings.mlr.press/v139/karampatziakis21a.html)、[Anytime-valid off-policy inference for contextual bandits](https://arxiv.org/abs/2210.10768)、[Confidence sequences for sampling without replacement，NeurIPS 2020](https://proceedings.neurips.cc/paper/2020/hash/e96c7de8f6390b1e6c71556e4e0a4959-Abstract.html)。配对本身与重要性加权的 anytime-valid 推断均已有先例，组合的增量价值需要严格对照。[生产环境 Agent 自适应基准与分层固定子集](https://arxiv.org/abs/2609.21267) 是方法增量的直接对照。

## 第 2 批

探索转向多智能体的工作组合和推理系统。新增 15 项原始工作和制品，见 [第 2 批文献图谱](LITERATURE-BATCH2.md)。公共系统元数据可校验到达与调用结构，策略反事实仍需要受控实验。
