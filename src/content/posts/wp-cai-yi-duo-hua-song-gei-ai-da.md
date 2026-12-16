---
title: "NewStarCTF 2025 Week2 Re 采一朵花，送给艾达 (1) wp"
slug: "wp-cai-yi-duo-hua-song-gei-ai-da"
date: 2026-12-14
updated: 2026-12-14
published: true
categories: ["CTF Writeup"]
tags: ["NewStarCTF", "Reverse", "花指令", "RC4"]
---

## NewStarCTF 2025 Week2 Re 采一朵花，送给艾达 (1) wp

> 发布于 2026-12-14 20:52:00

### 简要思路

1. `main` 中 `0x140001804 ~ 0x140001816` 存在三段套娃永恒跳转花指令（`xor eax, eax` + `jz/jnz` 夹三组 `E8 01 C3` 垃圾字节），整段 NOP（`0x90`）并在 `0x140001817` 按 `C` 恢复代码，删除并重建 `main` 函数后正常 `F5`。
2. 核心逻辑为魔改 RC4：密钥 `"EasyJunkCodes"`（长 13），S 盒初始化魔改为 `S[i] = (-i) & 0xff`，加密阶段将异或改为加法，密文为栈上连续 5 个 64 位小端常量（共 40 字节）。

### 解密脚本

```python
v4 = [0] * 40
v4 = [ 0xC7, 0x7F, 0xC1, 0x43, 0x03, 0x64, 0x75, 0x11,
       0x88, 0xB8, 0x8C, 0x55, 0xF6, 0xC0, 0x23, 0xDF,
       0x4D, 0x0F, 0x2E, 0x9E, 0xF6, 0x82, 0xF0, 0xF2,
       0xBC, 0x51, 0x6B, 0x08, 0x29, 0x83, 0x27, 0xE1,
       0xCB, 0xBD, 0xC6, 0x88, 0xB1, 0x80, 0x4F, 0x4E]
v8 =   [0x45, 0x61, 0x73, 0x79, 0x4A, 0x75, 0x6E, 0x6B, 0x43, 0x6F, 
  0x64, 0x65, 0x73]
v7 = 13
v5 = [0] * 256
v_4 = 0
v9 = 40
# rc4_init(a1: (__int64)v5, a2: (__int64)"EasyJunkCodes", a3: v7)
for i in range(0,256):
    v5[i] = (-(i&0xff))& 0xff
for j in range(0,256):
    v_4 = ((v5[j] + v_4 + (v8[j % v7]&0xff)) % 256)&0xffffffff
    v3 = v5[j] & 0xff
    v5[j] = (v5[v_4])&0xff
    v5[v_4] = v3 & 0xff

#rc4_crypt(a1: (__int64)v5, a2: (__int64)v6, a3: v9)
#v6为用户输入

v6 = [0] * 40
for i in range(40):
    v6[i] = v4[i]

#    rc4_crypt(a1: (__int64)v5, a2: (__int64)v6, a3: v9)

v7 = 0
v_6 = 0
for i in range(v9):
    v7 = (v7 + 1) % 256;
    v_6 = ((v5[v7]&0xff) + v_6) % 256;
    v4 = v5[v7] & 0xff
    v5[v7] = v5[v_6] & 0xff
    v5[v_6] = v4 & 0xff
    t = (((v5[v7] &0xff) + (v5[v_6]&0xff))&0xff)
    v6[i] = (v6[i] - (v5[t])&0xff)&0xff
print(bytes(v6).decode())
```

输出：

```text
flag{Junk_C0d3s_4Re_345y_t0_rEc0gn1Ze!!}
```
