# -*- coding: utf-8 -*-
"""
03_optimize_svm.py
基础题第二部分：对表现最好的 SVM(RBF) 进行优化
  优化 1：PCA 降维（140 维 -> k 维），结合累计方差贡献率与维度扫描确定 k
  优化 2：在降维后的特征上网格搜索超参数 C、gamma（5 折分层交叉验证）
  对比：优化前 vs 优化后 指标、混淆矩阵、训练/预测耗时
输出：
  results/pca_variance.csv, pca_dimension_scan.csv, grid_search_svm.csv,
  feature_selection_compare.csv, optimization_comparison.csv, models/final_svm_pca.joblib
  figures/fig09 ~ fig12
"""
import time
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.decomposition import PCA
from sklearn.svm import SVC
from sklearn.pipeline import Pipeline
from sklearn.model_selection import (StratifiedKFold, RepeatedStratifiedKFold,
                                     cross_val_score, GridSearchCV)
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             classification_report, confusion_matrix)

from data_utils import (FIG_DIR, RES_DIR, MODEL_DIR, CLASS_LABELS, CLASS_NAMES,
                        N_CLASSES, RANDOM_STATE, load_split)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)


def metrics(y_true, y_pred):
    return {
        "Accuracy": accuracy_score(y_true, y_pred),
        "Precision(macro)": precision_score(y_true, y_pred, average="macro", zero_division=0),
        "Recall(macro)": recall_score(y_true, y_pred, average="macro", zero_division=0),
        "F1(macro)": f1_score(y_true, y_pred, average="macro", zero_division=0),
        "F1(weighted)": f1_score(y_true, y_pred, average="weighted", zero_division=0),
    }


def draw_cm(ax, cm, title):
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(N_CLASSES)); ax.set_yticks(range(N_CLASSES))
    ax.set_xticklabels(CLASS_LABELS); ax.set_yticklabels(CLASS_LABELS)
    ax.set_xlabel("预测类别"); ax.set_ylabel("真实类别", labelpad=8); ax.set_title(title)
    vmax = cm.max()
    for i in range(N_CLASSES):
        for j in range(N_CLASSES):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > vmax * 0.55 else "black", fontsize=10)
    return im


def main():
    X_tr, X_te, y_tr, y_te = load_split()
    scaler = StandardScaler()
    A = scaler.fit_transform(X_tr)
    B = scaler.transform(X_te)

    # ============ 1. PCA 方差贡献率分析 ============
    pca_full = PCA(random_state=RANDOM_STATE).fit(A)
    evr = pca_full.explained_variance_ratio_
    cum = np.cumsum(evr)
    pd.DataFrame({"主成分": np.arange(1, 141), "方差贡献率": evr, "累计方差贡献率": cum}).to_csv(
        RES_DIR / "pca_variance.csv", index=False, encoding="utf-8-sig")
    for k in [1, 5, 10, 15, 20, 30, 50, 60]:
        print(f"前 {k:3d} 个主成分累计方差贡献率: {cum[k-1]:.4f}")

    fig, ax1 = plt.subplots(figsize=(10, 4.8))
    ax1.bar(np.arange(1, 141), evr, color="#4C72B0", alpha=0.75, label="单个主成分方差贡献率")
    ax1.set_xlabel("主成分编号")
    ax1.set_ylabel("方差贡献率", color="#4C72B0")
    ax1.tick_params(axis="y", labelcolor="#4C72B0")
    ax2 = ax1.twinx()
    ax2.plot(np.arange(1, 141), cum, color="#C44E52", lw=2, label="累计方差贡献率")
    ax2.set_ylabel("累计方差贡献率", color="#C44E52")
    ax2.tick_params(axis="y", labelcolor="#C44E52")
    ax2.axhline(0.95, color="gray", ls="--", lw=1)
    k15 = int(np.searchsorted(cum, 0.90) + 1)
    ax2.axvline(15, color="#55A868", ls=":", lw=1.5)
    ax2.annotate(f"k=15 累计 {cum[14]*100:.2f}%", xy=(15, cum[14]), xytext=(35, 0.86),
                 arrowprops=dict(arrowstyle="->", color="#55A868"), color="#2E7D32")
    ax2.set_ylim(0, 1.05)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="center right")
    ax1.set_title("标准化后 140 维特征的 PCA 方差贡献率")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig09_pca_variance.png", dpi=200)
    plt.close()

    # ============ 2. 降维维度扫描：PCA 维数 k 对 SVM 的影响 ============
    ks = [2, 5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 120, 140]
    scan_rows = []
    for k in ks:
        if k == 140:   # 不降维，作为对照
            pipe = Pipeline([("svm", SVC(C=10, gamma="scale", random_state=RANDOM_STATE))])
        else:
            pipe = Pipeline([("pca", PCA(n_components=k, random_state=RANDOM_STATE)),
                             ("svm", SVC(C=10, gamma="scale", random_state=RANDOM_STATE))])
        cv_acc = cross_val_score(pipe, A, y_tr, cv=cv, scoring="accuracy", n_jobs=-1).mean()
        t0 = time.time(); pipe.fit(A, y_tr); t_fit = time.time() - t0
        t0 = time.time(); y_pred = pipe.predict(B); t_pred = time.time() - t0
        m = metrics(y_te, y_pred)
        nsv = int(pipe[-1].n_support_.sum())
        scan_rows.append({"主成分数k": k, "累计方差贡献率": cum[k-1] if k < 140 else 1.0,
                          "5折CV准确率": cv_acc, "测试集准确率": m["Accuracy"],
                          "测试集F1(macro)": m["F1(macro)"], "支持向量数": nsv,
                          "训练时间(s)": t_fit, "预测时间(s)": t_pred})
        print(f"k={k:3d} CV={cv_acc:.4f} testAcc={m['Accuracy']:.4f} "
              f"macroF1={m['F1(macro)']:.4f} nSV={nsv} fit={t_fit:.3f}s pred={t_pred:.3f}s")
    scan = pd.DataFrame(scan_rows)
    scan.to_csv(RES_DIR / "pca_dimension_scan.csv", index=False, encoding="utf-8-sig")

    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
    axes[0].plot(scan["主成分数k"], scan["5折CV准确率"], "o-", label="5折交叉验证准确率")
    axes[0].plot(scan["主成分数k"], scan["测试集准确率"], "s--", label="测试集准确率")
    axes[0].set_xlabel("PCA 主成分个数 k"); axes[0].set_ylabel("准确率")
    axes[0].set_title("SVM 准确率随 PCA 维数的变化")
    axes[0].grid(alpha=0.3); axes[0].legend()
    axes[1].plot(scan["主成分数k"], scan["测试集F1(macro)"], "^-", color="#C44E52", label="测试集 F1(macro)")
    axes[1].set_xlabel("PCA 主成分个数 k"); axes[1].set_ylabel("F1(macro)")
    axes[1].set_title("SVM 宏平均 F1 随 PCA 维数的变化")
    axes[1].grid(alpha=0.3); axes[1].legend()
    for ax in axes:
        ax.axvline(15, color="gray", ls=":", lw=1)
        ax.annotate("k=15", xy=(15, ax.get_ylim()[0]), xytext=(18, ax.get_ylim()[0] + 0.03), fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig10_pca_dimension_scan.png", dpi=200)
    plt.close()

    # ============ 3. 在 PCA(15) 特征上网格搜索 (C, gamma) ============
    # 单次 5 折 CV 的前几名差异只有 0.0003（约 1 个样本），随机性太大；
    # 因此采用 5 折 × 3 次重复的分层交叉验证，让参数选择更稳定
    K = 15
    rcv = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=RANDOM_STATE)
    pipe = Pipeline([("pca", PCA(n_components=K, random_state=RANDOM_STATE)),
                     ("svm", SVC(kernel="rbf", random_state=RANDOM_STATE))])
    param_grid = {"svm__C": [1, 2, 5, 10, 20, 50, 100],
                  "svm__gamma": [0.001, 0.005, 0.01, 0.02, "scale"]}
    t0 = time.time()
    gs = GridSearchCV(pipe, param_grid, cv=rcv, scoring="accuracy", n_jobs=-1,
                      return_train_score=True).fit(A, y_tr)
    print(f"\n网格搜索耗时 {time.time()-t0:.1f}s，共 {len(gs.cv_results_['params'])} 组参数（5折×3次重复CV）")
    print("最优参数:", gs.best_params_, " 交叉验证准确率: %.4f" % gs.best_score_)
    res_df = pd.DataFrame(gs.cv_results_)[["param_svm__C", "param_svm__gamma", "mean_train_score",
                                           "mean_test_score", "std_test_score", "rank_test_score"]]
    res_df.columns = ["C", "gamma", "训练集CV准确率", "验证集CV准确率", "CV标准差", "排名"]
    res_df = res_df.sort_values("排名")
    res_df_show = res_df.copy()
    res_df_show["gamma"] = res_df_show["gamma"].astype(str)
    res_df_show.to_csv(RES_DIR / "grid_search_svm.csv", index=False, encoding="utf-8-sig")
    print(res_df_show.head(10).round(4).to_string(index=False))

    # 热力图（只画数值型 gamma）
    sub = res_df[res_df["gamma"] != "scale"].copy()
    sub["gamma"] = sub["gamma"].astype(float)
    pivot = sub.pivot(index="C", columns="gamma", values="验证集CV准确率")
    fig, ax = plt.subplots(figsize=(8, 5.8))
    im = ax.imshow(pivot.values, cmap="YlGnBu", aspect="auto")
    ax.set_xticks(range(len(pivot.columns))); ax.set_xticklabels([f"{g:g}" for g in pivot.columns])
    ax.set_yticks(range(len(pivot.index))); ax.set_yticklabels([f"{c:g}" for c in pivot.index])
    ax.set_xlabel("gamma"); ax.set_ylabel("C")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v = pivot.values[i, j]
            ax.text(j, i, f"{v:.4f}", ha="center", va="center", fontsize=9,
                    color="white" if v > pivot.values.mean() + 0.003 else "black")
    plt.colorbar(im, ax=ax, label="5折×3次重复交叉验证准确率")
    ax.set_title(f"PCA({K}) + SVM 网格搜索验证集准确率热力图（5折×3次重复CV）")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig11_grid_search_heatmap.png", dpi=200)
    plt.close()

    # ============ 4. 特征选择方法对比（SelectKBest + SVM） ============
    fs_rows = []
    for kf in [10, 20, 40, 60, 80, 100, 140]:
        p = Pipeline([("sel", SelectKBest(f_classif, k=kf)),
                      ("svm", SVC(C=10, gamma="scale", random_state=RANDOM_STATE))])
        sc = cross_val_score(p, A, y_tr, cv=cv, scoring="accuracy", n_jobs=-1).mean()
        p.fit(A, y_tr); pr = p.predict(B)
        fs_rows.append({"特征数": kf, "5折CV准确率": sc, "测试集准确率": accuracy_score(y_te, pr),
                        "测试集F1(macro)": f1_score(y_te, pr, average="macro")})
        print(f"SelectKBest k={kf:3d} CV={sc:.4f} testAcc={accuracy_score(y_te, pr):.4f}")
    fs = pd.DataFrame(fs_rows)
    fs.to_csv(RES_DIR / "feature_selection_compare.csv", index=False, encoding="utf-8-sig")

    # ============ 5. 优化前后对比 ============
    # 优化前：140 维原始标准化特征 + SVM(C=10, gamma='scale')
    base_model = SVC(C=10, gamma="scale", random_state=RANDOM_STATE)
    t0 = time.time(); base_model.fit(A, y_tr); t_fit0 = time.time() - t0
    t0 = time.time(); pred0 = base_model.predict(B); t_pred0 = time.time() - t0
    m0 = metrics(y_te, pred0)

    # 优化后：标准化 -> PCA(15) -> 网格搜索得到的最优 SVM
    final_model = gs.best_estimator_
    t0 = time.time(); final_model.fit(A, y_tr); t_fit1 = time.time() - t0
    t0 = time.time(); pred1 = final_model.predict(B); t_pred1 = time.time() - t0
    m1 = metrics(y_te, pred1)
    best_C, best_gamma = gs.best_params_["svm__C"], gs.best_params_["svm__gamma"]
    print("\n最终模型: StandardScaler + PCA(15) + SVC(C=%s, gamma=%s)" % (best_C, best_gamma))

    comp = pd.DataFrame([
        {"模型": "优化前：SVM(140维, C=10, gamma=scale)", **m0, "输入维度": 140,
         "支持向量数": int(base_model.n_support_.sum()), "训练时间(s)": t_fit0, "预测时间(s)": t_pred0},
        {"模型": f"优化后：PCA(15)+SVM(C={best_C}, gamma={best_gamma})", **m1, "输入维度": K,
         "支持向量数": int(final_model[-1].n_support_.sum()), "训练时间(s)": t_fit1, "预测时间(s)": t_pred1},
    ])
    comp.to_csv(RES_DIR / "optimization_comparison.csv", index=False, encoding="utf-8-sig")
    print(comp.round(4).to_string(index=False))

    pd.DataFrame(confusion_matrix(y_te, pred0, labels=CLASS_LABELS)).to_csv(
        RES_DIR / "confusion_matrix" / "cm_svm_before.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(confusion_matrix(y_te, pred1, labels=CLASS_LABELS)).to_csv(
        RES_DIR / "confusion_matrix" / "cm_svm_after.csv", index=False, encoding="utf-8-sig")
    (RES_DIR / "classification_report_svm_after.txt").write_text(
        f"优化后模型：PCA(15)+SVM(C={best_C}, gamma={best_gamma})\n\n" +
        classification_report(y_te, pred1, labels=CLASS_LABELS, digits=4, zero_division=0),
        encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    draw_cm(axes[0], confusion_matrix(y_te, pred0, labels=CLASS_LABELS),
            f"优化前 SVM（Acc={m0['Accuracy']:.4f}）")
    draw_cm(axes[1], confusion_matrix(y_te, pred1, labels=CLASS_LABELS),
            f"优化后 PCA({K})+SVM（Acc={m1['Accuracy']:.4f}）")
    plt.tight_layout()
    fig.subplots_adjust(wspace=0.25)
    plt.savefig(FIG_DIR / "fig12_confusion_before_after.png", dpi=200)
    plt.close()

    mets = ["Accuracy", "Precision(macro)", "Recall(macro)", "F1(macro)", "F1(weighted)"]
    x = np.arange(len(mets)); w = 0.36
    fig, ax = plt.subplots(figsize=(10, 5))
    b1 = ax.bar(x - w / 2, [m0[m] for m in mets], w, label="优化前 SVM", color="#8FAADC")
    b2 = ax.bar(x + w / 2, [m1[m] for m in mets], w, label=f"优化后 PCA({K})+SVM", color="#2F5597")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.008,
                f"{b.get_height():.4f}", ha="center", va="bottom", fontsize=8, rotation=90)
    ax.set_xticks(x); ax.set_xticklabels(mets)
    ax.set_ylim(0.5, 1.08); ax.set_ylabel("指标值")
    ax.set_title("SVM 优化前后各项指标对比（测试集）")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig13_opt_before_after_bar.png", dpi=200)
    plt.close()

    # 保存完整流程模型（标准化 + PCA + SVM）
    full_pipe = Pipeline([("scaler", StandardScaler()),
                          ("pca", PCA(n_components=K, random_state=RANDOM_STATE)),
                          ("svm", SVC(kernel="rbf", C=best_C, gamma=best_gamma, random_state=RANDOM_STATE))])
    full_pipe.fit(X_tr, y_tr)
    joblib.dump(full_pipe, MODEL_DIR / "final_svm_pca.joblib")
    print("[OK] 优化实验完成，最终模型已保存")


if __name__ == "__main__":
    main()