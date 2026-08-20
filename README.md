# D3：预测下一小时家庭用电（独立仓库）

本仓库是 **Day 3（时间序列）作业的独立仓库**，只包含 D3 内容，不与 Day 1 或其他天混用。

- 里程碑：`D3`（见 `submission.json`）
- 题目来源：`course/zh-CN/day-03-sequences/`
- 报告：`report.md`
- 答辩：`presentation.pptx`（3 分钟）

## 1. 问题与使用者

- **使用者**：希望提前看到用电变化、但不能依赖昂贵系统的家庭能源研究小组。
- **核心问题**：根据过去的家庭用电测量，比较**持续性基线**与一个**时间序列候选模型**，预测**下一小时平均有功功率**。
- **输入**：某小时及其之前若干小时的已知用电记录（滞后特征 + 小时编号）。
- **输出**：下一小时 `Global_active_power` 平均值的连续数值（单位 kW）。
- **重要错误**：预测与真实下一小时平均值相差很大，尤其是突增或突降时刻。
- **边界**：一户历史数据不能代表其他家庭，也不能直接用于电网控制或安全告警。

## 2. 真实数据

- **标题**：Individual household electric power consumption
- **所有者/发布者**：UCI Machine Learning Repository（经 Kaggle 发布）
- **原始 URL**：https://www.kaggle.com/datasets/uciml/electric-power-consumption-data-set
- **规模**：2,075,259 条按分钟记录（`household_power_consumption.txt`）
- **许可标签**：见 Kaggle 页面（CC BY 4.0 / 开放教育用途；请以页面实际标注为准）
- **本地位置**：`data/raw/household_power_consumption.txt`（**不提交到仓库**，见 `.gitignore`）

数据检查命令（只读校验，不写任何输出）：

```powershell
python analyze.py --check-data
```

**预期输出（本机实测）：**

```text
REAL DATA CHECK PASSED
rows: 2075259
time_start: 2006-12-16 17:24:00
time_end: 2010-11-26 21:02:00
missing_power_values: 25979
```

## 3. 环境与安装

- Python 3.12（实测 3.12.10；`requirements.txt` 同样兼容 3.10+）
- 依赖：`numpy>=2,<3`、`pandas>=2.2,<4`、`scikit-learn>=1.5,<2`、`matplotlib>=3.9`

```powershell
python -m pip install -r requirements.txt
```

## 4. 精确运行命令

所有命令都应在**本仓库根目录**（`ai-camp-2026-d3-power-forecast`）执行。

### 4.1 数据检查（真实来源校验）

```powershell
python analyze.py --check-data
```

### 4.2 数据准备（分钟 → 小时聚合，取前 150,000 行分钟记录）

```powershell
python analyze.py --prepare
```

**预期输出（本机实测）：**

```text
REAL DATA PREPARATION PASSED
source_rows_requested: 150000
hourly_rows: 2501
start: 2006-12-16 17:00:00
end: 2007-03-30 21:00:00
output: data\processed\hourly_power.csv
```

### 4.3 主程序（基线 vs 候选，同条件比较）

```powershell
python analyze.py
```

**预期输出（本机实测，节选）：**

```json
{
  "lags_hours": [1, 2, 3, 24],
  "train_rows": 1980,
  "test_rows": 496,
  "baseline":  { "mae_kw": 0.7937, "rmse_kw": 1.1118 },
  "candidate": { "mae_kw": 0.5623, "rmse_kw": 0.7789 }
}
```

**产生的文件：**

| 文件 | 内容 |
| --- | --- |
| `data/processed/hourly_power.csv` | 聚合后的小时数据（2501 行） |
| `metrics.json` | 基线与候选的 MAE/RMSE、高需求告警混淆矩阵、时间范围 |
| `largest_errors.csv` | 测试集误差最大的 12 个样本 |
| `forecast.png` | 第一个留出周的预测对比图（另保存一份到 `figures/predictions_week.png`） |

### 4.4 测试

```powershell
python -m unittest discover -s tests -v
```

**预期输出：** `Ran 5 tests ... OK`（覆盖：时间顺序划分、滞后特征只用过去值、按比例划分、候选模型确定性、MAE 计算）。

### 4.5 一键复现

从零到结果（在根目录依次执行）：

```powershell
python -m pip install -r requirements.txt
python analyze.py --check-data
python analyze.py --prepare
python analyze.py
python -m unittest discover -s tests -v
```

## 5. 结果摘要

数据窗口：前 150,000 条分钟记录 → 2,501 小时；时间范围 `2006-12-16 17:00` 至 `2007-03-30 21:00`。
划分：按时间顺序，前 80% 训练（1,980 小时）、后 20% 测试（496 小时）。特征：`lag_1, lag_2, lag_3, lag_24, hour_of_day`。

| 项目 | 基线（上一小时） | 候选（随机森林） | 含义 |
| --- | ---: | ---: | --- |
| MAE | 0.794 kW | **0.562 kW** | 平均每个预测小时误差；越低越好 |
| RMSE | 1.112 kW | 0.779 kW | 大误差被放大后的均方根误差 |
| 高需求召回率 | 0.184 | 0.132 | 真实高需求小时被成功告警的比例 |

候选在**同一测试时段、同一指标**下 MAE 比基线低约 **29%**，RMSE 低约 30%；但高需求时段的召回率略降（漏报从 31 增到 33），说明它整体更准、却仍会漏掉突发高需求/突降——这是对使用者最相关的一类错误。详见 `report.md`。

## 6. 一个真实失败案例

测试集误差最大的样本（`largest_errors.csv` 第 1 行）：预测 `2007-03-28 18:00` 的平均功率。

- 真实结果：`0.386 kW`
- 候选预测：`3.643 kW`（误差 3.26 kW）；持续性基线预测 `3.127 kW`（误差 2.74 kW）
- 观察：该时刻前三个小时（14–16 点）功率在 2.2–3.3 kW 的傍晚高位，模型被最近高值带偏；实际因家庭突然关停电器骤降到 0.386 kW。此类**突发下降**连“上一小时”基线也失败，说明这类事件难以仅靠过去滞后预测。
- 不能证明：不能证明“候选总是比基线差”，也不能用这一户推广到其他家庭。

## 7. 仓库结构

```text
ai-camp-2026-d3-power-forecast/
├── analyze.py                 # 主程序：数据检查/准备、滞后特征、基线与候选比较
├── make_presentation.py       # 生成 presentation.pptx 的脚本（可复现）
├── requirements.txt
├── tests/test_sequence.py     # 单元测试
├── README.md                  # 本文件
├── report.md                  # 书面报告（含真实失败案例）
├── presentation.pptx          # 3 分钟答辩 PPT
├── submission.json            # 提交清单（milestone = D3）
├── figures/predictions_week.png  # 留出周预测对比图（供报告/PPT 引用）
└── data/
    ├── raw/                   # 真实大数据，不提交
    └── processed/             # 生成的小时数据，不提交
```

## 8. 限制

- 只用**一户**的历史数据（约 3.5 个月窗口），**不能**推广到其他家庭或用户。
- 结果不能直接用于电网控制、安全告警或费用管理。
- 特征只用过去滞后值与小时编号，未纳入天气、节假日、家庭成员活动等外部信息。
- 只报平均误差会隐藏少数大错误，因此报告同时给出最大误差与高需求召回率。
