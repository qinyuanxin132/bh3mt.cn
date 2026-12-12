# 当前学习进度看板（PROGRESS）

> 最后更新：2026-12-12  
> 当前所在阶段：**阶段 2 终章（仅剩 `S2-06 C++ 逆向映射` + 陌生真题巩固，完成后阶段 2 全面毕业）**

---

## 一、当前主线焦点（防跑偏锚点）

1. **最新里程碑 🎉**：**Z3 `BitVec` 专题综合终考（`final_exam_z3`）审核通过！** 自主分析 12 字节可见字符 + `mix_chunk` 耦合小端拼装 + 10 轮 `transform` ARX 旋转 + `(int8_t)` 有符号/`uint8_t` 无符号混算，独立决定采用 **“Python 硬逆 `transform` + Z3 分治求解”**，排除首解确认 `unsat` 并亲手运行 `./final_exam_z3 'fcummeaexvjq'` 返回 `Correct!`，**模块 C「约束求解 Z3」正式点亮 `[x]`，累计点亮 16 颗 `[x]` 星点！**
2. **前序里程碑**：纯手写原生 Python 6 关打穿 **经典加密硬逆**（`flag{trace_layers_then_reverse_order!!!}`），S-RANK 打穿 **壳与动态找 OEP 手脱壳**、**花指令无提示去花** 与 **Linux 动调大考**。
3. **阶段 2 最终收尾项**：
   - **S2-06 C++ 逆向映射**：用自己写的 C++（`class`/`std::string`/`std::vector`/虚表）对照 IDA 伪代码，点亮模块 D 的 C++ 节点；
   - **陌生 CTF 真题巩固**：穿插刷 2~3 道真实 CTF 平台的陌生加密/综合 Linux Reverse 真题，检验纯独立手感。

---

## 二、阶段 2 实战任务队列

| 编号 | 训练专题 | 目标能力点 | 状态 | 备注 |
|---|---|---|---|---|
| S2-01 | `MYCTF 字节锁链` + `动调结业大考` | 无 F5 汇编 + `watch`/条件断点/SMC `dump` | ✅ 已完成 | 独立解出 `flag{Asm_1s_n0t_th4t_h4rd}` 与 `flag{gdb_gr4du4t3_s_r4nk_2026}` |
| S2-01b | `junk-code-lab` 无提示去花训练营（5 关） | 互补跳转 / 假 `call` 平栈 / 重叠指令 / 不透明谓词 / Python 批量去花 | ✅ 已完成 | 5 关全通，结业大考 `flag{d3junk_m4st3r_s_r4nk_2026}` S-RANK 毕业 |
| S2-01c | 壳专题（UPX / 魔改 UPX / 动态找 OEP 手脱壳） | `readelf` 查壳、修 `UPX!`、动态找 OEP、自制壳 `mprotect` 通用手脱 | ✅ 已完成 | 4 关 + 零提示补考 `final_exam_v2`（`flag{r3t4k3_p4ck3r_s_r4nk_2026!}`）10 分钟 S-RANK 毕业 |
| S2-02 | `换表 Base64` 硬逆实战 | 64 字符表指纹、索引偏移、纯手写高低位拼装 | ✅ 已完成 | Level 1 + Final Exam 外层实测通过 |
| S2-03 | `魔改 RC4` 硬逆实战 | 256 字节 S 盒 KSA/PRGA、撤销后置加法再异或 | ✅ 已完成 | Level 2 实测通过 |
| S2-04 | `魔改 TEA / XTEA / XXTEA` 硬逆实战 | 自定义 delta/轮数、`sum` 轮中更新、XXTEA 去依赖原地倒推 | ✅ 已完成 | Level 3 / 4A / 4B + Final Exam（`flag{trace_layers_then_reverse_order!!!}`）全通 |
| S2-04b | 陌生 CTF 加密混合真题（2~3 题） | 少提示独立识别与硬逆，消除小细节失误 | 🔄 推荐下一步 | 巩固经典加密实战稳定性 |
| S2-05 | `Z3 BitVec` 综合约束题 | `LShR` + `ULT/UGT` + `Extract/Concat` + `ZeroExt/SignExt` + 分治 | ✅ 已完成 | 终考 `final_exam_z3`（`fcummeaexvjq`）审核通过，模块 C Z3 点亮 `[x]` |
| S2-06 | `C++ 逆向映射` 实验 | `this` 指针、`std::string`、`std::vector`、虚表 | 🔄 下一目标 | 阶段 2 最后一项专题，完成后阶段 2 全面毕业 |

---

## 三、已完成历史队列（阶段 1 归档）

来源：`src/content/posts/CTF-shua-ti-ri-zhi-dwadw.md`（Crackmes.one Level 1 → Level 2）

| 编号 | 题目名 | 难度 / 训练点 | 状态 | 备注 |
|---|---|---|---|---|
| 01 | `nasm crack` | 1.0 · 汇编与输入校验 | ✅ 已完成 | 密码 `supersecret` |
| 02 | `Plain sight` | 1.1 · IDA 导航、查找校验 | ✅ 已完成 | 密码 `do_not_hardcode`（识别了 C++ `std::cin` / `operator==`） |
| 03 | `PieIsMyFav` | 1.0 · 算术判断与汇编阅读 | ✅ 已完成 | 密码 `3` |
| 04 | `simple XOR crackme` | 1.9 · 输入校验、字节处理 | ✅ 已完成 | 密码 `ABC&E@GH98K51NOP`（独立处理 `__m128i` 小端序与 XOR） |
| 05 | `jumpjumpjump` | 2.0 · 控制流与条件分析 | ✅ 已完成 | 密码 `!#&*/5<DMW`（还原 `strcat_str` 递推） |
| 06 | `ComputeTheKey` | 2.3 · 综合静态逆向 + 动态取密钥 | 📖 已看 WP（待复现） | 需用 `pwndbg` 亲手下 `$rebase(0x11C3)` 断点抓出 `fd c0 de` 才算吃透 |

> 注：如果本地还有其他待做的算法题，随时补充到本表。

---

## 四、下一步具体行动（下次对话直接从这里开始）

### S2-05 · Z3 BitVec

| 关卡 | 已有证据与状态 |
|---|---|
| Level 1 | ELF 输出 `Correct!`，排除第一解后为 `unsat`，已验收 |
| Level 2 | 已求出并提交过脚本，待补本人 ELF 验证 |
| Level 3 | 已接触拼接、提取和旋转，未记录通关 |
| Step 1（`step1_easy`） | 脚本和枚举写法正确，待补本人 ELF 验证 |
| Step 2 | 用户求得两组候选，本人运行 ELF 均得 `Correct!`，已验收 |
| Step 3 | 修正后的脚本正确，待补本人 ELF 验证 |
| Step 4 | 已求出输入，修正后的位宽建模已核对，待补本人 ELF 验证 |
| Step 5 | 建模脚本已核对，本人运行 `./step5 'le32'` 得到 `Correct!`，已验收 |
| Step 6 | 原题与补练版均通过，16 位左右旋建模已核对，本人验证得到 `Correct!` |
| Step 7 | 正向与分治模型均已核对，唯一解与本人 ELF 验证一致，已验收 |
| Final | `final_exam_z3` 通过。用户自主分析校验、选择分治并实现求解，过程中接受局部代码纠错。排除首解后为 `unsat`，本人运行 ELF 得到 `Correct!` |

- **上级审核结论（2026-12-12）**：已核验 `final_exam_z3.c` 源码与全部关卡日志。终考完整覆盖可见字符约束、小端 `Concat/Extract`、10 轮 ARX 旋转分治、`ZeroExt/SignExt` 有符号无符号混算及唯一性复核 `unsat`，学习者自主完成流程分析与分治决策并通过实测 `Correct!`，**批准模块 C「约束求解 Z3」正式点亮 `[x]`（累计 16 颗）**。
- **下一步**：开启 **`S2-06 C++ 逆向映射`** 收官阶段 2，或穿插 2~3 道真实 CTF 平台陌生真题巩固纯独立手感。
