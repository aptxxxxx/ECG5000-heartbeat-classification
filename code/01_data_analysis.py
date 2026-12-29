# -*- coding: utf-8 -*-
"""
01_data_analysis.py
1) 读取原始 ARFF，另存为 UCR 常用的 txt 格式（第一列为类别标签）
2) 合并 5000 条后按类别分层 7:3 划分训练集 / 测试集，保存为 csv
3) 绘制类别分布图、各类别波形示例图、各类别平均波形图
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from data_utils import (DATA_DIR, FIG_DIR, RES_DIR, CLASS_LABELS, CLASS_NAMES,
                        N_SAMPLES, RANDOM_STATE, load_arff, split_full)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False


def arff_to_txt(name):
    """把 ARFF 转成 UCR 的 txt 格式：每行 = 标签 + 140 个采样值"""
    text = (DATA_DIR / f"{name}.arff").read_text(encoding="utf-8", errors="ignore")
    lines = [l.strip() for l in text.split("@data", 1)[1].splitlines() if l.strip()]
    out = []
    for l in lines:
        parts = l.split(",")
        label = parts[-1].strip()
        values = [p.strip() for p in parts[:-1]]
        out.append(label + " " + " ".join(values))
    (DATA_DIR / f"{name}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"[OK] {name}.txt 写出 {len(out)} 行")


def main():
    # ---------- 1. 原始数据转 txt ----------
    arff_to_txt("ECG5000_TRAIN")
    arff_to_txt("ECG5000_TEST")

    # ---------- 2. 合并、分层划分并保存 ----------
    X_tr, X_te, y_tr, y_te = split_full()
    cols = [f"t{i}" for i in range(1, N_SAMPLES + 1)]
    pd.DataFrame(X_tr, columns=cols).assign(label=y_tr).to_csv(
        DATA_DIR / "ECG5000_train.csv", index=False)
    pd.DataFrame(X_te, columns=cols).assign(label=y_te).to_csv(
        DATA_DIR / "ECG5000_test.csv", index=False)

    print(f"训练集: {X_tr.shape}  测试集: {X_te.shape}")
    info = pd.DataFrame({
        "类别": CLASS_NAMES,
        "总样本数": [(y_tr == c).sum() + (y_te == c).sum() for c in CLASS_LABELS],
        "训练集": [(y_tr == c).sum() for c in CLASS_LABELS],
        "测试集": [(y_te == c).sum() for c in CLASS_LABELS],
        "占比(%)": [round(((y_tr == c).sum() + (y_te == c).sum()) / 5000 * 100, 2) for c in CLASS_LABELS],
    })
    info.to_csv(RES_DIR / "class_distribution.csv", index=False, encoding="utf-8-sig")
    print(info.to_string(index=False))
    print("统计量: 最小值 %.4f 最大值 %.4f 均值 %.4f 标准差 %.4f" % (
        X_tr.min(), X_tr.max(), X_tr.mean(), X_tr.std()))

    # ---------- 3. 类别分布图 ----------
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(len(CLASS_LABELS))
    w = 0.38
    b1 = ax.bar(x - w / 2, info["训练集"], w, label="训练集 (3500)", color="#4C72B0")
    b2 = ax.bar(x + w / 2, info["测试集"], w, label="测试集 (1500)", color="#DD8452")
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 20, str(int(h)),
                ha="center", va="bottom", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(CLASS_NAMES)
    ax.set_ylabel("样本数量")
    ax.set_title("ECG5000 训练集与测试集的类别分布")
    ax.legend()
    ax.set_ylim(0, max(info["训练集"]) * 1.15)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig01_class_distribution.png", dpi=200)
    plt.close()

    # ---------- 4. 各类别波形示例 ----------
    fig, axes = plt.subplots(len(CLASS_LABELS), 1, figsize=(10, 10), sharex=True)
    rng = np.random.RandomState(RANDOM_STATE)
    t = np.arange(N_SAMPLES)
    for ax, c in zip(axes, CLASS_LABELS):
        idx = np.where(y_tr == c)[0]
        chosen = rng.choice(idx, size=min(3, len(idx)), replace=False)
        for i in chosen:
            ax.plot(t, X_tr[i], lw=1, alpha=0.85)
        ax.set_ylabel(CLASS_NAMES[c - 1], rotation=0, ha="right", va="center")
        ax.grid(alpha=0.3)
    axes[-1].set_xlabel("采样点序号")
    fig.suptitle("ECG5000 各类别心搏波形示例（每个类别随机 3 条）", y=0.995)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig02_waveform_samples.png", dpi=200)
    plt.close()

    # ---------- 5. 各类别平均波形 ----------
    fig, ax = plt.subplots(figsize=(10, 5))
    for c in CLASS_LABELS:
        data_c = X_tr[y_tr == c]
        mean_c, std_c = data_c.mean(0), data_c.std(0)
        ax.plot(t, mean_c, lw=1.8, label=f"{CLASS_NAMES[c-1]} (n={(y_tr == c).sum()})")
        ax.fill_between(t, mean_c - std_c, mean_c + std_c, alpha=0.12)
    ax.set_xlabel("采样点序号")
    ax.set_ylabel("幅值（标准化前）")
    ax.set_title("各类别心搏的平均波形（阴影为 ±1 标准差）")
    ax.legend(fontsize=8, ncol=2)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig03_class_mean_waveform.png", dpi=200)
    plt.close()
    print("[OK] 图 fig01 ~ fig03 已保存到 figures/")


if __name__ == "__main__":
    main()