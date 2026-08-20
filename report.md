# 每日作业报告 — D3 时间序列

> 本报告为 D3 独立仓库 `report.md`，内容来自真实运行输出，可由 `README.md` 命令重新产生。

## 1. 本日问题

- 里程碑：**D3**
- 学生或小组：89
- 使用者：希望提前看到用电变化、但不能依赖昂贵系统的家庭能源研究小组
- 真实输入：Kaggle Household Electric Power Consumption（2,075,259 条按分钟记录）
- 需要的输出：下一小时 `Global_active_power` 平均值（单位 kW）的连续预测
- 与使用者最相关的错误：突增/突降时刻的预测偏差，尤其是突发高需求小时的漏报
- 本日产品边界：只做单户历史数据实验，不控制电器，不承诺推广到其他家庭，不能用于电网控制或安全告警

## 2. 真实数据或真实课程输入

- 所有者/发布者：UCI Machine Learning Repository（经 Kaggle 发布，账号 uciml）
- 标题：Individual household electric power consumption
- 原始 URL：https://www.kaggle.com/datasets/uciml/electric-power-consumption-data-set
- 许可标签：以 Kaggle 页面实际标注为准（开放教育用途）
- 下载/取得日期：2026-08-20（本机已从课程缓存获得同一来源副本）
- 预期文件与结构：`household_power_consumption.txt`，分号分隔，9 列（Date;Time;Global_active_power;Global_reactive_power;Voltage;Global_intensity;Sub_metering_1..3），2,075,259 行分钟记录
- 检查命令：`python analyze.py --check-data`（只读校验，不写输出）
- 实际检查结果：

```text
REAL DATA CHECK PASSED
rows: 2075259
time_start: 2006-12-16 17:24:00
time_end: 2010-11-26 21:02:00
missing_power_values: 25979
```

- 已知缺失、偏差或限制：原数据有 25,979 个功率缺失值（`?`），在分钟→小时聚合时按分钟丢弃；课程实验取前 150,000 行分钟记录作为课堂窗口（约 3.5 个月），因此本结果不代表整段 4 年数据。

## 3. 可复现运行

```powershell
# 当前目录
cd ai-camp-2026-d3-power-forecast

# 安装
python -m pip install -r requirements.txt

# 数据检查
python analyze.py --check-data
# 预期：REAL DATA CHECK PASSED；rows: 2075259

# 数据准备（前 150000 行分钟记录 → 小时平均）
python analyze.py --prepare
# 预期：REAL DATA PREPARATION PASSED；hourly_rows: 2501

# 主程序（基线与候选同条件比较）
python analyze.py
# 预期：metrics.json 打印；生成 largest_errors.csv 与 forecast.png

# 测试
python -m unittest discover -s tests -v
# 预期：Ran 5 tests ... OK
```

关键预期输出与实际输出文件位置：

- `data/processed/hourly_power.csv`：2,501 行小时数据（`2006-12-16 17:00` 至 `2007-03-30 21:00`）
- `metrics.json`：基线/候选 MAE 与 RMSE、高需求告警混淆矩阵、时间范围
- `largest_errors.csv`：测试集绝对误差最大的 12 个样本
- `forecast.png`（副本 `figures/predictions_week.png`）：第一个留出周的预测对比图

## 4. 基线与候选

### 简单基线

- 方法：**持续性基线**——用上一小时功率作为下一小时预测（`lag_1`）
- 为什么足够简单：只假设“下一小时和刚过去的一小时差不多”，无需训练，可解释、可复核
- 命令：`python analyze.py`（结果中 `baseline` 字段）
- 结果：MAE 0.794 kW；RMSE 1.112 kW

### 候选方法

- 学生完成的核心改动：
  1. `make_lagged`（TODO 1）：按时间排序，为 `LAGS=(1,2,3,24)` 各建 `shift(n)` 滞后列，取 `hour_of_day`，以 `shift(-1)` 建 `target_next`，丢弃含缺失值的行；
  2. `build_candidate`（TODO 2）：返回固定种子的 `RandomForestRegressor(n_estimators=200, max_depth=12, random_state=42)`；
  3. 新增只读 `--check-data` 校验，与 starter 文档契约一致。
- 保持不变的数据、划分、指标或参数：数据窗口、80/20 时间顺序划分、MAE/RMSE 定义、高需求阈值（训练目标 90 分位 3.16 kW）、未随机打乱时间
- 命令：`python analyze.py`
- 结果：MAE 0.562 kW；RMSE 0.779 kW

| 项目 | 基线 | 候选 | 含义 |
| --- | ---: | ---: | --- |
| 主指标 MAE | 0.794 kW | **0.562 kW** | 平均每个测试小时的绝对误差，越低越好 |
| RMSE | 1.112 kW | 0.779 kW | 大误差被平方放大后的误差 |
| 高需求召回率（阈值 3.16 kW） | 0.184 | 0.132 | 真实高需求小时被成功告警的比例 |

候选在**同一测试时段、同一指标**下 MAE 比基线低约 **29%**。这是一个有效结果，但高需求召回率不升反降（漏报 31→33），说明它整体更准、却在“突发高需求”这类对使用者最关键的样本上仍有漏报，不能只看平均误差。

## 5. 一个真实失败案例

- 样本位置/编号：`largest_errors.csv` 第 1 行（按 `absolute_error` 降序），`timestamp = 2007-03-28 17:00:00`（即预测 18:00 整点的平均功率）
- 真实结果：`0.386 kW`
- 系统输出：候选预测 `3.643 kW`（误差 3.26 kW）；持续性基线预测 `3.127 kW`（误差 2.74 kW）
- 可以观察到什么：该样本的滞后特征为 `lag_1=3.127`（16:00）、`lag_2=2.204`（15:00）、`lag_3=3.328`（14:00）、`lag_24=0.810`（昨日 17:00）、`hour_of_day=17`。前三个小时都在 2.2–3.3 kW 的傍晚高位，模型被最近高值带偏，预测仍为 3.6 kW；实际因家庭突然关停电器/离家务骤降到 0.386 kW。
- 说明的限制：模型基于“最近几小时的平均水平”外推，对**突发阶跃下降**不敏感；这种时刻连“上一小时”基线也失败（误差 2.74 kW），说明该类事件仅靠过去滞后难以预测。
- 不能证明什么：不能证明“候选总是比基线差”（同案例中基线误差 2.74 < 候选 3.26 只是单个样本）；也不能证明“这类事件不可预测”，更不能用这一户推广到其他家庭。
- 下一项最小检查：给特征加入滚动均值/滚动标准差、`lag_48`（更长日周期），或按小时分组建模，重跑后看该类突降样本的误差是否下降；同时复查召回率是否随 MAE 一起改善。

## 6. 智能体与学生工作边界

- 智能体提出/生成/修改了什么：完成两个 TODO（滞后特征、固定种子随机森林）、补充 `--check-data` 只读校验、补充 3 个单元测试、编写 README/report/PPT/submission.json，并在本机执行全部命令得到真实输出。
- 学生怎样核对文件、来源、输出、测试和 diff：打开 `analyze.py` 核对 `make_lagged`/`chronological_split`/`build_candidate`；重跑 `--check-data`、`--prepare`、`analyze.py` 与 `unittest`；用 `git status` / `git diff --check` 复核提交内容；确认 `data/raw/` 大文件、密钥、缓存未被提交。
- 学生修改或拒绝了什么建议：未改动数据窗口、划分比例、指标定义或测试阈值来“美化”结果；保留 80/20 时间顺序划分与原始指标。学生需将本报告与 `submission.json` 中的姓名/组名、GitHub URL 替换为真实值。
- 每名成员能独立解释的代码或证据：`make_lagged`（只用过去值）、`chronological_split`（时间顺序）、`build_candidate`（固定种子）、`metrics.json` 中每个数字的来源。

## 7. 结论与限制

在数据窗口（前 150,000 条分钟记录 → 2,501 小时）、80/20 时间顺序划分、同一 MAE/RMSE 指标下，固定种子随机森林（MAE 0.562 kW）比持续性基线（MAE 0.794 kW）平均误差低约 29%，说明在这个单户时间窗口内，使用多个过去滞后值的候选比“上一小时不变”更有用。**数据限制**：结果只来自一户约 3.5 个月的历史数据，且原始 4 年数据中还有大量未使用的时段，不能代表其他家庭或季节。**方法限制**：特征只有滞后值与小时编号，模型对突发阶跃（突降/突增）仍会漏报，高需求召回率反而略降。**决策边界**：本研究性结果不能直接用于电网控制、安全告警或费用管理。证据支持的最小结论是：在同一数据与评估条件下，候选整体更准但并未解决突发变化；下一步应聚焦突降/突增样本的特征与召回率，而不是扩大结论。

## 8. 提交复核

- [x] README 从新环境可以开始运行（含全部命令与预期输出）
- [x] 数据检查、测试和主程序重新运行通过
- [x] 报告数字与 `metrics.json` / `largest_errors.csv` 保存输出一致
- [x] `presentation.pptx` 可在 3 分钟内讲完（4 页）
- [x] `submission.json` 路径正确（milestone = D3）
- [x] 无密钥、大数据、私人信息、虚拟环境或缓存（`data/raw/` 已在 `.gitignore`）
- [ ] GitHub 网页复查并邮件发送 URL（待学生完成登录与推送）
