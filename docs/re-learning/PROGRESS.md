# 当前学习进度看板（PROGRESS）

> 最后更新：2026-12-11\
> 当前所在阶段：**阶段 2 尾声（经典加密硬逆已毕业，待补 Z3 `BitVec` 进阶 + C++ 逆向映射 + 陌生真题独立巩固）**

---

## 一、当前主线焦点（防跑偏锚点）

1. **最新里程碑 🎉**：纯手写原生 Python 打穿 **阶段 2 经典加密硬逆训练营（Level 1 ~ 4B + Final Exam 共 6 关）**——覆盖换表+偏移 Base64、魔改 RC4、魔改 TEA、魔改 XTEA、XXTEA 以及 PIE 去符号双层结业大考（`flag{trace_layers_then_reverse_order!!!}`），**模块 C「编码类」与「流密码与分组密码入门」正式双双点亮 `[x]`，累计点亮 15 颗 `[x]` 星点！**
2. **前序里程碑**：零提示 S-RANK 打穿 **壳与动态找 OEP 手脱壳大考**（`flag{r3t4k3_p4ck3r_s_r4nk_2026!}`）、**花指令无提示去花大考**（`flag{d3junk_m4st3r_s_r4nk_2026}`）与 **Linux 动调综合结业大考**（`flag{gdb_gr4du4t3_s_r4nk_2026}`）。
3. **阶段 2 剩余收尾项**：
   - **陌生加密真题独立巩固**：做 2~3 道减少提示的真实 CTF 编码/密码混合题（巩固括号优先级、`<=`/`<` 轮数、`=` 填充与 `struct` 转换）；
   - **Z3 `BitVec` 进阶**：补齐 `ULT/UGT`、`Concat/Extract` 与可见字符集约束；
   - **C++ 逆向映射**：用自己写的 C++（`class`/`std::string`/`std::vector`/虚表）对照 IDA 伪代码。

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
| S2-05 | `Z3 BitVec` 综合约束题 | `LShR` + `ULT/UGT` + `Extract/Concat` | 🔄 进行中 | 当前挑战 Step 7，Step 6 旋转补练已验收 |
| S2-06 | `C++ 逆向映射` 实验 | `this` 指针、`std::string`、`std::vector`、虚表 | ⏳ 待做 | 结合 `cpp-xue-xi-2.md` 实战 |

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
| Step 7 | 已完成正向推导，下一步写纯 Python `decrypt()`，待建模和本人 ELF 验证 |
| Final | 旧题讨论过部分建模且未完成，新零提示综合考核待出题 |

- 从 Step 7 的纯 Python `decrypt()` 接续。对 `-1427992978` 和 `887657517` 分别逆推 12 轮，求出 `v5`、`v6`，再用 Z3 建模两组拼接和全局加权和。
- Step 3、4 已做过，已有脚本与求解证据，后续有原始 ELF 输出时可补录。Step 7 完成后进入新终考。模块 C 的 Z3 项待新终考通过后更新。
- 后续仍可安排陌生加密真题与 C++ 逆向映射。
