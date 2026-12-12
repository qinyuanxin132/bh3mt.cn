# 学习者能力画像与诊断（PROFILE）

> 最后更新：2026-12-12  
> 当前定位：**CTF Reverse 中级进阶（Level 2.5+，动调 / 去花 / 手脱壳 / 经典加密硬逆 / Z3 约束求解五专题毕业，累计 16 颗 `[x]`）**  
> 实验环境：Arch Linux x86-64 / GCC 16 / GDB + pwndbg / IDA Pro / DIE / UPX 5.2 / Python (venv + z3-solver)  
> 个人解题偏好：**IDA 伪代码 → 纯原生 Python 正向逐行复刻 → 化简消除跨循环临时变量 → 严格逆序硬逆（保留原变量名，不依赖黑盒加密库）；遇到耦合约束善用“Python 硬逆 + Z3 分治”；偏好“先教后练，最终考核”节奏。**

---

## 一、能力维度总评（截至 2026-12-12 · Z3 `BitVec` 综合终考审核通过）

| 能力维度 | 真实掌握度 | 当前状态与表现 |
|---|---|---|
| **GDB / pwndbg 动态调试** | 🟢 已稳 | 零提示打穿 Level 1~7 + 结业大考，熟练串联 `entry` / `$rebase()` / `set $rax` / `set $rip` / `watch` 抓 `.init_array` / 条件断点 `b ... if` / `search` / `dump binary memory` 破 SMC |
| **算法逆推与经典加密硬逆** | 🟢 已稳 | 纯手写原生 Python 通关换表+偏移 Base64、魔改 RC4、魔改 TEA/XTEA/XXTEA 及双层组合结业大考；掌握 64 字符表指纹、256B S 盒、轮函数依赖化简、动态密钥索引、8/32 位截断与 `struct` 小端转换 |
| **Z3 约束求解** | 🟢 已稳（新晋毕业） | 审核通过 `final_exam_z3` 综合终考，熟练运用 `BitVec`、`LShR`、`ULT/UGT`、`Concat/Extract`、`RotateLeft/Right`、`ZeroExt/SignExt`、多解排除 `unsat` 及自主采用“Python 硬逆 + Z3 分治”；编码时需继续注意位宽与小端字节拼接顺序细节 |
| **x86-64 汇编阅读** | 🟢 已稳 | 脱离 IDA F5，纯手读 59 行含 8 个协作寄存器的 Win64 汇编独立还原逻辑并解出 `MYCTF 字节锁链` |
| **对抗与混淆（壳/花指令/反调试）** | 🟢 已稳 | 已实战掌握 Linux `ptrace` 绕过、`.init_array` 隐蔽初始化、SMC 动态 Dump、无提示去花（手工/Python 批量），以及标准/魔改 UPX 修复 + `pwndbg` 动态抓 `munmap`/`mprotect` 找 OEP 与手脱自制加密壳；待补 OLLVM / Windows 反调试 |
| **C++ 逆向与多平台** | 🟡 稳步推进 | C 去符号 ELF 已稳，C++ 刚入门，待建立 C++（`std::string`/`std::vector`/虚表）与 IDA 伪代码的映射（阶段 2 最后一项）；Windows 动调待解锁 |

---

## 二、博客已记录知识点盘点（接触过 ≠ 掌握）

来源：`src/content/posts/`

- **基础语言**：C 语言 #1~#5（含指针）、C++ #1~#2（基础语法 + 文字 RPG 实战）、Verilog 入门
- **汇编与编译优化**：x86-64 System V ABI、栈帧（`push rbp`/`call`/`ret`/`leave`）、`cmp`/`test` 与有符号/无符号跳转、GCC `-O0` vs `-O2`（`cmov`/`setcc`/指针步进）
- **文件结构与修改**：PE 结构 #1~#2（DOS/NT 头、RVA/RAW、Stud_PE）、ELF 文件结构入门、ELF Patch 实战 #1
- **常见逆向题型**：
  - 查壳脱壳：标准 UPX（`upx -d`）
  - 编码与加密：凯撒、XOR、Base64、ROL/ROR、RC4（西电 CTF 反方向的 RC4）、TEA/ARX 逆向通用原理（西电 CTF 请你喝茶 / 请 fanchai 喝茶）
  - 求解工具：Z3 入门（`z3-solver` 解 `license_check` 等）
  - 杂项与异构：简单花指令（`ez_flower`）、`.pyc` 版本识别与反编译（`pyinstxtractor` / Decompyle++）、Android APK（`apktool`）、8086 DOSBox

---

## 三、个人高频踩坑备忘录（做题前自查）

1. **读汇编先把寄存器分角色**：遇到多寄存器循环，先写注释标清每个寄存器对应什么变量（例如 `eax=cnt, edx=tmp, edi=arg`），不要混写成同一个变量。
2. **注意隐式修改标志位的指令**：`shr`、`sub`、`add`、`and`、`dec` 等执行后会直接更新 `ZF`/`SF`，后面的 `jne`/`je`/`jle` 往往直接用它们的结果，不一定有显式 `cmp`/`test`。
3. **纯 Python 写 8/32 位逆推必加掩码**：Python 整数无固定位宽，做完减法或移位容易出现负数或高位溢出，8 位随手 `& 0xff`，32 位随手 `& 0xffffffff`。
4. **区分纯 Python 与 Z3 写法**：`LShR(x, n)` 是 Z3 的 `BitVec` 专用逻辑右移；纯 Python 非负整数直接 `x >> n`。
5. **Z3 `BitVec` 有符号/无符号陷阱**：
   - 无符号右移必须用 `LShR(a, n)`，**不要用 `a >> n`**（默认算术右移）。
   - 无符号比较必须用 `ULT` / `ULE` / `UGT` / `UGE`，不要直接用 `<` / `>`。
6. **PIE 程序在 `pwndbg` 下断点**：先 `start` 或 `starti` 加载进程，再 `b *$rebase(0x偏移)`（或 `piebase` 后手动相加）。
7. **反编译赋值回看汇编位宽**：看到 `byte_xxxx = func()` 时确认汇编是 `mov ..., al`（只改 1 字节）还是整块覆盖，避免漏掉后面紧邻的静态数据。
8. **代码自校验（Anti-Tamper）避开 `0xCC`**：如果程序对 `main` 自身机器码算哈希，不要在 `main` 内部下普通软件断点（`b` 会写入 `0xCC` 改坏哈希）；改在被校验范围外的函数（如加密函数入口）下断点，或使用硬件断点 `hb`。
9. **分清 GDB 的 `p` 和 `x`**：`x/s $rax` 是把 `$rax` 当成内存地址去读取字符串；只想看寄存器本身的值（比如确认 `ptrace` 返回 `-1` 还是 `0`）应该用 `p/x $rax` 或 `i r rax`。
10. **去花指令“栈平衡成对消除”铁律**：假 `call` 配 `add rsp, 8`、假 `call $+5` 配 `add [rsp], N; ret`、`push reg` 配 `pop reg` 必须成对 NOP，否则触发 `sp-analysis failed` 或运行时崩栈；修完截断函数后记得 **删除函数 → `P` 重建 → `F5`**。
11. **自动化批量去花防误杀**：永远提取**整块多字节特征**（不要单字节替换 `0xE8`/`0xE9`/`0xEB`），替换前先 `data.count(pat)` 检查命中次数；IDA 导出密文数组善用 **`Shift+E`**。
12. **手脱壳与内存 Dump 铁律**：内存 `dump binary memory` 出的 `.bin` **只给 IDA 静态分析，不能直接拿来跑 GDB**（动调必须跑原可执行文件或 `upx -d` 还原后的文件）；UPX 5.x 解压后的 `/memfd:upx` 是只读共享页，下断必须用 **`hb *(BASE + 偏移)`**（不能用 `b`，也不能用 `$rebase()`）。
13. **三类 `catch syscall` 分工与去噪**：`munmap` 抓外层 UPX 自毁跳板、`ptrace` 抓反调试（`returned` 时 `set $rax = 0`）、`mprotect` 抓内层自制壳（盯 `RDX = 5/7` 并用 **`vmmap $rdi`** 区分匿名页与 `ld-linux` 系统库）；有 `ptrace` 时先只挂 `ptrace` 绕过后再挂 `mprotect`，可跳过全部启动期杂音。
14. **加密硬逆 4 个高频细节**：Python 中 `+`/`-` 优先级高于 `^`（务必加括号）；分清 `<= N`（跑 `N+1` 轮）与 `< N`（跑 `N` 轮）避免算错 TEA `sum` 初值；区分 Base64 结尾 `=` 填充与真实 `0x00` 字节；多层加密衔接时注意 `bytes` 与 `struct.unpack('<NI', ...)` 32 位小端整数数组的转换，复刻代码时保持变量名和下标一致。
15. **Z3 `BitVec` 建模 3 个细节**：C 中 `(int8_t)x` 参与 `int` 运算必须先取低 8 位再 `SignExt(24, ...)`，无符号 `uint8_t` 则用 `ZeroExt(24, ...)`；小端序拼 32 位字必须高字节在前 `Concat(b3, b2, b1, b0)`；遇到多轮非线性变换优先用 Python 逆推脱壳，再把耦合块分治喂给 Z3，最后排除首解确认 `unsat`。
