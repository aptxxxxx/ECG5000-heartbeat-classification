# -*- coding: utf-8 -*-
"""
04_deep_learning.py
附加题：基于一维卷积神经网络（1D-CNN）的 ECG5000 分类
  基线模型 CNN-Basic   ：StandardScaler 标准化 + 3 层 Conv1d(16/32/64) + 全连接，无 BN / Dropout
  优化模型 CNN-Improved：逐样本 z-score 标准化 + 通道加宽(32/64/128) + BatchNorm + Dropout(0.3)
                         + 标签平滑(0.05) + AdamW 权重衰减 + 余弦退火学习率
输出：
  results/dl_history_baseline.csv, dl_history_improved.csv, dl_metrics.csv
  results/classification_report_cnn_baseline.txt / classification_report_cnn_improved.txt
  figures/fig14_cnn_training_curves.png, fig15_cnn_improved_curves.png, fig16_cnn_compare.png
"""
import copy
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader

from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             classification_report, confusion_matrix)

from data_utils import FIG_DIR, RES_DIR, CLASS_LABELS, N_CLASSES, RANDOM_STATE, load_split

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

SEED = RANDOM_STATE
EPOCHS = 40
BATCH_SIZE = 64


def set_seed(seed=SEED):
    np.random.seed(seed)
    torch.manual_seed(seed)


def zscore_per_sample(X):
    """逐样本标准化：每条心搏减均值、除以标准差，消除幅值和基线漂移差异"""
    X = X.astype(np.float32)
    return (X - X.mean(axis=1, keepdims=True)) / (X.std(axis=1, keepdims=True) + 1e-8)


class CNN1D(nn.Module):
    """
    一维卷积神经网络：输入 (batch, 1, 140)
      3 个卷积块：Conv1d -> [BatchNorm] -> ReLU -> MaxPool1d(2)
      分类头：Flatten -> Dropout -> Linear(64*17, 64) -> ReLU -> Linear(64, 5)
    """

    def __init__(self, use_bn=True, in_bn=True, dropout=0.3, channels=(32, 64, 128)):
        super().__init__()
        c1, c2, c3 = channels
        # in_bn=False 时第一层卷积不接 BatchNorm（基线模型）
        self.features = nn.Sequential(
            nn.Conv1d(1, c1, kernel_size=7, padding=3),
            nn.BatchNorm1d(c1) if (use_bn and in_bn) else nn.Identity(),
            nn.ReLU(), nn.MaxPool1d(2),
            nn.Conv1d(c1, c2, kernel_size=5, padding=2),
            nn.BatchNorm1d(c2) if use_bn else nn.Identity(),
            nn.ReLU(), nn.MaxPool1d(2),
            nn.Conv1d(c2, c3, kernel_size=3, padding=1),
            nn.BatchNorm1d(c3) if use_bn else nn.Identity(),
            nn.ReLU(), nn.MaxPool1d(2),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(dropout) if dropout > 0 else nn.Identity(),
            nn.Linear(c3 * (140 // 8), 64),
            nn.ReLU(),
            nn.Dropout(dropout) if dropout > 0 else nn.Identity(),
            nn.Linear(64, N_CLASSES),
        )

    def forward(self, x):
        return self.classifier(self.features(x))


@torch.no_grad()
def evaluate(model, loader, criterion):
    model.eval()
    loss_sum, correct, n = 0.0, 0, 0
    preds, trues = [], []
    for xb, yb in loader:
        logits = model(xb)
        loss_sum += criterion(logits, yb).item() * len(yb)
        p = logits.argmax(1)
        correct += (p == yb).sum().item()
        n += len(yb)
        preds.append(p.numpy()); trues.append(yb.numpy())
    return loss_sum / n, correct / n, np.concatenate(preds), np.concatenate(trues)


def train_model(name, model, train_loader, val_loader, test_loader, optimizer,
                criterion, scheduler=None, early_stop=False):
    """训练模型并逐轮记录 loss / acc；early_stop=True 时保留验证集准确率最高的权重"""
    n_tr = len(train_loader.dataset)
    history, best_acc, best_state, best_epoch = [], -1.0, None, 0
    t_start = time.time()
    for epoch in range(1, EPOCHS + 1):
        model.train()
        loss_sum, correct = 0.0, 0
        for xb, yb in train_loader:
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()
            loss_sum += loss.item() * len(yb)
            correct += (logits.argmax(1) == yb).sum().item()
        tr_loss, tr_acc = loss_sum / n_tr, correct / n_tr
        va_loss, va_acc, _, _ = evaluate(model, val_loader, criterion)
        if scheduler is not None:
            scheduler.step()
        lr = optimizer.param_groups[0]["lr"]
        history.append({"epoch": epoch, "train_loss": tr_loss, "train_acc": tr_acc,
                        "val_loss": va_loss, "val_acc": va_acc, "lr": lr})
        if va_acc > best_acc:
            best_acc, best_epoch = va_acc, epoch
            best_state = copy.deepcopy(model.state_dict())
        if epoch == 1 or epoch % 5 == 0 or epoch == EPOCHS:
            print(f"[{name}] epoch {epoch:2d}/{EPOCHS} train_loss={tr_loss:.4f} train_acc={tr_acc:.4f} "
                  f"val_loss={va_loss:.4f} val_acc={va_acc:.4f} lr={lr:.5f}")
    t_train = time.time() - t_start
    if early_stop and best_state is not None:
        model.load_state_dict(best_state)
        print(f"[{name}] 验证集最高准确率 {best_acc:.4f}（第 {best_epoch} 轮），已恢复该轮权重")
    te_loss, te_acc, te_pred, te_true = evaluate(model, test_loader, criterion)
    print(f"[{name}] 测试集 loss={te_loss:.4f} acc={te_acc:.4f} 总用时={t_train:.1f}s")
    return pd.DataFrame(history), te_pred, te_true, t_train, best_epoch


def plot_curves(hist, title, path, best_epoch=None):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    axes[0].plot(hist["epoch"], hist["train_loss"], "o-", ms=3, label="训练集 Loss")
    axes[0].plot(hist["epoch"], hist["val_loss"], "s--", ms=3, label="验证集 Loss")
    axes[0].set_xlabel("训练轮次 (epoch)"); axes[0].set_ylabel("交叉熵损失")
    axes[0].set_title("Loss 变化曲线"); axes[0].legend(); axes[0].grid(alpha=0.3)
    axes[1].plot(hist["epoch"], hist["train_acc"], "o-", ms=3, label="训练集准确率")
    axes[1].plot(hist["epoch"], hist["val_acc"], "s--", ms=3, label="验证集准确率")
    axes[1].set_xlabel("训练轮次 (epoch)"); axes[1].set_ylabel("准确率")
    axes[1].set_title("Accuracy 变化曲线"); axes[1].legend(); axes[1].grid(alpha=0.3)
    if best_epoch:
        for ax in axes:
            ax.axvline(best_epoch, color="gray", ls=":", lw=1.2)
        axes[1].annotate(f"最优轮次 {best_epoch}", xy=(best_epoch, hist['val_acc'].max()),
                         xytext=(best_epoch + 2, hist['val_acc'].max() - 0.01), fontsize=9)
    fig.suptitle(title, y=1.0)
    plt.tight_layout()
    plt.savefig(path, dpi=200)
    plt.close()


def make_loader(X, y, shuffle=False):
    g = torch.Generator(); g.manual_seed(SEED)
    ds = TensorDataset(torch.tensor(X[:, None, :]), torch.tensor(y - 1, dtype=torch.long))
    return DataLoader(ds, batch_size=BATCH_SIZE, shuffle=shuffle,
                      generator=g if shuffle else None)


def main():
    set_seed()
    X_tr, X_te, y_tr, y_te = load_split()

    # ---------- 基线模型输入：StandardScaler ----------
    scaler = StandardScaler().fit(X_tr)
    Xtr_std = scaler.transform(X_tr).astype(np.float32)
    Xte_std = scaler.transform(X_te).astype(np.float32)
    # ---------- 优化模型输入：逐样本 z-score ----------
    Xtr_pz, Xte_pz = zscore_per_sample(X_tr), zscore_per_sample(X_te)

    # 基线模型从训练集中划 10% 作验证集
    X_t, X_v, y_t, y_v = train_test_split(Xtr_std, y_tr, test_size=0.1,
                                          random_state=SEED, stratify=y_tr)
    train_loader = make_loader(X_t, y_t, shuffle=True)
    val_loader = make_loader(X_v, y_v)
    test_loader = make_loader(Xte_std, y_te)

    rows, preds, reports = [], {}, {}

    # ================= 1. 基线 CNN-Basic =================
    set_seed()
    model_base = CNN1D(use_bn=False, in_bn=False, dropout=0.0, channels=(16, 32, 64))
    opt_base = torch.optim.Adam(model_base.parameters(), lr=1e-3)
    crit_base = nn.CrossEntropyLoss()
    hist_base, pred_base, true_te, t_base, _ = train_model(
        "CNN-Basic", model_base, train_loader, val_loader, test_loader, opt_base, crit_base)
    hist_base.to_csv(RES_DIR / "dl_history_baseline.csv", index=False, encoding="utf-8-sig")
    plot_curves(hist_base, "基线 1D-CNN（CNN-Basic）训练过程曲线",
                FIG_DIR / "fig14_cnn_training_curves.png")
    preds["baseline"] = pred_base
    reports["baseline"] = classification_report(true_te, pred_base, labels=range(N_CLASSES),
                                                digits=4, zero_division=0)

    # ================= 2. 优化 CNN-Improved =================
    set_seed()
    X_t2, X_v2, y_t2, y_v2 = train_test_split(Xtr_pz, y_tr, test_size=0.1,
                                              random_state=SEED, stratify=y_tr)
    train_loader2 = make_loader(X_t2, y_t2, shuffle=True)
    val_loader2 = make_loader(X_v2, y_v2)
    test_loader2 = make_loader(Xte_pz, y_te)

    model_imp = CNN1D(use_bn=True, in_bn=True, dropout=0.3, channels=(32, 64, 128))
    opt_imp = torch.optim.AdamW(model_imp.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt_imp, T_max=EPOCHS)
    crit_imp = nn.CrossEntropyLoss(label_smoothing=0.05)
    hist_imp, pred_imp, _, t_imp, best_ep = train_model(
        "CNN-Improved", model_imp, train_loader2, val_loader2, test_loader2,
        opt_imp, crit_imp, sched, early_stop=False)
    hist_imp.to_csv(RES_DIR / "dl_history_improved.csv", index=False, encoding="utf-8-sig")
    plot_curves(hist_imp, "优化 1D-CNN（CNN-Improved：BN + Dropout + 标签平滑 + 余弦退火）训练过程曲线",
                FIG_DIR / "fig15_cnn_improved_curves.png")
    preds["improved"] = pred_imp
    reports["improved"] = classification_report(true_te, pred_imp, labels=range(N_CLASSES),
                                                digits=4, zero_division=0)

    # ================= 3. 汇总指标 =================
    for key, name, pred, t in [("baseline", "CNN-Basic（基线）", pred_base, t_base),
                               ("improved", "CNN-Improved（优化）", pred_imp, t_imp)]:
        rows.append({"模型": name,
                     "Accuracy": accuracy_score(true_te, pred),
                     "Precision(macro)": precision_score(true_te, pred, average="macro", zero_division=0),
                     "Recall(macro)": recall_score(true_te, pred, average="macro", zero_division=0),
                     "F1(macro)": f1_score(true_te, pred, average="macro", zero_division=0),
                     "F1(weighted)": f1_score(true_te, pred, average="weighted", zero_division=0),
                     "训练耗时(s)": t})
        (RES_DIR / f"classification_report_cnn_{key}.txt").write_text(
            f"模型：{name}\n\n{reports[key]}", encoding="utf-8")
        pd.DataFrame(confusion_matrix(true_te, pred, labels=range(N_CLASSES))).to_csv(
            RES_DIR / "confusion_matrix" / f"cm_cnn_{key}.csv", index=False, encoding="utf-8-sig")
    dl_df = pd.DataFrame(rows)
    dl_df.to_csv(RES_DIR / "dl_metrics.csv", index=False, encoding="utf-8-sig")
    print("\n===== 深度学习模型对比 =====")
    print(dl_df.round(4).to_string(index=False))

    # ================= 4. 对比图：指标 + 混淆矩阵 =================
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    mets = ["Accuracy", "Precision(macro)", "Recall(macro)", "F1(macro)"]
    x = np.arange(len(mets)); w = 0.36
    b1 = axes[0].bar(x - w / 2, dl_df.iloc[0][mets].astype(float), w, label="CNN-Basic", color="#8FAADC")
    b2 = axes[0].bar(x + w / 2, dl_df.iloc[1][mets].astype(float), w, label="CNN-Improved", color="#2F5597")
    for b in list(b1) + list(b2):
        axes[0].text(b.get_x() + b.get_width() / 2, b.get_height() + 0.005, f"{b.get_height():.4f}",
                     ha="center", va="bottom", fontsize=7.5, rotation=90)
    axes[0].set_xticks(x); axes[0].set_xticklabels(mets)
    axes[0].set_ylim(0.5, 1.09); axes[0].set_title("测试集指标对比"); axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.3)

    for ax, key, title in [(axes[1], "baseline", "CNN-Basic 混淆矩阵"),
                           (axes[2], "improved", "CNN-Improved 混淆矩阵")]:
        cm = confusion_matrix(true_te, preds[key], labels=range(N_CLASSES))
        ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(N_CLASSES)); ax.set_yticks(range(N_CLASSES))
        ax.set_xticklabels(CLASS_LABELS); ax.set_yticklabels(CLASS_LABELS)
        ax.set_xlabel("预测类别"); ax.set_ylabel("真实类别")
        ax.set_title(f"{title}（Acc={accuracy_score(true_te, preds[key]):.4f}）")
        for i in range(N_CLASSES):
            for j in range(N_CLASSES):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=9,
                        color="white" if cm[i, j] > cm.max() * 0.55 else "black")
    plt.tight_layout()
    fig.subplots_adjust(wspace=0.28)
    plt.savefig(FIG_DIR / "fig16_cnn_compare.png", dpi=200)
    plt.close()
    print("[OK] 附加题深度学习实验完成")


if __name__ == "__main__":
    main()