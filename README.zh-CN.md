<p align="center">
  <img src="assets/banner.png" alt="Papilio Downloader" width="100%">
</p>

<h1 align="center">Papilio Downloader</h1>

<p align="center" lang="zh-CN">自托管 Telegram 下载器。搜索支持的平台、选择格式，并在机器人聊天或小程序中跟踪文件发送进度。</p>

<p align="center">
  <a href="README.md" lang="en"><img src="frontend/admin/src/shared/locale/flags/gb.svg" width="24" alt=""> English</a> ·
  <a href="README.fa.md" lang="fa"><img src="frontend/admin/src/shared/locale/flags/ir-lion-and-sun.svg" width="24" alt=""> فارسی</a> ·
  <a href="README.ru.md" lang="ru"><img src="frontend/admin/src/shared/locale/flags/ru.svg" width="24" alt=""> Русский</a> ·
  <strong lang="zh-CN"><img src="frontend/admin/src/shared/locale/flags/cn.svg" width="24" alt=""> 简体中文</strong>
</p>

<p align="center">
  <a href="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml"><img alt="Checks" src="https://github.com/amupouya/papilio-downloader/actions/workflows/check.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#quick-start">快速开始</a> ·
  <a href="#capabilities">功能</a> ·
  <a href="#development">开发</a> ·
  <a href="#releases">版本发布</a>
</p>

<a name="quick-start"></a>

## 快速开始

在 Linux amd64 服务器上通过 SSH 运行指定版本的安装程序。它会校验发布包、执行数据库迁移并启动所有服务。在尚未安装 Docker 的 Ubuntu 或 Debian 系统上，它可以安装 Docker Engine 和 Compose。

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL https://github.com/amupouya/papilio-downloader/releases/download/v1.0.0/papilio-downloader-1.0.0-linux-amd64-install.sh -o "$f" && if [ "$(id -u)" -eq 0 ]; then bash "$f"; else sudo bash "$f"; fi)
```

<details>
<summary>无需交互确认的安装</summary>

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && curl -fsSL https://github.com/amupouya/papilio-downloader/releases/download/v1.0.0/papilio-downloader-1.0.0-linux-amd64-install.sh -o "$f" && if [ "$(id -u)" -eq 0 ]; then bash "$f" --yes; else sudo bash "$f" --yes; fi)
```

</details>

管理面板监听 `127.0.0.1:8080`，默认安装目录为
`/opt/papilio-downloader`。安装完成后，使用运行安装程序的同一账户创建首位管理员：

```bash
cd /opt/papilio-downloader
docker compose --env-file .env --env-file release.env exec api papilio-downloader users owner
```

私下配置时可使用 SSH 端口转发。接入 Telegram 时，请将公网 HTTPS
反向代理指向该端口。在面板中注册 BotFather 提供的令牌，验证通过后在
Webhook 设置中填写 HTTPS 站点地址。小程序入口链接可在对应机器人的
设置中查看。每个机器人可使用独立的名称、徽标、颜色与模板。

离线安装时，从[发布页面](https://github.com/amupouya/papilio-downloader/releases/latest)
下载安装程序、归档文件和配套的 `.sha256`。在已安装 Docker 和 Compose
的服务器上运行：

```bash
sudo bash papilio-downloader-1.0.0-linux-amd64-install.sh \
  --archive papilio-downloader-1.0.0-linux-amd64.tar.gz --yes
```

升级时，请先备份数据库、配置和文件，然后在原目录运行新版安装程序。

<a name="capabilities"></a>

## 功能

| 平台 | 支持的功能 |
| --- | --- |
| **YouTube** | 视频、Shorts、播放列表、音频和搜索。 |
| **Instagram** | 照片、视频、按原顺序下载多图帖子、Reels、快拍和精选。 |
| **X 和 Pinterest** | X 帖子和 Spaces 回放，Pinterest 图钉和搜索。 |
| **SoundCloud、Spotify 和 Radio Javan** | 音频和受支持的合集，支持 SoundCloud 搜索和为 Spotify 曲目匹配完整录音。 |
| **TikTok 和公开媒体** | TikTok 帖子、直链文件、公开页面以及受支持的 HLS/DASH 流。 |
| **Telegram 和小程序** | 多机器人独立外观、清晰度选择、下载进度、频道订阅检查和已确认的发送统计。 |

任务通过 PostgreSQL 和 NATS JetStream 处理。统计仅记录已确认的发送，
结果未知的发送不会自动重试。部分来源可能受登录要求或服务器所在地区限制。

<a name="development"></a>

## 开发

参阅[后端指南](backend/README.md#development)和[管理面板指南](frontend/admin/README.md)。
在仓库根目录运行 `bash scripts/ci/package.sh 1.0.0` 可构建完整安装包。

<a name="releases"></a>

## 版本发布

[GitHub 发布页面](https://github.com/amupouya/papilio-downloader/releases)
提供带版本号的安装程序、完整 Linux amd64 归档包和 CPython 3.13 后端 wheel，
且归档包与 wheel 均附有校验值。

## 许可证

Papilio Downloader 按照 [GNU GPL 第 3 版](LICENSE) 发布。
