# A06 · L0 只读预筛草案

**先决条件。** 独立审查批准并冻结本稿、运行脚本及两库 SHA-256 后，才允许执行。无 SQLite C 扩展、VFS、第三方 Python 依赖、网络、GPU 或模型。预计 10–15 分钟完成脚本和一次本地执行，单次执行预算 60 秒墙钟／单 CPU／256 MiB，单条 SQL 2 秒。不是 L1 的替代物。

**问题。** 在六道预定题上，有没有能由独立分片口径判定的人工错误，以及相对 L1 预注册步数预算，全量重算是否经常够贵而局部检查仍够便宜。此筛查不实现或评估新选择器，不依据局部错因分布估计选择器收益。

## 冻结题集和两种计算

使用现有 `data/sql/chinook.sqlite`（MIT 示例数据）和 `data/sql/f1db.sqlite`（真实公开历史记录），以 `research/sql_input_provenance.json` 校验。以下是研究人员编写的六道固定题，主控制均是明确指定的手工 SQL 变体。自然错误与自然任务结果记缺失。

| 题 | 正确全量 SQL 的分组函数与来源 | 主控制的唯一变动 | 独立局部原始读出及 Python 累积方式 |
|---|---|---|---|
| C01 | `Invoice` 按 `CustomerId` 计数，日期 `>= '2010-01-01' AND < '2013-01-01'` | 日期上界改为 `'2012-12-01'` | 按片内 `Invoice.CustomerId IN (...)` 读键、原始日期，Python 按相同半开日期边界计数 |
| C02 | `Invoice` 按 `CustomerId`，`SUM(CAST(ROUND(Total*100) AS INTEGER))` | 先 INNER JOIN `InvoiceLine` 于 `InvoiceId`，对连接出的每行累加发票总值 | 按片内 `Invoice.CustomerId IN (...)` 读键、`Total`，以 `Decimal(str(Total))` 乘 100、ROUND_HALF_UP 到整数后逐笔累加 |
| C04 | `Track` 按 `GenreId`，`1.0*COUNT(Composer)/COUNT(*)` | `Composer` 缺失也计入分子，即以 `COUNT(*)` 代替分子上的 `COUNT(Composer)` | 按片内 `Track.GenreId IN (...)` 读键、`Composer`，分别累加非 None 数及总行数，再求比例 |
| F02 | `race_result` 接 `race` 于 `race_id=id`，2000–2025 年按年 `COUNT(DISTINCT driver_id)` | 改为 `COUNT(*)` | 以 `race.year BETWEEN ? AND ?` 的赛事片连接 `race_data`，过滤 `type='RACE_RESULT'`，读年份和车手 ID，以每年一个 set 累积 |
| F03 | `race_result` 接 `race` 于 `race_id=id`，1950–2025 年按年 `SUM(COALESCE(CAST(ROUND(points*100) AS INTEGER),0))` | 在年度聚合前以 `UNION ALL` 额外纳入 `sprint_race_result` 的 race_id、points | 以赛年份范围连接 `race_data`，过滤 `type='RACE_RESULT'`，读年份和 `race_points`；NULL 为 0，其他同 C02 整数化后累积 |
| F06 | `qualifying_result` 接 `race` 于 `race_id=id`，2006–2025 年按年 `1.0*COUNT(q3_millis)/COUNT(*)` | 分子改为计 `q2_millis` | 以赛年份范围连接 `race_data`，过滤 `type='QUALIFYING_RESULT'`，读年份与 `qualifying_q3_millis`，Python 累积非 None 数和总数，求比例 |

C01/C02 的键域为 `SELECT CustomerId FROM Customer ORDER BY CustomerId`，C04 为 `SELECT GenreId FROM Genre ORDER BY GenreId`。三道 F 题以表中闭区间全部整数年份为键域。SQL 结果在 Python 按固定键域对齐，域外键不参与业务答案，两路使用相同定义。COUNT/总和空组补 0，比例空组补 None，金额/积分整数、计数和 NULL 严格相等，比例容差 `1e-10 + 1e-10*abs(expected)`。C 题按升序每 `ceil(K/12)` 个键分片，F 题从起点起每 4 年一片，保留末尾残片。六题保留全部片并检查独立 Python 累积结果与正确 SQL 全量投影逐键一致。只用首片、中片（零基 `(n-1)//2`）、末片测试成本，若索引相同则去重。先验锁定这些片，绝不按人工错误的位置追加或替换。

## 最小运行流程

1. 以标准库 `hashlib`/ `sqlite3`/ `decimal`/ `time` 实现一份临时脚本。记录 `sqlite3.sqlite_version` 和配置。以文件 URI `mode=ro` 连接，`PRAGMA query_only=ON; PRAGMA mmap_size=0; PRAGMA cache_size=-2048`，用 `cached_statements=0`；每次被测查询新建连接。计时为 OS 可能已暖缓存条件，关闭连接不清 OS 缓存。除原生索引外保持数据库原状。哈希校验、连接/PRAGMA、控制变体、断言对账不计入任何查询的 VM 度量。读取 C 的键目录单独计成本；局部比较用目录全成本加被测片成本，全量侧也加同一目录成本。F 键域无需查询。
2. 正确全量、人工变体以及每个独立局部查询先各执行一遍，全部消费结果。封存每题两个布尔值 `all_local_matches` 和 `control_globally_wrong`，以及错误类别、超时、未完成或等价。成本分类不读取差异键。独立局部查询用 SQL 取原始列，Python 按上表逻辑归约，禁止复用全量聚合 SQL 或从全量输出填局部期望。可将断言任务先用 4 行内存样例检验，真实库无需额外诊断。
3. 只为六道正确全量、固定成本片和 C 的键目录做各三次相同查询。每次从提交 SQL 起安装 `conn.set_progress_handler(callback,100)`，令回调计数加一，并在单条 2 秒或总时限到达时返回非零；完成完整游标迭代后立刻解除。以三次的 `100 × 回调次数` 中位数作为 VDBE **近似值**。它有尾部量化误差，也可能受准备/重编译影响；任何阈值距离 ≤5% 时，用粒度 10 再做三次，仍在 ±5% 内标临界。记录每次 `perf_counter()` 全语句耗时，局部另记含 Python 归约耗时，时间只诊断。没有真实扫行 `NVISIT`、页读取/xRead、CPU 指令或耗时公平比较证据。已确认本机 Python SQLite 3.51.0 构建报告 `ENABLE_STMT_SCANSTATUS`，且有系统 sqlite3 和 clang；后续可核对可链接 SQLite 是否导出所需 C 接口，直接用本机能力实现 L1，无需为 L0 下载 SQLite。
4. 逐题留存最小摘要，含 DB 哈希/SQLite 版本、全局确错与全片独立一致、全量及三个片的 VM 近似中位数、单独计入的键目录、超时和临界分类、额外时间中位数。不落库查询原始行。解封后不用这些题重选 L1 用题、调整预算或优化排序阈值。所有 L0 结果都视为已暴露的开发诊断，后续独立确认使用新题。

## 固定裁决闸门

- **可判性。** 六题的所有局部都须与正确 SQL 对齐，且至少 5/6 人工变体真能改变全局答案，每个库至少 2/3。全局等价保持分母；未完成单列。
- **成本压力。** 将 C 题预算固定为 30,000、F 题为 120,000 VDBE 步的近似值。全量近似成本 >105% 预算计为明确超预算，<95% 计明确在预算内，区间中为未定。至少 3/6 全量明确超预算，且两个库各至少一题。在明确超预算题中，至少两题（每库至少一题）至少存在一个预定成本片，含键目录的近似成本低于该题预算和全量成本两者较小值的 45%。45% 为半预算附近留出误差的固定保守阈值。
- **通过 L0** 需同时通过成本压力和可判性，仅支持投入 L1 工程和独立审批。若明确在预算内与明确超预算的结果足以判定成本压力门槛无法成立，登记 **L0 停止**，不实现该版本 L1。若主要是局部口径错误、人工变体等价、超时或临界值导致未决，登记 **L0 未定**，记录保留，方案修订需另行冻结。无论 L0 结论如何，均不能宣布 L1 GO、实际等读成本或选择器收益。
