# -*- coding: utf-8 -*-
"""
02_classic_models.py
基础题第一部分：经典机器学习方法对比
  有监督（5 种）：逻辑回归、高斯朴素贝叶斯、支持向量机(SVM-RBF)、决策树、随机森林
  无监督（2 种）：K-Means 聚类、高斯混合模型 GMM(EM 算法)
输出：
  results/model_comparison.csv              各监督模型指标对比
  results/classification_report_*.txt       各模型分类报告
  results/confusion_matrix/*.csv            混淆矩阵
  results/unsupervised_metrics.csv          无监督方法指标
  figures/fig04 ~ fig08                     学习曲线、混淆矩阵、指标对比、聚类评估图
"""
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold, learning_curve
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.cluster import KMeans
from sklearn.mixture import GaussianMixture
from sklearn.decomposition import PCA
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             classification_report, confusion_matrix,
                             silhouette_score, adjusted_rand_score, normalized_mutual_info_score,
                             homogeneity_score, completeness_score, v_measure_score)
from scipy.optimize import linear_sum_assignment
from sklearn.base import clone

from data_utils import (FIG_DIR, RES_DIR, CLASS_LABELS, CLASS_NAMES, N_CLASSES,
                        RANDOM_STATE, load_split)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
CM_DIR = RES_DIR / "confusion_matrix"
CM_DIR.mkdir(exist_ok=True)

# 5 种有监督模型（超参数取课程中常用的初始设置）
MODELS = {
    "logistic": ("逻辑回归", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)),
    "gnb": ("朴素贝叶斯", GaussianNB()),
    "svm": ("SVM(RBF)", SVC(C=10, gamma="scale", random_state=RANDOM_STATE)),
    "dt": ("决策树", DecisionTreeClassifier(random_state=RANDOM_STATE)),
    "rf": ("随机森林", RandomForestClassifier(n_estimators=200, random_state=RANDOM_STATE, n_jobs=-1)),
}


def plot_confusion(cm, title, ax, cmap="Blues"):
    im = ax.imshow(cm, cmap=cmap)
    ax.set_xticks(range(N_CLASSES))
    ax.set_yticks(range(N_CLASSES))
    ax.set_xticklabels([str(c) for c in CLASS_LABELS])
    ax.set_yticklabels([str(c) for c in CLASS_LABELS])
    ax.set_xlabel("预测类别")
    ax.set_ylabel("真实类别")
    ax.set_title(title)
    vmax = cm.max()
    for i in range(N_CLASSES):
        for j in range(N_CLASSES):
            val = cm[i, j]
            color = "white" if val > vmax * 0.55 else "black"
            ax.text(j, i, str(val), ha="center", va="center", color=color, fontsize=9)
    return im


def main():
    X_tr, X_te, y_tr, y_te = load_split()
    scaler = StandardScaler()
    Xtr_s = scaler.fit_transform(X_tr)      # 标准化只在训练集上 fit，防止信息泄露
    Xte_s = scaler.transform(X_te)
    print(f"训练集 {Xtr_s.shape}，测试集 {Xte_s.shape}")

    rows, preds, probs = [], {}, {}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    for key, (name, model) in MODELS.items():
        t0 = time.time()
        model.fit(Xtr_s, y_tr)
        t_fit = time.time() - t0
        t0 = time.time()
        y_pred = model.predict(Xte_s)
        t_pred = time.time() - t0
        preds[key] = y_pred

        acc = accuracy_score(y_te, y_pred)
        p_m = precision_score(y_te, y_pred, average="macro", zero_division=0)
        r_m = recall_score(y_te, y_pred, average="macro", zero_division=0)
        f_m = f1_score(y_te, y_pred, average="macro", zero_division=0)
        f_w = f1_score(y_te, y_pred, average="weighted", zero_division=0)
        rows.append({"模型": name, "Accuracy": acc, "Precision(macro)": p_m, "Recall(macro)": r_m,
                     "F1(macro)": f_m, "F1(weighted)": f_w,
                     "训练时间(s)": t_fit, "预测时间(s)": t_pred})

        # 分类报告
        rep = classification_report(y_te, y_pred, labels=CLASS_LABELS, digits=4, zero_division=0)
        (RES_DIR / f"classification_report_{key}.txt").write_text(
            f"模型：{name}\n\n{rep}", encoding="utf-8")
        # 混淆矩阵
        cm = confusion_matrix(y_te, y_pred, labels=CLASS_LABELS)
        pd.DataFrame(cm, index=[f"真实{c}" for c in CLASS_LABELS],
                     columns=[f"预测{c}" for c in CLASS_LABELS]).to_csv(
            CM_DIR / f"cm_{key}.csv", encoding="utf-8-sig")
        print(f"{name:8s} acc={acc:.4f} macroF1={f_m:.4f} fit={t_fit:.2f}s pred={t_pred:.3f}s")

    df = pd.DataFrame(rows)
    df.to_csv(RES_DIR / "model_comparison.csv", index=False, encoding="utf-8-sig")
    print("\n===== 监督模型对比 =====")
    print(df.round(4).to_string(index=False))

    # ---------------- 图 4：学习曲线（训练集准确率 / 交叉验证准确率随样本量变化） ----------------
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.5))
    axes = axes.ravel()
    train_sizes = np.linspace(0.1, 1.0, 8)
    lc_rows = []
    for ax, (key, (name, _)) in zip(axes, MODELS.items()):
        # 克隆一个未训练的模型副本用于绘制学习曲线
        model = clone(MODELS[key][1])
        if key == "rf":
            model.set_params(n_jobs=-1)
        sizes, tr_scores, va_scores = learning_curve(
            model, Xtr_s, y_tr, train_sizes=train_sizes, cv=cv, scoring="accuracy", n_jobs=-1)
        tr_mean, va_mean = tr_scores.mean(1), va_scores.mean(1)
        ax.plot(sizes, tr_mean, "o-", label="训练集准确率")
        ax.plot(sizes, va_mean, "s-", label="5折交叉验证准确率")
        ax.fill_between(sizes, va_mean - va_scores.std(1), va_mean + va_scores.std(1), alpha=0.15)
        ax.set_title(name)
        ax.set_xlabel("训练样本数量")
        ax.set_ylabel("准确率")
        ax.set_ylim(0.75, 1.02)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc="lower right")
        for s, a, b in zip(sizes, tr_mean, va_mean):
            lc_rows.append({"模型": name, "训练样本数": int(s), "训练集准确率": a, "交叉验证准确率": b})
    axes[-1].axis("off")
    fig.suptitle("5 种有监督模型的学习曲线（训练过程准确率变化）", y=0.995)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig04_learning_curves.png", dpi=200)
    plt.close()
    pd.DataFrame(lc_rows).to_csv(RES_DIR / "learning_curve_data.csv", index=False, encoding="utf-8-sig")

    # ---------------- 图 5：5 种模型混淆矩阵 ----------------
    fig, axes = plt.subplots(2, 3, figsize=(15, 9.5))
    axes = axes.ravel()
    for ax, (key, (name, _)) in zip(axes, MODELS.items()):
        cm = confusion_matrix(y_te, preds[key], labels=CLASS_LABELS)
        plot_confusion(cm, f"{name}（Acc={accuracy_score(y_te, preds[key]):.4f}）", ax)
    axes[-1].axis("off")
    fig.suptitle("5 种有监督模型在测试集上的多分类混淆矩阵", y=0.995)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig05_confusion_matrices.png", dpi=200)
    plt.close()

    # ---------------- 图 6：指标对比柱状图（分左右两幅，避免数值尺度差太大） ----------------
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
    colors = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3"]

    # 左：Accuracy 与 F1(weighted)
    mets1 = ["Accuracy", "F1(weighted)"]
    x = np.arange(len(mets1)); w = 0.15
    for i, row in df.iterrows():
        vals = [row[m] for m in mets1]
        bars = axes[0].bar(x + (i - 2) * w, vals, w, label=row["模型"], color=colors[i])
        for b, v in zip(bars, vals):
            axes[0].text(b.get_x() + b.get_width() / 2, v + 0.002, f"{v:.3f}",
                         ha="center", va="bottom", fontsize=7.5)
    axes[0].set_xticks(x); axes[0].set_xticklabels(mets1)
    axes[0].set_ylim(0.80, 1.0); axes[0].set_ylabel("指标值")
    axes[0].set_title("整体指标：Accuracy 与加权 F1")
    axes[0].grid(axis="y", alpha=0.3)

    # 右：宏平均 Precision / Recall / F1
    mets2 = ["Precision(macro)", "Recall(macro)", "F1(macro)"]
    x = np.arange(len(mets2))
    for i, row in df.iterrows():
        vals = [row[m] for m in mets2]
        bars = axes[1].bar(x + (i - 2) * w, vals, w, label=row["模型"], color=colors[i])
        for b, v in zip(bars, vals):
            axes[1].text(b.get_x() + b.get_width() / 2, v + 0.006, f"{v:.3f}",
                         ha="center", va="bottom", fontsize=7)
    axes[1].set_xticks(x); axes[1].set_xticklabels(mets2)
    axes[1].set_ylim(0.40, 0.82); axes[1].set_ylabel("指标值")
    axes[1].set_title("宏平均指标（受小类别影响更大）")
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].legend(fontsize=8, ncol=2, loc="upper right")

    fig.suptitle("5 种有监督模型各项评价指标对比（测试集）", y=0.99)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig06_model_comparison.png", dpi=200)
    plt.close()

    # ================= 无监督方法对比：K-Means 与 GMM(EM) =================
    print("\n===== 无监督方法 =====")
    # K-Means：肘部法 + 轮廓系数选 k
    ks = list(range(2, 10))
    inertias, sils = [], []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(Xtr_s)
        inertias.append(km.inertia_)
        sils.append(silhouette_score(Xtr_s, km.labels_))
    fig, ax1 = plt.subplots(figsize=(8, 4.5))
    ax1.plot(ks, inertias, "o-", color="#4C72B0", label="簇内平方和 SSE（inertia）")
    ax1.set_xlabel("聚类簇数 k")
    ax1.set_ylabel("SSE", color="#4C72B0")
    ax1.tick_params(axis="y", labelcolor="#4C72B0")
    ax2 = ax1.twinx()
    ax2.plot(ks, sils, "s--", color="#C44E52", label="轮廓系数")
    ax2.set_ylabel("轮廓系数", color="#C44E52")
    ax2.tick_params(axis="y", labelcolor="#C44E52")
    ax1.axvline(5, color="gray", ls=":", lw=1)
    ax1.set_title("K-Means 肘部法与轮廓系数曲线（虚线为真实类别数 k=5）")
    ax1.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig07_kmeans_elbow_silhouette.png", dpi=200)
    plt.close()
    pd.DataFrame({"k": ks, "SSE": inertias, "轮廓系数": sils}).to_csv(
        RES_DIR / "kmeans_k_selection.csv", index=False, encoding="utf-8-sig")

    def cluster_metrics(y_true, labels, name, extra=None):
        cm = confusion_matrix(y_true, labels)
        r, c = linear_sum_assignment(-cm)
        clu_acc = cm[r, c].sum() / len(y_true)      # 匈牙利匹配后的聚类准确率
        purity = cm.max(axis=0).sum() / len(y_true)  # 聚类纯度
        res = {"方法": name, "簇数": len(np.unique(labels)),
               "轮廓系数": silhouette_score(Xtr_s, labels),
               "ARI": adjusted_rand_score(y_true, labels),
               "NMI": normalized_mutual_info_score(y_true, labels),
               "同质性": homogeneity_score(y_true, labels),
               "完整性": completeness_score(y_true, labels),
               "V-measure": v_measure_score(y_true, labels),
               "聚类纯度": purity, "聚类准确率": clu_acc}
        if extra:
            res.update(extra)
        return res

    t0 = time.time()
    km5 = KMeans(n_clusters=N_CLASSES, n_init=10, random_state=RANDOM_STATE).fit(Xtr_s)
    t_km = time.time() - t0
    km_labels = km5.labels_

    t0 = time.time()
    gmm5 = GaussianMixture(n_components=N_CLASSES, covariance_type="full", max_iter=100,
                           random_state=RANDOM_STATE).fit(Xtr_s)
    t_gmm = time.time() - t0
    gmm_labels = gmm5.predict(Xtr_s)

    unsup = pd.DataFrame([
        cluster_metrics(y_tr, km_labels, "K-Means", {"迭代次数": km5.n_iter_, "耗时(s)": t_km}),
        cluster_metrics(y_tr, gmm_labels, "GMM(EM)", {"迭代次数": gmm5.n_iter_, "耗时(s)": t_gmm}),
    ])
    unsup.to_csv(RES_DIR / "unsupervised_metrics.csv", index=False, encoding="utf-8-sig")
    print(unsup.round(4).to_string(index=False))

    # 无监督聚类结果与真实标签的列联表
    pd.crosstab(pd.Series(y_tr, name="真实类别"), pd.Series(km_labels, name="KMeans簇")).to_csv(
        RES_DIR / "kmeans_crosstab.csv", encoding="utf-8-sig")
    pd.crosstab(pd.Series(y_tr, name="真实类别"), pd.Series(gmm_labels, name="GMM簇")).to_csv(
        RES_DIR / "gmm_crosstab.csv", encoding="utf-8-sig")

    # ---------------- 图 8：PCA 二维投影下的真实标签 / K-Means / GMM ----------------
    p2 = PCA(n_components=2, random_state=RANDOM_STATE).fit_transform(Xtr_s)
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    cmap = plt.get_cmap("tab10")
    for c in CLASS_LABELS:
        m = y_tr == c
        axes[0].scatter(p2[m, 0], p2[m, 1], s=8, alpha=0.7, color=cmap(c - 1),
                        label=CLASS_NAMES[c - 1])
    axes[0].set_title("真实类别标签")
    axes[0].legend(fontsize=7, markerscale=2)

    for ax, labels, title, score in [
        (axes[1], km_labels, "K-Means 聚类结果", adjusted_rand_score(y_tr, km_labels)),
        (axes[2], gmm_labels, "GMM(EM) 聚类结果", adjusted_rand_score(y_tr, gmm_labels)),
    ]:
        for c in range(N_CLASSES):
            m = labels == c
            ax.scatter(p2[m, 0], p2[m, 1], s=8, alpha=0.7, color=cmap(c), label=f"簇{c}")
        ax.set_title(f"{title}（ARI={score:.3f}）")
        ax.legend(fontsize=8, markerscale=2)
    for ax in axes:
        ax.set_xlabel("第一主成分")
        ax.set_ylabel("第二主成分")
    fig.suptitle("PCA 二维投影下的真实类别与两种无监督聚类结果（训练集）", y=0.99)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig08_cluster_scatter_pca.png", dpi=200)
    plt.close()
    print("[OK] 经典模型对比实验完成")


if __name__ == "__main__":
    main()