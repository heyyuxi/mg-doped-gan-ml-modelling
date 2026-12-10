<p align="center">
  <img src="examples/showcase_visuals/gan_wordmark.svg" width="184" alt="Mg:GaN 项目字标">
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

![专题封面展示弛豫后的镁掺杂 GaN 超胞、局部原子环境示意图、预训练 MACE 示意图及带符号的自由能差图。](examples/showcase_visuals/readme_editorial_hero.svg)

*封面展示第 2 批第 1 号归档样本中[弛豫后的 Mg 间隙型超胞](research/crystal-views.json)，标称 `k = 4`。Ga 为浅棕色，N 为蓝色，Mg 为铜色。插图以同一结构中选定的 Mg 原子为中心，显示 4 Å 范围内的原子中心，未绘制化学键或标注位点归属。该半径仅用于示意。两种缺陷构建配比用于记录构建时的缺陷计数。*

*在原始建模中，预训练的 MACE 用于估算总能量 `E` 和原子受力 F<sub>i</sub> = −∇<sub>i</sub>E。公开分析以已提供的能量为输入。在 `k = 4`、298.15 K 下，经组成校正的归一化自由能差 `F_norm(VN) − F_norm(Mgi)` 在第 1–3 批分别为 +0.7204、+0.7559 和 −0.3243 eV/cell，合并后为 −0.1543 eV/cell。各批结果符号不一，未呈现稳健的机制偏好。*

**36,000** 条能量记录 · 母体超胞含 **360** 个原子 · **2** 种补偿机制

在氮化镓中，取代位 Mg 是受主。氮空位（V<sub>N</sub>）和间隙 Mg（Mg<sub>i</sub>）都能补偿它提供的空穴。两种机制对组成的改变不同，因此比较时需计入 GaN 交换。

缺陷构型的构建配比分别为 V<sub>N</sub> + 3 Mg<sub>Ga</sub> 和 Mg<sub>i</sub> + 2 Mg<sub>Ga</sub>，其中 Mg<sub>Ga</sub> 表示占据 Ga 位点的 Mg。这些式子仅用于记录构建时的缺陷计数。

## 第 3 批的初始结构

[![两个归档的初始超胞采用相同朝向与比例，图中标有晶胞边框，Ga 为浅棕色，N 为蓝色，Mg 为橙色。](examples/showcase_visuals/readme_initial_structures.svg)](examples/showcase_visuals/readme_initial_structures.svg)

两个初始几何结构均取自归档目录 `July_2025_no_seed_batch_3` 中第 3 批、标称 `k = 4` 的第 1000 号样本。两幅图的观察角度与比例一致，Ga 为浅棕色，N 为蓝色，Mg 为橙色。

**氮空位型，Ga<sub>168</sub>Mg<sub>12</sub>N<sub>176</sub>**\
`GaN_MgSub12_VN4_Sample1000_20250725_163201`

**Mg 间隙型，Ga<sub>172</sub>Mg<sub>12</sub>N<sub>180</sub>**\
`GaN_MgSub8_MgInt4_Sample1000_20250726_201742`

[以 3D 方式查看归档结构](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#structures) · [公开坐标来源](research/crystal-views.json) · [README 插图渲染脚本](scripts/render_readme_visuals.py)

## 样本自由能差的符号随批次变化

在标称 `k = 4`、温度为 298.15 K 时，经原子数平衡修正的自由能差为 `F_norm(VN) − F_norm(Mgi)`，单位为 eV/cell（电子伏特每超胞）。

**第 1 批** +0.7204 · **第 2 批** +0.7559 · **第 3 批** −0.3243 · **合并样本** −0.1543

在这组样本的比较中，自由能差为正时 Mg<sub>i</sub> 更有利，为负时 V<sub>N</sub> 更有利。自由能差出现符号反转，且[基于权重的有效样本量仅约为 1–2](examples/research_results/figure2_k4_sensitivity_ESS.png)，因此**无法得出哪种机制更有利的稳健结论**。

[![298.15 K 时六个标称 Mg 掺杂量对应的平衡修正自由能差。在 k = 4 时，第 1、2 批高于零，第 3 批和合并样本低于零。](examples/interactive/accepted_gap_explorer.png)](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results)

*298.15 K 时六个标称 Mg 掺杂量对应的平衡修正自由能差。*

[查看交互式结果](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results) · [离线交互图](examples/interactive/accepted_gap_explorer.html) · [交互图使用指南](examples/interactive/usage.md)

## 机器学习在流程中的作用

原始研究在伦敦大学学院（UCL）生成了原子构型，并在高性能计算系统上使用预训练的 MACE 原子间势，根据原子种类和位置估算总能量及各原子所受的力。公开的分析软件包以所提供的总能量为输入。[MACE 方法论文](https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html) · [MACE-MPA-0 medium 模型](https://mace-docs.readthedocs.io/en/latest/guide/foundation_models.html)

[![流程图：从 GaN 母体和 Mg 的局部环境出发，用预训练 MACE 求得能量与力，再基于所给能量进行比较，得出随批次变化的自由能差。](examples/showcase_visuals/mlip_workflow.svg)](examples/showcase_visuals/mlip_workflow.svg)

*原始建模用预训练 MACE 估计能量和力，后续分析基于所给能量比较两种缺陷机制。*

[打开完整流程图](examples/showcase_visuals/mlip_workflow.svg) · [插图来源与复现说明](docs/mlip-workflow-figure.md)

## 晶体与缺陷结构

[![六方纤锌矿 GaN 晶胞、正交晶胞和含 360 个原子的母体超胞，图中标出重复单元的分界。](examples/showcase_visuals/crystal_construction.png)](examples/showcase_visuals/crystal_construction.png)

*将六方纤锌矿晶胞转换为正交晶胞，再沿三个方向按 5 × 3 × 3 重复，得到 Ga₁₈₀N₁₈₀ 母体超胞。*

[归档结构对比图](examples/showcase_visuals/defect_mechanisms.png)展示了完整超胞，以及选定 Mg 位点周围 5 Å 范围内的局部结构。图中的缺陷配比示意未对归档结构中的具体位点作指认。[打开归档的氮空位结构图](examples/showcase_visuals/crystal_hero.png)。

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

工作流程会扣除 GaN 和 Mg₃N₂ 的参考能量。在相同的标称 `k` 下，V<sub>N</sub> 与 Mg<sub>i</sub> 两种结构的组成相差 `k` 个 GaN 化学式单元。经原子数平衡修正的自由能差等于未经该修正的归一化自由能差加上 `k × E_GaN`，其中 `E_GaN` 的单位为每化学式单元的电子伏特（eV）。

对于 `S` 个以相同概率抽取的构型，归一化自由能为 `F_norm = F_sum + k_B T ln(S)`，其中 `F_sum` 是对这些构型能量进行玻尔兹曼对数求和所得的未归一化自由能。权重有效样本量（ESS）衡量权重集中于少数构型的程度。[插图方法与数据可用性](docs/research-figures.md) · [从原始能量复现的指南](docs/showcase-raw-energy.md)

### 能量来源与局限

- **第 1 批**包含历史能量记录，其来源、模型检查点沿革和收敛情况尚未查明。
- **第 2、3 批**的能量已确认为在归档的弛豫后几何结构上用 MACE-MPA-0 medium 计算得到的单点能。
- 所提供的能量台账有 **36,000 条能量记录**，每批 12,000 条。几何结构及计算来源随批次而异。复现研究需要兼容的私有能量台账和参考能量。完整结构档案和模型检查点另行保存。

这些基于有限样本的比较无法确立平衡状态、物理熵、带电缺陷热力学性质、收敛性、采样独立性或预测准确性。

[分析实现](src/gan_mg/raw_showcase.py) · [测试](tests) · [CI 工作流](.github/workflows/ci.yml) · [研究网页与本地预览](research/README.md)

## 引用与发布范围

引用[软件](CITATION.cff)时请注明版本和提交，并引用随数据记录的原始研究来源。请注明 MACE 方法与 MACE-MPA-0 medium 模型的出处。[发布范围与声明](docs/release-scope.md)说明了[采用 MIT 许可的软件及其文档](LICENSE)、具有代表性的研究资产以及第三方条款。

## 在使用这项工作吗？

请根据上方的引用信息引用软件或数据集。如需报告复现问题、讨论研究方法或提出改进建议，请使用 [GitHub Issues](https://github.com/heyyuxi/mg-doped-gan-ml-modelling/issues)。
