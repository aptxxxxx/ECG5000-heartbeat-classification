# -*- coding: utf-8 -*-
"""
data_utils.py —— 公共数据读取与预处理工具
数据集：ECG5000（UCR 时间序列分类数据集，5000 条心电心搏，每条 140 个采样点，5 类）
"""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

# 项目根目录（code 的上一级）
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "figures"
RES_DIR = ROOT / "results"
MODEL_DIR = ROOT / "results" / "models"
for _d in (DATA_DIR, FIG_DIR, RES_DIR, MODEL_DIR):
    _d.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
TEST_SIZE = 0.3          # 测试集占 30%
N_SAMPLES = 140          # 每条心搏的采样点数
N_CLASSES = 5

# 类别含义（UCR 官网说明）
CLASS_NAMES = [
    "1 正常(N)",
    "2 R-on-T早搏",
    "3 室性早搏",
    "4 室上性早搏",
    "5 未分类",
]
CLASS_LABELS = [1, 2, 3, 4, 5]


def load_arff(path):
    """读取 UCR 的 ARFF 文件：前 140 列为数值波形，最后一列为类别标签"""
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    body = text.split("@data", 1)[1]
    rows = [line.strip().split(",") for line in body.splitlines() if line.strip()]
    arr = np.array(rows, dtype=float)
    X = arr[:, :-1]                     # (样本数, 140)
    y = arr[:, -1].astype(int)          # 标签 1~5
    return X, y


def load_split(standardize=False):
    """
    读取本实验实际使用的训练集/测试集（合并 5000 条后按类别分层 7:3 划分）。
    返回 X_train, X_test, y_train, y_test（未标准化，标准化在各脚本中只在训练集上 fit）
    """
    tr = pd.read_csv(DATA_DIR / "ECG5000_train.csv")
    te = pd.read_csv(DATA_DIR / "ECG5000_test.csv")
    feat = [f"t{i}" for i in range(1, N_SAMPLES + 1)]
    X_tr, y_tr = tr[feat].values, tr["label"].values.astype(int)
    X_te, y_te = te[feat].values, te["label"].values.astype(int)
    return X_tr, X_te, y_tr, y_te


def split_full():
    """合并官方 TRAIN+TEST 共 5000 条，分层抽样 7:3 划分"""
    X1, y1 = load_arff(DATA_DIR / "ECG5000_TRAIN.arff")
    X2, y2 = load_arff(DATA_DIR / "ECG5000_TEST.arff")
    X, y = np.vstack([X1, X2]), np.concatenate([y1, y2])
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    return X_tr, X_te, y_tr, y_te