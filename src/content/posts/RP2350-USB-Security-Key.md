---
title: "用几十块钱的 RP2350（Pico 2）手搓全功能 USB 安全密钥：FIDO2 / Passkey + OpenPGP + PIV + OATH 保姆级复刻与使用手册"
slug: "RP2350-USB-Security-Key"
date: 2026-12-10
updated: 2026-12-10
published: true
categories: ["Linux 与折腾"]
tags: ["rp2350", "pico2", "fido2", "passkey", "openpgp", "piv", "hardware-security"]
---

## 用几十块钱的 RP2350（Pico 2）手搓全功能 USB 安全密钥：FIDO2 / Passkey + OpenPGP + PIV + OATH 保姆级复刻与使用手册

> 📦 **配套完整复刻包下载（标准安全版，含已验双固件 UF2 + 补丁 + 构建脚本 + 验收工具，共 646KB）**：[rp2350-usb-security-key-repro.tar.gz](/downloads/rp2350-usb-security-key-repro.tar.gz)
>
> ✨ **作者同款定制增强版单文件 UF2（701KB，开箱即刷）**：[librekeys-pico-fido2-7.4-custom-rgb-nopin.uf2](/downloads/librekeys-pico-fido2-7.4-custom-rgb-nopin.uf2)
> - 在标准组合版基础上额外包含：**冷插免 PIN `sudo`/登录支持** + **GPIO 16 四颗 WS2812 333Hz 真彩微光灯条** + **`USER` 键自动识别（短按切 4 种灯效 / 长按切 4 档亮度）** + **GPIO 25 绿灯硬件 PWM 低亮呼吸定位**（仍保持零 OTP 写入、零防回滚，不含任何个人私钥，适用于任意 ≥4 MiB Flash 的 RP2350 / Pico 2 兼容板）。
> - SHA-256：`5fb2a3d65f2a1d296e987d6d8c8d79264c128b268e3b81fd54a80d77589a888f`
> - ⚠️ 注：该增强版为了实现拔插后无需先输 PIN 即可 `pam_u2f` 免密 `sudo`/解锁，关闭了 Flash 主密钥的 PIN 二次加密；仅推荐自用不带出门的桌面场景，外出随身使用请刷上面标准复刻包里的默认固件。
>
> 下载标准复刻包后在 Linux 终端解压并校验即可直接复刻（公开包已剔除作者个人板卡的原厂 Flash 快照，请按第 3.2 节先备份你自己的板子）：
>
> ```bash
> tar -xzf rp2350-usb-security-key-repro.tar.gz
> cd RP2350-repro
> sha256sum -c SHA256SUMS
> ```

如果你一直想体验 YubiKey 5 那样的硬件安全密钥（网站无密码 Passkey 登录、SSH 硬件密钥、GPG 签名加密与 Git 提交签名、PIV 证书和 TOTP 动态口令），又想先用一块几十块钱的 **RP2350（兼容 Pico 2，4 MiB Flash）** 完整跑通并吃透底层原理，这篇文章就是一份可直接照抄执行的 **Arch Linux x86_64 实机复刻与日常使用手册**。

本文对应的实机板卡目前运行 **LibreKeys One 7.4 定制组合固件**（USB ID `1d50:619b`），单镜像同时提供：

* **FIDO2 / WebAuthn / U2F**：无密码登录、多驻留凭据、PIN、短按 BOOT 物理确认、OpenSSH `ecdsa-sk`。
* **OpenPGP 3.4**：卡内生成 `nistp384` 签名/加密/认证密钥、GPG 签名验签、加密解密、Git 提交签名（无需 `pcscd`）。
* **PIV 5.7.0**：PIN 验证、AES-192 管理密钥认证、Slot `9A` ECC P-256 密钥生成与 ECDSA 签名。
* **OATH**：兼容 YKOATH 协议的 TOTP / HOTP 动态口令。

同时复刻包内也附带了先前验收过的单 FIDO 镜像（`pico-fido-8.0-pico2-no-otp.uf2`，`2e8a:10fe`），方便对比或回切。

---

## 为什么要定制编译？（四个实机踩坑与补丁说明）

上游 RP2350 固件直接刷进第三方实验板有几个隐藏坑，本文复刻包里的补丁（`patches/librekeys-rp2350-no-otp-ccid.patch`）针对实机问题做了四项核心改造：

1. **彻底禁用 RP2350 自动 OTP/eFuse 写入与防回滚元数据**：上游 `pico-keys-sdk` 默认会在启动时由 `init_otp_files()` 自动往 RP2350 OTP 写入 MKEK / DEVK 并永久锁页，带签名构建还会写入防回滚版本号。定制补丁移除了所有 `rom_func_otp_access` 写入路径并置空 `SECURE_BOOT_PKEY`，经 `picotool info -a` 与 `arm-none-eabi-nm` 复核确认零 OTP 写入符号、零防回滚元数据，完整保留 BOOTSEL 与调试访问。
2. **强制 BOOT 物理确认并修复按住超时 Bug**：上游未 commissioning 时默认跳过按键等待，且按住阶段的超时用 `start_button + 15000 < now` 计算——如果在第 16 秒才按下按键会瞬间误判超时。补丁改为默认强制 30 秒 BOOT 确认，并修复回绕与按住计时（从实际按下时刻 `pressed_at` 起算 15 秒）。
3. **为 RP2350 核心 1 分配 16 KiB 独立栈**：RP2350 默认 core1 栈仅 4 KiB，FIDO2 / OpenPGP 密码学操作极易栈溢出。补丁改用 `multicore_launch_core1_with_stack` 分配 16 KiB 对齐栈，并以 `MinSizeRel` 编译，确保 `copy_to_ram` 在 520 KiB SRAM 内留足余量。
4. **修复 TinyUSB CCID `SET_INTERFACE` 控制请求超时（`-99`）**：GnuPG `scdaemon` 内置 CCID 驱动打开读卡器时会发 USB `SET_INTERFACE` 控制请求，上游 `ccid_control_xfer_cb` 在 `CONTROL_STAGE_SETUP` 直接返回 `true` 却漏调 `tud_control_status(rhport, request)`，导致主机挂起 5 秒后报 `-99`。补上 `tud_control_status` 后，Arch Linux 下无需启动 `pcscd`，`gpg --card-status` 秒出。

---

## 1. 从哪里开始

| 目标 | 推荐路径 |
| --- | --- |
| 最快在同款板上复刻 | 校验文件 → 识别并备份目标板 → 刷组合固件 → 本机验收 |
| 自己从源码编译 | 完成硬件识别 → 执行第 9 节构建脚本 → 检查生成的 UF2 → 刷机和验收 |
| 先排查 USB 或 FIDO | 插板 → 跑第 4 节只读检查 |
| 做备用密钥 | 用同款空板刷组合固件，另设 PIN，再逐站独立登记 |
| 回到原厂固件 | 进入 BOOTSEL，用该物理板刷机前保存的快照恢复，见第 10 节 |

> **基础约定与安全边界**：
> - 先看说明再逐段执行命令，替换命令中的示例总线/设备号。
> - 任意固件烧录都会改写 Flash，切换固件分支可能导致旧凭据不可读；涉及个人账号前务必保留备用登录方式和恢复码。
> - **普通动态口令（TOTP/HOTP）属于 OATH**，而 **RP2350 OTP/eFuse** 是一次性硬件熔丝。本套固件未启用 Secure Boot / OTP 锁，物理接触设备仍可读取 Flash 或重刷固件；任何涉及永久 OTP 写入或锁调试的修改应另行评估。

---

## 2. 准备环境并校验文件

解压下载的复刻包并进入 `RP2350-repro` 目录：

```bash
tar -xzf rp2350-usb-security-key-repro.tar.gz
cd RP2350-repro
```

安装依赖并核对校验和（只刷现成 UF2 时，编译工具可跳过）：

```bash
# 运行与验收依赖（已安装会自动跳过）
sudo pacman -S --needed usbutils udisks2 acl gnupg libusb libfido2 openssh python python-pip

# 如需从源码自行构建，额外安装
sudo pacman -S --needed base-devel git cmake ninja curl

# 核对所有交付文件
sha256sum -c SHA256SUMS

# 创建本机验收用 Python 虚拟环境
python -m venv .venv
.venv/bin/python -m pip install -r tools/requirements.txt
.venv/bin/python -m pip install --no-deps -r tools/requirements-extra.txt
```

`requirements-extra.txt` 仅安装用于直连 CCID 的 `yubikit`，跳过 `ykman` 的 PC/SC 依赖；日常需要完整 `ykman` 时可另行安装。

---

## 3. 认板、备份和刷机

### 3.1 识别目标板

1. 先拔掉其他 USB 安全密钥，用**能传数据**的 USB 线直连电脑；执行 `lsusb`，插拔一次确认哪一行变化。
2. 找到板上 `BOOT` / `BOOTSEL` 按键（官方 Pico 2 在 USB 口附近，第三方板看丝印或原理图）。
3. 拔板，**按住 BOOT 不放**，插回 USB，再松开。检查是否出现 `2e8a:000f Raspberry Pi RP2350 Boot` 与 `RP2350` 磁盘：

```bash
lsusb -d 2e8a:000f
lsblk -o NAME,SIZE,FSTYPE,LABEL,MODEL,MOUNTPOINTS
```

> 注意：部分普通串口固件也会复用 `2e8a:000f`，务必结合 `RP2350` 磁盘确认已进入 BOOTSEL。实测原板为 RP2350 A4、QFN60、4 MiB Flash；Flash 容量或 BOOT 接线不同的板卡请先核对厂商资料。

### 3.2 备份你正在操作的板

若系统已有 `picotool` 可直接使用；否则先跑第 9 节构建脚本，会在 `build/host/bin/picotool` 生成工具。下面以 **Bus 003 Device 012** 为例，请替换为实时 `lsusb` 输出：

```bash
tool="$PWD/build/host/bin/picotool"
bus=003
address=012
sudo setfacl -m "u:$(id -un):rw" "/dev/bus/usb/$bus/$address"

"$tool" info -a --bus "$((10#$bus))" --address "$((10#$address))"
mkdir -p private && chmod 700 private
(umask 077
  "$tool" save -a -v private/this-board-before-flash.uf2 \
    --bus "$((10#$bus))" --address "$((10#$address))"
  sha256sum private/this-board-before-flash.uf2 > private/this-board-before-flash.sha256
)
```

每块物理板请单独保存自己的快照。投入使用后，Flash 快照可能包含敏感材料，应加密并妥善保管。

### 3.3 刷入组合版固件

在 BOOTSEL 模式下，可直接把 **`firmware/librekeys-pico-fido2-7.4-pico2-no-otp.uf2`** 拖进 `RP2350` 磁盘，或用终端命令（`/dev/sdb1` 务必先用 `lsblk` 核对；桌面已自动挂载时跳过 `udisksctl mount`）：

```bash
udisksctl mount -b /dev/sdb1
mount_dir=$(findmnt -rn -S LABEL=RP2350 -o TARGET)
test -n "$mount_dir" -a -r "$mount_dir/INFO_UF2.TXT" &&
  grep -q '^Board-ID: RP2350' "$mount_dir/INFO_UF2.TXT" &&
  cp firmware/librekeys-pico-fido2-7.4-pico2-no-otp.uf2 "$mount_dir/PICOFIDO.UF2"
```

复制完成后磁盘自动卸载并重启。几秒后执行 `lsusb -d 1d50:619b`，应看到 `OpenMoko, Inc. One`。

---

## 4. 只读检查与 FIDO2 验收

先跑一组只读检查（日常已绑账号的板子也可安全运行）：

```bash
lsusb -d 1d50:619b
fido2-token -L
.venv/bin/python tools/fido_check.py info
.venv/bin/python tools/ccid_check.py info
gpg --card-status
```

组合版应报告 `U2F_V2`、`FIDO_2_0`–`FIDO_2_2`、`rk: True`，以及 OpenPGP `3.4`、PIV `5.7.0` 和 OATH。全新空板的 `clientPin` 为 `False`。`ccid_check.py` 和 `gpg` 都会占用 CCID，请顺序执行。

以下写入测试**仅在空白实验板运行**（脚本会在 `tools/fido-test.cbor` 以 `0600` 权限暂存随机实验 PIN，重置后自动移除）：

```bash
.venv/bin/python tools/fido_check.py no-press   # 故意不按，约 30 秒后返回空响应/拒绝
.venv/bin/python tools/fido_check.py --lab pin  # 设置临时 PIN，验证错 PIN 拒绝与正 PIN 通过
.venv/bin/python tools/fido_check.py --lab local-one  # 短按 BOOT 确认
.venv/bin/python tools/fido_check.py --lab local-two  # 短按 BOOT 确认
.venv/bin/python tools/fido_check.py persisted
```

接着**拔下板子再正常插回（不按 BOOT）**，验证断电持久化、无凭据列表断言与 U2F：

```bash
.venv/bin/python tools/fido_check.py persisted
.venv/bin/python tools/fido_check.py assertion    # 短按一次 BOOT，本地 WebAuthn 验签
.venv/bin/python tools/fido_check.py --lab u2f    # 短按两次 BOOT，分别确认注册和认证
```

> 建议等第 7 节 SSH 验收跑完后再做 FIDO 清理：`--lab cleanup` 删除两个测试凭据，然后拔插并在上电 **10 秒内**运行 `--lab reset` 短按 BOOT 清空测试 PIN。

---

## 5. OpenPGP 卡内生成、GPG 签名与 Git 签名验收

在隔离的临时 `GNUPGHOME` 下实测（出厂默认 **User PIN `123456`**、**Admin PIN `12345678`**）：

```bash
mkdir -p lab
export GNUPGHOME="$(mktemp -d "$PWD/lab/gpg.XXXXXX")"
chmod 700 "$GNUPGHOME"
export GPG_TTY="$(tty)"
gpg --card-status
gpg --card-edit
```

在交互界面依次操作：
1. 确认 `Application type: OpenPGP`、版本 `3.4`、三个 Key 槽均为 `[none]`。
2. 输入 `admin` → `key-attr`，依次为 Signature / Encryption / Authentication 选择 **ECC → NIST P-384**（当前固件关闭 EdDSA，**勿选 Curve 25519 / Ed25519**）。
3. 输入 `generate`，卡外备份选 `n`，按提示输入 User PIN、有效期、姓名/邮箱与 Admin PIN，完成后 `quit`。
4. **拔插一次板子**，运行 `gpg --card-status` 确认三个指纹完整保留（如 `scdaemon` 持有旧连接，执行 `gpgconf --kill scdaemon` 后重查）。

实测签名验签与加密解密：

```bash
printf 'RP2350 OpenPGP acceptance check\n' > lab/message.txt
identity='pico-lab@example.invalid'   # 换成生成时填的邮箱或指纹

gpg --local-user "$identity" --armor --detach-sign --output lab/message.asc lab/message.txt
gpg --verify lab/message.asc lab/message.txt

gpg --trust-model always --encrypt --recipient "$identity" --output lab/message.gpg lab/message.txt
gpg --decrypt --output lab/message.dec lab/message.gpg
cmp lab/message.txt lab/message.dec
```

在临时仓库实测 Git 提交签名：

```bash
fingerprint='替换成完整指纹'
git init lab/git-sign
git -C lab/git-sign config user.name 'Pico Lab'
git -C lab/git-sign config user.email 'pico-lab@example.invalid'
git -C lab/git-sign config gpg.format openpgp
git -C lab/git-sign config user.signingkey "$fingerprint"
git -C lab/git-sign -c commit.gpgsign=true commit --allow-empty -m 'Verify Pico OpenPGP signing'
git -C lab/git-sign log -1 --show-signature
```

实验结束后，可在 `gpg --card-edit` 中执行 `admin` → `factory-reset` 清空测试密钥，再 `gpgconf --kill all` 退出隔离环境。

---

## 6. PIV 5.7.0 与 OATH（TOTP / HOTP）验收

```bash
.venv/bin/python tools/ccid_check.py info
.venv/bin/python tools/ccid_check.py --lab piv   # 按提示输入 PIN 123456 与 AES-192 管理密钥初值
.venv/bin/python tools/ccid_check.py --lab oath  # 写入临时 TOTP/HOTP 校验后自动删除
```

* PIV 出厂默认：PIN `123456`、PUK `12345678`，管理密钥为 24 字节 **AES-192**（`010203040506070801020304050607080102030405060708`）。脚本会在 Slot `9A` 生成 ECC P-256 密钥并完成 ECDSA 签名验签。
* **USB CCID 与 PC/SC 冲突处理**：日常只用 GnuPG 时无需启动 `pcscd`。若同时需要 `ykman` / `opensc` 而启用了 `pcscd.socket`，请在 `~/.gnupg/scdaemon.conf` 加一行 `disable-ccid` 并执行 `gpgconf --kill scdaemon`，让 GnuPG 统一走 `pcscd` 避免争抢。

---

## 7. OpenSSH `ecdsa-sk` 验收

```bash
mkdir -p lab/ssh && chmod 700 lab/ssh
ssh-keygen -t ecdsa-sk -O verify-required -f lab/ssh/id_pico
printf 'OpenSSH RP2350 test\n' > lab/ssh/payload
ssh-keygen -Y sign -f lab/ssh/id_pico -n pico-lab lab/ssh/payload
printf 'pico-lab %s\n' "$(cat lab/ssh/id_pico.pub)" > lab/ssh/allowed_signers
ssh-keygen -Y verify -f lab/ssh/allowed_signers -I pico-lab -n pico-lab \
    -s lab/ssh/payload.sig < lab/ssh/payload
```

---

## 8. 日常使用速查（清空测试数据后正式上手）

完成验收并清空 FIDO2 / OpenPGP / PIV 测试数据（确认 `clientPin: False`、OpenPGP 三槽均为 `[none]`）后，即可按以下四步投入日常使用：

### 8.1 网站无密码登录（Passkey / FIDO2）

在网站添加 Passkey 时选择 **USB 安全密钥**（勿存到浏览器）。首次使用按提示设置个人 FIDO2 PIN，随后**短按并松开 BOOT 键**确认；以后每次登录提示触摸时同样短按 BOOT。

| 服务 | 注册入口 |
| --- | --- |
| Google | Google 账号 → 安全性 → 通行密钥和安全密钥 → 使用其他设备。[Google 指南](https://support.google.com/accounts/answer/13548313) |
| GitHub | Settings → Password and authentication → Passkeys → Add a passkey。[GitHub 指南](https://docs.github.com/en/authentication/authenticating-with-a-passkey/managing-your-passkeys) |
| Microsoft | 个人账号 → 安全性 → 添加新的登录或验证方式。[Microsoft 指南](https://support.microsoft.com/en-us/accounts-billing/security/create-save-passkey) |
| ChatGPT | 网页端 Settings → Security → Passkeys。[OpenAI 指南](https://help.openai.com/en/articles/20001039-passkeys-to-secure-your-openai-account) |

### 8.2 Linux SSH 硬件密钥

当前组合固件未开启 EdDSA，请使用 `ecdsa-sk`：

```bash
sudo pacman -S --needed libfido2
ssh-keygen -t ecdsa-sk -O verify-required -f ~/.ssh/id_pico_primary
```

将 `~/.ssh/id_pico_primary.pub` 加入服务器 `~/.ssh/authorized_keys`（如需服务端也强制验证 PIN，行首加 `verify-required `），并妥善保管本地无 `.pub` 后缀的密钥句柄文件。

### 8.3 OpenPGP（GPG 签名、加密与 Git 自动签名）

```bash
# 1) 查看卡片并立即修改默认 PIN（1 改 User PIN，3 改 Admin PIN）
gpg --card-status
gpg --change-pin

# 2) 卡内生成个人密钥（admin → key-attr → 选 ECC / NIST P-384 → generate → quit）
gpg --edit-card

# 3) 配置 Git 自动用硬件密钥签名提交
git config --global user.signingkey <你的完整指纹>
git config --global commit.gpgsign true
```

如需每次 OpenPGP 签名都强制短按 BOOT 确认，可在 `gpg --edit-card` 中执行 `admin` → `uif 1 on`（`1`=签名，`2`=解密，`3`=认证）。

### 8.4 PIV / OATH 与备用密钥提醒

* 如需管理 PIV 或 OATH 动态口令，可安装 `yubikey-manager`（`ykman`）或 `opensc` 并启用 `sudo systemctl enable --now pcscd.socket`（配合 `~/.gnupg/scdaemon.conf` 写入 `disable-ccid`）。
* **单板务必保存恢复码**：在准备第二把备用密钥前，绑定个人账号后一定把各站点的一次性恢复码离线保存好；日后购入第二把兼容板或商业 FIDO2 密钥时，单独设 PIN 并逐站登记为备用密钥。

---

## 9. 从源码自行重建

复刻包内置固定提交版本的离线/联网构建脚本，默认全部在 `build/` 下完成，无需 `sudo`，也不触碰硬件：

```bash
# 构建 LibreKeys 组合固件
bash tools/build.sh combo

# 单独构建 Pico FIDO 8.0
bash tools/build.sh fido

# 一次构建两种
bash tools/build.sh all
```

| 组件 | 固定版本 |
| --- | --- |
| 组合仓库 | `librekeys/pico-fido2` (`bb03bd974cc6c7735c6d821854413c14cbf17e54`) |
| 组合子模块 | FIDO `1b5342b`、OpenPGP `f60ac70` (`v4.4.2-librekeys`)、SDK `fcb453f` (`v8.5.2-librekeys`) |
| 组合加密库 | Mbed TLS `v3.6.5` (`e185d7f`)、TinyCBOR `c0aad2f` |
| 单 FIDO | Pico FIDO v8.0 (`6ffcb81`)、SDK `7c5f4d9`、Mbed TLS v3.6.7、TinyCBOR v0.6.1 |
| 共用工具链 | Pico SDK 2.2.0、TinyUSB `86ad6e5`、picotool 2.3.1、xPack Arm GCC 15.2.1-1.1 |

产物输出在 `build/combo-firmware/pico_fido2.uf2` 与 `build/fido-firmware/pico_fido.uf2`，脚本会自动用 `picotool info -a` 复核无签名、无防回滚元数据并生成 `.info.txt`。

---

## 10. 常见排障与原厂恢复

* **普通模式不枚举**：换确认能传数据的线和直连 USB 口，按住 BOOT 插板确认 `RP2350` 盘后重刷 UF2。
* **USB 有设备但 HID 无权限**：用 `fido2-token -L`、`getfacl /dev/hidrawN` 检查当前桌面用户 ACL，避免全局 `0666`。
* **GPG 找不到卡**：确认没有其他程序占用 CCID，执行 `gpgconf --kill scdaemon` 后重试；开启了 `pcscd` 时给 `scdaemon.conf` 加 `disable-ccid`。
* **忘记 FIDO PIN**：确认备用登录可用后，拔插并在 10 秒内运行 `fido2-token -R /dev/hidrawN` 并短按 BOOT 重置（会清空 FIDO 凭据和 PIN）。
* **切回单 FIDO 8.0**：BOOTSEL 下改复制 `firmware/pico-fido-8.0-pico2-no-otp.uf2`（枚举为 `2e8a:10fe`）。
* **恢复你自己的原厂 Flash 快照**：进入 BOOTSEL 并授权当前 USB 节点后执行（`--ignore-partitions` 用于绕过当前分区布局约束）：

```bash
tool="$PWD/build/host/bin/picotool"
"$tool" load --ignore-partitions -v -x private/this-board-before-flash.uf2 --bus 3 --address 12
```
