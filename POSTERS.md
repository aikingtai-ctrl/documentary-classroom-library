# 纪录片片目封面

## 2026-12-07 全库补图首批

以站点 `data/library_full.json.gz` 的 20,533 个已发布唯一 ID 为准，补图前有 3,123 个精确图片映射，缺 17,410 个。先按精确来源编号采集公开档案图：2015 年起的 240 个未映射 IDFA UUID 经首次采集与重试，227 条取得官方图，13 条仍无官方图。逐张下载解码检查这 227 张图片：全部 HTTP 可取、宽高合格、无完全重复图片；总览图已人工检查。对 IDFA 页面偶发的无效 `og:image`，采集器现在可从同页的 `__NEXT_DATA__` 按相同 UUID 读取 `favoriteImage`，并把 IDFA 后台图片域名规范到公开媒体域名。来源图片只是档案影像，不等于影片原版海报。

另外，为 3 部确无首选官方图的 IDFA 片目在 A 机生成并验收概念图，复用《The River》旧归档概念图 1 张（IDFA 与本站记 1938，美国国家档案馆记 1937，目录留有年份说明）；2000–2007 年的 500 个未尝试 Wikidata 编号只找到 1 张精确 IMDb 作品图，已单独解码验收。合计本批新增 232 个图片映射，现有 **3,355 / 20,533**，仍缺 **17,178**。较早年代的公开图命中率不能由较新年代抽样推算，后续继续分年代采集、复核和生成。

第 11 页 `Q8775717` 旧概念图暂缓：西班牙 ICAA 把《En la brecha》列为剧情片，站点仍以 Q 号显示为纪录片；旧图的女工与摄影机无法证实为原片内容。待片目类型与展示文字复核后再补图。新增 3 张概念图的原生 PNG、1200×800 WebP、提示词、来源与 SHA-256 位于 A 机 `gallery-original-pngs\纪录片教学资源库\2026-12-07_全库补图`，网页只发布 WebP 预览；它们均不是原片画面或官方海报。

## 2026-12-07 第24页补图

当前第 24 页为全库序号 553–576，共 24 部。逐条核对已有映射与原始片目出处后，保留 5 张已匹配的来源图，为其余 19 个精确 `TH-DOC-*` ID 新生成原创概念图。目录图片映射由 3,104 增至 3,123 条；本页 24/24 有图片映射。原生 2496×1664 PNG、提示词、来源与逐件 SHA-256 保存在 A 机 `jintai-assets\生图\2026-12-07_纪录片教学资源库第24页`；网页仅发布每张 1200×800 WebP。概念图不属于官方海报、原片画面或历史照片。

图像主题依据 IDFA、丹麦电影学院 DFI 等原始档案逐片限定。`Q33528681` 的上游片目目前显示《Carl Pedersen》/1947，但同 ID 指向 DFI《Pjerrot》/1949；其概念图仅画舞台与戏服，并在页面标注「片目资料待核」，不能据图确定站点年份。`Q25605883`《Tajikistan》缺可核镜头资料，图只作地理推拟；`Q33541456`《Information (II)》是报纸广告短片，纪录片分类待核。第 576 条《Out of Evil》现有图题名吻合，但 1947/1950 公映年及类型口径需另核；第 559 条现有《Nuremberg and Its Lesson》德文海报经修复方宣传包核为同片，予以保留。

后续上游同步须保留本仓 `posters/`、`data/poster_catalog.json` 与海报脚本指纹。每次新批次先核 ID 与已发布图，确认来源和画面，再更新目录并做线上回读。

## 2026-12-04 深色页面

国内镜像使用 `dark-theme.css` 将页面改为黑色底、深灰卡片、暖白文字和朱橘强调色；海报与片目结构保持原有功能。样式表放在上游构建 CSS 之后加载，`scripts/sync_upstream.py` 在后续同步时保留这一顺序。原站仍需其所有者或编辑者在最新版源码中合入同款样式及海报后发布。

## 2026-12-04 归档图片恢复

从 A 机 `2026-12-01_gpu7_output迁移` 归档的 `发布交接包-前260-2026-11-30.zip` 核验 SHA-256 后，按 `app/posters.json` 的精确 `TH-DOC-*` 片目 ID 接入 260 张 WebP。原生 PNG 留在 A 机归档；网页使用压缩预览。交接包源码将其中 4 张标为真实影片画面或关联剧照，并给出 Wikimedia Commons 来源；另 256 张为概念海报，其中 `TH-DOC-EXT4641` 标为「剧情片概念海报 · 待复核」。概念图不能表述为影片官方海报或真实剧照。

这 260 条中 114 条覆盖此前的公开档案替代影像，146 条原先没有图片；`data/poster_catalog.json` 现有 3,104 个精确 ID 图片映射，其中 256 条为概念海报、4 条为这批有来源的影片影像。其他 20,273 部尚无这批归档图片，有公开来源图片者继续显示相应图片，其余显示片名档案封面。归档的 20,533 行进度台账明确只有 260 条 `mapped`，不能把全量顺序表当成已生成海报。

重复核验或接入后续同格式交接包：

```powershell
python scripts/import_concept_posters.py <交接包完整路径> --dry-run
python scripts/import_concept_posters.py <交接包完整路径>
```

导入器先核验 ZIP 清单、每个文件的 SHA-256、片目 ID 与现有正式海报，再原子写入图片和目录；已接入同一文件时可重复运行。

`posters.js` 为每条已发布片目显示封面。`data/poster_catalog.json` 按片目 ID 保存有来源记录的图片链接；无可核实图片时，用该片片名制作档案封面，并明确标注「原版海报待收录」。官方档案影像、IMDb 作品图和原版海报不能混称。

图片从记录的来源网站加载；来源站点暂时不可达时，卡片自动保留片名封面。详情页显示图片出处链接。

更新来源映射：

```powershell
python scripts/collect_posters.py --limit 500 --workers 2
python scripts/collect_posters.py --group wikidata --max-new 2000 --workers 2
python scripts/collect_posters.py --group idfa --max-new 100 --workers 2
python scripts/collect_posters.py --group non-wikidata --max-new 500 --workers 2
```

采集器默认读取本仓 `data/library_full.json.gz` 并写入 `data/poster_catalog.json`。它仅使用精确作品 ID：IDFA 官方档案页、Wikidata QID 及其 IMDb ID，避免按片名模糊搜索而串图。断点存于本地 `data/poster_progress.jsonl`，再次执行会跳过已检查及已收录的片目；`kind: poster`、`kind: concept_poster` 与 `kind: film_frame` 的映射始终优先，不会被公开来源采集覆盖。若要覆盖整个目录，省略 `--limit`；此操作会产生大量外站请求，应监测站点限流并分批执行。

公开来源映射只是一批可核实的替代影像，不代表原创概念海报。A 机迁移归档已找回前 260 张及其源码交接包；其余作品继续查旧 ChatGPT 账号、其他备份与后续交接包，找到后按 `TH-DOC-*` 片目 ID 校对。4 条真实影片影像的来源链接保存在 `data/poster_catalog.json` 的 `sourceUrl`，片目详情可点击核查。当前原站片目接口不含图片字段；更新原站仍需该 Site 的所有者或编辑者权限，不能把镜像上线等同于原站上线。

同步脚本 `scripts/sync_upstream.py` 中的 `DOC_SHIM` 会在每次上游更新后继续加载独立的 `posters.css`、`posters.js` 和图片映射表，不依赖上游编译产物的文件名。

原站可复用同一套 `posters.css`、`posters.js` 和 `data/poster_catalog.json`。原站版脚本会捕获自己的 `/api/library` 响应，取得当前页的片目 ID；因此接入时需将 CSS/JS 引用放在原站应用脚本之前，并把映射表部署到同源 `data/` 目录。
