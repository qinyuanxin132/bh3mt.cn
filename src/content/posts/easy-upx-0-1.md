---
title: "UPX壳及魔改壳 0--> 0.1"
slug: "easy-upx-0-1"
date: 2026-11-30
updated: 2026-11-30
published: true
categories: ["逆向工程"]
tags: ["UPX","pwndbg"]
---

## UPX壳及魔改壳 0--> 0.1

> 发布于 2026-11-30 10:22:58

## Level 1

### 什么是压缩壳

压缩壳（Packer）本质上就是「工业级、整文件级别的 SMC」

压缩壳（以 UPX 为例）：把整个原程序的代码和数据都当成一坨二进制数据压缩起来，外面包一层极小的解压器代码（Stub）。

```md
[磁盘上的加壳 ELF]
  ┌──────────────────────────┐
  │ 新 ELF 头 + 精简 Program Header (Entry Point 指向壳 Stub)
  │ 原程序压缩后的密文块 (Compressed Payload)
  │ UPX 解压器代码 (Unpacker Stub)
  │ UPX 元数据与魔数 ("UPX!")
  └──────────────────────────┘
                │
                │  1. 你运行 ./program，Linux 内核按 Program Header 加载壳
                ▼
  ┌──────────────────────────┐
  │ 2. CPU 从壳的入口点 (Entry Point) 启动，先执行 Stub
  │ 3. Stub 调用 mmap/mprotect 申请内存，把压缩块解压还原为真正的原程序
  │ 4. Stub 清理现场，一个大跳转 ──► 跳到原程序真正的入口 OEP (Original Entry Point)
  └──────────────────────────┘
                │
                ▼
         [原程序正常执行，就像从未加过壳一样]
```

> 核心概念 OEP（Original Entry Point）：原程序在没加壳时真正的入口地址（Linux ELF 里通常是原 _start）。静态分析看不到原代码，是因为磁盘上它还是压缩乱码；等壳把原程序解压完、刚跳到 OEP 的那一瞬间，内存里就是完整无损的原程序——这就是后面 Level 3/4 动态脱壳的根本原理。

### 识别UPX

> 为了学习如何判断魔改壳等，我们在这练习手动识别

1.看节表有没有被抹掉：

`readelf -S <目标文件>`

正常编译的 ELF 通常有 25~35 个节（.text, .rodata, .data...）；如果提示 没有节 / There are no sections，高度疑似加壳或抹节表。

2.看程序头（PT_LOAD）和入口点：

`readelf -l <目标文件>`

观察段数量是否异常精简、INTERP 是否消失、第一个 LOAD 段的 MemSiz 是否远大于 FileSiz（壳在预留解压空间）。

3.搜字符串与 UPX! 魔数

```python
strings <目标文件> | grep -i upx
# 或者用 Python/xxd 精确定位所有 "UPX!" 出现的偏移（Level 2 修魔改壳全靠这个！）
python3 -c 'import re; d=open("文件名","rb").read(); print([hex(m.start()) for m in re.finditer(b"UPX!", d)])'
```

4.验证并标准脱壳（建议先备份一份原文件，因为 upx -d 默认原地覆盖，或用 -o 指定输出）：

`upx -t <目标文件>                    # 仅检测是否是合法 UPX 壳`

`upx -d <目标文件> -o <脱壳后文件名>   # 脱壳并输出到新文件，不破坏原样本`

### 实战1

```bash
 readelf -S level1_target

本文件中没有节。
```

```bash
 readelf -l level1_target

Elf 文件类型为 DYN (共享目标文件)
Entry point 0x5a58
There are 6 program headers, starting at offset 64

程序头：
  Type           Offset             VirtAddr           PhysAddr
                 FileSiz            MemSiz              Flags  Align
  LOAD           0x0000000000000000 0x0000000000000000 0x0000000000000000
                 0x0000000000001000 0x0000000000004050  RW     0x1000
  LOAD           0x0000000000000000 0x0000000000005000 0x0000000000005000
                 0x0000000000001682 0x0000000000001682  R E    0x1000
  NOTE           0x0000000000000190 0x0000000000000190 0x0000000000000190
                 0x0000000000000024 0x0000000000000024  R      0x4
  NOTE           0x00000000000001b8 0x00000000000001b8 0x00000000000001b8
                 0x0000000000000040 0x0000000000000040  R      0x8
  NOTE           0x00000000000001f8 0x00000000000001f8 0x00000000000001f8
                 0x0000000000000020 0x0000000000000020  R      0x4
  GNU_STACK      0x0000000000000000 0x0000000000000000 0x0000000000000000
                 0x0000000000000000 0x0000000000000000  RW     0x10
```

`0x0000000000001000 0x0000000000004050`

差的很多

```bash
 strings level1_target | grep -i upx
G[UPX!8
Learn how UPX compre
RPhupX
UPX!
$Info: This file is packed with the UPX executable packer http://upx.sf.net $
$Id: UPX 5.20 Copyright (C) 1996-2026 the UPX Team. All Rights Reserved. $
UPX!
UPX!
```

很多UPX!魔数

尝试标准脱壳

```bash
 upx -d level1_target -o aaa
                       Ultimate Packer for eXecutables
                          Copyright (C) 1996 - 2026
UPX 5.2.0       Markus Oberhumer, Laszlo Molnar & John Reiser    Jun 8th 2026

        File size         Ratio      Format      Name
   --------------------   ------   -----------   -----------
     14512 <-      6564   45.23%   linux/amd64   aaa

Unpacked 1 file.
```

还原成功

```c++
__int64 __fastcall main(int a1, char **a2, char **a3)
{
  _BYTE *v3; // rax
  _BYTE *i; // rcx
  _QWORD v6[16]; // [rsp+0h] [rbp-98h] BYREF
  unsigned __int64 v7; // [rsp+88h] [rbp-10h]

  v7 = __readfsqword(0x28u);
  memset(v6, 0, sizeof(v6));
  puts(s: "=== PACKER LAB LEVEL 1 ===\nLearn how UPX compresses ELF segments and restores them at runtime.");
  printf(format: "Input flag: ");
  if ( fgets(s: (char *)v6, n: 128, stream: stdin) != nullptr )
  {
    *((_BYTE *)v6 + strcspn(s: (const char *)v6, reject: "\r\n")) = 0;
    if ( strlen(s: (const char *)v6) == 26 )
    {
      v3 = v6;
      for ( i = &unk_20A0; (*v3 ^ 0x55) == *i; ++i )
      {
        if ( ++v3 == (char *)&v6[3] + 2 )
        {
          puts(s: "Correct! Level 1 cleared!");
          return 0;
        }
      }
    }
    puts(s: "Wrong!");
  }
  return 1;
}
```

写解密脚本

```python
i = [0x33, 0x39, 0x34, 0x32, 0x2E, 0x20, 0x25, 0x2D, 0x0A, 0x39, 
  0x34, 0x2C, 0x30, 0x27, 0x0A, 0x64, 0x0A, 0x20, 0x3B, 0x25, 
  0x34, 0x36, 0x3E, 0x30, 0x31, 0x28]
a = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
f = 0
for t in i:
    a[f] = t ^ 0x55
    f += 1
print(bytes(a).decode())
```

`flag{upx_layer_1_unpacked}`

## Level 2：魔改 UPX 修复

### 魔改原理

加完 UPX 壳后，用十六进制编辑器把文件里的 UPX! 改成别的 4 字节（比如 0000、FAKE、CTF!）

脱壳时（upx -d）：upx -d 是个“认死理”的工具，它在动手脱壳前，会严格校验 Linux ELF 里的 3 处 UPX! 元数据魔数（对照你在 Level 1 看过的 level1_demo_upx）：

```md
[Linux UPX ELF 文件结构简图]
┌───────────────────────────────────────────────────────────┐
│ 0x000 ~ 0x21x : ELF Header + Program Headers + NOTE       │
│ 0x21c 左右    : ① l_info 结构里的 "UPX!"                  │  ◄─ 坏了报错: CantUnpackException: l_info corrupted
│ ...           : 压缩后的原程序 + UPX Stub 代码            │
│ 文件末尾前 ~46B: ② 压缩流尾部校验 "UPX!"                  │  ◄─ 坏了报错: Exception: compressed data violation
│ 文件末尾前 ~36B: ③ PackHeader 魔数 "UPX!" (紧邻 EOF)       │  ◄─ 坏了报错: NotPackedException: not packed by UPX
└───────────────────────────────────────────────────────────┘
```

破解思路：把这几处被改掉的 4 字节魔数原位修回 UPX!

### 核心排查与修复套路

手动排查

以level2_target为例

#### 1.

```bash
 readelf -S level2_target 

本文件中没有节。
```

```bash
 readelf -l level2_target 

Elf 文件类型为 DYN (共享目标文件)
Entry point 0x5a38
There are 6 program headers, starting at offset 64

程序头：
  Type           Offset             VirtAddr           PhysAddr
                 FileSiz            MemSiz              Flags  Align
  LOAD           0x0000000000000000 0x0000000000000000 0x0000000000000000
                 0x0000000000001000 0x0000000000004050  RW     0x1000
  LOAD           0x0000000000000000 0x0000000000005000 0x0000000000005000
                 0x0000000000001662 0x0000000000001662  R E    0x1000
  NOTE           0x0000000000000190 0x0000000000000190 0x0000000000000190
                 0x0000000000000024 0x0000000000000024  R      0x4
  NOTE           0x00000000000001b8 0x00000000000001b8 0x00000000000001b8
                 0x0000000000000040 0x0000000000000040  R      0x8
  NOTE           0x00000000000001f8 0x00000000000001f8 0x00000000000001f8
                 0x0000000000000020 0x0000000000000020  R      0x4
  GNU_STACK      0x0000000000000000 0x0000000000000000 0x0000000000000000
                 0x0000000000000000 0x0000000000000000  RW     0x10
```

`0x0000000000001000 0x0000000000004050`差得很多，而且没有节

#### 2.用 xxd 找篡改点

看文件尾最后 64 字节

`xxd <目标> | tail -n 6`

```bash
 xxd level2_target | tail -n 6
00001930: 8175 2470 3057 303f 80c1 0076 0107 03d7  .u$p0W0?...v....
00001940: 8b04 0e36 5b3f 0e01 bf00 0000 0000 8004  ...6[?..........
00001950: 00ff 0000 0000 4354 4621 0000 0000 0000  ......CTF!......
00001960: 4354 4621 0e16 0208 c0d8 f4b8 a8ab 5c47  CTF!..........\G
00001970: b038 0000 6019 0000 b038 0000 0000 00d4  .8..`....8......
00001980: 2402 0000                                $...
```

UPX 的 PackHeader 魔数永远在 文件末尾倒数第 36 字节（EOF - 0x24）

`4354 4621` (CTF!)就是魔数

隔了好多00 `4354 4621` 是第二个

看文件头 0x200 ~ 0x250 附近

`xxd -s 0x200 -l 0x50 <目标>`

```bash
00000200: 0100 0000 474e 5500 0000 0000 0400 0000  ....GNU.........
00000210: 0400 0000 0000 0000 e48e 475b 4354 4621  ..........G[CTF!
00000220: 380c 0e16 0000 0000 b038 0000 0010 0000  8........8......
00000230: 8803 0000 f200 0000 0200 0000 f6fb 21ff  ..............!.
00000240: 7f45 4c46 0201 0100 0300 3e00 0dc0 110f  .ELF......>.....
```

我们找到了一样的魔数`CTF!`

位置分别是

`0x0000021c 0x00001960 0x00001956`

写python替换脚本

```python
b = bytearray(open("level2_target", "rb").read())
for off in [0x0000021c,0x00001960,0x00001956]:  # 换成你自己算出来的实际偏移
    b[off:off+4] = b"UPX!"
open("level2_fixed", "wb").write(b)
```

upx 标准解压试试

```bash
 upx -d level2_fixed -o bbb
                       Ultimate Packer for eXecutables
                          Copyright (C) 1996 - 2026
UPX 5.2.0       Markus Oberhumer, Laszlo Molnar & John Reiser    Jun 8th 2026

        File size         Ratio      Format      Name
   --------------------   ------   -----------   -----------
     14512 <-      6532   45.01%   linux/amd64   bbb

Unpacked 1 file.
```

IDA 打开试试

```c++
__int64 __fastcall main(int a1, char **a2, char **a3)
{
  _BYTE *v3; // rcx
  _BYTE *v4; // rsi
  char v5; // dl
  _QWORD v7[16]; // [rsp+0h] [rbp-98h] BYREF
  unsigned __int64 v8; // [rsp+88h] [rbp-10h]

  v8 = __readfsqword(0x28u);
  memset(v7, 0, sizeof(v7));
  puts(s: "=== PACKER LAB LEVEL 2 ===\nModified UPX header challenge!");
  printf(format: "Input flag: ");
  if ( fgets(s: (char *)v7, n: 128, stream: stdin) != nullptr )
  {
    *((_BYTE *)v7 + strcspn(s: (const char *)v7, reject: "\r\n")) = 0;
    if ( strlen(s: (const char *)v7) == 29 )
    {
      v3 = v7;
      v4 = &unk_2080;
      v5 = 0;
      while ( *v4 == v5 + (*v3 ^ 0x37) )
      {
        v5 += 3;
        ++v3;
        ++v4;
        if ( v5 == 87 )
        {
          puts(s: "Correct! Level 2 cleared!");
          return 0;
        }
      }
    }
    puts(s: "Wrong!");
  }
  return 1;
}
```

写解密脚本

```python
i = [0x51, 0x5E, 0x5C, 0x59, 0x58, 0x60, 0x18, 0x64, 0x80, 0x5D, 
  0x65, 0x70, 0x8C, 0x81, 0x2D, 0x7D, 0x36, 0x87, 0x9E, 0x8E, 
  0x3F, 0x93, 0x9E, 0xAD, 0x4D, 0x52, 0x53, 0x52, 0x9E]
a = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
v4 = i
v5 = 0
f = 0
for t in i:
    a[f] = ((((t - v5)&0xff)^ 0x37)&0xff)
    v5 += 3
    f += 1
print(bytes(a).decode())
```

`flag{f1x_upx_m4g1c_b4ck_2026}`

## level 3: pwndbg 动态找 OEP 手脱壳

