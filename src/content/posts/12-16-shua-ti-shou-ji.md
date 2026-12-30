---
title: "12-16-刷题手记"
slug: "12-16-shua-ti-shou-ji"
date: 2026-12-16
updated: 2026-12-16
published: true
categories: ["CTF Writeup"]
tags: ["Reverse", "SMC", "GDB", "pwndbg", "AmateursCTF", "LACTF"]
---

## 10   headache    AmateursCTF 2023 · ELF64    ★★★★☆  保护、综合校验

> 📦 **原题附件下载（15KB）**：[headache.tar.gz](/downloads/headache.tar.gz)

### ida打开

第一处效验：`if ( strlen(s) == 61 )`

第二处效验 ：`if ( (unsigned int)sub_401290(a1: s) != 0 )`

进入效验函数：

---效验`if ( (*a1 ^ a1[25]) != 86 )`

以及

```c++
  do
    *v2++ ^= 0xEA228DE6;
  while ( *(v2 - 1) != -366834202 );
```

`loc_4012A4`打开是纯乱码而且在text段

猜测是自修改

while循环的汇编：

```asm
.text:0000000000404381                 xor     [rsi], eax
.text:0000000000404383                 add     rsi, 4
.text:0000000000404387                 cmp     [rsi-4], eax
.text:000000000040438A                 jnz     short loc_404381
.text:000000000040438C                 call    loc_4012A4
.text:0000000000404391                 retn
```

发现是先自修改完然后call调用

断点应该打在0x40438C

还需要知道自修改在哪结束

观察循环的汇编，rsi是v2指向的地址，而且会自增，通过在循环结束时拿rsi的值就可以知道在哪结束

### 尝试动调

断点1 ： 第二处效验：

`b *0x40129B`

断点2 ： 自修改循环结束

`b *0x40438C`

`r`运行并输入61位的flag `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`

`b► 0x40129b  ✘ je     0x404374                    <0x404374>` 

改zf为1

`set $eflags = $eflags | 0x40`

继续`c`

程序成功停在了循环结束处`b► 0x40438c    call   0x4012a4                    <0x4012a4>`

提取出解完密的部分

`dump binary memory /home/qinyuanxin132/Downloads/aaadec.bin 0x4012A4 $rsi`

### IDA加载

![alt text](../attachments/upload/image-fd28fa1d.png)

![alt text](../attachments/upload/image-1-e83b6fa0.png)

选好起始地址，取消选择创建段

旧残留会影响分析，先保存然后彻底关掉ida再打开

### 替换方法2：

如果依然被旧程序干扰，尝试使用此方法

```python
# ===== 配置 =====
elf_path = "headache"
dump_path = "aaadec.bin"
output = "headache_new"

base = 0x400000
start = 0x4012A4

# ===== 读取 =====
with open(elf_path, "rb") as f:
    elf = bytearray(f.read())

with open(dump_path, "rb") as f:
    data = f.read()

# ===== 回填 =====
offset = start - base

assert 0 <= offset <= len(elf) - len(data)

elf[offset:offset + len(data)] = data

# ===== 保存 =====
with open(output, "xb") as f:
    f.write(elf)

print("回填起点:", hex(start))
print("回填终点:", hex(start + len(data)))
print("文件偏移:", hex(offset))
print("回填长度:", hex(len(data)))
```

### 继续ida分析

```c++
__int64 __fastcall sub_4012A4(__int64 a1)
{
  _DWORD *v2; // rsi

  if ( (*(_BYTE *)(a1 + 14) ^ *(_BYTE *)(a1 + 45)) != 29 )
    return 0;
  v2 = &loc_4012BC;
  do
    *v2++ ^= 0xBEBF59E8;
  while ( *(v2 - 1) != -1094755864 );
  return ((__int64 (*)(void))loc_4012BC)();
}
```

依旧和上个函数一模一样

看来是要进行多次动调

尝试写脚本

## 1   ctfd_plus   LACTF · ELF64

> 📦 **原题附件下载（2.7KB）**：[ctfd_plus.tar.gz](/downloads/ctfd_plus.tar.gz)

### python解密脚本
```python
c = [
  0x74, 0x92, 0x7F, 0x9C, 0xE9, 0x0C, 0xBB, 0xC2, 0x29, 0x19, 
  0x9B, 0x40, 0xD7, 0x6E, 0x3D, 0xBE, 0x04, 0xE1, 0x83, 0x4F, 
  0x83, 0xD4, 0x85, 0x91, 0xAF, 0x70, 0x5D, 0xFD, 0xF1, 0x7F, 
  0xC4, 0x88, 0x71, 0xFA, 0x78, 0xE6, 0x0D, 0xDF, 0xCB, 0x72, 
  0xA7, 0x3D, 0xB6, 0xF4, 0x3D, 0x9E, 0x29, 0x54, 0xF4, 0x7B, 
  0x05, 0xAA, 0xA3, 0x4D, 0x14, 0x14, 0x3C, 0x02, 0xC6, 0xE1, 
  0x39, 0xB5, 0xB9, 0x74, 0x0F, 0xD8, 0x5F, 0x54, 0x29, 0x73, 
  0x7A, 0x04, 0x3F, 0xD9, 0x41, 0xAD, 0xD0, 0xBC, 0x16, 0x96, 
  0x50, 0x62, 0x59, 0x76, 0x0F, 0xEC, 0xA7, 0xAA, 0x2F, 0xF2, 
  0xB1, 0x21, 0x7E, 0xB3, 0x80, 0x87, 0x15, 0x14, 0x8D, 0x76, 
  0x60, 0xAD, 0xF3, 0x56, 0x4D, 0x6F, 0x84, 0x2C, 0x3E, 0x57, 
  0x38, 0x15, 0x9E, 0x7B, 0x95, 0x6A, 0x70, 0x08, 0x03, 0xAA, 
  0xBC, 0xBF, 0xC7, 0x27, 0x4D, 0x88, 0x2E, 0x47, 0x71, 0x09, 
  0x34, 0xBC, 0x94, 0xC0, 0x70, 0x95, 0xEA, 0x21, 0x55, 0xD6, 
  0xBE, 0x14, 0x84, 0x86, 0x8D, 0xEC, 0xF7, 0xFF, 0xFF, 0x65, 
  0x14, 0xAA, 0xA7, 0x6A, 0xD1, 0x21, 0x0C, 0xC1, 0x97, 0x84, 
  0xF7, 0xD2, 0x3A, 0x51, 0xCA, 0xBB, 0x11, 0x62, 0xE5, 0xC8, 
  0x99, 0x87, 0xBD, 0xFC, 0x37, 0xB5, 0xED, 0x29, 0xCC, 0x44, 
  0x5D, 0xD9, 0x8A, 0x40, 0xB1, 0x02, 0x09, 0x2D]
inputt = [0] * 47
v5 = [0] * (len(c)//4)
for i in range(0,len(c),4):
    v5[i//4] = c[i] |c[i+1] << 8 | c[i+2] << 16 | c[i+3] << 24
v4 = 0
while True:
    if v4 == 47:
        break
    v1 = 0
    i = v4
    for t in range(32):
        v3 = ((((v5[i] * v5[i]) & 0xffffffff) >> t) & 0xffffffff) | ((((v5[i] * v5[i]) & 0xffffffff) << (32 - t)) & 0xffffffff)
        v5[i] = (v1 ^ (4919 * v3 + 69210935))&0xffffffff
        v1 = (v1 + 322376503) & 0xffffffff
    v6 = (((v5[i] >> 24)&0xff) + v5[i] + ((v5[i] >> 16)&0xffff) + ((v5[i] >> 8) &0xffffffff)) & 0xff
    inputt[v4] = v6
    v4 += 1
print(bytes(inputt).decode())
```

### 尝试动调

由于是对密文进行解密然后跟输入比较，所以我们直接动调

```gdb
b► 0x55555555510e  ✘ je     0x5555555550f8              <0x5555555550f8>
 
   0x555555555110    lea    rdi, [rip + 0xf11]              RDI => 0x555555556028 ◂— 'Incorrect flag.'
   0x555555555117    call   puts@plt                    <puts@plt>
```

je跳走是正确分支

所以我们要打断点在`*$rebase(0x110e)`

修改zf为1`set $eflags = $eflags | 0x40`

记得拿这次循环的解密好的密文

`printf "%c", $al`

```gdb
pwndbg> printf "%c\n", $al
l
pwndbg> set $eflags = $eflags | 0x40
pwndbg> c

pwndbg> printf "%c\n", $al
a
pwndbg> set $eflags = $eflags | 0x40
pwndbg> c

pwndbg> printf "%c\n", $al
c
pwndbg> set $eflags = $eflags | 0x40
pwndbg> c

pwndbg> printf "%c\n", $al
t
pwndbg> set $eflags = $eflags | 0x40
pwndbg> c

pwndbg> printf "%c\n", $al
f
pwndbg> set $eflags = $eflags | 0x40
pwndbg> c
......
```

`lactf{m4yb` ......太繁琐了

我们发现到断点执行的三个命令都是固定的

`commands`：告诉 GDB，接下来的命令在每次命中指定断点时自动执行。

语法：

```gdb
commands 断点编号
    命令1
    命令2
    命令3
end
```

`silent` 静默命中断点

`set gdb-workaround-stop-event enabled`防止pwndbg的死锁检测

```gdb
entry
set gdb-workaround-stop-event enabled
b *$rebase(0x110e)
commands 1
    silent
    set $eflags = $eflags | 0x40
    printf "%c", $al
    c
end
```

`lactf{m4yb3_th3r3_1s_s0m3_m3r1t_t0_us1ng_4_db}`
