# -*- coding: utf-8 -*-
"""
05_make_report.py
读取 results 目录下的实验结果，用 python-docx 生成《实验报告.docx》
排版：A4、页边距 2.5 cm、正文五号宋体 1.5 倍行距、首行缩进 2 字符、三线表、图题在图下、表题在表上、页脚页码
"""
import re
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from data_utils import ROOT, FIG_DIR, RES_DIR

OUT = ROOT / "实验报告.docx"


# ============================ 基础工具函数 ============================
def set_run_font(run, ascii_font="Times New Roman", east_asia="宋体", size=None,
                 bold=None, color=None, italic=None):
    run.font.name = ascii_font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rFonts.get(qn(attr)) is not None:
            del rFonts.attrib[qn(attr)]
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_asia)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color


def style_font(style, ascii_font, east_asia, size, bold=False):
    style.font.name = ascii_font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rFonts.get(qn(attr)) is not None:
            del rFonts.attrib[qn(attr)]
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_asia)


CITE_RE = re.compile(r"(\[\[\d+(?:-\d+)?\]\])")


def add_body(doc, text, indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    """正文段落：五号宋体，1.5 倍行距，首行缩进 2 字符；支持 [[n]] 上标引用标记"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = align
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(21) if indent else Pt(0)
    for seg in CITE_RE.split(text):
        if not seg:
            continue
        if CITE_RE.fullmatch(seg):
            r = p.add_run(seg.replace("[[", "[").replace("]]", "]"))
            set_run_font(r, size=10.5)
            r.font.superscript = True
        else:
            r = p.add_run(seg)
            set_run_font(r, size=10.5)
    return p


def add_h1(doc, text):
    p = doc.add_paragraph(style="Heading 1")
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", "黑体", 12, bold=False, color=RGBColor(0, 0, 0))
    pf = p.paragraph_format
    pf.space_before = Pt(12); pf.space_after = Pt(6)
    pf.line_spacing = 1.5; pf.first_line_indent = Pt(0)
    pf.keep_with_next = True
    return p


def add_h2(doc, text):
    p = doc.add_paragraph(style="Heading 2")
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", "黑体", 10.5, bold=False, color=RGBColor(0, 0, 0))
    pf = p.paragraph_format
    pf.space_before = Pt(6); pf.space_after = Pt(3)
    pf.line_spacing = 1.5; pf.first_line_indent = Pt(0)
    pf.keep_with_next = True
    return p


def add_caption(doc, text, before=3, after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.0
    pf.space_before = Pt(before); pf.space_after = Pt(after)
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", "黑体", 9, bold=False)
    return p


def add_figure(doc, filename, caption, width_cm):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.space_before = Pt(6); pf.space_after = Pt(2)
    pf.keep_with_next = True
    run = p.add_run()
    run.add_picture(str(FIG_DIR / filename), width=Cm(width_cm))
    add_caption(doc, caption, before=0, after=8)


def _set_cell_text(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.0
    pf.space_before = Pt(1.5); pf.space_after = Pt(1.5)
    r = p.add_run(str(text))
    set_run_font(r, "Times New Roman", "宋体", 9, bold=bold)
    # 单元格垂直居中
    tcPr = cell._tc.get_or_add_tcPr()
    vAlign = OxmlElement("w:vAlign"); vAlign.set(qn("w:val"), "center"); tcPr.append(vAlign)


def add_three_line_table(doc, headers, rows, widths, first_col_left=True):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout"); layout.set(qn("w:type"), "fixed"); tblPr.append(layout)

    # 三线表边框：顶线 1pt、底线 1pt，无竖线和内部横线
    borders = OxmlElement("w:tblBorders")
    for tag, sz in (("top", 8), ("left", 0), ("bottom", 8), ("right", 0), ("insideH", 0), ("insideV", 0)):
        el = OxmlElement(f"w:{tag}")
        if sz:
            el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0"); el.set(qn("w:color"), "000000")
        else:
            el.set(qn("w:val"), "none"); el.set(qn("w:sz"), "0")
            el.set(qn("w:space"), "0"); el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)

    # 表头
    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); trPr.append(th)
    cant = OxmlElement("w:cantSplit"); trPr.append(cant)
    for j, h in enumerate(headers):
        cell = hdr.cells[j]
        _set_cell_text(cell, h, bold=True)
        cell.width = Cm(widths[j])
        tcPr = cell._tc.get_or_add_tcPr()
        tcB = OxmlElement("w:tcBorders")
        btm = OxmlElement("w:bottom"); btm.set(qn("w:val"), "single"); btm.set(qn("w:sz"), "4")
        btm.set(qn("w:space"), "0"); btm.set(qn("w:color"), "000000")
        tcB.append(btm); tcPr.append(tcB)

    # 数据行
    for i, row in enumerate(rows):
        tr = table.rows[i + 1]
        trPr = tr._tr.get_or_add_trPr(); trPr.append(OxmlElement("w:cantSplit"))
        for j, val in enumerate(row):
            cell = tr.cells[j]
            align = WD_ALIGN_PARAGRAPH.LEFT if (j == 0 and first_col_left) else WD_ALIGN_PARAGRAPH.CENTER
            _set_cell_text(cell, val, bold=False, align=align)
            cell.width = Cm(widths[j])
    for j, w in enumerate(widths):
        table.columns[j].width = Cm(w)
    return table


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman"); rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rPr.append(rFonts)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "18"); rPr.append(sz)
    r.append(rPr)
    t = OxmlElement("w:t"); t.text = "1"; r.append(t)
    fld.append(r)
    p._p.append(fld)


def f4(v):
    return f"{float(v):.4f}"


# ============================ 开始生成文档 ============================
def main():
    doc = Document()

    # 页面设置
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Cm(2.5)
    add_page_number_footer(sec)

    # 样式设置
    normal = doc.styles["Normal"]
    style_font(normal, "Times New Roman", "宋体", 10.5)
    npf = normal.paragraph_format
    npf.line_spacing = 1.5; npf.space_before = Pt(0); npf.space_after = Pt(0)
    style_font(doc.styles["Heading 1"], "Times New Roman", "黑体", 12, bold=False)
    style_font(doc.styles["Heading 2"], "Times New Roman", "黑体", 10.5, bold=False)

    # 读取结果数据
    dist = pd.read_csv(RES_DIR / "class_distribution.csv")
    model_df = pd.read_csv(RES_DIR / "model_comparison.csv")
    unsup = pd.read_csv(RES_DIR / "unsupervised_metrics.csv")
    opt = pd.read_csv(RES_DIR / "optimization_comparison.csv")
    dl = pd.read_csv(RES_DIR / "dl_metrics.csv")
    scan = pd.read_csv(RES_DIR / "pca_dimension_scan.csv")
    grid = pd.read_csv(RES_DIR / "grid_search_svm.csv", dtype=str)
    fs = pd.read_csv(RES_DIR / "feature_selection_compare.csv")

    # ====================== 题名与作者 ======================
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.3
    r = p.add_run("基于多类机器学习与一维卷积网络的 ECG5000 心搏分类实验")
    set_run_font(r, "Times New Roman", "黑体", 18, bold=False)

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0); p.paragraph_format.space_after = Pt(2)
    r = p.add_run("曾楷杰　智能2401班　学号：2024040293")
    set_run_font(r, "Times New Roman", "楷体", 12)

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0); p.paragraph_format.space_after = Pt(10)
    r = p.add_run("（《人工智能基础》课程大作业实验报告）")
    set_run_font(r, "Times New Roman", "宋体", 9)

    # ====================== 中文摘要 ======================
    abstract_cn = (
        "心电心搏分类是心律失常辅助诊断的基础任务。本文以 UCR 时间序列数据集 ECG5000 为对象，"
        "完成从经典机器学习到深度学习的五分类对比实验。数据合并后按类别分层划分为 3500 条训练样本和 1500 条测试样本，"
        "选取逻辑回归、高斯朴素贝叶斯、支持向量机（RBF 核）、决策树和随机森林五种有监督方法，"
        "并以 K-Means 和高斯混合模型（EM 算法）两种无监督方法作对比。测试集上 SVM 表现最好，准确率为 95.47%，"
        "宏平均 F1 为 0.6275；随机森林次之，准确率为 95.13%。针对 SVM，引入主成分分析将 140 维波形压缩到 15 维"
        "（累计方差贡献率 94.23%），再用 5 折×3 次重复分层交叉验证对惩罚系数 C 和核参数 gamma 做网格搜索，"
        "最优模型准确率提升至 95.87%，宏平均 F1 提升至 0.6888，支持向量数由 732 降到 585。"
        "附加题构建一维卷积神经网络，经批归一化、Dropout、标签平滑和余弦退火学习率优化后，"
        "测试集准确率由 94.47% 提高到 96.13%。实验表明，降维与正则化能够缓解小样本和类别不平衡带来的过拟合，"
        "类别 5 等少数类样本不足仍是各模型共同的误差来源。"
    )
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.4; pf.space_after = Pt(2); pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run("摘要："); set_run_font(r, "Times New Roman", "黑体", 9)
    r = p.add_run(abstract_cn); set_run_font(r, "Times New Roman", "仿宋", 9)

    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.4; pf.space_after = Pt(10); pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run("关键词："); set_run_font(r, "Times New Roman", "黑体", 9)
    r = p.add_run("ECG5000；心搏分类；支持向量机；主成分分析；一维卷积神经网络")
    set_run_font(r, "Times New Roman", "仿宋", 9)

    # ====================== 英文题名与摘要 ======================
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format; pf.first_line_indent = Pt(0); pf.space_before = Pt(6); pf.space_after = Pt(2); pf.line_spacing = 1.3
    r = p.add_run("Beat Classification on ECG5000 with Classical Machine Learning and One-Dimensional Convolutional Networks")
    set_run_font(r, "Times New Roman", "黑体", 13, bold=False)

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format; pf.first_line_indent = Pt(0); pf.space_after = Pt(4)
    r = p.add_run("ZENG Kaijie　(Intelligent Science 2401, Student ID: 2024040293)")
    set_run_font(r, "Times New Roman", "宋体", 10.5)

    abstract_en = (
        "This report studies five-class heartbeat classification on the UCR ECG5000 dataset. "
        "After merging the official split and re-splitting by class stratification, 3500 training and 1500 test beats were obtained. "
        "Five supervised methods (logistic regression, Gaussian naive Bayes, RBF-kernel SVM, decision tree and random forest) "
        "were compared with two unsupervised methods (K-Means and Gaussian mixture model solved by EM). "
        "On the test set, SVM achieved the best accuracy of 95.47% with a macro-F1 of 0.6275, followed by random forest (95.13%). "
        "For SVM, principal component analysis reduced the 140-dimensional waveform to 15 principal components "
        "(94.23% cumulative explained variance), and a grid search over C and gamma with repeated stratified 5-fold cross-validation "
        "improved the accuracy to 95.87%, the macro-F1 to 0.6888, and reduced the number of support vectors from 732 to 585. "
        "In the bonus task, a one-dimensional convolutional neural network was optimized with batch normalization, dropout, "
        "label smoothing and cosine-annealing learning rate, raising the test accuracy from 94.47% to 96.13%. "
        "The results show that dimensionality reduction and regularization alleviate overfitting caused by limited samples and class imbalance, "
        "while the scarcity of minority classes such as class 5 remains the main source of error."
    )
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.4; pf.space_after = Pt(2); pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run("Abstract: "); set_run_font(r, "Times New Roman", "黑体", 9, bold=True)
    r = p.add_run(abstract_en); set_run_font(r, "Times New Roman", "宋体", 9)

    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.4; pf.space_after = Pt(6); pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run("Keywords: "); set_run_font(r, "Times New Roman", "黑体", 9, bold=True)
    r = p.add_run("ECG5000; heartbeat classification; support vector machine; principal component analysis; 1D-CNN")
    set_run_font(r, "Times New Roman", "宋体", 9)

    # ====================== 1 数据集背景与任务描述 ======================
    add_h1(doc, "1 数据集背景与任务描述")
    add_h2(doc, "1.1 数据集背景")
    add_body(doc,
        "ECG5000 是 UCR 时间序列分类档案中的心电心搏数据集，原始信号取自 PhysioNet 的 BIDMC 充血性心力衰竭数据库（chfdb）"
        "的 chf07 记录[[1-2]]。该数据先由 20 小时连续心电信号中提取出单个心搏，再经插值统一为相同长度，最终随机选取 5000 条心搏。"
        "每条样本包含 140 个等间隔采样点，按心搏形态与节律标注为 5 类：1 为正常心搏（N），2 为 R-on-T 型室性早搏（R-on-T PVC），"
        "3 为室性早搏（PVC），4 为室上性早搏（SP 或 EB），5 为未分类心搏（UB）。数据全部来自同一名患者，个体差异较小，"
        "分类难点主要集中在形态相近的异常心搏之间。")
    add_h2(doc, "1.2 任务描述与数据分布")
    add_body(doc,
        "大作业要求任选数据集完成分类或预测任务。本文选择 ECG5000 的五分类任务：输入一条 140 点的心电波形，输出其所属的心搏类别。"
        "原始数据以 ARFF 格式提供，包含官方划分的 500 条训练样本和 4500 条测试样本。统计发现官方训练集中类别 5 仅有 2 条样本，"
        "若直接使用该划分，模型几乎无法学习这一类别，测试指标也会被类别 1 和类别 2 主导。因此本文将两部分合并为 5000 条完整数据，"
        "再按类别分层以 7:3 的比例划分训练集（3500 条）和测试集（1500 条），随机种子固定为 42，使各类别在两个子集中的比例保持一致。"
        "各类别的样本数量见表1和图1。")
    add_caption(doc, "表1 ECG5000 各类别样本分布", before=6, after=3)
    rows = [[r_["类别"], str(int(r_["总样本数"])), str(int(r_["训练集"])), str(int(r_["测试集"])), f"{r_['占比(%)']:.2f}"]
            for _, r_ in dist.iterrows()]
    add_three_line_table(doc, ["类别", "总样本数", "训练集", "测试集", "占比/%"], rows, [3.8, 2.6, 2.6, 2.6, 2.4])
    add_body(doc,
        "由表1可知，类别 1 和类别 2 合计占全部样本的 93.72%，而类别 3、4、5 分别只占 1.92%、3.88% 和 0.48%，"
        "最大类与最小类的样本数相差约 122 倍，属于典型的不平衡多分类问题。这意味着准确率容易被多数类拉高，评价时需要同时关注宏平均指标和各类别召回率。")
    add_figure(doc, "fig01_class_distribution.png", "图1 ECG5000 训练集与测试集的类别分布", 12.5)
    add_body(doc,
        "图2给出了每个类别随机 3 条样本的波形，图3给出了各类别的平均波形及 ±1 标准差范围。可以看出，类别 1、2、4 的 QRS 波群位置相近，"
        "整体轮廓相似，差异主要在 R 波峰值前后的下降与回升形态；类别 3 在前段（采样点 0～15）下降更深、恢复更慢；类别 5 的样本形态差异较大，"
        "平均波形的标准差范围明显更宽。此外，波形在相邻采样点之间高度相关，这一特点也解释了后文 PCA 仅用少量主成分就能保留绝大部分方差的现象。")
    add_figure(doc, "fig02_waveform_samples.png", "图2 各类别心搏波形示例（每个类别随机 3 条）", 11.5)
    add_figure(doc, "fig03_class_mean_waveform.png", "图3 各类别心搏的平均波形（阴影为 ±1 标准差）", 13.5)

    # ====================== 2 实验方法与流程 ======================
    add_h1(doc, "2 实验方法与流程")
    add_h2(doc, "2.1 实验环境与数据预处理")
    add_body(doc,
        "实验在本机 Windows 环境下完成，Python 版本为 3.13，主要依赖 scikit-learn 1.10.0[[9]]、PyTorch 2.13.0（CPU 版）、"
        "NumPy 2.5.2[[10]]、pandas 3.1.2 和 Matplotlib 3.11.1。整个流程分为四个脚本：数据整理与可视化（01_data_analysis.py）、"
        "经典模型对比（02_classic_models.py）、SVM 优化（03_optimize_svm.py）和附加题深度学习（04_deep_learning.py），"
        "公共的数据读取函数放在 data_utils.py 中。原始 ARFF 数据另存为 UCR 常用的 txt 格式，实际使用的训练集与测试集保存为 "
        "ECG5000_train.csv 和 ECG5000_test.csv。")
    add_body(doc,
        "原始数据无缺失值和异常标记。由于 140 个采样点的取值范围不同，实验对特征做 z-score 标准化，即减去训练集均值、除以训练集标准差；"
        "标准化参数只在训练集上拟合，再应用到测试集，避免测试集信息泄露到训练过程中。附加题中另尝试了逐样本标准化，"
        "即对每条心搏单独减均值、除以标准差，以减弱基线漂移和幅值差异的影响。")

    add_h2(doc, "2.2 有监督方法")
    add_body(doc, "实验选取课程中讲过的 5 种经典有监督方法，均使用 scikit-learn 实现，超参数取常用初始设置，具体见表2。")
    for t in [
        "（1）逻辑回归：用线性模型计算各类别的得分，经 Softmax 函数转换为概率，训练时最小化交叉熵损失，最大迭代次数设为 1000。",
        "（2）高斯朴素贝叶斯：假设给定类别后各特征条件独立且服从高斯分布，由训练集直接估计各类别的均值、方差与先验概率，"
        "预测时取后验概率最大的类别。该方法不需要迭代训练，计算量最小。",
        "（3）支持向量机（SVM）[[3]]：使用 RBF 核函数，在高维特征空间中寻找最大间隔分类超平面，多分类采用一对一（one-vs-one）策略，"
        "惩罚系数 C 取 10，gamma 取 'scale'。",
        "（4）决策树[[5]]：采用 CART 算法，以基尼指数选择最优划分特征，递归分裂直至叶节点纯净，本文不限制树的最大深度。",
        "（5）随机森林[[4]]：以 200 棵 CART 决策树为基学习器，每棵树在自助采样集上训练，分裂时随机抽取候选特征，预测时按多数投票决定类别。",
    ]:
        add_body(doc, t)
    add_caption(doc, "表2 5 种有监督模型的参数设置", before=6, after=3)
    add_three_line_table(doc, ["模型", "方法类型与核心思想", "主要参数设置"], [
        ["逻辑回归", "线性分类模型，Softmax 输出类别概率，交叉熵损失", "max_iter=1000"],
        ["高斯朴素贝叶斯", "生成式模型，特征条件独立且服从高斯分布", "默认参数（var_smoothing=1e-9）"],
        ["SVM(RBF)", "最大间隔分类器，核技巧处理非线性边界", "kernel='rbf'，C=10，gamma='scale'"],
        ["决策树", "CART 树，基尼指数划分特征", "不限制最大深度"],
        ["随机森林", "Bagging 集成 200 棵决策树，多数投票", "n_estimators=200"],
    ], [2.8, 7.2, 6.0])

    add_h2(doc, "2.3 无监督方法")
    add_body(doc,
        "为满足分类任务需加入无监督方法对比的要求，实验选取 K-Means 与高斯混合模型（GMM，用 EM 算法求解）两种方法，"
        "均设簇数 k=5，在标准化后的训练集上聚类，再与真实标签比较。")
    add_body(doc,
        "（1）K-Means[[7]]：最小化各样本到所属簇中心的平方距离之和，交替执行“样本分配”和“簇中心更新”两步，n_init 取 10、随机种子取 42。")
    add_body(doc,
        "（2）GMM[[8]]：假设数据由 5 个高斯分布混合生成。E 步根据当前参数计算每个样本属于各高斯分量的后验概率，"
        "M 步用后验概率加权更新混合系数、均值向量和协方差矩阵，迭代至收敛（max_iter=100，协方差类型为 full）。")
    add_body(doc,
        "聚类评价同时采用内部指标和外部指标：内部指标为轮廓系数；外部指标包括调整兰德指数（ARI）、归一化互信息（NMI）、同质性、完整性、"
        "V-measure，以及聚类纯度（每个簇中多数类样本数之和占总样本的比例）和经匈牙利算法匹配类别后得到的聚类准确率。")

    add_h2(doc, "2.4 评价指标")
    add_body(doc,
        "对分类结果采用准确率（Accuracy）、精确率（Precision）、召回率（Recall）和 F1 值，并同时报告宏平均（macro）与加权平均（weighted）"
        "两种汇总方式。宏平均先分别计算每个类别的指标再取算术平均，各类别权重相同，能够反映模型在少数类上的表现；"
        "加权平均按各类别的测试样本数加权，接近整体准确率，反映模型在多数样本上的整体表现。此外绘制多分类混淆矩阵，"
        "直观展示误判集中在哪些类别之间。所有指标均基于 1500 条测试集样本计算。")

    # ====================== 3 经典模型实验结果与分析 ======================
    add_h1(doc, "3 经典模型实验结果与分析")
    add_h2(doc, "3.1 有监督模型指标对比")
    add_body(doc, "5 种有监督模型在测试集上的各项指标见表3，指标对比见图4，混淆矩阵见图5。")
    add_caption(doc, "表3 5 种有监督模型在测试集上的指标对比", before=6, after=3)
    rows = []
    for _, r_ in model_df.iterrows():
        rows.append([r_["模型"], f4(r_["Accuracy"]), f4(r_["Precision(macro)"]), f4(r_["Recall(macro)"]),
                     f4(r_["F1(macro)"]), f4(r_["F1(weighted)"]), f"{r_['训练时间(s)']:.3f}", f"{r_['预测时间(s)']:.3f}"])
    add_three_line_table(doc, ["模型", "Accuracy", "Precision (macro)", "Recall (macro)", "F1 (macro)",
                               "F1 (weighted)", "训练时间/s", "预测时间/s"], rows,
                         [2.3, 1.85, 1.95, 1.9, 1.85, 1.95, 2.0, 2.0])
    add_body(doc,
        "从表3可以看出，SVM(RBF) 在准确率（95.47%）、宏平均精确率（0.7107）、宏平均召回率（0.5848）和宏平均 F1（0.6275）四项上均为最高；"
        "随机森林的准确率（95.13%）和加权 F1（0.9419）略低于 SVM，但宏平均召回率只有 0.5379，比 SVM 低 4.7 个百分点；"
        "逻辑回归和决策树的准确率分别为 93.73% 和 91.47%；高斯朴素贝叶斯的准确率最低，为 87.07%。训练时间上，"
        "朴素贝叶斯最快（约 0.01 s），SVM 约 0.19 s，逻辑回归、随机森林和决策树在 0.4～0.8 s 之间，所有模型在 3500 条训练样本上的耗时都不足 1 s。")
    add_figure(doc, "fig06_model_comparison.png", "图4 5 种有监督模型各项评价指标对比（测试集）", 15.5)
    add_body(doc,
        "结合图5的混淆矩阵可以解释上述差异。5 个模型的错误几乎都集中在异常心搏之间：SVM 把 58 条类别 4 样本中的 30 条判为类别 2，"
        "把 29 条类别 3 样本中的 11 条判为类别 2，类别 5 的 7 条样本全部判错；类别 1 和类别 2 的 F1 分别达到 0.9915 和 0.9462。"
        "朴素贝叶斯的条件独立假设与相邻采样点强相关的实际情况不符，把 48 条类别 1 样本误判为类别 5，类别 3、4 的召回率也偏低。"
        "决策树在训练集上可以完全拟合，但单棵树的方差较大，泛化能力有限；随机森林通过 Bagging 降低了方差，准确率提升到 95.13%，"
        "但对类别 3、4 的识别仍弱于 SVM。逻辑回归是线性模型，对波形这种非线性分类边界只能做粗略划分。")
    add_figure(doc, "fig05_confusion_matrices.png", "图5 5 种有监督模型在测试集上的多分类混淆矩阵", 15.5)

    add_h2(doc, "3.2 训练过程（学习曲线）分析")
    add_body(doc,
        "为观察模型随训练样本增加的收敛过程，对每个模型在 5 折分层交叉验证下计算不同训练集规模（280 至 2800 条）的训练集准确率与验证准确率，"
        "结果见图6。")
    for t in [
        "逻辑回归：训练集准确率从 0.989 缓慢下降到 0.969，交叉验证准确率从 0.925 上升到 0.942，两条曲线逐渐靠近，说明模型容量适中，增加样本可稳定提升泛化性能。",
        "高斯朴素贝叶斯：训练集与验证准确率都在 0.87～0.93 之间且很早就走平，训练集准确率甚至随样本增加而下降，表明其误差主要来自模型假设过强，而不是样本不足。",
        "SVM(RBF)：训练集准确率约 0.98，验证准确率随样本增加从 0.93 升至 0.95，二者差距逐渐缩小，到 2800 条时验证曲线仍在缓慢上升，说明该模型对样本量仍有一定需求。",
        "决策树：训练集准确率始终为 1.0，验证准确率仅在 0.89～0.91 之间，过拟合最严重。",
        "随机森林：训练集准确率同样为 1.0，验证准确率从 0.935 提升到 0.95，优于单棵决策树，但训练集与验证集之间仍有约 5 个百分点的差距。",
    ]:
        add_body(doc, t)
    add_figure(doc, "fig04_learning_curves.png", "图6 5 种有监督模型的学习曲线（训练过程准确率变化）", 15.5)

    add_h2(doc, "3.3 无监督聚类对比")
    add_body(doc,
        "K-Means 需要预先指定簇数。图7给出了 k 从 2 到 9 的簇内平方和（SSE）与轮廓系数曲线：SSE 随 k 增大单调下降，"
        "在 k=4 之后下降速度明显放缓；轮廓系数在 k=4 时最大（0.3728），k=5 时为 0.2481。考虑到数据真实类别数为 5，"
        "为了与真实标签计算外部指标，实验仍取 k=5。")
    add_figure(doc, "fig07_kmeans_elbow_silhouette.png", "图7 K-Means 肘部法与轮廓系数曲线", 11.8)
    add_body(doc, "两种无监督方法在训练集上的评价指标见表4。K-Means 迭代 33 次，耗时约 0.20 s；GMM 迭代 24 次，耗时约 2.41 s。")
    add_caption(doc, "表4 K-Means 与 GMM(EM) 的聚类评价指标（训练集，k=5）", before=6, after=3)
    rows = []
    for _, r_ in unsup.iterrows():
        rows.append([r_["方法"], f4(r_["轮廓系数"]), f4(r_["ARI"]), f4(r_["NMI"]), f4(r_["同质性"]),
                     f4(r_["完整性"]), f4(r_["V-measure"]), f4(r_["聚类纯度"]), f4(r_["聚类准确率"])])
    add_three_line_table(doc, ["方法", "轮廓系数", "ARI", "NMI", "同质性", "完整性", "V-measure", "聚类纯度", "聚类准确率"],
                         rows, [1.9, 1.75, 1.7, 1.7, 1.75, 1.75, 1.85, 1.85, 1.95])
    add_body(doc,
        "由表4可知，GMM 在轮廓系数（0.2633）、ARI（0.6050）、NMI（0.5720）、同质性（0.6814）、完整性（0.4928）和聚类准确率（0.7680）上均优于 K-Means，"
        "ARI 从 0.5032 提高到 0.6050；两者的聚类纯度接近，分别为 0.9211 和 0.9220。")
    add_body(doc,
        "图8展示了 PCA 降到二维后的真实类别与两种聚类结果。正常心搏（类别 1）在投影中聚集最紧密，K-Means 仍将其拆成两个簇（1161 条和 768 条），"
        "原因是球形簇假设难以适应正常心搏内部的多峰分布；GMM 用协方差各自独立的椭圆高斯分量去拟合，对类别 1 与类别 2 的划分更接近真实边界。"
        "列联表显示，两类方法都把类别 3、4 的大多数样本并入类别 2 所在的簇，这与有监督模型在类别 3、4 上召回率偏低相互印证。"
        "总体来看，无监督聚类纯度虽然超过 0.92，但 ARI 仅在 0.50～0.61 之间，说明在原始波形空间中类间重叠明显，"
        "无监督方法可以揭示数据结构，但分类精度仍需要标签信息。")
    add_figure(doc, "fig08_cluster_scatter_pca.png", "图8 PCA 二维投影下的真实类别与两种无监督聚类结果（训练集）", 15.5)

    add_h2(doc, "3.4 最优模型选择与误差分析")
    add_body(doc,
        "综合准确率、宏平均 F1、加权 F1 以及训练预测速度，SVM(RBF) 是 5 种有监督方法中表现最好的模型，因此选为后续优化的对象。"
        "表5给出优化前 SVM 在各类别上的精确率、召回率和 F1。")
    add_caption(doc, "表5 优化前 SVM(RBF) 在测试集各类别上的分类报告", before=6, after=3)
    add_three_line_table(doc, ["类别", "精确率", "召回率", "F1", "测试样本数"], [
        ["1 正常(N)", "0.9864", "0.9966", "0.9915", "876"],
        ["2 R-on-T 早搏", "0.9153", "0.9792", "0.9462", "530"],
        ["3 室性早搏", "0.7895", "0.5172", "0.6250", "29"],
        ["4 室上性早搏", "0.8621", "0.4310", "0.5747", "58"],
        ["5 未分类", "0.0000", "0.0000", "0.0000", "7"],
    ], [3.6, 2.6, 2.6, 2.6, 2.6])
    add_body(doc,
        "从表5可见，SVM 在多数类上已接近上限，主要短板有三处。第一，类别 5 在训练集中只有 17 条、测试集中只有 7 条，模型从未将其预测正确；"
        "第二，类别 3 的召回率仅为 0.5172，类别 4 仅为 0.4310，两者超过一半的样本被误判为类别 2；第三，宏平均精确率 0.7107 明显低于准确率 95.47%，"
        "说明少数类上的错误对宏平均指标影响很大。由于类别 1 和类别 2 占测试集的 93.7%，模型只要把多数类分好，准确率就会很高，"
        "因此后续优化不能只看准确率，还要关注宏平均 F1 与各类别召回率的变化。")

    # ====================== 4 最优模型优化 ======================
    add_h1(doc, "4 最优模型优化")
    add_h2(doc, "4.1 优化思路")
    add_body(doc,
        "对 140 维原始波形，SVM(RBF) 需要在整个特征空间上计算样本间距离，而相邻采样点高度相关、信息冗余较大，距离计算也会受到微弱噪声的影响。"
        "此外，在 3500 条样本、5 个类别的情况下，模型参数对分类边界的形态影响明显。基于这两点，本文采用主成分分析（PCA）[[6]]对特征降维，"
        "再在降维后的特征上对 SVM 的 C 和 gamma 做网格搜索；同时尝试了基于 F 检验的 SelectKBest 特征选择和类别权重平衡作为对照方案。")

    add_h2(doc, "4.2 PCA 降维与主成分个数选择")
    add_body(doc,
        "对标准化后的训练集做 PCA，各主成分的方差贡献率及累计贡献率见图9和表6。第一主成分解释了 32.42% 的方差，前 5 个主成分累计达到 79.64%，"
        "前 10 个达到 90.39%，前 15 个达到 94.23%，前 20 个达到 95.66%。相邻采样点的高度相关性使大部分能量集中在前若干个正交方向上，"
        "因此可以用远少于 140 维的主成分表示原始波形。")
    add_caption(doc, "表6 前若干个主成分的累计方差贡献率", before=6, after=3)
    pca_rows = []
    for k_ in [5, 10, 15, 20, 30, 50, 60]:
        cumval = scan.loc[scan["主成分数k"] == k_, "累计方差贡献率"].values[0]
        pca_rows.append([str(k_), f"{cumval * 100:.2f}"])
    add_three_line_table(doc, ["主成分个数 k", "累计方差贡献率/%"], pca_rows, [4.2, 4.6])
    add_figure(doc, "fig09_pca_variance.png", "图9 标准化后 140 维特征的 PCA 方差贡献率", 14.8)
    add_body(doc,
        "为确定保留多少个主成分，令 k 依次取 2 至 140，在标准化训练集上以 StandardScaler→PCA→SVM(C=10, gamma='scale') 的流程做 5 折分层交叉验证，"
        "并在测试集上评估，结果见图10。当 k 从 2 增加到 8 时，测试准确率由 92.13% 快速上升到 95.53%；k 在 10～25 之间进入平台期，"
        "交叉验证准确率稳定在 0.950 左右，测试准确率在 95.6%～95.9% 之间；k=15 时 5 折交叉验证准确率为 0.9506、测试集准确率为 95.87%、"
        "宏平均 F1 为 0.6888，均为各取值中最好；k 继续增大到 30～140 时准确率基本持平或略有下降（k=140 时 95.47%），宏平均 F1 也回落到 0.63 附近。"
        "k 过小（如 2～5）会丢失类别 3、4、5 所需的细节，k 过大则把噪声和冗余方向重新引入。因此选择 k=15，此时累计方差贡献率为 94.23%，"
        "输入维度压缩到原来的 10.7%，支持向量数由 732 降到 585。")
    add_figure(doc, "fig10_pca_dimension_scan.png", "图10 SVM 准确率与宏平均 F1 随 PCA 维数的变化", 15.5)

    add_h2(doc, "4.3 超参数网格搜索")
    add_body(doc,
        "固定 PCA 主成分数为 15 后，对 SVM 的惩罚系数 C 与 RBF 核参数 gamma 做网格搜索。考虑到单次 5 折交叉验证中排名靠前的几组参数差异只有 0.0003"
        "（约相当于 1 个样本），随机性较大，实验采用 5 折×3 次重复的分层交叉验证，以减少划分随机性对参数选择的影响。C 的候选值为 {1, 2, 5, 10, 20, 50, 100}，"
        "gamma 的候选值为 {0.001, 0.005, 0.01, 0.02, 'scale'}，其中 gamma='scale' 即 1/(特征数×特征方差)，共 35 组组合，结果见图11和表7。")
    add_caption(doc, "表7 PCA(15)+SVM 网格搜索验证集准确率前 8 名（5 折×3 次重复分层交叉验证）", before=6, after=3)
    top8 = grid.head(8)
    rows = []
    for _, r_ in top8.iterrows():
        c_str = r_["C"]
        c_str = str(int(float(c_str))) if float(c_str).is_integer() else c_str
        g_str = r_["gamma"]
        g_str = str(int(float(g_str))) if g_str not in ("scale",) and float(g_str).is_integer() else g_str
        rows.append([str(int(r_["排名"])), c_str, g_str, f4(r_["训练集CV准确率"]), f4(r_["验证集CV准确率"]), f4(r_["CV标准差"])])
    add_three_line_table(doc, ["排名", "C", "gamma", "训练集 CV 准确率", "验证集 CV 准确率", "CV 标准差"], rows,
                         [1.5, 1.6, 1.9, 3.4, 3.4, 2.4])
    add_figure(doc, "fig11_grid_search_heatmap.png", "图11 PCA(15)+SVM 网格搜索验证集准确率热力图（5 折×3 次重复交叉验证）", 11.8)
    add_body(doc,
        "从表7和图11可以看出，最优组合为 C=10、gamma='scale'，重复交叉验证准确率为 0.9505±0.0060；前 8 名组合的验证准确率都在 0.9496～0.9505 之间，"
        "彼此差异远小于标准差，说明在该区域内模型对参数不敏感、稳定性好。热力图显示，当 gamma 增大到 0.02 时验证准确率明显下降"
        "（C=100、gamma=0.02 时降至 0.9279），因为核宽过窄会使模型只记住训练样本；C 过小（C=1）时正则化过强，准确率同样略有下降。"
        "最终选定 PCA(15)+SVM(C=10, gamma='scale') 作为优化后的模型。")

    add_h2(doc, "4.4 特征选择对照实验")
    add_body(doc,
        "为了与 PCA 降维比较，实验又用过滤式特征选择 SelectKBest（评分函数为方差分析的 F 值 f_classif）保留前 k 个原始采样点，再训练相同的 SVM，结果见表8。")
    add_caption(doc, "表8 SelectKBest 特征选择 + SVM(C=10, gamma='scale') 的结果", before=6, after=3)
    rows = [[str(int(r_["特征数"])), f4(r_["5折CV准确率"]), f4(r_["测试集准确率"]), f4(r_["测试集F1(macro)"])] for _, r_ in fs.iterrows()]
    add_three_line_table(doc, ["保留特征数 k", "5 折 CV 准确率", "测试集准确率", "测试集 F1(macro)"], rows, [2.6, 3.6, 3.6, 3.2])
    add_body(doc,
        "由表8可见，k=10 时测试准确率只有 93.47%，特征太少导致信息不足；k=40 时测试准确率 95.53%，宏平均 F1 为 0.6495；"
        "k=100 时交叉验证准确率最高（0.9511），但测试准确率为 95.40%；k=140 时即为原始模型（95.47%）。整体上，SelectKBest 没有带来一致的提升，"
        "且保留的特征数远多于 PCA 的 15 个。原因是 F 检验对每个采样点单独打分，忽略了相邻点之间的组合形态，而 PCA 的每个主成分都是 140 个采样点的线性组合，"
        "能够保留波形的整体轮廓信息。另外，实验还尝试在 SVM 中设置 class_weight='balanced'，测试准确率反而下降到 92.33%，宏平均召回率未见提高，"
        "说明简单的类别加权会让分类边界向少数类偏移、牺牲大量多数类样本，因此没有采用。")

    add_h2(doc, "4.5 优化前后结果对比")
    add_body(doc, "优化前后的指标对比见表9和表10，混淆矩阵对比见图12，指标柱状对比见图13。")
    add_caption(doc, "表9 SVM 优化前后的整体指标对比（测试集）", before=6, after=3)
    rows = []
    names = ["优化前：SVM（140 维）", "优化后：PCA(15)+SVM"]
    for i, (_, r_) in enumerate(opt.iterrows()):
        rows.append([names[i], f4(r_["Accuracy"]), f4(r_["Precision(macro)"]), f4(r_["Recall(macro)"]),
                     f4(r_["F1(macro)"]), f4(r_["F1(weighted)"]), str(int(r_["输入维度"])), str(int(r_["支持向量数"])),
                     f"{r_['训练时间(s)']:.3f} / {r_['预测时间(s)']:.3f}"])
    add_three_line_table(doc, ["模型", "Accuracy", "Precision (macro)", "Recall (macro)", "F1 (macro)", "F1 (weighted)",
                               "输入维度", "支持向量数", "训练/预测时间/s"], rows,
                         [3.0, 1.5, 1.55, 1.5, 1.5, 1.55, 1.35, 1.5, 2.35])
    add_body(doc,
        "优化后测试集准确率由 95.47% 提高到 95.87%（1500 条测试样本中多分对 6 条），宏平均精确率由 0.7107 提高到 0.8233，"
        "宏平均召回率由 0.5848 提高到 0.6314，宏平均 F1 由 0.6275 提高到 0.6888，加权 F1 由 0.9477 提高到 0.9532。"
        "模型输入维度从 140 降到 15，支持向量数从 732 降到 585，训练时间由 0.240 s 降到 0.122 s，预测时间由 0.147 s 降到 0.082 s。")
    add_caption(doc, "表10 SVM 优化前后各类别指标对比", before=6, after=3)
    add_three_line_table(doc, ["类别", "优化前精确率", "优化前召回率", "优化前 F1", "优化后精确率", "优化后召回率", "优化后 F1"], [
        ["1 正常(N)", "0.9864", "0.9966", "0.9915", "0.9898", "0.9966", "0.9932"],
        ["2 R-on-T 早搏", "0.9153", "0.9792", "0.9462", "0.9205", "0.9830", "0.9507"],
        ["3 室性早搏", "0.7895", "0.5172", "0.6250", "0.8095", "0.5862", "0.6800"],
        ["4 室上性早搏", "0.8621", "0.4310", "0.5747", "0.8966", "0.4483", "0.5977"],
        ["5 未分类", "0.0000", "0.0000", "0.0000", "0.5000", "0.1429", "0.2222"],
    ], [3.1, 2.1, 2.1, 1.95, 2.1, 2.1, 1.95])
    add_figure(doc, "fig12_confusion_before_after.png", "图12 SVM 优化前后的混淆矩阵对比", 14.8)
    add_body(doc,
        "从表10和图12看，类别 5 的召回率由 0 提高到 0.1429（7 条中识别出 1 条），精确率为 0.5000；类别 3 的召回率由 0.5172 提高到 0.5862，"
        "F1 由 0.6250 提高到 0.6800；类别 4 的召回率由 0.4310 微升到 0.4483；类别 1、2 保持稳定并略有提升。"
        "类别 4 仍有 30 条被判为类别 2，说明这类样本与类别 2 在形态上确实高度相似，仅靠 PCA 降维和参数调优难以根本解决，需要更细粒度的时序特征或非线性更强的模型。")
    add_figure(doc, "fig13_opt_before_after_bar.png", "图13 SVM 优化前后各项指标对比（测试集）", 13.5)

    # ====================== 5 附加题 ======================
    add_h1(doc, "5 附加题：基于一维卷积神经网络的深度学习分类")
    add_h2(doc, "5.1 网络结构与训练设置")
    add_body(doc,
        "心电波形是一维时序信号，相邻时刻的局部形态（如 QRS 波群的宽度和起伏）对类别判断起主要作用，因此附加题选择一维卷积神经网络（1D-CNN）[[11]]。"
        "网络输入为 1×140 的单通道波形，主体由 3 个卷积块组成：每个卷积块依次为 Conv1d、ReLU 和最大池化 MaxPool1d(2)，三层卷积的核长分别为 7、5、3，"
        "均采用相同填充以保持序列长度，每次池化使长度减半，经过三次池化后序列长度为 17。之后展平为一维向量，经 64 个神经元的全连接层输出 5 类得分。")
    add_body(doc,
        "为了体现优化过程，实验先训练结构简单的基线网络 CNN-Basic，再针对其过拟合问题设计改进网络 CNN-Improved，两者的具体配置见表11。"
        "基线模型采用 16/32/64 三个卷积通道，不加批归一化与 Dropout，使用 Adam 优化器[[12]]，学习率 1e-3，训练 40 轮，批大小 64，损失函数为普通交叉熵。"
        "改进模型将通道数增加到 32/64/128，在每个卷积层后加入批归一化（BatchNorm）[[14]]，在全连接层前后加入丢弃率 0.3 的 Dropout[[13]]，"
        "损失函数采用平滑系数 0.05 的标签平滑[[16]]，优化器改为带权重衰减的 AdamW[[17]]（学习率 1e-3，权重衰减 1e-4），"
        "并使用余弦退火策略将学习率逐步降到 0[[15]]，输入改为逐样本 z-score 标准化。两模型均从训练集中分层划出 10%（350 条）作为验证集，"
        "用于观察训练过程中的验证损失与准确率，测试集 1500 条只在训练结束后评估一次。")
    add_caption(doc, "表11 基线 1D-CNN 与优化 1D-CNN 的配置对比", before=6, after=3)
    add_three_line_table(doc, ["项目", "CNN-Basic（基线）", "CNN-Improved（优化）"], [
        ["输入标准化", "StandardScaler（按采样点标准化）", "逐样本 z-score 标准化"],
        ["卷积通道数", "16 / 32 / 64", "32 / 64 / 128"],
        ["卷积核长度", "7 / 5 / 3", "7 / 5 / 3"],
        ["池化方式", "每个卷积块后 MaxPool1d(2)", "每个卷积块后 MaxPool1d(2)"],
        ["批归一化", "无", "每个卷积层后 BatchNorm1d"],
        ["Dropout", "无", "0.3（全连接层前后）"],
        ["标签平滑", "无", "0.05"],
        ["优化器与学习率", "Adam，学习率 1e-3", "AdamW，学习率 1e-3，权重衰减 1e-4"],
        ["学习率调度", "固定学习率", "余弦退火（T_max=40）"],
        ["可训练参数量", "78,949", "175,365"],
    ], [3.6, 5.8, 6.4])

    add_h2(doc, "5.2 基线模型的训练过程与结果")
    add_body(doc,
        "图14为 CNN-Basic 的训练曲线。训练集损失从第 1 轮的 0.621 降到第 40 轮的 0.047，训练集准确率从 82.51% 升到 98.25%；"
        "验证集损失在第 16 轮达到较低值 0.198 后整体呈上升趋势，第 40 轮回升到 0.313，验证集准确率在 94.9%～95.7% 之间波动，不再随训练轮次提高。"
        "这是典型的过拟合：模型在训练集上的误差持续下降，但对未见样本的泛化能力停止改善。基线模型在测试集上的准确率为 94.47%，"
        "宏平均 F1 为 0.6189，加权 F1 为 0.9434，低于优化前的 SVM。")
    add_figure(doc, "fig14_cnn_training_curves.png", "图14 基线 1D-CNN（CNN-Basic）训练过程曲线", 15.5)

    add_h2(doc, "5.3 模型优化结果")
    add_body(doc,
        "图15为 CNN-Improved 的训练曲线。引入批归一化、Dropout、标签平滑、权重衰减和余弦退火后，训练集损失从 0.476 平稳下降到 0.280"
        "（标签平滑使损失存在约 0.25 的下界，不会无限接近 0），训练集准确率从 91.11% 升到 98.32%；验证集损失在整个训练过程中稳定在 0.356～0.376 之间，"
        "没有出现基线模型后期明显上升的现象，验证集准确率稳定在 95.1%～95.7% 之间，过拟合得到有效抑制。两个模型在测试集上的指标对比见表12。")
    add_figure(doc, "fig15_cnn_improved_curves.png", "图15 优化 1D-CNN（CNN-Improved）训练过程曲线", 15.5)
    add_caption(doc, "表12 两种 1D-CNN 模型在测试集上的指标对比", before=6, after=3)
    rows = []
    for _, r_ in dl.iterrows():
        rows.append([r_["模型"], f4(r_["Accuracy"]), f4(r_["Precision(macro)"]), f4(r_["Recall(macro)"]),
                     f4(r_["F1(macro)"]), f4(r_["F1(weighted)"]), f"{r_['训练耗时(s)']:.1f}"])
    add_three_line_table(doc, ["模型", "Accuracy", "Precision (macro)", "Recall (macro)", "F1 (macro)", "F1 (weighted)", "训练耗时/s"],
                         rows, [3.8, 1.85, 2.0, 1.95, 1.85, 1.95, 1.9])
    add_body(doc,
        "优化后测试集准确率由 94.47% 提高到 96.13%，提升 1.66 个百分点；宏平均精确率由 0.6075 提高到 0.6909，宏平均 F1 由 0.6189 提高到 0.6455，"
        "加权 F1 由 0.9434 提高到 0.9560。图16的混淆矩阵显示，改进模型对类别 3 的召回率由 0.5000 提高到 0.6897，对类别 2 的召回率由 0.9358 提高到 0.9830，"
        "对类别 1 的召回率由 0.9932 提高到 0.9989；类别 4 的召回率由 0.5000 降到 0.4483，类别 5 的 7 条样本仍全部判错。"
        "总体而言，改进措施在保持训练过程稳定的同时提高了整体准确率以及对多数类和类别 3 的识别效果，但少数类样本不足的问题仍未解决。")
    add_figure(doc, "fig16_cnn_compare.png", "图16 CNN-Basic 与 CNN-Improved 的指标及混淆矩阵对比", 15.5)

    add_h2(doc, "5.4 与经典方法的结果对比")
    add_body(doc, "将附加题模型与基础题模型放在一起比较，全部有监督模型和深度模型按测试集准确率排序见表13。")
    add_caption(doc, "表13 全部有监督模型与深度模型测试集结果汇总（按准确率排序）", before=6, after=3)
    add_three_line_table(doc, ["模型", "类型", "测试集准确率/%", "宏平均 F1", "备注"], [
        ["CNN-Improved（1D-CNN）", "深度学习", "96.13", "0.6455", "加权 F1 为 0.9560，整体最优"],
        ["PCA(15)+SVM（优化后）", "有监督", "95.87", "0.6888", "宏平均 F1 最高，经典模型最优"],
        ["SVM(RBF)（优化前）", "有监督", "95.47", "0.6275", "基础题 5 种方法中最优"],
        ["随机森林", "有监督", "95.13", "0.5804", "200 棵决策树，Bagging 集成"],
        ["逻辑回归", "有监督", "93.73", "0.5741", "线性模型"],
        ["决策树", "有监督", "91.47", "0.5254", "单棵树，训练集准确率 1.0"],
        ["朴素贝叶斯", "有监督", "87.07", "0.5043", "条件独立假设过强"],
    ], [4.6, 1.8, 2.6, 2.0, 5.0])
    add_body(doc,
        "由表13可知，深度学习模型 CNN-Improved 的测试集准确率最高（96.13%），加权 F1 也最高（0.9560）；优化后的 PCA(15)+SVM 准确率为 95.87%，"
        "但宏平均 F1 为 0.6888，高于 CNN-Improved 的 0.6455，主要原因是该模型在类别 5 上识别出了 1 条样本，而 CNN 对类别 5 的召回率为 0。"
        "两类方法各有侧重：SVM 训练快、参数少、在宏平均指标上更均衡；1D-CNN 能自动从波形中学习局部形态特征，在整体准确率上略占优势，"
        "但参数量约 17.5 万、训练耗时约 34 s，且对少数类仍然不敏感。")

    # ====================== 6 总结 ======================
    add_h1(doc, "6 总结")
    add_body(doc, "本文围绕 ECG5000 心搏五分类任务，完成了经典机器学习与深度学习的对比实验，主要结论如下。")
    for t in [
        "（1）在 5 种经典有监督方法中，SVM(RBF) 综合表现最好，测试集准确率为 95.47%，宏平均 F1 为 0.6275；随机森林准确率与其接近（95.13%），但宏平均召回率偏低；"
        "朴素贝叶斯受条件独立假设限制，准确率最低（87.07%）。学习曲线进一步说明决策树和随机森林存在明显过拟合，SVM 与逻辑回归的验证准确率仍随样本增加而提高。",
        "（2）无监督对比中，GMM(EM) 的 ARI（0.6050）和聚类准确率（76.80%）优于 K-Means（0.5032 和 66.11%），两者纯度均超过 0.92，但聚类结果与真实标签仍有明显差距，难以直接用于分类。",
        "（3）对 SVM 采用 PCA 降维与重复交叉验证网格搜索后，输入维度由 140 降到 15（保留 94.23% 的方差），测试集准确率提高到 95.87%，宏平均 F1 提高到 0.6888，"
        "支持向量数由 732 减至 585，训练与预测耗时约减半；SelectKBest 特征选择和类别加权的对照实验未带来提升。",
        "（4）附加题中，在基线 1D-CNN 上加入批归一化、Dropout、标签平滑、AdamW 与余弦退火，并改用逐样本标准化后，测试集准确率由 94.47% 提高到 96.13%，"
        "验证集损失在训练后期保持稳定，过拟合得到抑制。",
    ]:
        add_body(doc, t)
    add_body(doc,
        "实验仍存在不足：类别 5 在全部数据中只有 24 条（测试集 7 条），类别 3、4 的样本也偏少，所有模型在这几类上的召回率都不高；实验只采用一次 7:3 划分，"
        "没有做多次重复划分的统计检验；深度学习部分没有尝试过采样、代价敏感损失或注意力机制。后续可以尝试分层过采样、类别权重与标签平滑结合、集成学习以及"
        "1D-CNN 结合注意力机制等方法，进一步改善少数类识别效果。")

    # ====================== 参考文献 ======================
    add_h1(doc, "参考文献")
    refs = [
        "[1] Goldberger A L, Amaral L A N, Glass L, et al. PhysioBank, PhysioToolkit, and PhysioNet: components of a new research resource for complex physiologic signals[J]. Circulation, 2000, 101(23): e215-e220.",
        "[2] Dau H A, Bagnall A, Kamgar K, et al. The UCR time series archive[J]. IEEE/CAA Journal of Automatica Sinica, 2019, 6(6): 1293-1305.",
        "[3] Cortes C, Vapnik V. Support-vector networks[J]. Machine Learning, 1995, 20(3): 273-297.",
        "[4] Breiman L. Random forests[J]. Machine Learning, 2001, 45(1): 5-32.",
        "[5] Quinlan J R. Induction of decision trees[J]. Machine Learning, 1986, 1(1): 81-106.",
        "[6] Jolliffe I T. Principal Component Analysis[M]. 2nd ed. New York: Springer, 2002.",
        "[7] MacQueen J. Some methods for classification and analysis of multivariate observations[C]//Proceedings of the Fifth Berkeley Symposium on Mathematical Statistics and Probability. Berkeley: University of California Press, 1967: 281-297.",
        "[8] Dempster A P, Laird N M, Rubin D B. Maximum likelihood from incomplete data via the EM algorithm[J]. Journal of the Royal Statistical Society: Series B (Methodological), 1977, 39(1): 1-38.",
        "[9] Pedregosa F, Varoquaux G, Gramfort A, et al. Scikit-learn: machine learning in Python[J]. Journal of Machine Learning Research, 2011, 12: 2825-2830.",
        "[10] Harris C R, Millman K J, van der Walt S J, et al. Array programming with NumPy[J]. Nature, 2020, 585(7825): 357-362.",
        "[11] LeCun Y, Bottou L, Bengio Y, et al. Gradient-based learning applied to document recognition[J]. Proceedings of the IEEE, 1998, 86(11): 2278-2324.",
        "[12] Kingma D P, Ba J. Adam: a method for stochastic optimization[C]//Proceedings of the 3rd International Conference on Learning Representations (ICLR). 2015.",
        "[13] Srivastava N, Hinton G, Krizhevsky A, et al. Dropout: a simple way to prevent neural networks from overfitting[J]. Journal of Machine Learning Research, 2014, 15(1): 1929-1958.",
        "[14] Ioffe S, Szegedy C. Batch normalization: accelerating deep network training by reducing internal covariate shift[C]//Proceedings of the 32nd International Conference on Machine Learning (ICML). 2015: 448-456.",
        "[15] Loshchilov I, Hutter F. SGDR: stochastic gradient descent with warm restarts[C]//Proceedings of the 5th International Conference on Learning Representations (ICLR). 2017.",
        "[16] Szegedy C, Vanhoucke V, Ioffe S, et al. Rethinking the inception architecture for computer vision[C]//Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR). 2016: 2818-2826.",
        "[17] Loshchilov I, Hutter F. Decoupled weight decay regularization[C]//Proceedings of the 7th International Conference on Learning Representations (ICLR). 2019.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Pt(0); pf.left_indent = Pt(21); pf.first_line_indent = Pt(-21)
        pf.line_spacing = 1.15; pf.space_before = Pt(0); pf.space_after = Pt(2)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run(ref)
        set_run_font(r, "Times New Roman", "宋体", 9)

    # ====================== 附录 ======================
    add_h1(doc, "附录A 程序、数据与结果文件清单")
    add_body(doc, "本实验的全部文件均位于项目目录下，按用途分为 data、code、figures、results 四个文件夹，提交压缩包时保持目录结构不变。", indent=True)
    for t in [
        "（1）数据文件（data）：ECG5000_TRAIN.arff、ECG5000_TEST.arff 为下载的原始数据；ECG5000_TRAIN.txt、ECG5000_TEST.txt 为转换后的 UCR txt 格式；"
        "ECG5000_train.csv（3500 条）和 ECG5000_test.csv（1500 条）为实际使用的训练数据和测试数据。",
        "（2）程序文件（code）：data_utils.py 提供数据读取与公共路径；01_data_analysis.py 完成格式转换、数据划分与探索性可视化；"
        "02_classic_models.py 完成 5 种有监督模型和 2 种无监督模型的训练与对比；03_optimize_svm.py 完成 PCA 降维、网格搜索与优化前后对比；"
        "04_deep_learning.py 完成 1D-CNN 基线模型与优化模型的训练与对比；05_make_report.py 生成实验报告。按 01→02→03→04→05 的顺序运行即可复现全部结果。",
        "（3）图表文件（figures）：fig01～fig16 共 16 张图，依次对应正文图1～图16。",
        "（4）结果文件（results）：model_comparison.csv（模型指标对比）、unsupervised_metrics.csv（无监督指标）、pca_dimension_scan.csv（PCA 维度扫描）、"
        "grid_search_svm.csv（网格搜索结果）、feature_selection_compare.csv（特征选择对比）、optimization_comparison.csv（优化前后对比）、"
        "dl_metrics.csv（深度学习指标）、confusion_matrix 文件夹（各模型混淆矩阵）以及各模型的 classification_report_*.txt 分类报告；"
        "models/final_svm_pca.joblib 为保存的最终 SVM 模型（含标准化与 PCA）。",
    ]:
        add_body(doc, t)

    doc.save(str(OUT))
    print("[OK] 实验报告已生成:", OUT)


if __name__ == "__main__":
    main()