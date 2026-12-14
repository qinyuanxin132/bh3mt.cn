---
title: "512MB 小鸡 + Google Drive 搭建 5TB 私人无损云音乐站（Navidrome + rclone + Caddy）"
slug: "Navidrome-GoogleDrive-Music"
date: 2026-12-10
updated: 2026-12-10
published: true
categories: ["Linux 与折腾"]
tags: ["vps", "navidrome", "rclone", "google-drive"]
---

## 512MB 小鸡 + Google Drive 搭建 5TB 私人无损云音乐站（Navidrome + rclone + Caddy）

如果你手头有一台 **512MB 内存 / 20GB 硬盘的海外小鸡**（如 AWS Lightsail \$5/月 套餐），又刚好有 **Google One / Gemini Pro 附赠的大容量 Google Drive（2TB–5TB）**，完全可以把它们组合起来，零 Docker、零额外存储费搭一套私人版 **无损音乐站**：

* **存储后端**：Google Drive（把海量 Hi-Res 无损 `.flac` 和 `.lrc` 同步歌词全放云盘，**不占小鸡 20GB 硬盘**）。
* **挂载层**：`rclone`（配合**自建专属 Google Cloud OAuth `client_id`**，彻底摆脱公共 ID 限速与 7 天过期坑）。
* **音乐服务**：`Navidrome`（Go 语言编写，仅占 ~40MB 内存，自带高颜值网页播放器 + 同步歌词，完美兼容 Subsonic 协议）。
* **HTTPS 反代**：`Caddy`（自动申请和续期 Let's Encrypt 证书）。

> [!NOTE]
> 本文全程面向**实战复现**，重点记录用 **Google 账号 + Google Drive 当存储后端**时的完整步骤与真实踩坑（含 OAuth 申请、防 7 天过期、防公共 ID 限速、512MB 内存调优、起播加速与封面错乱修复）。

---

## 一、准备工作（服务器、域名与防火墙）

### 1. 服务器选配（以 AWS Lightsail \$5/月为例）

* **系统**：推荐 **`Debian 12`**（对 512MB 内存最友好；AWS Debian 默认 SSH 用户名为 `admin`）。
* **地区**：选延迟较低的海外机房（如 **首尔 / 东京**，直连 Google Drive 速度极快）。
* **网络**：保持 **`Dual-stack`（IPv4 + IPv6）**，建议在 `Networking` 里附加一个免费静态 IP 固定住（防止关机重启后 IP 变动）。
* **防火墙放行**（来源均选 `Anywhere IPv4 0.0.0.0/0`）：

| Application | Protocol | Port | 用途 |
| :--- | :--- | :--- | :--- |
| **SSH** | `TCP` | `22` | 远程管理 |
| **HTTP** | `TCP` | `80` | Caddy 自动签发/续期证书 |
| **HTTPS** | `TCP` | `443` | 音乐站 HTTPS 访问 |

### 2. 添加域名解析

去你的域名 DNS 服务商（阿里云 / 腾讯云 / Cloudflare 等）添加一条 **A 记录**：

* **主机记录**：`music`（最终访问地址为 `https://music.example.com`）
* **记录值**：你的服务器公网 IP（如 `43.201.**.**`）
* *(若使用 Cloudflare，建议先关闭橙色小云朵选 **DNS Only**，确保 Caddy 首次签证书顺利通过。)*

---

## 二、核心环节：配置 Google Drive 后端与专属 OAuth `client_id`

> [!IMPORTANT]
> **为什么一定要自己建 `client_id`？**
> `rclone` 默认内置的公共 `client_id` 由全球用户共享，上传几十 GB 无损音乐或日常扫库时极易触发 `RATE_LIMIT_EXCEEDED`（速度暴跌到 200 KiB/s 甚至卡死在 100%），且官方已公告公共 ID 将逐步停用。
> 自己去 Google Cloud 免费建一个专属 `client_id`（**无需绑卡、完全免费**），即可独享每分钟上万次 API 配额！

### 1. 在 Google Cloud 启用 Google Drive API

1. 打开 `https://console.cloud.google.com/`，登录你存歌的 Google 账号。
2. 点击顶部项目选择器 → **新建项目**（名称随意，如 `rclone-music`），创建后切换到该项目。
3. 顶部搜索框搜 **`Google Drive API`** → 点进去 → 点击 **启用（Enable）**，确认状态变为「已启用」：

![启用 Google Drive API](../attachments/upload/01-google-drive-api.jpg)

### 2. 配置 OAuth 同意屏幕并添加测试用户

1. 顶部搜索框搜 **`Google Auth Platform`**（或左侧菜单点 **`OAuth 同意画面`**）→ 点击 **开始（Get Started）**：
   * 应用名称填 `rclone`
   * 用户支持邮箱与开发者联系邮箱均选你的 Gmail
   * 用户类型选 **`外部（External）`** → 创建。
2. 左侧点 **`目标受众（Audience / 対象）`** → 在 **测试用户（Test users）** 里点击添加，把**你自己的 Gmail 地址**加进去并保存。*(不加这一步，授权时会直接报 403。)*

### 3. 创建桌面端 OAuth 客户端（拿到 ID 和密钥）

1. 左侧点 **`客户端（Clients / クライアント）`** → **`创建客户端`**。
2. 应用类型选 **`桌面应用（Desktop app / デスクトップ アプリ）`** → 点创建。
3. **先不要急着关闭弹窗！** 往下滚动弹窗，把里面的 **`Client ID`**（`xxx.apps.googleusercontent.com`）和 **`Client Secret`**（`GOCSPX-xxx`）全部复制保存好（可顺手点下载 JSON 备份）。

### 4. 发布应用，防止 7 天后 Token 过期（关键避坑！）

> [!WARNING]
> Google Cloud 新建的 OAuth 应用默认处于 **「测试中（Testing）」** 状态，该状态下 Refresh Token **每 7 天强制过期一次**，会导致音乐站每过一周就掉线！必须点一次「发布应用」切到正式环境。

1. 左侧点 **`品牌（Branding / ブランディング）`**，把 **应用主页链接** 和 **隐私政策链接** 都填上你的音乐站域名（如 `https://music.example.com`），并在下方 **已批准的域名** 里点 `+ 添加域名` 填入主域名（如 `example.com`），点击底部 **保存**。
2. 切回左侧 **`目标受众（Audience / 対象）`**，此时 **`发布应用（Publish App / アプリを公開）`** 按钮会变亮，点击并确认发布（**无需提交 Google 审核**）。
3. 看到状态变为 **`正式环境（In production / 本番環境）`** 即可，顶部的“需要验证”黄色横幅无需理会（100 人以内自用不受影响，Token 将永久自动续期）：

![OAuth 切换为正式环境](../attachments/upload/03-oauth-production.jpg)

---

## 三、本地用 `rclone` 高速上传无损曲库

不要用 Google Drive 网页端直接拖几百上千首大 `.flac` 文件（网页上传极易报 `上传错误 38` 且无法可靠断点续传）。推荐在**本地电脑**装 `rclone` 多线程并发上传，同时顺手把生成的 `rclone.conf` 直接拷给服务器复用，**不用在无浏览器的服务器上二次折腾授权**。

### 1. 本地安装与授权（以 Linux 为例，Windows/macOS 同理）

```bash
# Arch Linux
sudo pacman -S rclone
# Debian / Ubuntu
# sudo apt install -y rclone
```

运行交互配置（需保持本地可访问 Google）：

```bash
rclone config
```

按顺序输入：

1. `n`（新建）→ 名字填 **`gdrive`**
2. **`Storage>`**：直接输入英文 **`drive`** 回车 *(注意：不要输数字 `1`，列表第 1 个是其他网盘！)*
3. **`client_id>`**：粘贴上面拿到的专属 `Client ID`
4. **`client_secret>`**：粘贴专属 `Client Secret`
5. **`scope>`**：输入 **`1`**（Full access）
6. `service_account_file>`：直接回车留空
7. `Edit advanced config?`：`n`
8. `Use web browser to automatically authenticate?`：**`y`**

此时浏览器会自动弹出 Google 授权页。因为是自建私有应用，会提示“未经 Google 验证”，点击蓝色按钮旁边的 **`继续（続行）`** → 勾选权限继续即可：

![自建 OAuth 应用点击继续授权](../attachments/upload/02-oauth-unverified-continue.png)

授权成功后回到终端，Team Drive 选 `n`，确认保存 `y` → `q` 退出。

### 2. 多线程高速上传全部歌曲与歌词

将本地曲库目录上传到 Google Drive 的 `Music` 文件夹（如果路径或文件夹名含 `&` 等特殊字符，**务必加上双引号**）：

```bash
rclone copy "/你的本地音乐路径/" "gdrive:Music" --transfers 6 --drive-chunk-size 64M --retries 10 -P
```

* `--drive-chunk-size 64M`：显著减少 API 请求次数，大体积 Hi-Res `.flac` 轻松跑满本地上传带宽（换用专属 `client_id` 后速度可稳定拉满，告别限速）：

![换用专属 client_id 后 rclone 高速上传](../attachments/upload/04-rclone-speed.jpg)

---

## 四、服务器端部署（零 Docker，512MB 内存丝滑跑）

登录你的服务器 SSH，依次执行以下 4 步。

### 1. 开启 2GB Swap + 开启 BBR 加速 + 安装基础组件

512MB 内存的小鸡务必加一个 Swap 防 OOM，同时开启 Linux 内核 BBR 改善国内直连抗丢包和缓冲速度：

```bash
# 1. 创建 2GB Swap 虚拟内存
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

# 2. 开启 BBR 拥塞控制加速
echo -e "net.core.default_qdisc=fq\nnet.ipv4.tcp_congestion_control=bbr" | sudo tee -a /etc/sysctl.conf && sudo sysctl -p

# 3. 安装 rclone、fuse3、ffmpeg 和 Caddy
sudo apt update && sudo apt install -y rclone fuse3 ffmpeg curl debian-keyring debian-archive-keyring apt-transport-https
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install -y caddy
```

### 2. 同步 `rclone.conf` 并配置开机自动挂载 `/mnt/music`

1. 在**本地电脑**执行 `cat ~/.config/rclone/rclone.conf`，完整复制输出内容（注意不要把行号或折行符拷进去）。
2. 在**服务器终端**写入配置：

```bash
mkdir -p ~/.config/rclone
cat <<'EOF' > ~/.config/rclone/rclone.conf
# 将本地复制的 [gdrive] 完整配置粘贴到这里
EOF
chmod 600 ~/.config/rclone/rclone.conf
```

3. 配置 `rclone-music.service` 开机自动挂载（**已针对小鸡优化首包起播速度与热歌缓存**）：

```bash
sudo mkdir -p /mnt/music
sudo sed -i 's/^#user_allow_other/user_allow_other/' /etc/fuse.conf

sudo tee /etc/systemd/system/rclone-music.service >/dev/null <<'EOF'
[Unit]
Description=Mount Google Drive Music via rclone
After=network-online.target
Wants=network-online.target

[Service]
Type=notify
User=admin
ExecStart=/usr/bin/rclone mount "gdrive:Music" /mnt/music \
  --config=/home/admin/.config/rclone/rclone.conf \
  --allow-other \
  --vfs-cache-mode full \
  --vfs-cache-max-size 2G \
  --vfs-cache-max-age 72h \
  --vfs-read-chunk-size 1M \
  --vfs-read-ahead 16M \
  --buffer-size 16M \
  --dir-cache-time 12h \
  --read-only
ExecStop=/bin/fusermount -u /mnt/music
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload && sudo systemctl enable --now rclone-music
sleep 3 && ls /mnt/music | head
```

> [!TIP]
> **为什么这样配挂载参数？**
> * `--vfs-read-chunk-size 1M --vfs-read-ahead 16M`：切新歌时只需先从 Google Drive 拉取 **1MB 首包**就能立刻开播（比默认 16MB 快几倍），同时后台异步预读 16MB 保证不卡顿。
> * `--vfs-cache-mode full --vfs-cache-max-size 2G`：从 20GB SSD 中划出 **2GB 专门缓存热歌**，听过的歌再次播放直接 0.1 秒本地秒开，且不会撑爆硬盘。

### 3. 安装与配置 Navidrome

```bash
# 下载并解压最新版 Navidrome
NAVI_VER=$(curl -s https://api.github.com/repos/navidrome/navidrome/releases/latest | grep '"tag_name"' | cut -d'"' -f4 | sed 's/^v//')
curl -L "https://github.com/navidrome/navidrome/releases/download/v${NAVI_VER}/navidrome_${NAVI_VER}_linux_amd64.tar.gz" -o /tmp/navidrome.tar.gz
sudo mkdir -p /opt/navidrome /var/lib/navidrome
sudo tar -xzf /tmp/navidrome.tar.gz -C /opt/navidrome
sudo chown -R admin:admin /opt/navidrome /var/lib/navidrome

# 写入核心配置（已包含优先内嵌封面 + 500MB 转码缓存）
sudo tee /opt/navidrome/navidrome.toml >/dev/null <<'EOF'
MusicFolder = "/mnt/music"
DataFolder = "/var/lib/navidrome"
Address = "127.0.0.1"
Port = 4533
CoverArtPriority = "embedded, cover.*, folder.*, front.*"
TranscodingCacheSize = "500MB"
DefaultDownsamplingFormat = "mp3"

[Scanner]
Schedule = "@every 1h"
EOF

# 创建 systemd 服务
sudo tee /etc/systemd/system/navidrome.service >/dev/null <<'EOF'
[Unit]
Description=Navidrome Music Server
After=rclone-music.service
Requires=rclone-music.service

[Service]
User=admin
WorkingDirectory=/var/lib/navidrome
ExecStartPre=/usr/bin/mountpoint -q /mnt/music
ExecStart=/opt/navidrome/navidrome --configfile /opt/navidrome/navidrome.toml
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload && sudo systemctl enable --now navidrome
```

### 4. 配置 Caddy 自动 HTTPS 反代

把下面的 `music.example.com` 换成你的真实域名：

```bash
sudo tee /etc/caddy/Caddyfile >/dev/null <<'EOF'
music.example.com {
    reverse_proxy 127.0.0.1:4533
}
EOF
sudo systemctl reload caddy
```

等待几秒让 Caddy 自动签发 Let's Encrypt 证书，浏览器打开 `https://music.example.com`，创建你的管理员账号和密码即可进入音乐站！

![Navidrome 网页端同步歌词与无损播放效果](../attachments/upload/06-navidrome-lyrics.jpg)

---

## 五、实操高频踩坑与优化指南

### 坑 1：平铺曲库放了一张封面图，导致「全员同一张封面」

如果你的所有歌曲都平铺在同一个目录下，并且里面不小心混进了一张 `Folder.jpg` 或 `cover.jpg`，Navidrome 默认会优先读取目录封面，导致整个曲库所有专辑全部变成同一张图：

![误传目录封面图导致全员同封面](../attachments/upload/05-cover-bug.jpg)

**解决方法**：
1. 删除云盘根目录里误传的 `.jpg / .png` 图片：
   ```bash
   rclone delete "gdrive:Music" --include "*.jpg" --include "*.png" --max-depth 1
   ```
2. 确保 `navidrome.toml` **顶部**（不要写在 `[Scanner]` 块下面）已配置 `CoverArtPriority = "embedded, cover.*, folder.*, front.*"`。
3. 清理图片缓存并重启服务：
   ```bash
   sudo rm -rf /var/lib/navidrome/cache/images/* && sudo systemctl restart rclone-music navidrome
   ```
4. 回到网页右上角活动图标点击 **放大镜（完整扫描 / Full Scan）**，再按 `Ctrl + Shift + R` 强制刷新即可恢复全部原版内嵌封面。

### 坑 2：网页端开启 MP3 转码后无法拖拽进度条

* **原因**：当你在右上角头像 → **播放器（Players）→ `NavidromeUI`** 开启实时 `mp3 audio` 转码时，浏览器对正在实时转码的音频流拿不到精确的总字节长度，首次播放未缓存歌曲时无法往后拖拽进度条。
* **取舍建议**：
  * **网页端听歌**：配合本文的 `1M` 首包 + `2GB` 缓存，其实可以直接把 `NavidromeUI` 保持 **`Raw`（不转码）**，既享真无损音质，进度条又能任意秒拖。
  * **想要「MP3 省流量 + 任意拖进度条 + 0 秒无缝切歌」**：直接使用原生客户端（见下文），客户端支持 Subsonic 服务端精准定位跳转和**预加载下一首**！

### 坑 3：AWS 光帆重启注意事项

* 服务器维护想重启释放内存时，请执行 `sudo reboot` 或在网页点 **`Reboot`**，**切勿点 `Stop` 关机再开**（若未绑定静态 IP，`Stop` 会导致公网 IP 变更，域名解析失效）。

---

## 六、全平台高颜值客户端推荐（彻底做到 0 秒切歌）

网页版切未听过的新歌时，需要现走一遍「服务器 → Google Drive」首包（约 1–2 秒）。换用支持 **「预加载下一首 / 无缝播放」** 的客户端后，听当前歌时后台已把下一首提前缓存好，体验与网易云/Spotify 无异：

* **Linux / Windows / macOS**：**Feishin**（开源高颜值 Navidrome 客户端，GitHub：`jeffvli/feishin`，Arch AUR 可直接 `yay -S feishin-bin`）或 **音流桌面版**。
* **Android / iOS**：
  * **音流（Stream Music）**：官网 `https://music.aqzscn.cn`，中文界面友好，支持歌词与缓存。
  * **Symfonium**（Android，Google Play）：功能、颜值和缓存机制天花板。
  * **Tempo**（Android，Google Play / F-Droid）：免费开源极简。

连接时类型选 **Navidrome / Subsonic**，服务器地址填 `https://music.example.com`，输入你的账号密码即可畅听。

> [!CAUTION]
> **版权与合规提醒**：请仅限私人自用（保持账号密码登录，不要公开分发或开放匿名注册），避免触发云厂商的 DMCA 版权投诉。
