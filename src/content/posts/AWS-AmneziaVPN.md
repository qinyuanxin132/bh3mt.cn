---
title: "AWS Lightsail 日本东京自建点对点 VPN（AmneziaVPN）完整教程"
slug: "AWS-AmneziaVPN"
date: 2026-12-03
updated: 2026-12-03
published: true
categories: ["Linux 与折腾"]
tags: ["vps"]
---

## AWS Lightsail 日本东京自建点对点 VPN（AmneziaVPN）完整教程

本教程基于 **AWS Lightsail（日本东京）+ AmneziaVPN（AmneziaWG 混淆 WireGuard 协议）**，适合国内直连、稳定使用 **Claude** 及日常高速科学上网，支持 **Linux / Windows / Android / iOS** 全平台通用。

---

## 一、服务器购买与初始化（AWS Lightsail 东京）

### 1. 注册 AWS 国际站账号

* 访问国际站 `https://aws.amazon.com`（**不要进中国区 `amazonaws.cn`**）。
* **注册时不要开梯子**：直接用国内真实网络、真实拼音地址、`+86` 手机号注册，避免触发风控。
* **绑定信用卡（Visa / Mastercard）**：
  * 卡片内需提前预留至少 **¥15–¥20（约 \$2）** 余额，用于 AWS **\$1 预授权验卡**（过几天会自动退回）。
  * 账单地址保持与联系地址一致（全英文/拼音，不要填中文）。

### 2. 解锁日本东京区域（新号必做）

新注册的 AWS 账号默认可能锁定单个区域（如悉尼），按以下步骤解锁全球区域：

1. 打开 `https://settings.aws.com/`，先完成顶部提示的 **手机号短信验证**。
2. 在页面中找到 **「激活高级功能 (Activate advanced AWS features)」**，按向导验证邮箱并确认激活。
3. 打开付款首选项 `https://console.aws.amazon.com/billing/home#/paymentpreferences/paymentmethods`：
   * 点击「默认付款首选项」→ **编辑** → 将付款货币设为 **`USD（美元）`** 并保存。
4. 确认银行已收到 **\$1 预授权成功** 通知（如果之前卡里没钱导致 Lightsail 报 `403 Incomplete AWS registration`，充值后重新编辑/验证卡片并等待几分钟即可恢复）。

> [!TIP]
> 新账号通常赠送 **\$100–\$120 免费抵扣金**（有效期一般为 **6 个月**，可在账单左侧「积分 / Credits」查看精确到期日）。激活高级功能后，已有抵扣金依然有效，会自动抵扣 Lightsail 账单。

### 3. 创建日本东京实例

在 AWS 控制台顶部搜索 **`Lightsail`** 进入，点击 **`Create an instance`**：

* **Select a Region**：选 **`Tokyo (ap-northeast-1)`**（注意：千万不要选 Hong Kong，Claude 不支持香港 IP）。
* **Select a platform**：选中间的 **`Linux operating system`**。
* **Select a blueprint**：选 **`Ubuntu 24.04 LTS`**。
* **Select a plan type**：`General purpose`。
* **Select a network type**：保持 **`Dual-stack`（IPv4 + IPv6）**（不要选 IPv6-only，兼容性差）。
* **Select a size**：
  * 推荐 **`$7 USD/月`**（1 GB 内存 / 2 vCPU / 2 TB 流量）或 **`$12 USD/月`**（2 GB 内存 / 2 vCPU / 3 TB 流量）。
  * 不要选 `$5` 的 512 MB 套餐，跑 Docker 容易内存不足。
* **Automatic snapshots**：**不要勾选**（额外收费）。
* 点击右下角 **`Create instance`**，等待约 1 分钟至状态变为 **`Running`**。

### 4. 配置防火墙规则（关键！）

点进刚创建的实例 → 切换到 **`Networking（网络）`** 标签页 → 在 **IPv4 Firewall** 中确保配置好以下 3 条规则：

| Application | Protocol | Port or port range | Allowed inbound traffic (Source IP) |
| :--- | :--- | :--- | :--- |
| **SSH** | `TCP` | `22` | **`Anywhere IPv4` (`0.0.0.0/0`)** |
| **HTTPS** | `TCP` | `443` | **`Anywhere IPv4` (`0.0.0.0/0`)** |
| **Custom** | `UDP` | `1-65535` | **`Anywhere IPv4` (`0.0.0.0/0`)** |

> [!IMPORTANT]
> **SSH（22 端口）** 来源必须改成 `Anywhere IPv4 (0.0.0.0/0)`，不要停留在 `Lightsail browser SSH only`，否则本地电脑无法连接安装。

### 5. 检测 IP 连通性与纯净度（支持免费换 IP）

1. **测国内连通性**：打开 `https://www.itdog.cn/tcping/`，输入 `<你的服务器IP>:22` 测试。
   * 如果全国一片绿，说明 IP 未被墙。
   * 如果全国一片红（超时），说明抽到了被墙 IP，直接换 IP：
     * 进入实例 **`Networking`** → 点击 **`Attach static IP`**（绑定到运行中实例**免费**）即可换一个新公网 IP。
     * 若新 IP 仍不满意，在 Lightsail 主页左侧 **`Networking`** 中将该静态 IP **`Detach`（解绑）→ `Delete`（删除）**，再重新申请。*(闲置未绑定的静态 IP 会收费，换掉的务必删除！)*
2. **测纯净度**：打开 `https://ippure.com` 或 `https://ping0.cc` 查询你的 IP，确保定位一致为 `Japan, Tokyo` 且非红标高危。

### 6. 下载 SSH 私钥并开启 BBR 加速

1. **下载私钥**：在 Lightsail 页面进入 **`Account` → `SSH keys`**（或在实例 `Connect` 页面下方），下载 **Tokyo (`ap-northeast-1`)** 的默认 `.pem` 私钥保存到电脑（如 `~/Downloads/`）。
2. **开启 BBR 加速**：在实例页面点 **`Connect using SSH`** 打开网页终端，粘贴运行：

```bash
echo -e "net.core.default_qdisc=fq\nnet.ipv4.tcp_congestion_control=bbr" | sudo tee -a /etc/sysctl.conf && sudo sysctl -p
```

---

## 二、一键部署服务端（AmneziaVPN）

只需在**任意一台电脑**上完成一次服务端部署，之后所有设备扫码/复制配置即可通用。

1. 前往官方 GitHub Releases 下载对应系统的客户端：
   `https://github.com/amnezia-vpn/amnezia-client/releases`
2. 打开 **AmneziaVPN**，选择 **`Self-hosted VPN（自建服务器）`**。
3. 填写服务器连接信息：
   * **Server IP**：你的东京公网 IP（如 `54.95.**.***`）
   * **Username**：**`ubuntu`**（AWS Ubuntu 默认用户名是 `ubuntu`，不是 `root`）
   * **SSH 密钥**：用文本编辑器打开 `.pem` 文件（或终端执行 `cat ~/Downloads/*.pem`），**完整复制从 `-----BEGIN RSA PRIVATE KEY-----` 到 `-----END RSA PRIVATE KEY-----` 的全部内容**粘贴进去。
4. 安装类型选择默认的 **`自动（将安装 AmneziaWG 协议）`** → 点击 **`继续`**，等待 1–2 分钟自动部署完成。

> [!NOTE]
> **如果遇到 `ErrorCode: 302. SSH内部错误`**:  

* 很多高校校园网会屏蔽出站 `22` 端口。部署的这 2 分钟可以临时**连接手机热点**（或开启旧梯子的全局/TUN 模式）完成安装；安装完成后切回校园网即可正常使用 VPN，日常连接不再依赖 22 端口。  

> * 连接 AmneziaVPN 前，请务必**关闭其他代理/VPN 软件**，避免网卡路由冲突。

### 导出多设备共享配置

部署完成后，在 AmneziaVPN 主界面点击底部的 **分享（Share）** 图标：

* 选择 **为当前协议生成共享配置（AmneziaWG）**。
* 可直接生成 **二维码**（给手机扫）或 **`vpn://...` 文本码**（发给 Windows / Linux 电脑粘贴导入）。
* 建议给每台设备单独生成一份配置，支持多设备同时在线不互相挤掉。

---

## 三、Linux 连接教程

### 1. 安装与启动

1. 在 GitHub Releases 下载 `AmneziaVPN_*_linux_x64.run`。
2. 赋予执行权限并运行安装：

   ```bash
   chmod +x ~/Downloads/AmneziaVPN_*_linux_x64.run
   ~/Downloads/AmneziaVPN_*_linux_x64.run
   ```

   *(安装过程提示 `wayland` 或 `NetworkManager` 警告可忽略，看到 `Created symlink ... AmneziaVPN.service` 即安装成功。)*
3. 从系统应用菜单打开 **AmneziaVPN**。若 Wayland 环境下打不开窗口，用终端强制 X11 模式启动：

   ```bash
   QT_QPA_PLATFORM=xcb /opt/AmneziaVPN/client/bin/AmneziaVPN
   ```

### 2. 导入配置与连接

* 若是新 Linux 设备：首页点 **`我已有连接数据（I have the data to connect）`** → 粘贴 `vpn://...` 配置码即可。
* 点击主界面大按钮连接。

### 3. 解决 Linux 连上后无法解析域名（`域名解析出现暂时性错误`）

部分 Linux 发行版上 AmneziaVPN 不会自动接管系统 DNS，连上后若 `ping 1.1.1.1` 通但 `ping github.com` 报域名解析错误，执行以下命令即可立刻生效：

```bash
echo -e "nameserver 1.1.1.1\nnameserver 8.8.8.8" | sudo tee /etc/resolv.conf
```

验证出口 IP：

```bash
curl -s ip.sb
```

返回你的日本东京 IP 即代表彻底通畅。

---

## 四、Windows 连接教程

1. 在 GitHub Releases（`https://github.com/amnezia-vpn/amnezia-client/releases`）下载文件名包含 **`x64.exe`** 的 Windows 安装包。
2. 双击安装（过程中如提示安装虚拟网卡驱动或弹出管理员权限确认，全部点允许/是）。
3. 打开 **AmneziaVPN**：
   * 点击 **`我已有连接数据`**（或主页左下角 `+` 号）。
   * 选择 **`文本（Text）`**，粘贴电脑端分享出来的 `vpn://...` 字符串，点击继续导入。
4. 确认已关闭 Clash / v2ray 等其他代理软件，点击主界面连接按钮即可全局走日本出口。

---

## 五、手机连接教程（Android & iOS）

### Android（安卓）

1. 在 GitHub Releases 下载最新版的 **`.apk`** 安装包直接安装（或通过 Google Play 搜索 **`AmneziaVPN`** 安装）。
2. 打开 App → 点击 **`我已有连接数据`** → 选择 **扫描二维码**（扫描电脑端 Share 页面生成的二维码）或粘贴 `vpn://...` 文本码。
3. 点击连接，首次连接时系统会弹出「创建 VPN 连接请求」，点 **确定/允许** 即可。

### iOS（iPhone / iPad）

1. 切换至**非国区 Apple ID**（如美区、日区），在 App Store 搜索并下载 **`AmneziaVPN`**。
2. 打开 App → 选择 **`我已有连接数据`** → 扫描电脑端生成的二维码（或粘贴 `vpn://...` 文本码）。
3. 点击连接，首次使用会提示「添加 VPN 配置」，验证面容/密码允许后即可连接。

---

## 六、日常测速与 Claude 防风控建议

* **测速网站**：
  * `https://speed.cloudflare.com`（推荐，可看下载、上传、延迟、抖动与丢包率）
  * `https://fast.com`
* **Claude 检测**：打开 `https://ippure.com/claude.html`，确认 **出口 IP 为东京、WebRTC 安全、DNS 无泄露**。
* **防封号细节**：
  * **固定 IP**：只用这台固定日本 IP 登录 Claude，不要在多个国家节点间反复横跳。
  * **避免多号同 IP**：如果两人各自有独立 Claude 账号，建议**分开各自注册 AWS、一人一台独立服务器**，避免关联封号，同时还能各自享受一份免费抵扣金。
  * **浏览器语言**：可单独建一个浏览器配置文件专门用 Claude，将首选语言改为 `English (United States)`。
* **费用提醒**：务必在手机日历中记录 **AWS 抵扣金（6 个月）到期前几天** 的提醒，到期前如不打算继续付费，记得在 Lightsail 控制台删除实例和静态 IP。
