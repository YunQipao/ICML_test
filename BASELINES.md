# 基线与实验设置

CPU 数据制品从 [τ²-Bench 官方仓库](https://github.com/sierra-research/tau2-bench/tree/989d3285ae669e49503324bdb9981bf14fccedeb/data/tau2/results/final) 固定版本下载。作者生成的轨迹和奖励来自原始实验制品，项目将在独立审查后记录自己的重算与比较。

控制面在本机与服务器通过六项测试。测试有一个 CPU 种子回显任务和模拟 GPU 占用。真实 GPU 只读检查发现忙碌。所有测试可能产生的样本为技术冒烟数据。

数据制品已实际下载，来源和 SHA-256 见 research/input_provenance.json。三个固定制品各 456 条，覆盖 114 个任务且每任务四次。GPT-4.1 与 o4-mini 的 retail 任务定义相同，456 个 task/trial/seed 键完全可对齐。此核对只读取结构及配对键，未统计奖励、模型差值或任何研究指标。相同种子字段只说明配对来源可追溯，仍须核查模拟器的实际 determinism 和模型交互对同种子共享随机性的限制。

B07 复现 τ²-Bench 公布的成功判定，reward 落在 1±1e−6。官方汇总移除基础设施异常，B07 的完全配对条件须另行预注册并报告异常影响。官方源码可验证于制品发布提交。两 retail 原始配置所记内部生成对象 c30d59… 未能在公开 Git 对象库访问。两个模型的用户配置、环境配置及总种子哈希相同。[指标代码](https://github.com/sierra-research/tau2-bench/blob/989d3285ae669e49503324bdb9981bf14fccedeb/src/tau2/metrics/agent_metrics.py)

A06 数据准备使用公开 [Chinook v1.4.5](https://github.com/lerocha/chinook-database/releases/tag/v1.4.5) 与 [F1DB v2026.22.0](https://github.com/f1db/f1db/releases/tag/v2026.22.0)。两份 SQLite 数据库通过只读 quick_check。前者是示例库，后者为真实赛车记录。SHA-256 与下载入口见 research/sql_input_provenance.json。尚未运行查询成果比较。

B04 的 [LongMemEval oracle 公共制品](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/98d7416c24c778c2fee6e6f3006e7a073259d48f/longmemeval_oracle.json) 已校验 LFS 哈希。500 条，来源、版本和结构见 research/longmemeval_input_provenance.json。它提供问答及证据会话，适用于先估计现象是否可观测。

B04 [元数据审计](handoffs/b04-data-preflight.json) 从两个时间相关层固定抽 60 题，11 题含提问时间之后的会话，共 16 段，其中 1 题没有严格可见前缀。这里只核对时间戳和会话对应关系，未标注内容、实际歧义或行动价值。

## 第 2 批公开制品

- [Azure Splitwise 原始推理负载](https://github.com/Azure/AzurePublicDataset/blob/master/AzureLLMInferenceDataset2023.md)。已固定下载代码 8,819 请求与对话 19,366 请求，含到达、输入和输出长度。
- [GitHub Copilot Coding Agent 2026](https://github.com/Azure/AzurePublicDataset/blob/master/GitHubCopilotCodingAgentDataset2026.md)。已下载发布方 SHA-256 核验的 2026-06-06 日分片。公开字段包括匿名模型、会话、调用、工具批次和令牌，不含工具内容、生产共享队列 ID 或终态效果。研究报告须归因于 Liu 等 arXiv:2608.00101。
- 原始文件链接及哈希见 [serving_input_provenance.json](research/serving_input_provenance.json)。
