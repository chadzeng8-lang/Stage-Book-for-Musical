# Stagebook · 走台本（网页版）

离线优先的剧团排练工具：编排走位与编舞、演员练戏、灯光场控。免账号、免联网，数据保存在本机浏览器。

界面固定为**简体中文**。本仓库专注网页版；桌面端 / 移动端外壳与多语言界面已移除。

## 项目来源

本项目脱胎于开源项目 [YiChenLu0119-prog/stagebook](https://github.com/YiChenLu0119-prog/stagebook)（走台本），在其基础上裁剪并本地化。原项目采用 GPL-3.0-only，本仓库继续遵循同一许可；感谢原作者与贡献者。

## 快速上手

1. 用 Chrome 或 Edge 打开 [`dist/Stagebook.html`](dist/Stagebook.html)（或同目录的 `走台本.html` / `index.html`）。
2. 新建演出，或点右上角 **⋯ → 导入 → 导入演出包 ZIP**。
3. 按角色切换：
   - **排戏**：导演 / 编舞排走位与动作
   - **练戏**：走位排练 · 大字练歌 · 排练视频
   - **控台**：灯光与场控提示

找不到功能时，用放大镜 **查找功能**；图文说明见顶栏 **?** 或 **⋯ → 常见问题（图文）**。

## 示例包

可下载 [《汉密尔顿》17 曲排练包](https://github.com/YiChenLu0119-prog/stagebook/releases/download/v10.1.2/Hamilton-17-song-production-vocal-reviewed.zip)（约 323 MB），再 **导入演出包 ZIP** 体验。部分声部数据仍需音乐复核。

## 本地储存

网页版默认写入浏览器本地库（IndexedDB / OPFS）。清站点数据可能丢库，重要进度请 **保存 / 导出 ZIP** 备份。左下角 **储存管理** 可查看占用与清理备份。

## 从源码构建

```sh
python build.py
```

生成 `dist/Stagebook.html`、`走台本.html`、`index.html`。校验：

```sh
node scripts/check.cjs
python validate.py dist
```

开发说明见 [docs/development.md](docs/development.md)、[AI-DEVELOPMENT.md](AI-DEVELOPMENT.md)。演出包格式见 [AI-GUIDE.md](AI-GUIDE.md)。

## 许可

采用 [GPL-3.0-only](LICENSE)。自行导入的音乐、歌词与剧目素材保留各自版权。
