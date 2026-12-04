# 纪录片片目封面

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
