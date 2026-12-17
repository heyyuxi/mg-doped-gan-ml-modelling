<p align="center">
  <img src="examples/showcase_visuals/gan-research-banner.webp" width="100%" alt="铁黑蓝色 GaN 研究横幅，含示意性原子点阵">
</p>

<div align="center">

# 机器学习辅助的镁掺杂氮化镓原子尺度建模

</div>

<p align="center"><strong><a href="README.md">English</a></strong> · <strong>简体中文</strong></p>

<p align="center">
  <a href="https://heyyuxi.github.io/mg-doped-gan-ml-modelling/">研究网站</a> ·
  <a href="#try-the-analysis">快速入门</a> ·
  <a href="#methods">研究方法</a>
</p>

<p align="center">
  <a href="https://github.com/heyyuxi/mg-doped-gan-ml-modelling/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/Release-v0.1.0-0a5a57" alt="发布版本 v0.1.0"></a>
  <a href="https://github.com/heyyuxi/mg-doped-gan-ml-modelling/actions/workflows/ci.yml?query=branch%3Amain"><img src="https://github.com/heyyuxi/mg-doped-gan-ml-modelling/actions/workflows/ci.yml/badge.svg?branch=main" alt="main 分支的测试与合成数据复现状态"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Software-MIT-0a5a57" alt="项目软件及软件文档采用 MIT 许可证"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.10%2B-0a5a57" alt="声明的最低 Python 版本为 3.10"></a>
  <a href="https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html"><img src="https://img.shields.io/badge/Method-pretrained%20MACE-0a5a57" alt="原始建模采用预训练的 MACE 方法"></a>
</p>

<a href="https://heyyuxi.github.io/mg-doped-gan-ml-modelling/">
  <picture>
    <source media="(prefers-reduced-motion: no-preference)" type="image/webp" srcset="examples/showcase_visuals/gan-hero-preview.webp">
    <img src="examples/showcase_visuals/gan-hero-poster.png" alt="研究网站首页录屏：旋转的 GaN 晶体和鼠标揭示效果。" width="1200">
  </picture>
</a>

*研究网站首页录屏（英文）。点击进入实时交互。* [访问交互式研究网站](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/)

## 一览

- **研究问题** — 在氮化镓（GaN）中，两种缺陷都可能抵消镁掺杂的作用。在抽样构型中，哪种缺陷在能量上更有利？
- **软件用途** — 以已提供的总能量为输入，在计入组成差异后比较两种机制。研究分析使用了 **36,000 条已提供的能量记录**。
- **样本结果** — 在标称 `k = 4`、温度为 298.15 K 时，样本自由能差的符号随批次变化，因此这次比较未显示出对任一机制的稳健偏好。
- **如何复现** — [公开的快速入门](#try-the-analysis)使用合成教学数据。复现研究中的比较需要兼容的私有能量台账和参考能量。[原始能量复现指南](docs/showcase-raw-energy.md)

## 目录 / Table of Contents

1. [速览（TL;DR）](#一览)
2. [计算材料学（DFT）](#从原子出发探索材料)
3. [机器学习](#为什么用机器学习)
4. [GaN 缺陷](#为什么比较这两种缺陷)
5. [分析流程如何运作](#机器学习在流程中的作用)
6. [研究结果](#the-sampled-gap-changes-sign-across-batches)
7. [交互式结果](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results)
8. [3D 结构](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#structures)
9. [可以用合成数据做什么](#try-the-analysis)
10. [研究方法与复现](#methods)
11. [能量来源与局限](#能量来源与局限)
12. [封面与结构图注](#figure-notes)
13. [引用](#引用与发布范围)

## 从原子出发探索材料

改变晶体中的几个原子，就可能改变材料导电、发光或响应环境的方式。然而，要知道该换哪些原子、把它们放在哪里，以及随后会发生什么，并不容易。

实验让我们能够决定制备什么材料、改变制备条件、测量材料的性质，并据此加深理解。但原子的排列方式可能多得惊人，要在实验室里逐一尝试，通常并不现实。计算提供了互补的途径。它就像一个虚拟实验室，让我们在制备材料之前先研究它们。

<p align="center">
  <img src="examples/showcase_visuals/readme_cleanroom.jpg" width="260" alt="罗切斯特理工学院光刻洁净室里，黄色照明下的工作台和仪器">
  <img src="examples/showcase_visuals/readme_pleiades.jpg" width="260" alt="NASA 艾姆斯研究中心 Pleiades 超级计算机的一排机柜">
</p>

*罗切斯特理工学院的光刻洁净室与 NASA 艾姆斯研究中心的高性能计算设施。两张照片展示了材料研究常用的实验与计算设施。[洁净室照片来源](IMAGE_CREDITS.md#cleanroom) · [超算照片来源](IMAGE_CREDITS.md#supercomputer)。*

### 为什么用机器学习？

量子力学为理解原子间的相互作用提供了物理基础。密度泛函理论（DFT）是广泛用于计算电子结构的量子力学方法。实际计算通常对电子间的相互作用作近似处理，从而估算体系的能量和各原子所受的力。随着体系增大、待比较的构型增多，反复进行这类计算也就越来越耗费计算资源。[Kohn 和 Sham 的论文](https://doi.org/10.1103/PhysRev.140.A1133) · [原子尺度基础模型研究](https://arxiv.org/abs/2401.00096)

如果能让模型从已有的计算结果中学习，我们是否就可以省去为每个新构型重新求解电子结构的开销？

这就是机器学习原子间势的基本思路。这类模型从量子力学参考数据中学习，可以用较低的计算成本估算能量和原子受力，从而在经过验证的适用范围内研究更多构型。通过复用参考计算所提供的信息，基于物理的探索得以扩大规模。[原子尺度基础模型研究](https://arxiv.org/abs/2401.00096)

<picture>
  <source media="(max-width: 767px)" srcset="examples/showcase_visuals/dft_to_ml_stacked.svg">
  <img src="examples/showcase_visuals/dft_to_ml.svg" alt="一般流程用参考能量和原子受力训练机器学习原子间势，再用训练好的模型评估新结构。本研究的原始建模用预训练 MACE 进行推断，公开分析则从已提供的总能量出发。">
</picture>

*流程示意。上方三步依次是用 DFT 计算参考能量和原子受力、拟合原子间势、用训练好的模型评估适用范围内的新构型。下方是本研究的流程。原始建模调用预训练 MACE 估算能量和原子受力，公开软件以已提供的总能量开展统计分析。*

<a name="为什么比较这两种缺陷"></a>

### 为什么掺镁还不够？

氮化镓（GaN）是一种半导体，应用涵盖蓝光发光二极管（LED）和电力电子器件。当镁（Mg）取代镓（Ga）时，会充当受主，有助于产生可移动的正电荷载流子，也就是空穴。这是实现 p 型导电的重要一步。[蓝光 LED 研究](https://doi.org/10.1063/1.111832) · [GaN 功率晶体管研究](https://doi.org/10.1109/TED.2007.908601) · [缺陷补偿研究](https://doi.org/10.1103/PhysRevB.93.165207)

<p align="center">
  <img src="examples/showcase_visuals/readme_gan_charger.jpg" width="270" alt="带有 USB-C 和 USB-A 接口的白色 Lazos 氮化镓墙插充电器">
</p>

*Lazos L-AC-G30 30 W 墙插充电器是氮化镓在电力电子中的一个商用实例。[厂商规格](https://lazos-life.com/l-ac-g30/) · [摄影：Qurren，CC BY-SA 4.0，已调整尺寸](IMAGE_CREDITS.md#gan-charger)。*

但晶体并不总会按预期响应。其他原子尺度的缺陷可能抵消镁掺杂的作用，这种现象称为缺陷补偿。两种可能的机制分别是**氮空位**（V<sub>N</sub>），即常规位点上缺少氮原子，以及**间隙镁**（Mg<sub>i</sub>），即额外的镁原子位于常规晶格位点之间。[缺陷补偿研究](https://doi.org/10.1103/PhysRevB.93.165207)

<picture>
  <source media="(max-width: 767px)" srcset="examples/showcase_visuals/gan_defect_compensation_stacked.svg">
  <img src="examples/showcase_visuals/gan_defect_compensation.svg" alt="三幅抽象的位点占据示意图。取代位镁占据镓位点，两幅补偿机制示意图分别显示氮原子缺失和额外的镁原子位于已占据的位点之间。">
</picture>

*位点占据示意。浅棕、蓝、铜色分别表示镓、氮和镁，空心蓝圈表示氮空位，铜色虚线圈标出各图中的变化。两幅补偿机制图保留了相同的取代位镁，便于比较。圆点仅示意位点的占据情况。实际结构见[归档的 GaN 构型](#batch-3-initial-structures)。*

[归档初始坐标](research/crystal-views.json) · [静态对比图与归档详情](#batch-3-initial-structures) · [旋转图渲染脚本](scripts/render_readme_rotation.py)

哪种机制在能量上更有利？答案会随镁掺杂量、温度或所考察的原子构型而改变吗？同一种机制可以对应许多不同的原子排列，局部原子环境的变化也可能改变能量，因此分析比较了多种抽样构型。两种构建配比对超胞组成的改变不同，因此分析在比较前计入了 GaN 的交换。

<a name="机器学习在流程中的作用"></a>

### 从原子到证据

本项目结合机器学习辅助的原子尺度建模和统计热力学研究这些问题。原始建模生成了原子构型，并在高性能计算系统上使用预训练的 MACE，根据原子种类和位置估算总能量及各原子所受的力。配套的开源软件以已提供的总能量为起点，提供可复现的分析流程，用于比较两种补偿机制。[MACE 方法论文](https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html) · [MACE-MPA-0 medium 模型](https://mace-docs.readthedocs.io/en/latest/guide/foundation_models.html)

分析涵盖三个抽样批次的 36,000 条能量记录，考察哪种机制看起来更有利，以及这一倾向是否稳健。得到一个结果只是第一步，弄清它有多可信同样重要。

<picture>
  <source media="(max-width: 767px)" srcset="examples/showcase_visuals/mlip_workflow_stacked.svg">
  <img src="examples/showcase_visuals/mlip_workflow.svg" alt="从含 360 个原子的 GaN 母体超胞构建两类缺陷构型。预训练 MACE 根据原子种类和位置估算能量与受力。后续分析从已提供的能量出发，发现经平衡修正的自由能差在不同批次间符号相反。">
</picture>

*原始建模用预训练 MACE 估计能量和力，后续分析基于所给能量比较两种缺陷机制。*

[横版流程图](examples/showcase_visuals/mlip_workflow.svg) · [竖版流程图](examples/showcase_visuals/mlip_workflow_stacked.svg) · [插图来源与复现说明](docs/mlip-workflow-figure.md)

<a name="the-sampled-gap-changes-sign-across-batches"></a>

## 样本自由能差的符号随批次变化

在标称 `k = 4`（每个超胞含 12 个 Mg 原子）、温度为 298.15 K 时，前两批样本中间隙镁机制更有利，第三批中则是氮空位机制更有利。下表给出经原子数平衡修正的归一化自由能差 F<sub>norm</sub>(V<sub>N</sub>) − F<sub>norm</sub>(Mg<sub>i</sub>)，单位为电子伏特每超胞（eV/cell）。

| 样本 | 自由能差（eV/cell） |
| --- | ---: |
| 第 1 批 | +0.7204 |
| 第 2 批 | +0.7559 |
| 第 3 批 | −0.3243 |
| 合并样本 | −0.1543 |

在这组样本的比较中，自由能差为正时 Mg<sub>i</sub> 更有利，为负时 V<sub>N</sub> 更有利。在上述条件下，各批次和合并样本中，两种机制的[权重有效样本量（ESS）均约为 1–2](examples/research_results/figure2_k4_sensitivity_ESS.png)，也就是说，统计权重主要集中在少数构型上。自由能差的符号跨批次反转，权重又高度集中，因此**样本无法支持哪种机制更有利的稳健结论**。

[![298.15 K 时六个标称 Mg 掺杂量对应的平衡修正自由能差。在 k = 4 时，第 1、2 批高于零，第 3 批和合并样本低于零。](examples/interactive/accepted_gap_explorer.png)](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results)

*298.15 K 时六个标称 Mg 掺杂量对应的平衡修正自由能差。*

[查看交互式结果](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results) · [离线交互图](examples/interactive/accepted_gap_explorer.html) · [交互图使用指南](examples/interactive/usage.md)

<a href="https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results">
  <picture>
    <source media="(prefers-reduced-motion: no-preference)" type="image/webp" srcset="examples/showcase_visuals/gan-browser-demo.webp">
    <img src="examples/showcase_visuals/gan-browser-poster.png" width="360" alt="网站录屏展示拖动视角查看第 3 批氮空位结构，以及随后操作图表的 Temperature 和 Pooled 控件。">
  </picture>
</a>

*研究网站操作演示。拖动时，视角绕归档的第 3 批初始结构旋转，原子位置保持不变。图表随后切换到温度视图，并隐藏合并样本序列。* [查看静态预览](examples/showcase_visuals/gan-browser-poster.png)

<a name="try-the-analysis"></a>

## 快速入门

克隆或下载本仓库，然后在仓库根目录下用 Python 3.10+ 运行以下命令。快速入门和[已执行的 Jupyter 笔记本](examples/notebooks/synthetic_raw_energy.ipynb)均使用为教学编造的合成数据。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install ".[plot]"
ganmg showcase raw-synthetic --outdir showcase-synthetic
```

在 Windows PowerShell 中，用 `.venv\Scripts\Activate.ps1` 激活虚拟环境。其余命令相同。

<a name="methods"></a>

## 研究方法

**所给总能量 → 扣除参考能量并计入 GaN 交换 → 有限样本的归一化玻尔兹曼比较 → 诊断指标与图表**

工作流程会扣除 GaN 和 Mg<sub>3</sub>N<sub>2</sub> 的参考能量。在相同的标称 `k` 下，V<sub>N</sub> 与 Mg<sub>i</sub> 两种结构的组成相差 `k` 个 GaN 化学式单元。经原子数平衡修正的自由能差等于未经该修正的归一化自由能差加上 *k* × E<sub>GaN</sub>，其中 E<sub>GaN</sub> 的单位为每化学式单元的电子伏特（eV）。

对于 `S` 个以相同概率抽取的构型，归一化自由能为 F<sub>norm</sub> = F<sub>sum</sub> + k<sub>B</sub> *T* ln(*S*)，其中 F<sub>sum</sub> 是对这些构型能量进行玻尔兹曼对数求和所得的未归一化自由能。权重有效样本量（ESS）衡量权重集中于少数构型的程度。[插图方法与数据可用性](docs/research-figures.md) · [从原始能量复现的指南](docs/showcase-raw-energy.md)

### 能量来源与局限

- **第 1 批**包含历史能量记录，其来源、模型检查点沿革和收敛情况尚未查明。
- **第 2、3 批**的能量已确认为在归档的弛豫后几何结构上用 MACE-MPA-0 medium 计算得到的单点能。
- 所提供的能量台账有 **36,000 条能量记录**，每批 12,000 条。第 1、2、3 批的源数据标识分别为 `July1`、`July2` 和 `July3`。合并样本汇集了全部三批记录。几何结构及计算来源随批次而异。
- 提供兼容的私有能量台账和参考能量后，可用 `ganmg showcase raw` 调用同一分析流程，复现研究中的比较。完整结构档案和模型检查点另行保存。[原始能量输入规范](docs/showcase-raw-energy.md#input-contract)

这些基于有限样本的比较无法确立平衡状态、物理熵、带电缺陷热力学性质、收敛性、采样独立性或预测准确性。

[分析实现](src/gan_mg/raw_showcase.py) · [测试](tests) · [CI 工作流](.github/workflows/ci.yml) · [研究网页与本地预览](research/README.md)

<a name="figure-notes"></a>

## 插图说明

封面使用第 2 批第 1 号归档样本中弛豫后的 Mg 间隙型超胞，标称 `k = 4`。Ga 为浅棕色，N 为蓝色，Mg 为铜色。插图显示同一结构中选定 Mg 原子周围 4 Å 范围内的原子中心，该半径仅用于示意。图中未绘制化学键或标注位点归属。MACE 面板展示总能量 `E` 和原子受力 F<sub>i</sub> = −∇<sub>i</sub>E。结果图采用[上表的四个带符号的自由能差](#the-sampled-gap-changes-sign-across-batches)。[公开坐标](research/crystal-views.json) · [封面渲染脚本](scripts/render_readme_hero.py)

封面中的两种构建配比 V<sub>N</sub> + 3 Mg<sub>Ga</sub> 和 Mg<sub>i</sub> + 2 Mg<sub>Ga</sub> 表示构建时引入的缺陷数，其中 Mg<sub>Ga</sub> 指占据 Ga 位点的 Mg。

<a name="batch-3-initial-structures"></a>

### 第 3 批的初始结构

[![两个归档的初始超胞采用相同朝向与比例，图中标有晶胞边框，Ga 为浅棕色，N 为蓝色，Mg 为橙色。](examples/showcase_visuals/readme_initial_structures.svg)](examples/showcase_visuals/readme_initial_structures.svg)

两个初始几何结构均取自归档目录 `July_2025_no_seed_batch_3` 中第 3 批、标称 `k = 4` 的第 1000 号样本。两幅图的观察角度与比例一致，Ga 为浅棕色，N 为蓝色，Mg 为橙色。

**氮空位型，Ga<sub>168</sub>Mg<sub>12</sub>N<sub>176</sub>**\
`GaN_MgSub12_VN4_Sample1000_20250725_163201`

**Mg 间隙型，Ga<sub>172</sub>Mg<sub>12</sub>N<sub>180</sub>**\
`GaN_MgSub8_MgInt4_Sample1000_20250726_201742`

[以 3D 方式查看归档结构](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#structures) · [公开坐标来源](research/crystal-views.json) · [README 插图渲染脚本](scripts/render_readme_visuals.py)

### 晶体与缺陷结构

[![六方纤锌矿 GaN 晶胞、正交晶胞和含 360 个原子的母体超胞，图中标出重复单元的分界。](examples/showcase_visuals/crystal_construction.png)](examples/showcase_visuals/crystal_construction.png)

*将六方纤锌矿晶胞转换为正交晶胞，再沿三个方向按 5 × 3 × 3 重复，得到 Ga<sub>180</sub>N<sub>180</sub> 母体超胞。*

[归档结构对比图](examples/showcase_visuals/defect_mechanisms.png)展示了完整超胞，以及选定 Mg 位点周围 5 Å 范围内的局部结构。图中的缺陷配比示意未对归档结构中的具体位点作指认。[打开归档的氮空位结构图](examples/showcase_visuals/crystal_hero.png)。

## 引用与发布范围

本项目源于 Yuxi Zhang 在伦敦大学学院（University College London）攻读材料与分子建模（Materials and Molecular Modelling）硕士期间开展的计算材料研究。原始研究使用预训练的 MACE 进行原子尺度建模。公开项目在此基础上，对已提供的能量进行可复现分析，并提供可视化与交互式探索。

引用[软件](CITATION.cff)时请注明版本和提交，并引用随数据记录的原始研究来源。请注明 MACE 方法与 MACE-MPA-0 medium 模型的出处。[发布范围与声明](docs/release-scope.md)说明了[采用 MIT 许可的软件及其文档](LICENSE)、具有代表性的研究资产以及第三方条款。

## 在使用这项工作吗？

请根据上方的引用信息引用软件或数据集。如需报告复现问题、讨论研究方法或提出改进建议，请使用 [GitHub Issues](https://github.com/heyyuxi/mg-doped-gan-ml-modelling/issues)。
