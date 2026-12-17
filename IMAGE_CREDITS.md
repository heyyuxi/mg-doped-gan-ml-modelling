# Image credits / 图片来源与授权

The facilities pictured here illustrate experimental and computational settings. The license or public-domain status listed for each photograph applies to its repository copy. The original links preserve the full attribution and any original notices.

照片中的设施用于说明实验和计算各自的场景。每张照片的许可或公有领域状态适用于其在本仓库中的副本，原图链接保留完整署名和原有声明。

## Cleanroom

**Rochester Institute of Technology 28.jpg**, Tomwsulcer, 2012. Photolithography cleanroom in Engineering Hall at Rochester Institute of Technology. [Source page](https://commons.wikimedia.org/wiki/File:Rochester_Institute_of_Technology_28.jpg) · [Original JPEG](https://upload.wikimedia.org/wikipedia/commons/b/b2/Rochester_Institute_of_Technology_28.jpg)

**许可与处理 / License and edits**

[CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/). The dedication allows copying, modifying and redistributing. Cropped from the 1257 × 843 original to 1257 × 838 (removed 2 pixels at the top and 3 at the bottom), resized to 600 × 400 and re-encoded as JPEG with metadata omitted. [Repository JPEG](examples/showcase_visuals/readme_cleanroom.jpg)

照片由 Tomwsulcer 拍摄，内容为罗切斯特理工学院工程楼内的光刻洁净室。CC0 1.0 允许复制、修改和再分发。原图顶部裁去 2 像素、底部裁去 3 像素，缩至 600 × 400 后重新编码为 JPEG，并移除元数据。

Original SHA-256 / 原图 SHA-256

`b2a7cada9ce14878e2087cff62411d2be02bee32a6f0f926e85904baede3a2c6`

## Supercomputer

**Pleiades row.jpg**, NASA Ames Research Center, 2008. A row of Pleiades supercomputer cabinets. [Source page](https://commons.wikimedia.org/wiki/File:Pleiades_row.jpg) · [Original JPEG](https://upload.wikimedia.org/wikipedia/commons/d/d4/Pleiades_row.jpg) · [NASA identification](https://spinoff.nasa.gov/Spinoff2010/ct_5.html)

**许可与处理 / License and edits**

Public domain in the United States as a NASA work. NASA material is generally available for factual use, subject to its guidelines on insignia and implied endorsement. The copy takes a 540 × 360 crop starting at (0, 94) in the 540 × 687 original, with a JPEG re-encode and metadata omitted. [NASA image and media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) · [Repository JPEG](examples/showcase_visuals/readme_pleiades.jpg)

照片由 NASA 艾姆斯研究中心提供，内容为 Pleiades 超级计算机的一排机柜。该 NASA 作品在美国属于公有领域，事实性使用须遵守 NASA 对标识及暗示背书的指引。自原图坐标 (0, 94) 裁取 540 × 360 区域后重新编码为 JPEG，并移除元数据。

Original SHA-256 / 原图 SHA-256

`b8dc68f6b9ec57c66e319eb18645dbcced2f20c984ae381ea9da4583c2a1ddb3`

## GaN charger

**Lazos GaN Charger 30W L-AC-G30.jpg**, Qurren, 2024. Lazos identifies the L-AC-G30 as a 30 W GaN wall charger with USB-C and USB-A outputs. [Source page](https://commons.wikimedia.org/wiki/File:Lazos_GaN_Charger_30W_L-AC-G30.jpg) · [Original JPEG](https://upload.wikimedia.org/wikipedia/commons/d/d3/Lazos_GaN_Charger_30W_L-AC-G30.jpg) · [Manufacturer specifications](https://lazos-life.com/l-ac-g30/)

**许可与处理 / License and edits**

The original is available under several licenses. This repository distributes the resized photo under [CC BY-SA 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/). The license permits redistribution and adaptation with attribution, a license link, a change notice and the same license for adaptations. Credit does not imply endorsement. The entire 2903 × 2177 image was resized to 600 × 450 and re-encoded as JPEG with metadata omitted. [Repository JPEG](examples/showcase_visuals/readme_gan_charger.jpg)

照片由 Qurren 拍摄。厂商确认 L-AC-G30 是带有 USB-C 和 USB-A 接口的 30 W 氮化镓墙插充电器。仓库中的照片副本采用 CC BY-SA 4.0 国际许可。再分发和改编时须保留署名、提供许可链接、注明更改，并以相同许可发布改编作品。署名不代表背书。原图未经裁剪，整幅缩至 600 × 450 后重新编码为 JPEG，并移除元数据。

Original SHA-256 / 原图 SHA-256

`516f54f3b8597b89fc37b7f436c203664dbe5b5444a6cea3349c601c842f83e8`

## Motion / 动图

- **Crystal comparison / 晶体对比** — Run `python scripts/render_readme_rotation.py` with Pillow 13.0.0 to regenerate the [camera rotation](examples/showcase_visuals/readme_crystal_rotation.gif) from the [public viewer coordinates](research/crystal-views.json). Both panels use the same orthographic camera and scale. Atom positions stay fixed.
- **Results explorer / 结果浏览器** — [Stage the research page locally](research/README.md) and open its themed results explorer at a 539 × 600 viewport (device scale 1). Capture nominal loading, Temperature, and Temperature with Pooled unchecked. Quantize to 128 colors per frame and assemble the [GIF](examples/showcase_visuals/readme_results_explorer.gif) with durations of 1.4, 1.4 and 1.8 seconds and no loop extension.
- **Research site demo / 研究网站演示** — At 508 × 560 (device scale 1), capture the default archived Batch 3 nitrogen-vacancy structure in the Atlas, a pointer drag that rotates its camera, and the same three chart views from the locally staged site. The [WebP](examples/showcase_visuals/gan-browser-demo.webp) loops and the [PNG](examples/showcase_visuals/gan-browser-poster.png) is its first frame.

两幅晶体视图采用相同的正交投影相机和比例，动画中原子坐标始终固定。结果录屏和网站演示均在本地构建的公开版研究网页上录制，依次展示镁掺杂量视图、温度视图及取消勾选合并样本后的温度视图。README 在动图上方保留了静态图。
