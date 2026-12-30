# 学习与实战日志（LOG）

> 按时间倒序或顺序追加，记录每次测验、刷题突破、踩坑与掌握度变化。

---

## 2026-11-19 ~ 2026-11-20｜建档与首次摸底小测

### 1. 博客盘点与建档
- 梳理了 `src/content/posts/` 下的全部逆向/C/C++/汇编/PE/ELF/Z3 笔记与 WP。
- 在 `docs/re-learning/` 建立持久化学习档案项目（`README.md`、`PROFILE.md`、`ROADMAP.md`、`PROGRESS.md`、`LOG.md`），便于长期追踪与多 AI 无缝交接。

### 2. 首次摸底小测（4 题）结果
- **题 1（x86-64 `-O2` 优化汇编阅读：popcount 函数）**：
  - 做对：识别 1 个参数 `edi`、返回值 `eax=0`、`test/jle` 对应 `if (a <= 0) return 0`。
  - 暴露问题：把 `eax`/`edx`/`edi` 混写成同一个变量 `b`；对 `shr edi, 1` 隐式更新 `ZF` 配合 `jne` 的机制不熟。
- **题 2（字节变换逆推：`ROR2 + ADD + XOR`）**：
  - 做对：逆运算顺序与 `ROL2` 逆变换完全正确。
  - 暴露问题：纯 Python 减法漏写 `& 0xff` 截断；混写了 Z3 的 `LShR` 到纯 Python 表达式里。
- **题 3（Z3 `BitVec` 无符号右移避坑）**：
  - 做对：正确选择 `BitVec(..., 8)`。
  - 现场踩坑并当场修正：初版写了 `a >> 1`，Z3 按算术右移给出伪解 `[a=230, b=102]`；改用 `LShR(a, 1)` 后立即跑出正解 `[a=96, b=35]`。
- **题 4（`pwndbg` PIE 下断点 + `ptrace` 反调试绕过）**：
  - 诚实反馈“不会，只知道大概和内存偏移有关”。
  - 确认 **GDB/pwndbg 动态调试** 为当前最优先补齐的核心短板，已补充 `start` + `b *$rebase(0x偏移)` 与 `ptrace` 绕过两条基础招式。

### 3. 下一步计划
- 立刻进入阶段 1，从 `02 Plain sight` 开始逐题刷完剩余 5 道 Crackme，并强制结合 `pwndbg` 动手练习。

---

## 2026-11-20｜连破 5 道 Crackme，挺进综合题 `ComputeTheKey`

- 独立完成 `02 Plain sight`、`03 PieIsMyFav`、`04 simple XOR crackme`、`05 jumpjumpjump` 共 4 题（累计 5/6）。
- **亮点**：第 2 题独立看懂了 C++ 的 `std::cin` 与 `std::operator==`；第 4 题遇到 `__m128i` 16 字节 SIMD 常量时，自己反应出小端序字节排列并写了带 `& 0xff` 的 Python 脚本一次验证通过。
- **当前卡点**：第 6 题 `ComputeTheKey` 的 `sub_11C3` 代码较长且有 `sub_1312(main, ...)`，产生畏难情绪；准备通过“拆解核心 `sub_11A9` + `pwndbg` 动态抓取密钥”带练突破。

---

## 2026-11-23 ~ 2026-11-24｜GDB 动调从 0 到 0.1 突破，首批能力树节点点亮！

- 独立打通 `ctf-debug-lab` 全部 4 关并沉淀为博客文章 [GDB学习0-->0.1](../../src/content/posts/gdb-0-1-stady-1.md)：
  - Level 1：在 `strcmp@plt` 下断点，用 `x/s $rsi` 偷看明文 Flag。
  - Level 2：用 `set $rax = 0` 绕过 `ptrace` 反调试，并用 `set $eax = 1` 与 `set $rip = 0x4012fc` 两种方式通关。
  - Level 3（PIE + Stripped）：实战掌握 `entry` → `piebase` → `b *$rebase(偏移)` 黄金三连。
  - Level 4（Mini Boss）：独立组合 `ptrace` 绕过 + `set $rip = $rebase(0x13e2)` 跳过 Admin PIN 校验 + 校验点 `x/s $rsi` 拿 Flag。
- **能力树跃迁**：
  - 模块 B「GDB + pwndbg 基础」：`[~]` → `[x]`
  - 模块 B「PIE 程序动态定位与偏移下断点」：`[ ]` → `[x]`
  - 模块 B「运行时修改寄存器/内存绕过校验」：`[ ]` → `[~]`
  - 模块 E「Linux / Windows 常见反调试识别与绕过」：`[ ]` → `[~]`
- **小细节备忘**：看寄存器本身数值用 `p/x $rax` 或 `i r rax`，`x/s $rax` 是把寄存器当指针解引用读字符串。

---

## 2026-11-24｜无 F5 纯汇编独立解出 `MYCTF 字节锁链`，阶段 1 正式毕业！

- 仅凭纯 `objdump` 反汇编（`disasm.txt`，无 IDA F5 伪代码），独立分析 59 行 Win64 汇编并解出 `flag{Asm_1s_n0t_th4t_h4rd}`，撰写 [myctf 字节锁链 wp](../../src/content/posts/MYCTF-zi-jie-suo-lian-wp.md)。
- **核心亮点**：
  - 彻底克服 5 天前摸底时“多寄存器混成一个变量”的短板，精准理清 `r12`/`r15`/`r14`/`r13d`/`rbx`/`rax`/`rcx`/`edx`/`esi` 的职责。
  - 一眼看穿 CBC 链式状态 `r13d = eax` 在校验通过时必然等于上一轮目标密文 `r14[i-1]`，直接构造前驱数组一步逆推。
  - `ROL3` → `ROR3` 逆推顺序与 `& 0xff` 位宽截断零失误。
- **能力树跃迁（累计点亮 6 颗 `[x]`）**：
  - 模块 A「x86-64 寄存器、调用约定与栈帧」：`[~]` → `[x]`
  - 模块 A「条件跳转与标志位」：`[~]` → `[x]`
  - 模块 A「多寄存器数据流追踪（无 F5 独立还原）」：`[ ]` → `[x]`
  - 模块 C「位运算与字节变换与 Python 位宽处理」：`[~]` → `[x]`
- **路线推进**：阶段 1 正式毕业 ✅，主线切换至 **阶段 2（经典加密盲解 + Z3 进阶 + C++ 逆向映射）**。

---

## 2026-11-25｜动调专题 S-RANK 结业大考通关，累计点亮 10 颗 `[x]`！

- 接续打穿 `ctf-debug-lab` Level 5 ~ Level 7 及最终综合结业大考，完善 [GDB学习0-->0.1](../../src/content/posts/gdb-0-1-stady-1.md)：
  - Level 5：使用 `watch *(int*)$rebase(0x4094)` 抓出 `.init_array` 隐藏初始化现行，并结合 `search "flag{"` 定位栈明文。
  - Level 6：使用条件断点 `b *$rebase(0x13AD) if ...` 在 300 轮变换中精准断在明文轮次。
  - Level 7 & 结业大考：零提示独立打穿 **PIE + 去符号 + `ptrace` 反调试 + `.init_array` 隐藏密钥 + SMC（`mprotect` 自解密） + `dump binary memory` + IDA 二次反编译 + Python 逆推**，成功拿到 `flag{gdb_gr4du4t3_s_r4nk_2026}`。
- **能力树跃迁（6 颗 → 10 颗 `[x]`）**：
  - 模块 B「运行时修改寄存器/内存绕过校验与内存 dump」：`[~]` → `[x]`
  - 模块 B「条件断点、硬件观察点（`watch`）、全内存搜索与调用栈回溯」：`[ ]` → `[x]`
  - 模块 D「C 语言去符号 ELF/PE 逆向」：`[~]` → `[x]`
  - 模块 E「SMC（代码自修改）与动态 Dump」：`[ ]` → `[x]`

---

## 2026-11-26｜花指令「无提示去花」专题 S-RANK 毕业，累计点亮 11 颗 `[x]`！

- 在本地实战靶场 `junk-code-lab` 独立打穿全部 5 关（去符号 Linux x86-64 ELF，含 PIE 结业大考）：
  - **Level 1**（互补条件永恒跳转 `jz/jnz`、`jb/jae` + `0xE8`/`0xE9`）：掌握 IDA `U → Patch 0x90 → C → P → F5` 标准手法，解出 `flag{e8_jnz_jz_nop_it_all}`。
  - **Level 2**（假 `call $+5` + `add [rsp], N; ret` 与假 `call` + `add rsp, 8`）：掌握返回地址落点加法、栈平衡成对消除铁律、删除残缺函数重建 `P` 修复 `sp-analysis failed`，解出 `flag{f4k3_c4ll_r3t_st4ck_f1x}`。
  - **Level 3**（`jmp loc+1` 重叠指令 + 不透明谓词 + 套娃组合）：掌握无需背机器码的“`U` 拆跳转 → `+1` 目标按 `C` 让 IDA 自己翻译”通解，解出 `flag{0v3rl4p_jmp_4nd_0p4qu3}`。
  - **Level 4**（15 处跨函数重复花指令）：编写 Python 增量特征匹配脚本批量替换等长 `0x90` 生成 `_patched` ELF，0.01 秒全图自动去花并直接 F5，解出 `flag{pyth0n_b4tch_d3junk_pr0}`。
  - **Final Exam**（PIE + 去符号 + 6 种混合花指令 + `ROL2` + 魔数 `i % 5` + CBC 链式校验）：独立使用 Python 多字节特征增量去花把全部核心函数洗净出 F5，解出 `flag{d3junk_m4st3r_s_r4nk_2026}`，S-RANK 毕业！
- **能力树跃迁（10 颗 → 11 颗 `[x]`）**：
  - 模块 E「花指令识别与去花」：`[~]` → `[x]`
- **实用技巧沉淀**：IDA 开启操作码字节数显示、`Shift+E` 一键导出数组、自动化去花永远用整块多字节特征并先 `count()` 防误杀、GCC 魔数 `0xCCCCCCCCCCCCCCCD` 识别为 `i % 5`。

---

## 2026-11-29 ~ 2026-12-02｜壳原理、魔改 UPX 修复与动态找 OEP 手脱壳专题 S-RANK 毕业，累计点亮 13 颗 `[x]`！

- 在本地实战靶场 `packer-lab` 完整打穿 4 个教学带练关 + 零提示补考大考，并同步沉淀博客笔记 [UPX壳及魔改壳 0--> 0.1](../../src/content/posts/easy-upx-0-1.md)：
  - **Level 1**（标准 UPX 解剖）：对比 `readelf -S / -l` 吃透 Linux ELF 加壳特征（节表清空、极简 `PT_LOAD`、首个 `LOAD` 为 `RW` 且 `MemSiz >> FileSiz`），`upx -d` 脱壳解出 `flag{upx_layer_1_unpacked}`。
  - **Level 2**（魔改 UPX 修复）：掌握不依赖对照样本的 3 处 `UPX!` 结构偏移定位法（`EOF - 0x24`、往前跳过 `00` 的前 4 字节、以及 `readelf -l` 最后一个 `NOTE` 末尾 `+4`），Python 原位修回并脱壳解出 `flag{f1x_upx_m4g1c_b4ck_2026}`。
  - **Level 3**（`upx -d` 彻底失效 → `pwndbg` 动态找 OEP / Dump）：吃透 UPX 5.x Linux 运行时 `catch syscall munmap` 自毁跳板（`pop rdx; pop rax; notrack jmp *rax`）+ `vmmap` 识别 `/memfd:upx` 圈出 `BASE ~ END` Dump 给 IDA + `BASE + 0x18` 读 `e_entry` 配合硬件断点 `hb` 断在 OEP（避开只读共享页 `b` 报错与 `$rebase()` 失效），解出 `flag{dyn4m1c_0ep_f0und_1n_gdb}`。
  - **Level 4**（脱离 UPX 的自定义加密壳）：掌握通用 `b mprotect` / `catch syscall mprotect`（盯 `RDX = 5/7` 与 `vmmap $rdi` 识别匿名页）→ `dump binary memory` → IDA Binary 64-bit `C/P/F5` 通杀流程，解出 `flag{cust0m_p4ck3r_mpr0t3ct_2026}`。
  - **Final Exam V2（零提示补考）**：10 分钟内完全独立零提示打穿「3 处不同魔数篡改 UPX + `ptrace` 反调试 + `mmap`/`mprotect` 自定义加密壳 + `ROR2/XOR` 校验」双层综合题——直接 `r` 探出 `Debugger detected!` → `catch syscall ptrace` + `set $rax = 0` → `catch syscall mprotect` + `vmmap $rdi` 验明 `[anon_...]` → Dump 进 IDA `C/P/F5` 一穿到底解出 `flag{r3t4k3_p4ck3r_s_r4nk_2026!}`，S-RANK 毕业！
- **能力树跃迁（11 颗 → 13 颗 `[x]`）**：
  - 模块 E「标准 UPX 查壳与脱壳（`upx -d`）」：`[~]` → `[x]`
  - 模块 E「魔改 UPX 修复与动态找 OEP 手动脱壳」：`[ ]` → `[x]`
- **核心避坑沉淀**：内存 Dump 的 `.bin` 仅用于 IDA 静态分析不可直接运行；`/memfd:upx` 只读共享页必须用 `hb` 且不可用 `$rebase()`；分清 `munmap`（UPX 外层）/ `ptrace`（反调试）/ `mprotect`（自制壳内层）分工，配合 `vmmap $rdi` 1 秒区分系统库杂音与匿名 shellcode。

---

## 2026-12-02 ~ 2026-12-07｜经典加密硬逆专题（Base64 / RC4 / TEA / XTEA / XXTEA）6 关全通，累计点亮 15 颗 `[x]`！

- 全程不调黑盒加密库，坚持**「IDA 伪代码 → 纯原生 Python 正向复刻 → 化简消依赖 → 严格逆序硬逆」**方法论，打穿全部 6 关并撰写博客手记 [CTF Crypto-in-RE 硬逆手记：Base64 / RC4 / TEA](../../src/content/posts/CTF-Crypto-in-RE.md)：
  - **Level 1（换表 + 偏移 Base64）**：手写反查表、撤销 `+11` 索引偏移并逐位拼回 3 字节原文。
  - **Level 2（魔改 RC4）**：手写 KSA + PRGA 重建 256 字节 S 盒密钥流，先撤销后置 `+39` 再异或还原。
  - **Level 3（魔改 TEA）**：24 轮、自定义 `delta`，`struct` 32 位小端整数拆包倒推。
  - **Level 4A（魔改 XTEA）**：27 轮、动态密钥索引、准确处理 `sum` 在轮中间更新的逆序对齐。
  - **Level 4B（XXTEA）**：9 个 `uint32`、11 轮，主动化简消去临时变量 `v11` 的跨循环依赖，从尾至首原地恢复。
  - **Final Exam（PIE + 去符号 + 双层变换）**：独立识别并手写外层换表偏移 Base64 + 内层魔改 TEA 逆推脚本，解出 `flag{trace_layers_then_reverse_order!!!}` 并通过真实 ELF 验证。
- **能力树跃迁（13 颗 → 15 颗 `[x]`）**：
  - 模块 C「编码类（换表 Base64 / 变种硬逆）」：`[~]` → `[x]`
  - 模块 C「流密码与分组密码入门（RC4 / TEA / XTEA / XXTEA 硬逆）」：`[~]` → `[x]`
- **待巩固细节**：Python `+`/`-` 与 `^` 优先级加括号、`<=` 与 `<` 轮数差异、`=` 填充与真实 `0x00` 区分、`struct` 字节/整数转换一致性。

---

## 2026-12-10｜S2-05 Z3 BitVec 专题接续

- 依据交接记录恢复至 Step 5（小端序拼接与位段提取），已讨论 `HIWORD`，待提交建模脚本与本人 ELF 验证。
- 已将交接包中的 ELF 放入本地靶场。`step5` 使用样例参数 `abcd` 试运行输出 `Wrong!`，确认可启动。
- Level 1 已有 ELF 与唯一性验收证据。其余关卡的脚本、求解与 ELF 验收进度见看板。旧终考已讨论过建模，后续安排新零提示综合考核。

- **Step 5 已验收**。脚本正确建模 32 位小端拼接、`HIWORD` 与字节提取，以及两个无符号字节提升到 32 位后相加。用户提交 `b'le32'`，本人运行 `./step5 'le32'` 得到 `Correct!`。排除首解的写法已核对，第二次检查的具体状态未单独记录。
- **Step 2 已验收**。用户求得 `b'R;og'` 和 `b'Z3go'`，本人分别运行 ELF 均得 `Correct!`。汇编确认加权和通过 `al` 截为低 8 位再比较。已实测至少两解。
- **Step 4 脚本复核通过**。用户提交修正版，在异或后先取低 8 位，再符号扩展到 32 位进行乘加，待补本人 ELF 输出。
- 按用户要求接续 Step 6。新 ELF 使用 8 位十六进制文本输入，独立校验结构聚焦循环移位。已通过本地正例、反例与格式检查，待用户独立分析和验证。
- **Step 6 ELF 已验证**。用户提交十进制结果 `1883263403`，转为八位十六进制 `704051ab` 后本人运行得到 `Correct!`。待核对建模脚本。
- 核对 Step 6 的 F5 和 ELF 后确认，编译器已把旋转折叠进比较常量，用户脚本与可见逻辑一致。已发放 `step6_rotate` 并验证实际旋转指令及正反例，原题的 `Correct!` 记录保留。

---

## 2026-12-11｜Step 6 循环移位验收，进入 Step 7

- 已核对旋转前提取低 16 位、左右旋方向和负常量的补码比较。本人运行 `./step6_rotate 2f3dceea` 得到 `Correct!`。
- 已发放 `step7`。出题侧已验证 Python 逆推、Z3 分块求解、候选筛选与 ELF 正反例，待学习者独立提交。
- Step 7 收尾记录：已理清两组输入下标（0–3、4–7）及 32 位正向轮函数 `RotateLeft(i + result - 1640531527, 7) ^ 0xA5371CD3`。下次从独立编写逆向循环开始。正式建模时将字节先零扩展到 32 位再累加，核对 `v3 == 3881`。

---

## 2026-12-12｜Step 7 正向求解与 ELF 验证

- 正向 Z3 模型得到 `b'HXvtIwpw'`。本人运行 `./step7 'HXvtIwpw'` 得到 `Correct!`。待完成纯 Python 逆推与 Z3 分治。
- Step 7 分治复核通过。两组纯 Python 逆推常量均经正向回代验证，Z3 分治模型所得唯一解与已通过 ELF 验证的输入一致。
- 已发放新零提示综合考核 `final_exam_z3`。出题侧通过唯一性、ELF 正反例与输入格式验证，待学习者独立提交。
- `final_exam_z3` 综合考核通过。用户自主分析校验流程，采用 Python 逆推与 Z3 分治并写出求解脚本。过程中针对位宽、字节拼接和逆运算顺序做过局部代码纠错。复核时排除首解后得到 `unsat`，本人运行 `./final_exam_z3 'fcummeaexvjq'` 得到 `Correct!`。
- **上级审核通过（2026-12-12）**：核验 `final_exam_z3.c` 考点含金量与全系列验收证据，确认已具备工程级 Z3 `BitVec` 建模与“Python 硬逆 + Z3 分治”能力，**批准点亮模块 C「约束求解 Z3」为 `[x]`（15 颗 → 16 颗 `[x]`）**。

---

## 2026-12-14 ~ 2026-12-16｜真题实战连破（NewStarCTF Week2 + LACTF + AmateursCTF 探索）

- **NewStarCTF 2025 Week2**：
  - `Forgotten_Code`：将裸 Windows `.s` 交叉汇编为 `.o` 丢进 IDA（`__usercall` / Visual C++ ABI），纯手写小端拼接与交替异或密钥 TEA 硬逆一次秒出 `flag{4553m81y_5_s0o0o0_345y_jD5yQ5mD9}`。
  - `采一朵花，送给艾达 (1)`：手工 NOP 三段套娃永恒跳转花指令并重建 `main`，纯手写魔改 RC4 解出 `flag{Junk_C0d3s_4Re_345y_t0_rEc0gn1Ze!!}`。
- **CTF-Reverse-10 赛前真题热身**（见 [12-16-刷题手记](../../src/content/posts/12-16-shua-ti-shou-ji.md)）：
  - `01-ctfd-plus`（LACTF）：同时用纯 Python 逆推 + **GDB `commands 1` 断点自动化脚本**（`silent` + `set $eflags = $eflags | 0x40` 改 ZF + `printf "%c", $al` + `c` + `set gdb-workaround-stop-event enabled`）直接吐出 `lactf{m4yb3_th3r3_1s_s0m3_m3r1t_t0_us1ng_4_db}`！
  - `10-headache`（AmateursCTF 2023）：自主识破多层套娃 SMC，动调改 ZF 绕过首层校验 + `dump binary memory` + 编写 Python 回填脚本还原第二层代码，为后续自动化多层解包打下基础。

