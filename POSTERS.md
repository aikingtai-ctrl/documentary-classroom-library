# 纪录片片目封面

`posters.js` 为每条已发布片目显示封面。`data/poster_catalog.json` 按片目 ID 保存有来源记录的图片链接；无可核实图片时，用该片片名制作档案封面，并明确标注「原版海报待收录」。官方档案影像、IMDb 作品图和原版海报不能混称。

图片从记录的来源网站加载；来源站点暂时不可达时，卡片自动保留片名封面。详情页显示图片出处链接。

更新来源映射：

```powershell
python scripts/collect_posters.py --limit 500 --workers 2
python scripts/collect_posters.py --group wikidata --max-new 2000 --workers 2
python scripts/collect_posters.py --group idfa --max-new 100 --workers 2
python scripts/collect_posters.py --group non-wikidata --max-new 500 --workers 2
```

采集器默认读取本仓 `data/library_full.json.gz` 并写入 `data/poster_catalog.json`。它仅使用精确作品 ID：IDFA 官方档案页、Wikidata QID 及其 IMDb ID，避免按片名模糊搜索而串图。断点存于本地 `data/poster_progress.jsonl`，再次执行会跳过已检查及已收录的片目；`kind: poster` 的原海报映射始终优先，不会被公开来源采集覆盖。若要覆盖整个目录，省略 `--limit`；此操作会产生大量外站请求，应监测站点限流并分批执行。

现有公开来源映射只是一批可核实的替代影像，不代表此前生成的原版海报。用户回忆旧图由 ChatGPT 生图生成，优先从当时的 ChatGPT 对话、「我的图像」或该账号的导出包找回原图；镜像仓历史和当前原站片目接口均未包含旧海报字段，也需核对原 Site 所属账户的历史版本或对象存储。找回后按 `TH-DOC-*` 片目 ID 校对，再接入两个站点。

同步脚本 `scripts/sync_upstream.py` 中的 `DOC_SHIM` 会在每次上游更新后继续加载独立的 `posters.css`、`posters.js` 和图片映射表，不依赖上游编译产物的文件名。

原站可复用同一套 `posters.css`、`posters.js` 和 `data/poster_catalog.json`。原站版脚本会捕获自己的 `/api/library` 响应，取得当前页的片目 ID；因此接入时需将 CSS/JS 引用放在原站应用脚本之前，并把映射表部署到同源 `data/` 目录。
