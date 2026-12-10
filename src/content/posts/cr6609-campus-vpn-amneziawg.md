---
title: "小米 CR6609 校园网路由实录：从开箱自动认证到 AmneziaWG 内核态提速"
slug: "cr6609-campus-vpn-amneziawg"
date: 2026-12-10
updated: 2026-12-10
published: true
categories: ["Linux 与工具"]
tags: ["OpenWrt", "ImmortalWrt", "CR6609", "AmneziaWG", "校园网"]
---

# 小米 CR6609 校园网路由实录：从开箱自动认证到 AmneziaWG 内核态提速

> 发布于 2026-12-10 22:05:00

我手上的 CR6609 已预刷 ImmortalWrt。最终方案是：路由器用 5 GHz 连校园 Wi‑Fi，电脑只插 LAN 网线；路由器负责 Dr.COM 自动登录，并把电脑的外网流量送进日本 VPS 的 AmneziaWG 3.1 隧道。停掉 VPN 时，电脑的外网和公共 DNS 都被拦住，路由器仍能访问校园认证服务。

前 7 节先把**用户态方案**完整跑通（含自动认证、DNS 分流与断线保护），此时 VPN 下载受限于 MT7621 的 Go 用户态包处理，实测约 16–18 Mbps、CPU 占满。第 8 节在不刷机、不改动日本 VPS 的前提下，为当前内核离线交叉编译并切换到了 **AmneziaWG 3.1 内核模块**，同源 4 并发实测提升到 **85 Mbps**（单连接 **47.8 Mbps**），且路由器 CPU 仍有余量。

## 配套文件下载

- 完整复现包（含全部脚本、用户态 MIPS 二进制、内核模块与 SDK 编译脚本）：[下载 CR6609-repro-kit.zip](/downloads/CR6609-repro-kit.zip)
- 单独下载内核模块（仅适用于 ImmortalWrt 25.12.2 `ramips/mt7621`、Linux `6.12.103`、ABI `6a2bf6a139096c2bbdc3e52f4b809523`）：[下载 amneziawg-6.12.103-mt7621.ko](/downloads/amneziawg-6.12.103-mt7621.ko)（107 KB，SHA-256：`f433ffd94b2785bb4ff0bf1ef88a4385d6ea3c1e37737e637af74a00a74bd2c1`）

> 个人认证 URL、客户端私钥配置不要放进公开仓库；不同内核版本或不同 ABI 的固件**切勿**强行加载该 `.ko`，请按第 8 节用对应 SDK 重新编译。

## 0. 开始前

| 项目 | 本文使用的环境 |
| --- | --- |
| 路由器 | 机身铭牌 CR6609，固件首页显示 CR6608 |
| 固件 | ImmortalWrt 25.12.2，内核 6.12.103，`ramips/mt7621`，软件包架构 `mipsel_24kc` |
| 内核 ABI | `6.12.103-1-6a2bf6a139096c2bbdc3e52f4b809523` |
| 校园上联 | 开放 Wi‑Fi，接入后用 Dr.COM 网页认证 |
| 电脑 | Linux＋SSH，用网线连接 LAN |
| VPN | 已经可用的自建 AmneziaWG 3.1 VPS；路由器另用一份客户端配置 |

下面用 `CampusWiFi` 表示校园 Wi‑Fi，`192.168.123.1` 是我这台路由器的 LAN 地址。`10.10.20.3` 和 `203.0.113.10` 分别是示例认证地址和示例 VPS 地址，执行时要替换。本文的 VPN 二进制与内核模块适用于这里的小端 MIPS 平台，其他平台需要对应构建。校园网接入方式和允许使用的设备以学校规定为准。

下载配套包 [CR6609-repro-kit.zip](/downloads/CR6609-repro-kit.zip)，解压后进入 `cr6609-repro`。包内有 `scripts/`、`kernel/` 以及 `awg31-mipsel.tar.gz`。下面标为「电脑终端」的命令在这个目录运行。保持终端打开，后面会复用 `ROUTER`。

```sh
cd cr6609-repro
ROUTER=root@192.168.123.1
```

拓扑如下：

```text
电脑 ── LAN 网线 ── CR6609 ── 5 GHz 校园 Wi‑Fi ── 校园网
                      │                              │
                      │                       Dr.COM 认证、校园 DNS
                      └── AmneziaWG 隧道 ── 日本 VPS ── 互联网
```

## 1. 开箱、接线、进入管理页

1. 路由器通电，等约 1–2 分钟。网线的一端插电脑，另一端插路由器的 **LAN** 口。此处校园网上联走 Wi‑Fi。
2. 浏览器打开卖家给的管理地址。我这台是 `http://192.168.123.1`。没拿到地址可试 `http://192.168.1.1`，或查看电脑「有线连接」的 IPv4 默认网关。需要排查时可临时关闭电脑 Wi‑Fi；显示「以太网无互联网」时也可以访问管理页。
3. 首页如果提示 **No password set!**，点 **Go to password configuration…**，设置自己的 `root` 管理密码。
4. 进 **System → Backup / Flash Firmware → Generate archive**，下载配置备份。核对机身铭牌和首页型号。有型号差异时，按实际固件和硬件分别记录，本文不涉及刷机。
5. 在电脑终端确认 SSH 能用：

```sh
ssh "$ROUTER" 'ubus call system board'
```

如果这条命令返回系统、设备和版本信息，就能继续。第一次连接时，核对 SSH 主机密钥后再确认。Windows/macOS 读者也可以在带 OpenSSH 的终端运行同样的 SSH 命令。

## 2. 路由器接入校园 Wi‑Fi

### 2.1 先接上一条能用的链路

1. 打开 **Network → Wireless**。`radio0` 是 2.4 GHz，`radio1` 是 5 GHz。点设备行右侧的 **Scan**，找和电脑当前校园网同名的 SSID。多个同名条目是不同接入点，可以优先试信号最强的一条。
2. 点该条目的 **Join Network**。新接口名填 `wwan`，防火墙区域选 **`wan`**。保留 *Replace wireless configuration* 和 *Lock to BSSID* 未勾。确认无线模式是 **Client**；本文的校园 Wi‑Fi 本身是开放的，网页认证在获得 IP 后发生。
3. 点 **Submit → Save**。如果列表有两条开放的 `ImmortalWrt` 热点，核对它们是 **Mode: Master**，在电脑通过网线管理时分别禁用。保留校园网客户端，点 **Save & Apply**。
4. 在 **Network → Interfaces** 看 `wwan`：应显示 DHCP client、有载波、收到 IPv4。电脑临时关闭自己的 Wi‑Fi，只留 LAN 网线，打开学校官方认证页，手动登录，再访问普通网站。认证跳转不出现时可以在浏览器直接输入已知认证页地址。

如果 `wwan` 有 IPv4 但上不了网，先看门户认证是否成功。没有 IPv4 时先排查 Wi‑Fi 关联及 DHCP。这两种状态对应不同问题。

电脑是打开认证页的设备。在这套 IPv4 NAT 拓扑里，校园网通常识别的是路由器的上联会话。关浏览器或关电脑后，会话通常仍在；学校如何绑定和清理会话取决于认证系统。[RFC 8952 网页认证架构](https://www.rfc-editor.org/info/rfc8952/)

### 2.2 已经连了 2.4 GHz，怎么换到 5 GHz

我一开始用 2.4 GHz。电脑直连下载约 149 Mbps，经路由器只有约 50 Mbps。查 `wwan` 实际使用的频率和速率：

```sh
ssh "$ROUTER" 'd=$(ifstatus wwan | jsonfilter -e @.l3_device); [ -n "$d" ] && iw dev "$d" link'
```

`freq: 2462` 是 2.4 GHz 信道 11。我的链路信号约 −30 dBm，协商速率 72.2 Mbps，测速约 50 Mbps 与此相符。点 `radio1` 的 **Scan** 后，我找到信号 −34 dBm 的 5 GHz 接入点。移动已有客户端的好处是继续使用同一个 `wwan`，认证脚本的接口名也不用改。

**路由器 SSH 中**执行以下各行。前提是 `radio1` 的扫描确实能看到目标，且没有需要保留的待应用无线改动。`sed` 那行必须只输出一个配置名。

```sh
uci changes wireless
s=$(uci show wireless | sed -n "s/^wireless\\.\\([^.]*\\)\\.ssid='CampusWiFi'$/\\1/p")
printf '%s\n' "$s"
uci get "wireless.$s.network"
uci get "wireless.$s.device"
```

将 `CampusWiFi` 替换为真实 SSID。确认无线配置唯一、网络是 `wwan`、设备是 `radio0`，再运行：

```sh
cp /etc/config/wireless /tmp/wireless-before-5g
uci set "wireless.$s.device=radio1"
uci set wireless.radio1.channel=auto
uci set wireless.radio1.disabled=0
uci -q delete "wireless.$s.bssid" || :
uci commit wireless
wifi reload
```

无线会短暂中断。等约 30 秒，用上一条 `iw` 查询命令确认频率为 `5xxx`；验收时 `wwan` 要重新拿到 IPv4。若一直连不上，在重启前从 LAN SSH 回退：

```sh
cp /tmp/wireless-before-5g /etc/config/wireless && wifi reload
```

我换到 5 GHz 后在同一测速站测到约 **140 Mbps 下载**。该结果用于对照校园链路，后面日本 VPN 的测试使用另一个测速节点。

## 3. Dr.COM 自动登录和掉线恢复

### 3.1 抓取自己的认证请求

1. 电脑通过 LAN 上网，关闭电脑 Wi‑Fi。打开校园网认证页，按 **F12 → Network**，勾选 **Preserve log**。
2. 在认证失效时，用学校网页正常登录一次。找到 `/drcom/login?…` 那一条，确认方法为 `GET`。`chkstatus` 是状态查询；HTTP 200 只代表有响应。
3. **Copy → Copy URL**，把完整 URL 在电脑上保存成 `campus-login.url`，只有一行并以换行结尾。原样保留参数顺序、重复字段和 URL 编码。不要把真实 URL 放进文章或仓库。

这一套用于我校的网页能稳定重放 GET 的场景。URL 可能有账号、密码、令牌和动态 IP。没有认证时重放一次，随后能正常上网，才能证明可复用。其他校园网若需要会话 Cookie、动态令牌或不同登录接口，需要按其认证机制处理。GET 是方法；`http://` 下传输是明文。

### 3.2 安装脚本

**电脑终端**：

```sh
ssh "$ROUTER" 'umask 077 && cat > /etc/nytd-login.url && chmod 600 /etc/nytd-login.url' < campus-login.url
ssh "$ROUTER" 'cat > /usr/sbin/nytd-autologin && chmod 700 /usr/sbin/nytd-autologin && sh -n /usr/sbin/nytd-autologin' < scripts/campus-autologin.sh
ssh "$ROUTER" 'command -v uclient-fetch; command -v jsonfilter; command -v crond; uclient-fetch -T 8 -O /dev/null https://www.baidu.com/'
ssh "$ROUTER" '/usr/sbin/nytd-autologin'
```

如果已联网，应看到 `Already online`。脚本先等 `wwan` 有 IPv4，连续两次 HTTPS 探测失败才发登录请求，随后再次探测。它根据登录 URL 生成默认 `/a79.htm` Referer。如果学校实际用另一个认证页，或在已认证状态下也打不开探测站，先改脚本里的 Referer 或探测地址再启用任务。

进 LuCI **System → Scheduled Tasks**，保留已有内容，新增一行并 **Save**：

```cron
*/3 * * * * /usr/sbin/nytd-autologin >/dev/null 2>&1
```

**电脑终端**：

```sh
ssh "$ROUTER" '/etc/init.d/cron enable && /etc/init.d/cron restart'
ssh "$ROUTER" '/etc/init.d/cron status; pidof crond; crontab -l'
```

验证时，电脑只走 LAN，在校园门户点**注销**，观察普通网页暂时无法访问。先别手动登录，给任务约 4 分钟。能重新上网并看到 `Internet access restored` 就通过：

```sh
ssh "$ROUTER" 'logread -e nytd-login'
```

最后在适合短暂断网时重启路由器一次，确认 `wwan` 重新获得 IPv4、`cron` 显示 `running`、电脑恢复上网。Wi‑Fi 和 DHCP 由路由器恢复，脚本负责认证过期后的重新登录。

## 4. 复用现有日本 VPS，先测 VPN 握手

我已经在日本 VPS 跑了 AmneziaWG 3.1，所以给路由器添加了一个 peer。电脑客户端用原来的 peer。两边使用各自的配置，避免同一个 peer 在两个设备间反复切换。

1. 在 AmneziaVPN 点底部分享图标，新建一个给路由器用的用户。
2. 选现有 VPS 和 **AmneziaWG**，格式选 **AmneziaWG native format**。
3. 在电脑上保存为配套包目录里的 `router.conf`。这个目录内的个人认证文件和客户端配置不要一起上传到博客。文件有私钥和预共享密钥，只留本地，直接通过 SSH 传给路由器。已经公开过的 peer 可以在应用 **Users** 中撤销后重新导出。[Amnezia 官方配置导出说明](https://docs.amnezia.org/documentation/instructions/share-connection/)

在**电脑终端**核对架构、检查软件源、安装 TUN：

```sh
ssh "$ROUTER" 'apk --print-arch; uname -r; apk update && apk search "*amnezia*"'
ssh "$ROUTER" 'apk add kmod-tun && ls -l /dev/net/tun'
```

我这台的软件源没有 AmneziaWG，`kmod-tun` 可以从匹配的源安装。重启后如果 `apk add --simulate` 报找不到索引缓存，先 `apk update` 再查；遇到内核依赖不匹配应停下来核对版本。

上传配套包里的 MIPS 用户态程序并试一次握手：

```sh
ssh "$ROUTER" 'tar -xzf - -C /tmp' < awg31-mipsel.tar.gz
ssh "$ROUTER" '/tmp/awg31-mipsel/amneziawg-go --version; /tmp/awg31-mipsel/awg --version'
ssh "$ROUTER" 'umask 077 && cat > /tmp/awg31-mipsel/router.conf && sh /tmp/awg31-mipsel/test-handshake.sh /tmp/awg31-mipsel/router.conf' < router.conf
```

成功时显示 `Handshake OK`。这个测试建立临时接口，通过 keepalive 发起握手，然后清理接口。它不往 LAN 加默认路由。失败时先检查 VPS 端点、协议版本、独立 peer 和校园网上联，再排查 MTU 或性能。

压缩包内附对应源码。`amneziawg-go` 使用上游 `v3.1.20261116`，以 Go 的 `GOOS=linux GOARCH=mipsle GOMIPS=softfloat CGO_ENABLED=0` 构建；`awg` 使用上游 `v3.1.20260812`，以 ImmortalWrt 25.12.2 的 MT7621 musl 工具链静态交叉编译。二进制已经在 MIPS 24Kc 模拟环境和这台路由器验证过。[AmneziaWG-Go 源码](https://github.com/amnezia-vpn/amneziawg-go) · [AmneziaWG 工具源码](https://github.com/amnezia-vpn/amneziawg-tools)

## 5. VPN 常驻，开始接管 LAN 流量

这一步会改变**路由器 LAN 设备的外网路径**。为了保住正在用的远程聊天或会议，我让管理电脑暂时走自己的校园 Wi‑Fi 和桌面 VPN，保留 LAN 网线用于 SSH。配置完成后才迁移电脑。

仍在**电脑终端**、仍从配套包根目录操作：

```sh
tar -cf - -C scripts amneziawg-run.sh amneziawg-service.sh install-router.sh |
  ssh "$ROUTER" 'tar -xf - -C /tmp/awg31-mipsel && sh /tmp/awg31-mipsel/install-router.sh'

ssh "$ROUTER" '/etc/init.d/amneziawg-router status; /etc/init.d/amneziawg-router enabled && echo enabled'
ssh "$ROUTER" 'ip -4 addr show dev awgvpn; ip -4 rule show; ip -4 route show table 121'
ssh "$ROUTER" '/usr/lib/amneziawg-router/awg show awgvpn latest-handshakes'
```

应看到服务 `running`、开机自启 `enabled`、`awgvpn` 有导出配置里的 IPv4，且表 `121` 有默认路由。`latest-handshakes` 的时间戳非零代表已有握手；一直是零应返回上一步排查。

安装脚本做了四件事：

| 部分 | 实现 |
| --- | --- |
| 常驻 | `procd` 管理 `/etc/init.d/amneziawg-router`；开机启动，进程退出时尝试重启 |
| 隧道 | 建立 `awgvpn`，载入 `/etc/amneziawg-router/peer.conf`，接口 MTU 设为 1380 |
| 路由 | 来自 `br-lan` 的转发流量查表 `121`；路由器自己仍用主路由经 `wwan` 访问 VPS 和校园认证服务 |
| 防火墙 | 添加 `awgvpn` 区域，允许 LAN 向 VPN 转发并做 IPv4 NAT |

路由器上的配置文件权限为 `0600`。临时目录里的原生配置在完成测试后删除。到这一步已经能走 VPN，**下节完成前还没有严格的 VPN 掉线保护**。

## 6. DNS 分流与断线保护

我要的效果是：电脑保持自动获取 DNS，路由器用 DHCP 下发 `1.1.1.1`、`8.8.8.8`；电脑的查询和网页一起进隧道。路由器自己的校园认证及联网探测仍走 `wwan`，用其 DHCP 提供的校园 DNS。Dr.COM 登录 URL 直接写 IP 时，提交本身无需解析域名。

第一次验收找到一个坑：这个 ImmortalWrt 的 `dnsmasq` 开了 `dns_redirect`，把 LAN 发给公共 DNS 的 UDP 查询重定向到路由器本地。仅下发两个公共 DNS 地址，实际查询仍可能走错。下面的脚本把重定向和防泄漏规则一起处理。[OpenWrt DHCP 与 DNS 示例](https://openwrt.org/docs/guide-user/base-system/dhcp_configuration?s%5B%5D=admin) · [firewall4 规则模板](https://lxr.openwrt.org/source/firewall4/root/usr/share/firewall4/templates/ruleset.uc)

在**电脑终端**安装：

```sh
tar -cf - -C scripts lan-vpn-guard.nft install-dns-guard.sh rollback-dns-guard.sh test-dns-guard.sh |
  ssh "$ROUTER" 'umask 077 && mkdir -p /tmp/awg-dns-stage && tar -xf - -C /tmp/awg-dns-stage && sh /tmp/awg-dns-stage/install-dns-guard.sh'
```

脚本备份防火墙和 DHCP 配置，使用 `fw4 check` 检查后应用。它会：

- 给 LAN 下发两条 IPv4 DNS，关闭固件原有的 DNS 重定向和 LAN 的 IPv6 DNS 广播。
- 在普通转发规则之前拒绝 LAN 走非 VPN 接口出网，当前方案同时拒绝 LAN 向外转发 IPv6。停掉 VPN 时，LAN 仍可通过网线访问路由器管理页和 SSH。
- 拒绝 LAN 设备向路由器的 TCP/UDP 53 查询，防止复用路由器的校园 DNS。路由器自己的查询仍可以从校园网出去。
- 关闭软件和硬件流量卸载，确保 LAN 数据包经过断线保护规则。

**检查安装状态**：

```sh
ssh "$ROUTER" 'uci get dhcp.lan.dhcp_option; uci get dhcp.@dnsmasq[0].dns_redirect'
ssh "$ROUTER" 'nft list chain inet fw4 lan_vpn_guard_forward; nft list chain inet fw4 lan_vpn_guard_input'
ssh "$ROUTER" 'cat /tmp/resolv.conf.d/resolv.conf.auto; /etc/init.d/cron status'
```

应看到 `6,1.1.1.1,8.8.8.8`、重定向值 `0`、两条保护链，以及 `wwan` 的校园 DNS。

### 用一个隔离的 LAN 客户端验收

如果管理电脑的断网会影响现有工作，可以先保留其单独的网络，用路由器上的临时网络命名空间模拟 LAN 客户端。以下测试会**短暂停掉路由器 VPN**，结束时脚本尝试恢复。已有其他 LAN 用户时选合适的测试时间。配套脚本针对本文的 `192.168.123.0/24` 拓扑，使用临时测试地址 `.253`，请先确认该地址空闲。

```sh
ssh "$ROUTER" 'apk update && apk add ip-full kmod-veth curl'
ssh "$ROUTER" 'sh /tmp/awg-dns-stage/test-dns-guard.sh http://10.10.20.3/a79.htm 203.0.113.10'
```

替换最后一行的校园认证页 URL 和真实 VPS 出口 IPv4。预期结果：

| 测试 | 应观察到 |
| --- | --- |
| DHCP 重新申请租约 | 获得 `1.1.1.1 8.8.8.8` |
| VPN 在线 | 两台公共 DNS 均可解析，出口查询为 VPS IPv4 |
| LAN 访问路由器 DNS | 被拦截 |
| VPN 暂停 | LAN 公共 DNS 和外网访问都失败 |
| VPN 暂停时由路由器访问校园网 | 认证页可达，校园 DNS 能解析 |
| VPN 恢复 | LAN 恢复原 VPS 出口 |

如果后面还要接着做第 8 节的内核态升级，可以保留 `ip-full` 和 `curl`（内核态建接口必须用到 `ip-full`）；若只停在用户态方案，确认这三个包是临时安装的再按需删除，并清掉 `/tmp/awg31-mipsel/router.conf`。

**紧急恢复**：如果只需重连隧道，从 LAN 执行 `/etc/init.d/amneziawg-router restart`。若刚应用保护规则就发现配置不适用，可运行 `sh /tmp/awg-dns-stage/rollback-dns-guard.sh`，它会用刚才的快照恢复防火墙和 DHCP。只在快照之后没有其他需要保留的网络改动时使用。此回退会恢复当时的直出策略。若要停用路由器 VPN，可在完成必要的回退后执行 `/etc/init.d/amneziawg-router stop` 和 `/etc/init.d/amneziawg-router disable`。这些命令在路由器 SSH 中执行。

### 几个容易误判的现象

| 看到的现象 | 先做什么 |
| --- | --- |
| SSH 提示输入密码时不显示任何字符 | 正常输入并按回车。密码输入默认不回显。 |
| SSH 最后一行只显示一个 `>` | 命令没输完。按 Ctrl+C 回到正常提示符，再按本文位置逐条执行或用文件重定向上传。 |
| `jsonfilter` 报 `unexpected end of data` | 它前面应当接 `ifstatus wwan` 的 JSON。检查多行粘贴时有没有把命令拼错。 |
| `wwan` 显示还是 2462 MHz | 5 GHz 的扫描成功只说明能看到接入点。检查当前客户端是否真的在 `radio1` 下，再测一次。 |
| 保存了定时任务，重启 cron 后立刻查不到 PID | 稍等，重新查 `/etc/init.d/cron status` 和 `crontab -l`。 |
| VPN 有握手，但公共 DNS 超时 | 先查固件自带的 `dns_redirect` 或其他 DNS 重定向，再排查 UDP 53 的路径。 |

## 7. 电脑迁移与用户态基线测速

1. 把电脑有线网卡设为自动获取 IPv4 地址和 DNS，重新接网线或续租。
2. 保留 LAN 网线，关闭电脑 Wi‑Fi 和桌面 VPN。否则电脑可能仍从自己的无线网卡出网，或让桌面 VPN 接管默认路由。
3. 检查电脑实际获得的 DNS，以及公网出口：

```sh
# Linux：用 nmcli device status 找到有线接口名后替换 ETH_INTERFACE
nmcli -f IP4.GATEWAY,IP4.DNS,IP6.DNS device show ETH_INTERFACE
curl -4fsS https://1.1.1.1/cdn-cgi/trace | grep -E '^(ip|loc)='
```

DNS 应是 `1.1.1.1`、`8.8.8.8`，出口应是 VPS 的公网 IP。测速时在另一个终端观察路由器 `top -d 1`：

| 测试 | 下载 |
| --- | ---: |
| 2.4 GHz 校园上联，普通转发 | 约 50 Mbps |
| 5 GHz 校园上联，普通转发 | 约 140 Mbps |
| 用户态 VPN，同一下载源单连接 | 16.8 Mbps |
| 用户态 VPN，同一下载源四连接合计 | 16.9 Mbps |
| 用户态 VPN，浏览器测速 | 下载 17.8 Mbps，上传 15.3 Mbps |

测速期间，`amneziawg-go` 占用约 **64%–75% CPU**（整机仅剩 **8% idle**），四并发下载完全没有提高总吞吐。而同一台电脑直连校园网自己跑桌面 VPN 可以过百兆，说明瓶颈就是 MT7621 上用户态 TUN 拷贝和 Go 软实现加解密的开销。

## 8. 进阶提速：编译并切换到 AmneziaWG 3.1 内核模块

目标很明确：**不刷机、不改动日本 VPS、不破坏现有防泄漏规则**，只把路由器上的 `awgvpn` 从用户态 `amneziawg-go` 换成匹配当前内核 ABI 的内核模块 `amneziawg.ko`。

### 8.1 核对内核版本与 ABI（不要强装）

先确认路由器内核版本、官方 kmod 仓库里的 ABI 哈希，以及已有模块 `tun.ko` 的 `vermagic`：

```sh
ssh "$ROUTER" 'uname -a; grep kmods /etc/apk/repositories.d/*.list 2>/dev/null || grep kmods /etc/apk/repositories; strings /lib/modules/$(uname -r)/tun.ko | grep vermagic='
```

在我这台 CR6609 上，结果是：

- 内核：`Linux ImmortalWrt 6.12.103 #0 SMP ... mips GNU/Linux`
- 官方 kmod 仓库 ABI：`6.12.103-1-6a2bf6a139096c2bbdc3e52f4b809523`
- `tun.ko` vermagic：`6.12.103 SMP mod_unload MIPS32_R2 32BIT `

如果这三个值与你的路由器**完全一致**，可以直接使用配套包里的 `kernel/amneziawg-6.12.103-mt7621.ko`（或单独下载 [amneziawg-6.12.103-mt7621.ko](/downloads/amneziawg-6.12.103-mt7621.ko)），跳到 8.3 节。只要有任何一项不同，请按 8.2 节用对应版本的官方 SDK 重新编译。

### 8.2 使用官方 SDK 离线交叉编译 `amneziawg.ko`

在 Linux 电脑上准备好两样东西，放在同一个目录：

1. 与固件完全同版本的官方 SDK：`immortalwrt-sdk-25.12.2-ramips-mt7621_gcc-14.3.0_musl.Linux-x86_64.tar.zst`（用官方 `sha256sums` 校验后解压）；
2. 上游内核模块源码：[amneziawg-linux-kernel-module](https://github.com/amnezia-vpn/amneziawg-linux-kernel-module)（本文使用 `v3.1.20261113-02`），放在 `awg-kernel/`。

解包 SDK 后有一个小细节：ImmortalWrt 25.12.2 的 SDK 解压后，`linux-6.12.103/` 目录下没有 `.vermagic` 文件，实际 ABI 哈希写在 SDK 根目录的 `include/kernel.mk`（`LINUX_VERMAGIC` 默认值）里。配套包中的 `kernel/build-module.sh` 已经处理了这点，编译完成后会自动用交叉工具链执行 `--strip-debug` 将 `.ko` 从 758 KB 精简到 **107 KB**，并核对 `vermagic`、架构和符号依赖：

```sh
tar --zstd -xf immortalwrt-sdk-25.12.2-ramips-mt7621_gcc-14.3.0_musl.Linux-x86_64.tar.zst
sh kernel/build-module.sh
```

关键校验输出应满足：

- `file`：`ELF 32-bit LSB relocatable, MIPS, MIPS32 rel2 version 1 (SYSV)`
- `vermagic`：`6.12.103 SMP mod_unload MIPS32_R2 32BIT `（与路由器 `tun.ko` 一字不差）
- `depends`：`libcurve25519-generic,udp_tunnel,ip6_udp_tunnel,libchacha20poly1305,chacha-mips`

### 8.3 安装官方匹配源依赖与 `ip-full`

上面 `modinfo` 给出了精确的 5 个内核依赖模块，它们都可以直接从路由器现用的官方匹配 ABI 源安装。另外有一个容易踩的坑：**OpenWrt 默认的 BusyBox `ip` 不支持 `ip link add dev awgvpn type amneziawg`**，因此必须安装 `ip-full`：

```sh
ssh "$ROUTER" 'apk update && apk add kmod-udptunnel4 kmod-udptunnel6 kmod-crypto-lib-curve25519 kmod-crypto-lib-chacha20poly1305 ip-full curl'
```

上传精简后的内核模块到 `/tmp/amneziawg.ko`（Dropbear 默认没有 `sftp-server`，直接走 `ssh` 管道传输更稳）并核对 SHA-256：

```sh
ssh "$ROUTER" 'cat > /tmp/amneziawg.ko && sha256sum /tmp/amneziawg.ko' < kernel/amneziawg-6.12.103-mt7621.ko
```

### 8.4 带自动回滚的临时加载与吞吐对照

切换前同样让管理电脑临时走校园 Wi‑Fi＋桌面 VPN（或手机热点），保留网线给 SSH。使用配套包里的 `scripts/trial-kernel.sh` 做**临时试用**：它会先挂一个 10 分钟自动回滚看门狗（超时自动删测试接口、卸载模块并恢复旧用户态服务），再停旧服务、按顺序 `modprobe` 5 个依赖并 `insmod /tmp/amneziawg.ko`（不加 `-f` 强制参数），复用 `/etc/amneziawg-router/peer.conf` 拉起内核态 `awgvpn`：

```sh
ssh "$ROUTER" 'sh -s' < scripts/trial-kernel.sh
ssh "$ROUTER" 'dmesg | tail -n 6'
```

看到 `amneziawg: AmneziaWG 3.1.20261113-02 loaded.` 且 `ip -d link show dev awgvpn` 显示 `amneziawg`，无内核报错即加载成功。

我在路由器上用同一个独立 LAN 命名空间（`veth` 挂 `br-lan`，独立 `resolv.conf` 指向 `1.1.1.1`）做了同源对比测速，结果非常有意思：

| 测试源与模式 | 用户态 `amneziawg-go` | 内核态 `amneziawg.ko` |
| --- | --- | --- |
| `speed.cloudflare.com`（20 MB 单 / 4×10 MB 并发） | 16.4 Mbps / 15.3 Mbps（**CPU 92% 忙**，8% idle） | 8.7 Mbps / 15.5 Mbps（**CPU 26% 忙，74% idle**） |
| 东京 Vultr HTTP 镜像（10 s 单连接） | *(受用户态 CPU 上限约 16.8 Mbps 制约)* | **47.8 Mbps**（5.98 MB/s） |
| 东京 Vultr HTTP 镜像（10 s 4 并发） | *(受用户态 CPU 上限约 16.9 Mbps 制约)* | **85.0 Mbps**（10.62 MB/s，含本地 4 个 `curl` 仍有 **17% idle**） |
| 路由器内存占用 | 109 MB | 97 MB |

第一行差点造成误判：当时 Cloudflare 节点本身在限速，两边都只跑了 ~15.5 Mbps；但看 `top` 一眼就能分辨——用户态已经把 CPU 打满（仅剩 8% idle），而内核态还有 **74% idle**。换到不限速的东京 HTTP 镜像后，内核态立刻拉到 **单连接 47.8 Mbps、4 并发 85.0 Mbps**，并且路由器本机跑 4 个 `curl` 仍留有 17% CPU 余量；换成真实 LAN 电脑下载时，还能省掉路由器本地的 `curl` 开销。

### 8.5 持久化到 `procd`、复验与一键回退

确认提速明显、握手与日本出口稳定、`dmesg` 无异常且 `awgvpn` 0 丢包后，就可以持久化到 `/lib/modules/6.12.103/amneziawg.ko` 并把 `/etc/init.d/amneziawg-router` 切到内核态。

`procd` 托管的 `/usr/lib/amneziawg-router/run` 需要留在前台运行并在收到 `SIGTERM` 时立即清理规则和接口。内核态没有常驻守护进程，因此在 `scripts/amneziawg-run-kernel.sh` 里用一个可被信号立刻打断的 `sleep 60 & wait` 循环监控 `awgvpn` 接口存活性；同时把原用户态脚本备份为 `/usr/lib/amneziawg-router/run.userspace`（`amneziawg-go` 保留不动）。

**电脑终端**执行持久化：

```sh
ssh "$ROUTER" 'cat > /tmp/amneziawg-run-kernel.sh' < scripts/amneziawg-run-kernel.sh
ssh "$ROUTER" 'sh -s' < scripts/persist-kernel.sh
ssh "$ROUTER" 'rm -f /tmp/amneziawg.ko /tmp/amneziawg-run-kernel.sh /tmp/awg-rollback.sh'
```

最后再跑一遍第 6 节的 [test-dns-guard.sh](/downloads/CR6609-repro-kit.zip)（使用真实校园认证页 URL 和真实 VPS 出口 IPv4），完整验收 `/etc/init.d/amneziawg-router stop` / `start` 闭环：

```sh
ssh "$ROUTER" 'mkdir -p /tmp/awg-dns-stage && sh -s http://10.10.20.3/a79.htm 203.0.113.10 && rm -rf /tmp/awg-dns-stage' < scripts/test-dns-guard.sh
```

验收通过后（DHCP DNS `1.1.1.1 8.8.8.8`、日本出口、停 VPN 阻断 LAN 外网与公共 DNS、停 VPN 时校园认证页和校园 DNS 仍可达、重启恢复日本出口、`AUTOSTART: enabled`），就可以把电脑切回路由器 LAN 口正常使用。

- **一键回退到用户态**（路由器 SSH 执行）：

```sh
cp -p /usr/lib/amneziawg-router/run.userspace /usr/lib/amneziawg-router/run && /etc/init.d/amneziawg-router restart
```

- **后续升级提醒**：如果日后跨内核版本 `sysupgrade` 升级固件，旧的 `amneziawg.ko` 会因内核版本变化而无法加载；升级前可以先切回 `run.userspace`，升级后再用对应新版本 SDK 重新编译一次 `amneziawg.ko` 即可。
