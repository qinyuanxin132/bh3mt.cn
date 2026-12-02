---
title: "UPX壳及魔改壳 0--> 0.1"
slug: "easy-upx-0-1"
date: 2026-11-30
updated: 2026-12-02
published: true
categories: ["逆向工程"]
tags: ["UPX","pwndbg"]
---

## UPX壳及魔改壳 0--> 0.1

> 发布于 2026-11-30 10:22:58

> 📦 **配套练习题打包下载（Level 1 ~ 4 + 结业大考 `final_exam` / `final_exam_v2`，共 17KB）**：[packer-lab.tar.gz](/downloads/packer-lab.tar.gz)
>
> 下载后在 Linux（x86-64，glibc >= 2.38，需安装 `upx` / `gdb`）终端解压即可全套复现：
>
> ```bash
> mkdir packer-lab && tar -xzf packer-lab.tar.gz -C packer-lab && cd packer-lab && chmod +x *
> ```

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

#### 1. a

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

### 原理

既然程序自己能跑，就让它自己把壳脱在内存里，我们在它刚脱完、准备交棒给原程序的那一瞬间截胡！

1. 进程启动，CPU 先跑 UPX 的解压 Stub；
2. Stub 通过 mmap / memfd 申请内存，把压缩的原 ELF 一字不差地解压还原到内存里（包括完整的 \x7fELF 头、.text、.rodata、.data），顺便把动态链接器 ld-linux-x86-64.so.2 也映射进来；
3. 最关键的收尾动作（抓 OEP 的黄金锚点）：解压彻底完成后，Stub 要“毁尸灭迹”——调用 munmap 系统调用把自己（壳代码）从内存里卸载掉，紧接着执行一段极短的跳板代码完成大跨度交棒：

```asm
pop    rdx
pop    rax
notrack jmp *rax    ; 大跨度跳走！交棒给 ld-linux -> 再跳进原程序 OEP (_start)
```

4.就在这最后一次 munmap 触发的瞬间，原 ELF 已经在内存里 100% 解压完毕了！我们直接读内存里还原出来的 ELF 头的 e_entry（偏移 +0x18），就能精确算出 OEP，下断点直接拦在原程序门口！

### 流程

UPX 壳在内存中把原程序解压出来之后，壳自己还占着内存，干完活必须“自毁卸载”（释放内存，顺便避免地址冲突），Linux 下释放内存的系统调用就是 munmap

所以你会看到壳调用 munmap 释放了三次内存：

前两次 munmap：是在释放解压过程中用完的临时缓冲区，由壳里的一个通用函数调用。你在 GDB 里看到它后面跟着：

```asm
pop rcx
cmp rax, 0xfffffffffffff000   ; Linux syscall 返回负数(-1 ~ -4095)表示出错
jb  ...                       ; 没出错就跳去 ret，返回壳里继续干活！
ret
```

>看到 ret 就说明：壳还没干完，还要返回壳代码继续往下跑！

**第三次** munmap（核心！壳的“自毁跳板”）：这次壳要删掉的是 壳自己所在的整块内存页！ 你想想：如果壳执行 syscall 把自己删了，下一条指令还留在壳里，CPU 立刻就段错误（Segfault）崩了。 所以 UPX 想了个绝招：把短短 4 条“收尾指令”提前放到了安全区里执行：

```gdb
syscall             ; 1. 执行 munmap，把壳自己从内存里彻底抹掉
pop    rdx          ; 2. 从栈上弹出恢复 rdx（Linux 规定进入程序时 rdx 要交给系统约定）
pop    rax          ; 3. 从栈上弹出 UPX 提前压好的目标入口地址（ld-linux 的入口）
notrack jmp *rax    ; 4. 间接跳去 rax 指向的地址！再也不回来了！
```

> (注：jmp *rax 就是把 RIP 改成 rax；前面的 notrack 是 Intel 硬件防劫持保护 CET 的前缀，告诉 CPU“这次间接跳转是合法的，别拦截我”。)

此时壳已经把原程序 100% 解压在内存里了。接下来按顺序做 3 步：

1.在 vmmap 里揪出原程序的基址 BASE

```gdb
vmmap
```

### 实战尝试

先到入口挂上munmap 拦截器

```gdb
gdb ./level3_target
starti
catch syscall munmap
```

![alt text](../attachments/upload/image-dfaf1f59.png)

在第五次c的时候看到了

```gdb
 ► 0x7ffff7ff92cf    pop    rdx     RDX => 0
   0x7ffff7ff92d0    pop    rax     RAX => 0x7ffff7fcf820
   0x7ffff7ff92d1    notrack jmp rax                    <0x7ffff7fcf820>
```

看 vmmap，圈出内存里还原好的原 ELF（BASE ~ END）

`vmmap`

```gdb
pwndbg> vmmap
LEGEND: STACK | HEAP | CODE | DATA | WX | RODATA
             Start                End Perm     Size  Offset File (set vmmap-prefer-relpaths on)
    0x7ffff7fae000     0x7ffff7faf000 r--p     1000       0 /usr/lib/ld-linux-x86-64.so.2
    0x7ffff7faf000     0x7ffff7fdc000 r-xp    2d000    1000 /usr/lib/ld-linux-x86-64.so.2
    0x7ffff7fdc000     0x7ffff7feb000 r--p     f000   2e000 /usr/lib/ld-linux-x86-64.so.2
    0x7ffff7feb000     0x7ffff7fee000 rw-p     3000   3d000 /usr/lib/ld-linux-x86-64.so.2
    0x7ffff7fee000     0x7ffff7fef000 rw-p     1000       0 [anon_7ffff7fee]
    0x7ffff7fef000     0x7ffff7ff0000 r-xp     1000       0 /memfd:upX (deleted)
    0x7ffff7ff0000     0x7ffff7ff4000 r--p     4000       0 [vvar]
    0x7ffff7ff4000     0x7ffff7ff6000 r--p     2000       0 [vvar_vclock]
    0x7ffff7ff6000     0x7ffff7ff8000 r-xp     2000       0 [vdso]
    0x7ffff7ff8000     0x7ffff7ff9000 r--p     1000       0 [anon_7ffff7ff8]
    0x7ffff7ff9000     0x7ffff7ffa000 r-xp     1000       0 /memfd:upx (deleted)
    0x7ffff7ffa000     0x7ffff7ffb000 r--p     1000       0 [anon_7ffff7ffa]
    0x7ffff7ffb000     0x7ffff7ffd000 rw-p     2000       0 [anon_7ffff7ffb]
    0x7ffff7ffe000     0x7ffff7fff000 r--p     1000       0 level3_target
    0x7ffffffde000     0x7ffffffff000 rw-p    21000       0 [stack]
0xffffffffff600000 0xffffffffff601000 --xp     1000       0 [vsyscall]
```

```gdb
BASE          (r--p)  ◄── 起点 BASE：ELF 文件头（/memfd:upx 正上方紧挨的那一页）
BASE + 0x1000 (r-xs)  ◄── /memfd:upx（原程序代码段 .text）
BASE + 0x2000 (r--p)  ◄── 原程序只读数据 .rodata
... ~ END     (rw-p)  ◄── 终点 END：最后一个连续的 rw-p 段的 End Addr
```

根据upx找到了

`0x7ffff7ff8000     0x7ffff7ff9000 r--p     1000       0 [anon_7ffff7ff8]`

使用`x/4bx <BASE>`命令确认找的地址是否正确

```gdb
pwndbg> x/4bx 0x7ffff7ff8000
0x7ffff7ff8000: 0x7f    0x45    0x4c    0x46
```

看到了elf的魔数，说明入口找对了

把还原后的 ELF 存盘丢进 IDA

`dump binary memory level3_dump.bin <BASE> <END>`

要把这 4 个紧紧连在一起的段 全部打包：

```gdb
0x7ffff7ff8000 ~ 0x7ffff7ff9000（r--p ELF 头）
0x7ffff7ff9000 ~ 0x7ffff7ffa000（r-xs /memfd:upx 代码段 .text）
0x7ffff7ffa000 ~ 0x7ffff7ffb000（r--p 只读数据 .rodata）
0x7ffff7ffb000 ~ 0x7ffff7ffd000（rw-p 数据段 .data）
```

`dump binary memory level3_dump.bin 0x7ffff7ff8000 0x7ffff7ffd000`

用IDA打开

`*v7 == __builtin_rotateleft8(*(_BYTE *)v6 ^ 0xA5, 3)`

这行就是效验了

让程序停在这里尝试在内存中搜索flag

`LOAD:0000000000001176                 cmp     [rcx], al`

在 /memfd:upx 里的地址（无论是 OEP 还是刚才 IDA 看到的 main 偏移 0x10a0）下断都要用 hb（硬件断点）

`hb *$rebase(0x1176)`

会报错：$rebase() 是去 vmmap 里找原磁盘文件 level3_target 的加载基址，但 UPX 刚才已经用 munmap 把原壳卸载、把新程序解压到了 /memfd:upx 里，所以 pwndbg 找不到主程序基址了（返回了 None）

动调尝试：

```gdb
x/gx <BASE> + 0x18          # 从 ELF 头偏移 +0x18 读出 e_entry（记作 E）
d 1                         # 删掉之前的 munmap 拦截器
hb *(<BASE> + <E>)          # 在 OEP 下硬件断点！
c                           # 放行，让 ld-linux 做完动态链接后稳稳停在 OEP (_start)
```

```gdb
pwndbg> x/gx 0x7ffff7ff8000 + 0x18
0x7ffff7ff8018:0x00000000000011c0
```

去start

hb *(0x7ffff7ff8018 + 0x00000000000011c0)

到效验的循环函数口

(用算出来的基址+偏移)

hb *(0x7ffff7ff8000 + 0x1176)

`if ( sub_1040(a1: v15) == 30 )`

注意要30个字符

```gdb
pwndbg> search "flag{"
Searching for byte: b'flag{'
```

这题不是在内存里解密明文 flag，而是把你的输入正向加密（ROL8(x ^ 0xA5, 3)）后再去和密文数组 unk_20A0 比对，所以内存里永远不会出现明文 flag{

老老实实看反编译吧

`__builtin_rotateleft8(*(_BYTE *)v6 ^ 0xA5, 3)`

反过来就是

v6 = (((x >> 3)&0xff | (x << 5)&0xff)^ 0xA5)&0xff

写python脚本

```python
i = [  0x1E, 0x4E, 0x26, 0x16, 0xF6, 0x0E, 0xE6, 0x5E, 0x8C, 0x46, 
  0xA4, 0x36, 0xD7, 0xAC, 0x06, 0xAE, 0xD7, 0x1E, 0xAC, 0x86, 
  0x5E, 0x0E, 0xD7, 0xA4, 0x5E, 0xD7, 0x16, 0x0E, 0x3E, 0xC6]
a = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
f = 0
for t in i:
    a[f] = (((t >> 3)&0xff | (t << 5)&0xff)^ 0xA5)&0xff
    f += 1
print(bytes(a).decode())
```

`flag{dyn4m1c_0ep_f0und_1n_gdb}`

## level 4:脱离 UPX 的自定义加密壳通用脱壳法

在真实 CTF 里，很多题根本不是 UPX，而是出题人自己写了个小壳（把真正校验 flag 的机器码加密藏在数组里，运行时再解密执行）。你连它的壳名都叫不出来，也不可能有现成的脱壳机。

但无论出题人把外壳写得多花哨（哪怕外壳用 AES/魔改加密去解密内层代码），在 Linux 上它都绝对绕不开操作系统的内存权限铁律：

> 磁盘上加密的字节，必须先写进内存，再赋予“可执行（X）”权限，CPU 才能跳进去跑！

所以所有自制壳在 Linux 下逃不出这两种套路：

标准 W^X 写法：mmap(RW) 申请可写页 → 解密机器码写进去 → 调用 mprotect(addr, len, PROT_READ|PROT_EXEC)（权限值 0x5）改成可执行 → call addr 跳进去；

粗暴 RWX 写法：直接 mmap(RWX)（权限值 0x7）申请可读可写可执行页 → 解密写进去 → call addr 跳进去。

这意味着：你根本不需要去逆向外壳那套复杂的解密算法！只要拦在它刚解密完、调用 mprotect 改成可执行（或刚要 call 进新内存）的那一瞬间，内存里躺着的就是 100% 明文机器码，直接 dump 抢下来丢进 IDA！

### 「边敲边懂」通用手脱壳 4 步走

#### Step 1：拦在权限切换的黄金瞬间

```gdb
gdb ./level4_target
b mprotect
r
```

为什么直接 b mprotect？ 遇到动态链接的自制壳，直接对 libc 的 mprotect 下断（如果是静态链接或内联汇编 syscall，就换成 catch syscall mprotect），程序会在刚好解密完 payload、正要把内存改成可执行的那一瞬间停住——连外壳的解密循环都不用看！

- b mprotect：断在 libc 的 mprotect() 函数入口（软件符号断点）。
- catch syscall mprotect：断在 CPU 执行 syscall 指令进入内核的那一刻（内核级拦截）。

1. 先试 b mprotect（动态链接、正常调用 libc 的程序首选）：  
    - 优点：最干净！能直接跳过 ld-linux 启动期的杂音，一断就是程序自己调的。
2. 只要遇到以下任一情况，立刻换 catch syscall mprotect（终极兜底，100% 逃不掉）：
    - 敲 b mprotect 时 GDB 提示 Function "mprotect" not defined（比如静态链接去符号，或者加了 UPX 壳）；
    - b mprotect 下成功了但跑完了根本没断住（说明出题人没走 libc，而是自己用内联汇编直接写 mov eax, 10; syscall 绕过了 libc！）。

> 小技巧：catch syscall mprotect 在 ld-linux 启动时可能会多断一两次，看一眼 $rdx（权限），只要不是 0x5（RX）或 0x7（RWX）就直接 c 跳过；或者如果程序能 start 停在入口，等 start 之后再敲 catch syscall mprotect，就完全没杂音了！

尝试:

我们现在主要目的是保存内存的代码而不是动调，所以多走一点也可以成功保存

```gdb
gdb ./level4_target
b mprotect
r
```

`c` 然后检查rdx为5或者7的时候停

```gdb
pwndbg> p $rdx
$4 = 0x5
```

#### Step 2：核对 3 个寄存器参数，确认抓到的是真货

```gdb
p/x $rdi      # 第 1 参数 addr：解密后代码的起始地址
p/x $rsi      # 第 2 参数 len ：这段内存的长度
p/x $rdx      # 第 3 参数 prot：目标权限（1=R, 2=W, 4=X → 0x5=RX, 0x7=RWX）
x/10i $rdi    # 瞄一眼前 10 条指令，确认已经是规整汇编而不是乱码！
```

```gdb
pwndbg> p/x $rdi
$6 = 0x7ffff7f80000
pwndbg> p/x $rsi
$7 = 0x1000
pwndbg> p/x $rdx
$8 = 0x5
pwndbg> x/10i $rdi
   0x7ffff7f80000:  mov    BYTE PTR [rsp-0x38],0x3b
   0x7ffff7f80005:  mov    BYTE PTR [rsp-0x37],0x3c
   0x7ffff7f8000a:  mov    BYTE PTR [rsp-0x36],0x30
   0x7ffff7f8000f:  mov    BYTE PTR [rsp-0x35],0x3f
   0x7ffff7f80014:  mov    BYTE PTR [rsp-0x34],0xc8
   0x7ffff7f80019:  mov    BYTE PTR [rsp-0x33],0x31
   0x7ffff7f8001e:  mov    BYTE PTR [rsp-0x32],0xc0
   0x7ffff7f80023:  mov    BYTE PTR [rsp-0x31],0xcf
   0x7ffff7f80028:  mov    BYTE PTR [rsp-0x30],0xcd
   0x7ffff7f8002d:  mov    BYTE PTR [rsp-0x2f],0x8
```

#### Step 3：一键把明文机器码 Dump 存盘

`dump binary memory level4_payload.bin $rdi ($rdi + $rsi)`

#### Step 4：把“无 ELF 头的裸机器码”拖进 IDA 看 F5

自制壳 Dump 出来的 level4_payload.bin 往往只是一段纯函数机器码（没有 ELF 头）

IDA 打开裸机器码的标准动作：

1. 拖进 IDA，加载格式保持 Binary file，Processor 选 MetaPC (64-bit)（或者 x86-64，弹窗提示 64-bit 时选 64-bit）；
2. 加载完后光标停在最开头 0x0，依次按三个键：
    - C（Code：告诉 IDA “从这里开始是汇编指令，不是数据”）
    - P（Procedure：告诉 IDA “把这段指令识别成一个函数”）
    - F5（直接反编译出 C 伪代码！）

#### 最后静态分析

```c++
__int64 __fastcall sub_0(__int64 a1)
{
  __int64 v1; // rax
  __int64 v3; // rdx
  _BYTE v4[56]; // [rsp+0h] [rbp-38h] BYREF

  qmemcpy(v4, ";<0?", 4);
  v4[4] = -56;
  v4[5] = 49;
  v4[6] = -64;
  v4[7] = -49;
  v4[8] = -51;
  v4[9] = 8;
  v4[10] = -52;
  v4[11] = 63;
  v4[12] = -51;
  v4[13] = 8;
  v4[14] = 38;
  v4[15] = 47;
  v4[16] = 20;
  v4[17] = -42;
  v4[18] = 38;
  v4[19] = -43;
  v4[20] = -43;
  v4[21] = -46;
  v4[22] = 27;
  v4[23] = -34;
  v4[24] = 28;
  v4[25] = 45;
  v4[26] = -37;
  v4[27] = 47;
  v4[28] = 27;
  v4[29] = 28;
  v4[30] = 37;
  v4[31] = 40;
  v4[32] = -14;
  v1 = 0;
  while ( *(_BYTE *)(a1 + v1) != 0 )
  {
    if ( ++v1 == 65 )
      return 0;
  }
  if ( (_DWORD)v1 == 33 )
  {
    v3 = 0;
    while ( v4[(int)v3] == ((unsigned __int8)(v3 + 66) ^ (unsigned __int8)(*(_BYTE *)(a1 + v3) + 19)) )
    {
      if ( ++v3 == 33 )
        return 1;
    }
  }
  return 0;
}
```

写python脚本

```python
v4 = [
    ord(';'), ord('<'), ord('0'), ord('?'),
    -56, 49, -64, -49, -51, 8, -52, 63, -51, 8,
    38, 47, 20, -42, 38, -43, -43, -46, 27, -34,
    28, 45, -37, 47, 27, 28, 37, 40, -14
]
a1 = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
v3 = 0
for v3 in range(-1,33,1):
  a1[v3] = (((((v4[v3])&0xff) ^ ((v3 + 66)&0xff))&0xff) - 19)&0xff
#    v4[(int)v3] == ((unsigned __int8)(v3 + 66) ^ (unsigned __int8)(*(_BYTE *)(a1 + v3) + 19))

print(bytes(a1).decode())
```

flag{cust0m_p4ck3r_mpr0t3ct_2026}

## 5

`gdb ./final_exam`

先尝试使用`b mprotect`

`r`

```gdb
pwndbg> b mprotect
❌️ Function "mprotect" not defined.
```

我们换用`catch syscall mprotect`

![alt text](../attachments/upload/image-1-d897ba52.png)

在rax为0x5或0x7的时候停下

```ai
教给你一个 100% 盲打通用、1 秒分辨真假 mprotect 的绝招——敲一句：

gdb
vmmap $rdi
如果 $rdi 后面带着系统文件路径（比如 /usr/lib/ld-linux-x86-64.so.2 或 libc.so.6）→ 系统库加载杂音，直接 c 跳过！
如果 $rdi 后面是 空白的匿名内存（没有任何文件路径），而且权限刚从 rw-p 切到 r-xp（RDX = 5）→ 100% 是自制壳自己 mmap 出来的明文代码，立刻 Dump！
```

```gdb
pwndbg> p $rdx
$16 = 0x1
pwndbg> c
Continuing.
Debugger detected! Access denied.
[Inferior 1 (process 180991) exited with code 01]
```

装上反调试了，加上`catch syscall ptrace`，这样就会直接停住了

直接只用`catch syscall ptrace`，两次`c`就到反调试这了

![alt text](../attachments/upload/image-2-8ed0bf22.png)

绕过反调试

`set $rax = 0`

挂`catch syscall mprotect`

又走了一次c后让输入密文了，随便输入后停住后检查

```gdb
pwndbg> p $rdx
$1 = 0x5
pwndbg> p/x $rdi
$2 = 0x7ffff7ffd000
pwndbg> p/x $rsi
$3 = 0x1000
pwndbg> p/x $rdx
$4 = 0x5
pwndbg> x/10i $rdi
   0x7ffff7ffd000:	mov    BYTE PTR [rsp-0x38],0x47
   0x7ffff7ffd005:	mov    BYTE PTR [rsp-0x37],0xe6
   0x7ffff7ffd00a:	mov    BYTE PTR [rsp-0x36],0x83
   0x7ffff7ffd00f:	mov    BYTE PTR [rsp-0x35],0xe1
   0x7ffff7ffd014:	mov    BYTE PTR [rsp-0x34],0x84
   0x7ffff7ffd019:	mov    BYTE PTR [rsp-0x33],0x6
   0x7ffff7ffd01e:	mov    BYTE PTR [rsp-0x32],0x6c
   0x7ffff7ffd023:	mov    BYTE PTR [rsp-0x31],0xe8
   0x7ffff7ffd028:	mov    BYTE PTR [rsp-0x30],0x7
   0x7ffff7ffd02d:	mov    BYTE PTR [rsp-0x2f],0x1e
```

```gdb
pwndbg> vmmap $rdi
LEGEND: STACK | HEAP | CODE | DATA | WX | RODATA
               Start                End Perm     Size  Offset File (set vmmap-prefer-relpaths on)
      0x7ffff7ffa000     0x7ffff7ffc000 r--p     2000       0 [anon_7ffff7ffa]
►     0x7ffff7ffc000     0x7ffff7ffe000 rw-p     2000       0 [anon_7ffff7ffc] +0x1000
      0x7ffff7ffe000     0x7ffff7fff000 r--p     1000       0 .gemini/antigravity/scratch/packer-lab/final_exam
```

保存

`dump binary memory aaa.bin $rdi ($rdi + $rsi)`

IDA 按 C → P → F5

```c++
__int64 __fastcall sub_0(__int64 a1)
{
  __int64 v1; // rax
  __int64 v3; // rdx
  char v4; // si
  _BYTE v5[56]; // [rsp+0h] [rbp-38h]

  v5[0] = 71;
  v5[1] = -26;
  v5[2] = -125;
  v5[3] = -31;
  v5[4] = -124;
  v5[5] = 6;
  v5[6] = 108;
  v5[7] = -24;
  v5[8] = 7;
  v5[9] = 30;
  v5[10] = 36;
  v5[11] = -31;
  v5[12] = 44;
  v5[13] = -125;
  v5[14] = 7;
  v5[15] = -118;
  v5[16] = 100;
  v5[17] = 45;
  v5[18] = 103;
  v5[19] = -27;
  v5[20] = -97;
  v5[21] = -24;
  v5[22] = 99;
  v5[23] = 8;
  v5[24] = -61;
  v5[25] = -120;
  v5[26] = 30;
  v5[27] = 69;
  v5[28] = -59;
  v5[29] = 108;
  v5[30] = -31;
  v5[31] = -65;
  v5[32] = -120;
  v1 = 0;
  while ( *(_BYTE *)(a1 + v1) != 0 )
  {
    if ( ++v1 == 65 )
      return 0;
  }
  if ( (_DWORD)v1 == 33 )
  {
    v3 = 0;
    v4 = 92;
    while ( v5[(int)v3] == 3 * (_BYTE)v3 + __builtin_rotateright8(*(_BYTE *)(a1 + v3) ^ v4, 3) )
    {
      v4 += 23;
      ++v3;
      if ( v4 == 83 )
        return 1;
    }
  }
  return 0;
}
```

## 6.补考

这次有经验了，我们直接先r一遍看看有没有反调试

```gdb
pwndbg> r
Starting program: /home/qinyuanxin132/.gemini/antigravity/scratch/packer-lab/final_exam_v2 
Downloading separate debug info for system-supplied DSO at 0x7ffff7ff6000
Debugger detected!                                                                  
[Inferior 1 (process 203535) exited with code 01]
```

有反调试我们就挂上`catch syscall ptrace`

`c`了一次就到了

![alt text](../attachments/upload/image-3-496a1165.png)

绕过反调试`set $rax = 0`

挂上`catch syscall mprotect`

进入程序了

```gdb
pwndbg> c
Continuing.
=== PACKER LAB FINAL EXAM V2 ===
Zero hints. Clean solo run!
Input flag: asdasd
```

检查特征

`p/x $rdi`

`p/x $rsi`

`p/x $rdx`

`x/10i $rdi`

`vmmap $rdi`

基本是了：

```gdb
      0x7ffff7ffa000     0x7ffff7ffc000 r--p     2000       0 [anon_7ffff7ffa]
►     0x7ffff7ffc000     0x7ffff7ffe000 rw-p     2000       0 [anon_7ffff7ffc] +0x1000
```

存盘

`dump binary memory /home/qinyuanxin132/.gemini/antigravity/scratch/packer-lab/aaabbbccc $rdi ($rdi + $rsi)`

IDA打开

c p f5

```c++
__int64 __fastcall sub_0(__int64 a1)
{
  __int64 v1; // rax
  __int64 v3; // rdx
  _BYTE v4[40]; // [rsp+0h] [rbp-28h]

  v4[0] = -12;
  v4[1] = 49;
  v4[2] = -73;
  v4[3] = -16;
  v4[4] = -114;
  v4[5] = -113;
  v4[6] = 57;
  v4[7] = -120;
  v4[8] = 122;
  v4[9] = 75;
  v4[10] = 52;
  v4[11] = -56;
  v4[12] = 70;
  v4[13] = 48;
  v4[14] = 7;
  v4[15] = -64;
  v4[16] = -115;
  v4[17] = -100;
  v4[18] = 3;
  v4[19] = -39;
  v4[20] = -99;
  v4[21] = -101;
  v4[22] = -59;
  v4[23] = 21;
  v4[24] = -107;
  v4[25] = 90;
  v4[26] = 64;
  v4[27] = 0x80;
  v4[28] = -62;
  v4[29] = -100;
  v4[30] = 0x80;
  v4[31] = 107;
  v1 = 0;
  while ( *(_BYTE *)(a1 + v1) != 0 )
  {
    if ( ++v1 == 65 )
      return 0;
  }
  if ( (_DWORD)v1 == 32 )
  {
    v3 = 0;
    while ( (__builtin_rotateright8(*(_BYTE *)(a1 + v3) + 5 * v3, 2) ^ 0x6D) == v4[(int)v3] )
    {
      if ( ++v3 == 32 )
        return 1;
    }
  }
  return 0;
}
```

python脚本

```python
v4 = [
    -12, 49, -73, -16, -114, -113, 57, -120,
    122, 75, 52, -56, 70, 48, 7, -64,
    -115, -100, 3, -39, -99, -101, -59, 21,
    -107, 90, 64, 0x80, -62, -100, 0x80, 107
]
a1 = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
for v3 in range(0,32,1):
    a1[v3] =((((((v4[v3]&0xff) ^ 0x6D)&0xff) << 2)&0xff | ((((v4[v3]&0xff) ^ 0x6D)&0xff) >> 6)&0xff) - 5 * v3)&0xff
print(bytes(a1).decode())
```

flag{r3t4k3_p4ck3r_s_r4nk_2026!}
