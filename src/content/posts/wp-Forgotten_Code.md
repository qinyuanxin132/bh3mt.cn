---
title: "NewStarCTF 2025 Week2 Re Forgotten_Code wp"
slug: "wp-Forgotten_Code"
date: 2026-12-14
updated: 2026-12-14
published: true
categories: ["CTF Writeup"]
tags: ["NewStarCTF", "Reverse", "TEA", "汇编"]
---

## NewStarCTF 2025 Week2 Re Forgotten_Code wp

> 发布于 2026-12-14 14:02:00

> 📦 **原题附件下载（1.6KB）**：[forgotten-code.zip](/downloads/forgotten-code.zip)

从调用约定是c d 8能看出来是windows编译

先编译成.o

```bash
#arch
sudo pacman -S mingw-w64-binutils
x86_64-w64-mingw32-as 原文件名.s -o chal_win.o
```

IDA打开，在选项中选择`visual`编译器

![alt text](../attachments/upload/image-63cf4a1d.png)

解密脚本

```python
a1 = [0x482550FF,0x2A60A11E,0x0FA9D5DB7,0x8B4B2A10,0x0D38D2D8E,0x4092276,0x0FAD7E1BA,0x98F9C1B9]
print(a1)
ng = [0x73, 0x70, 0x7F, 0x76, 0x75, 0x63, 0x74, 0x70, 0x7C, 0x78, 
  0x65, 0x62, 0x7C, 0x68, 0x76, 0x7E]

v6 = 32

for k in range(0,4,1):
    t0 = k*2
    t1 = k*2+1
    for i in range(0,16):
        ng[i] = (0x11 ^ ng[i])&0xff
    ng1 = (ng[0] | ng[1] << 8 | ng[2] << 16 | ng[3 ] << 24) & 0xffffffff
    dword_294 = (ng[4] | ng[5] << 8 | ng[6] << 16 | ng[7] << 24) & 0xffffffff
    dword_298  = (ng[8] | ng[9] << 8 | ng[10] << 16 | ng[11] << 24) & 0xffffffff
    dword_29C  = (ng[12] | ng[13] << 8 | ng[14] << 16 | ng[15] << 24) & 0xffffffff
    v4 = a1[t1]
    v5 = a1[t0]
    v3 = 3337565984
    for i in range(0x1f,-1,-1):
        v4 = (v4 - ((v5 + v3) ^ (dword_298 + 16 * v5) ^ ((v5 >> 5) + dword_29C)))&0xffffffff
        v5 = (v5 - ((v4 + v3) ^ (ng1 + 16 * v4) ^ ((v4 >> 5) + dword_294)))&0xffffffff
        v3 = (v3 + 1640531527)&0xffffffff
    a1[t1] = v4
    a1[t0] = v5

print(a1)
```
