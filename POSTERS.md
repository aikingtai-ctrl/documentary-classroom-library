# 纪录片片目封面

`posters.js` 为每条已发布片目显示封面。`data/poster_catalog.json` 按片目 ID 保存有来源记录的图片链接；无可核实图片时，用该片片名制作档案封面，并明确标注「原版海报待收录」。官方档案影像、IMDb 作品图和原版海报不能混称。

更新来源映射：

```powershell
python scripts/collect_posters.py --limit 500 --workers 2
```

采集器仅使用精确作品 ID：IDFA 官方档案页、Wikidata QID 及其 IMDb ID。它记录图片来源，避免按片名模糊搜索而串图。断点存于本地 `data/poster_progress.jsonl`，再次执行会跳过已检查片目。若要覆盖整个目录，省略 `--limit`；此操作会产生大量外站请求，应监测站点限流并分批执行。

同步脚本 `scripts/sync_upstream.py` 中的 `DOC_SHIM` 会在每次上游更新后继续加载独立的 `posters.css`、`posters.js` 和图片映射表，不依赖上游编译产物的文件名。
