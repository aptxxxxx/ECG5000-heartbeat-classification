# ECG5000 心搏分类大作业（智能2401 曾楷杰 2024040293）

## 目录结构

```
├── 实验报告.docx          # 课程实验报告（正文 + 图1~16 + 表1~13 + 参考文献 + 附录）
├── README.md              # 本说明
├── data/                  # 数据文件
│   ├── ECG5000_TRAIN.arff / ECG5000_TEST.arff   # 原始数据（UCR 官方格式）
│   ├── ECG5000_TRAIN.txt  / ECG5000_TEST.txt    # 转换后的 UCR txt 格式
│   ├── ECG5000_train.csv  (3500 条，含标签)
│   └── ECG5000_test.csv   (1500 条，含标签)
├── code/                  # 程序代码
│   ├── data_utils.py          # 公共路径、ARFF 读取、合并分层划分
│   ├── 01_data_analysis.py    # 数据转换、划分与探索性可视化（图1~3）
│   ├── 02_classic_models.py   # 5 种有监督 + 2 种无监督模型对比（图4~8）
│   ├── 03_optimize_svm.py     # PCA 降维、网格搜索、特征选择（图9~13）
│   ├── 04_deep_learning.py    # 附加题 1D-CNN 基线 + 优化（图14~16）
│   └── 05_make_report.py      # 由 results/ 生成 实验报告.docx
├── figures/               # fig01~fig16 全部图表（PNG）
└── results/               # 全部指标 CSV、分类报告 TXT、混淆矩阵、最终模型
```

## 运行环境与复现命令

- Python 3.13，依赖：numpy、pandas、matplotlib、scikit-learn、torch（CPU 可跑）、python-docx

```bash
cd code
python 01_data_analysis.py
python 02_classic_models.py
python 03_optimize_svm.py
python 04_deep_learning.py
python 05_make_report.py
```

脚本内 `data_utils.py` 通过相对路径定位 `data/`、`figures/`、`results/`，因此需在 `code/` 目录下运行。

## 实验设置与主要结果

- 数据：ECG5000 合并 5000 条后按类别分层 7:3 划分（random_state=42），训练 3500 / 测试 1500；标准化使用训练集参数。
- 基础题 5 种有监督模型（测试集）：

| 模型 | Accuracy | F1(macro) | F1(weighted) |
|---|---|---|---|
| SVM(RBF, C=10) | 0.9547 | 0.6275 | 0.9477 |
| 随机森林(200) | 0.9513 | 0.5804 | 0.9419 |
| 逻辑回归 | 0.9373 | 0.5741 | 0.9306 |
| 决策树 | 0.9147 | 0.5254 | 0.9170 |
| 高斯朴素贝叶斯 | 0.8707 | 0.5043 | 0.8986 |

- 无监督对比（训练集，k=5）：K-Means ARI 0.5032 / 纯度 0.9211；GMM(EM) ARI 0.6050 / 纯度 0.9220。
- 最优模型优化：PCA(15) 累计方差 94.23% + 重复分层 5 折×3 网格搜索 C=10、gamma='scale'，准确率 95.47%→95.87%，宏平均 F1 0.6275→0.6888，支持向量 732→585，训练/预测耗时约减半。最终模型保存于 `results/models/final_svm_pca.joblib`。
- 附加题 1D-CNN（CPU）：基线 0.9447 → 加入 BatchNorm、Dropout(0.3)、标签平滑(0.05)、AdamW、余弦退火与逐样本标准化后 0.9613（宏平均 F1 0.6455）。