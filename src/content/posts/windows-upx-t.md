---
title: "windows通用脱壳"
slug: "windows-upx-t.md"
date: 2026-12-29
updated: 2026-12-29
published: true
categories: [""]
tags: [""]
---

> 发布于 2026-09-20 05:22:58

## 1.Windows x64dbg 通用脱壳 SOP

### Step 1：停在程序入口点（EP）

1. 将 64 位目标拖入 **x64dbg**（32 位用 x32dbg）。
2. 加载后默认先停在 `ntdll.dll` 的系统断点，按一次 **`F9`**，停到主程序的**入口点（EntryPoint）**（确认 `RIP` 已落在主程序 `.exe` 内）。

### Step 2：看内存布局，锁定“目标节”与“壳节”

按 **`Alt+M`** 打开 **`内存布局`**，找到主程序对应的连续几行（以 `PE 标头` 开头）：

- **壳节**：当前 `RIP`（EP）所在的节，存放压缩数据与解压代码（如原 UPX 的 `UPX1`，魔改壳常会改掉节名）。
- **目标节**：空间最大、用于存放解压后原始代码与数据的节（如原 UPX 的 `UPX0`，通常排在壳节前面）。

### Step 3：内存执行断点抓 OEP（附 TLS 回调避坑）

1. 在 `内存布局` 中右键**目标节** → **设置内存断点 → 执行 → 一次性（Singleshoot）**。
   - *不选“写入”的原因*：解压过程会写入成千上万次；选“执行”只会在壳解压完、跳进目标节执行第一条指令时断下。
2. 切回 `CPU` 窗口按 **`F9`** 运行。

> **高频避坑：撞到 TLS 回调怎么办？**
> 壳在跳向真正 OEP 之前，通常会先替系统 `call` 原程序的 **TLS 回调函数**（如 MinGW 程序默认自带 2 个 TLS 回调），这会导致内存执行断点**提前触发**。
> **识别特征**：

1. 看右下角**栈顶 `[RSP]`**：返回地址仍然落在**壳节**内（说明是壳 `call` 进来的，跑完 `ret` 还会回壳里）；
2. 看参数与逻辑：`RCX = 模块基址`、`RDX = 1`（`DLL_PROCESS_ATTACH`）、`R8 = 0`，函数内常见 `cmp edx, 1` / `cmp edx, 2`。

> - **处理方法**：按 **`Ctrl+F9`** + **`F8`** 返回壳节 → 回 `Alt+M` 给目标节**再下一次“执行（一次性）”断点** → 按 **`F9`**，重复直到跳过所有 TLS 回调。

### Step 4：确认真正的 OEP（3 条验收标准）

断下来后不要急着 Dump，先核对 3 点：

1. **栈顶判据（最准）**：右下角栈顶 `[RSP]` 直接显示 `返回到 kernel32.BaseThreadInitThunk+...`，不再指向壳节，说明壳已彻底撤场。
2. **入口汇编特征**：
   - MinGW-w64 常见：`sub rsp, 28` → 清零全局变量 → `call __tmainCRTStartup`；
   - MSVC x64 常见：`sub rsp, 28` → `call __security_init_cookie` → `jmp __scrt_common_main_seh`。
3. **代码完整可读**：往下翻反汇编能看到规整的函数与已解析的 API 调用，不再是乱码或解压循环。

### Step 5：用 Scylla 一键 Dump + 修复 IAT

确认 `RIP` 稳稳停在真 OEP 上（**不要再按 `F8`/`F9`**）：

1. 按 **`Ctrl+I`**（或 `插件(P) → Scylla`），确认右下角 **`OEP`** 自动填入的正是当前 `RIP`。
2. 点 **`Dump`**，保存为英文文件名（如 `target_dump.exe`，避免中文/括号路径兼容性问题），**不要关闭 Scylla**。
3. 点 **`IAT Autosearch`** → 拿到非零 `VA` 和 `Size`（默认搜索失败再试高级搜索）。
4. 点 **`Get Imports`** → 确认列表全为绿色 `✓`（若有少量红色无效项，点 `Show Invalid` 后右键 `Delete thunk` 删除）。
5. 点 **`Fix Dump`** → 选中刚保存的 `target_dump.exe`，生成 **`target_dump_SCY.exe`**，看到 `Import Rebuild success` 即完成。

