---
title: "CTF Crypto-in-RE 硬逆手记：Base64 / RC4 / TEA"
slug: "CTF-Crypto-in-RE"
date: 2026-12-7
updated: 2026-12-7
published: true
categories: ["逆向工程"]
tags: ["Reverse", "Crypto", "Base64", "RC4", "TEA"]
---

## CTF Crypto-in-RE 硬逆手记：Base64 / RC4 / TEA

> 发布于 2026-12-7 10:22:58

> 📦 **配套练习题打包下载（Level 1 ~ 4B + 结业大考 `final_exam`，共 8.1KB）**：[crypto-hardrev-lab.tar.gz](/downloads/crypto-hardrev-lab.tar.gz)
>
> 下载后在 Linux（x86-64）终端解压即可全套复现（含 `level1` / `level2` / `level3` / `level4a` / `level4b` / `final_exam`，不含源码防剧透）：
>
> ```bash
> mkdir crypto-lab && tar -xzf crypto-hardrev-lab.tar.gz -C crypto-lab && cd crypto-lab && chmod +x *
> ```

### Level 1：换表 Base64 硬逆

IDA

```c++
__int64 __fastcall transform(__int64 a1, unsigned __int64 a2, __int64 a3)
{
  unsigned __int8 v3; // al
  unsigned __int8 v4; // al
  __int64 v5; // rax
  char v6; // dl
  __int64 v7; // rax
  char v8; // dl
  __int64 v9; // rax
  unsigned __int8 v12; // [rsp+25h] [rbp-13h]
  unsigned __int8 v13; // [rsp+26h] [rbp-12h]
  unsigned __int8 v14; // [rsp+27h] [rbp-11h]
  __int64 v15; // [rsp+28h] [rbp-10h]
  __int64 v16; // [rsp+28h] [rbp-10h]
  __int64 v17; // [rsp+28h] [rbp-10h]
  unsigned __int64 v18; // [rsp+30h] [rbp-8h]

  v18 = 0;
  v15 = 0;
  while ( v18 < a2 )
  {
    v14 = *(_BYTE *)(a1 + v18);
    if ( v18 + 1 >= a2 )
      v3 = 0;
    else
      v3 = *(_BYTE *)(v18 + 1 + a1);
    v13 = v3;
    if ( v18 + 2 >= a2 )
      v4 = 0;
    else
      v4 = *(_BYTE *)(v18 + 2 + a1);
    v12 = v4;
    *(_BYTE *)(v15 + a3) = alphabet[((v14 >> 2) + 11) & 0x3F];
    v5 = v15 + 1;
    v16 = v15 + 2;
    *(_BYTE *)(v5 + a3) = alphabet[(((16 * v14) & 0x30 | (v13 >> 4)) + 11) & 0x3F];
    if ( v18 + 1 >= a2 )
      v6 = 61;
    else
      v6 = alphabet[(((4 * v13) & 0x3C | (v12 >> 6)) + 11) & 0x3F];
    v7 = v16;
    v17 = v16 + 1;
    *(_BYTE *)(a3 + v7) = v6;
    if ( v18 + 2 >= a2 )
      v8 = 61;
    else
      v8 = alphabet[(v12 + 11) & 0x3F];
    v9 = v17;
    v15 = v17 + 1;
    *(_BYTE *)(a3 + v9) = v8;
    v18 += 3LL;
  }
  *(_BYTE *)(a3 + v15) = 0;
  return a3 + v15;
}
```

先转换成简单的python正向

```python
a3 = [
    0x68, 0x79, 0x34, 0x2F, 0x68, 0x35, 0x6D, 0x6C, 0x42, 0x44,
    0x2F, 0x54, 0x72, 0x79, 0x5A, 0x6B, 0x74, 0x33, 0x51, 0x6D,
    0x72, 0x62, 0x6D, 0x5A, 0x44, 0x50, 0x68, 0x4D, 0x53, 0x44,
    0x52, 0x54, 0x72, 0x50, 0x2F, 0x2F, 0x74, 0x45, 0x49, 0x51
]

a = [   0x33, 0x50, 0x35, 0x36, 0x7A, 0x6F, 0x31, 0x6A, 0x51, 0x70, 0x4E, 
        0x73, 0x48, 0x66, 0x56, 0x4C, 0x4B, 0x59, 0x30, 0x63, 0x52, 
        0x64, 0x71, 0x37, 0x49, 0x4A, 0x6E, 0x39, 0x47, 0x58, 0x75, 
        0x43, 0x65, 0x62, 0x44, 0x72, 0x68, 0x42, 0x76, 0x74, 0x53, 
        0x61, 0x54, 0x69, 0x2F, 0x32, 0x55, 0x41, 0x5A, 0x79, 0x45, 
        0x38, 0x77, 0x2B, 0x57, 0x46, 0x6D, 0x4F, 0x4D, 0x67, 0x34, 
        0x78, 0x6C, 0x6B]

#a2是循环次数
#a1是flag

v18 = 0
v15 = 0

while (v18 < 30):
    v14 = a1[v18]
    v3 = a1[v18 + 1]
    v4 = a1[v18 + 2]
    a3[v15] = a[(((v14 >> 2) + 11) & 0x3F)]
    a3[v15 + 1] = a[(((16 * v14) & 0x30 | (v3 >> 4)) + 11) & 0x3F]
    v6 = a[(((4 * v3) & 0x3C | (v4 >> 6)) + 11) & 0x3F]
    a3[v15 + 2] = v6
    a3[v15 + 3] = a[(v4 + 11) & 0x3F]
    v15 += 4
    v18 += 3
```

写逆向脚本

```python
a3 = [
    0x68, 0x79, 0x34, 0x2F, 0x68, 0x35, 0x6D, 0x6C, 0x42, 0x44,
    0x2F, 0x54, 0x72, 0x79, 0x5A, 0x6B, 0x74, 0x33, 0x51, 0x6D,
    0x72, 0x62, 0x6D, 0x5A, 0x44, 0x50, 0x68, 0x4D, 0x53, 0x44,
    0x52, 0x54, 0x72, 0x50, 0x2F, 0x2F, 0x74, 0x45, 0x49, 0x51
]
a = [   0x33, 0x50, 0x35, 0x36, 0x7A, 0x6F, 0x31, 0x6A, 0x51, 0x70, 0x4E, 
        0x73, 0x48, 0x66, 0x56, 0x4C, 0x4B, 0x59, 0x30, 0x63, 0x52, 
        0x64, 0x71, 0x37, 0x49, 0x4A, 0x6E, 0x39, 0x47, 0x58, 0x75, 
        0x43, 0x65, 0x62, 0x44, 0x72, 0x68, 0x42, 0x76, 0x74, 0x53, 
        0x61, 0x54, 0x69, 0x2F, 0x32, 0x55, 0x41, 0x5A, 0x79, 0x45, 
        0x38, 0x77, 0x2B, 0x57, 0x46, 0x6D, 0x4F, 0x4D, 0x67, 0x34, 
        0x78, 0x6C, 0x6B]
a1 = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]

v5 = 37
v16 = 38
v7 = 38
v17 = 39
v15 = 40
v18 = 30
v9 = 39

while (v18 != 0):
    v18 -= 3
    v15 -= 4
    v8 = a3[v15 + 3]
    v4 = (a.index(v8) - 11) & 0x3F
    v6 = a3[v15 + 2]
    # (4 * v3) & 0x3C | (v4 >> 6) = (a.index(v6) - 11)
    v4_h = (((a.index(v6) - 11) &0x03) << 6) 
    v4 = v4 | v4_h
    v3_l = (((a.index(v6) - 11) & 0x3C) >> 2)
    t = a3[v15 + 1]
    #((16 * v14) & 0x30 | (v3 >> 4))= (a.index(t) - 11)
    v3_h = ((a.index(t) - 11) &0x0f) << 4
    v3 = v3_h | v3_l
    v14_l = ((a.index(t) - 11) & 0x30) >> 4
    t = a3[v15]
    v14_h = ((a.index(t) -11) & 0x3F) << 2
    v14 = v14_h | v14_l
    a1[v18] = v14
    a1[v18 + 1] = v3
    a1[v18 + 2] = v4
print(bytes(a1).decode())
```

### Level 2：RC4 流密码硬逆

IDA:

```c++
unsigned __int64 __fastcall transform(__int64 a1, unsigned __int64 a2, __int64 a3)
{
  unsigned __int64 result; // rax
  _BYTE v4[264]; // [rsp+18h] [rbp-120h]
  int v5; // [rsp+120h] [rbp-18h]
  char v6; // [rsp+127h] [rbp-11h]
  unsigned __int64 j; // [rsp+128h] [rbp-10h]
  int v8; // [rsp+130h] [rbp-8h]
  unsigned int i; // [rsp+134h] [rbp-4h]

  v8 = 0;
  for ( i = 0; i <= 0xFF; ++i )
    v4[i] = i;
  for ( i = 0; i <= 0xFF; ++i )
  {
    v8 = (unsigned __int8)(v8 + v4[i] + key[i & 7]);
    v6 = v4[i];
    v4[i] = v4[v8];
    v4[v8] = v6;
  }
  v8 = 0;
  i = 0;
  for ( j = 0; ; ++j )
  {
    result = j;
    if ( j >= a2 )
      break;
    i = (unsigned __int8)(i + 1);
    v8 = (unsigned __int8)(v4[i] + v8);
    v6 = v4[i];
    v4[i] = v4[v8];
    v4[v8] = v6;
    v5 = (unsigned __int8)v4[(unsigned __int8)(v4[i] + v4[v8])];
    *(_BYTE *)(a3 + j) = (v5 ^ *(_BYTE *)(a1 + j)) + 39;
  }
  return result;
}
```

先写直观的python正向

```python
key = [0x76, 0x69, 0x6F, 0x6C, 0x65, 0x74, 0x5F, 0x39]
a3 = [  0xE9, 0xDE, 0x8A, 0x31, 0x1A, 0x71, 0xDD, 0x66, 0xD8, 0xCC, 
  0x1A, 0x54, 0xCD, 0x60, 0xFA, 0x05, 0xA3, 0x2A, 0x05, 0x6B, 
  0x1E, 0x6E, 0x47, 0xC6, 0x3F, 0xC4, 0xCF, 0x34, 0x0C, 0x65, 
  0x66]

v8 = 0
i = 0

v4 = list(range(256))

while i <= 0xFF:
    v8 = ((v8 + v4[i] + key[i & 7])&0xff)
    v6 = v4[i]
    v4[i] = v4[v8]
    v4[v8] = v6
    i += 1

v8 = 0
i = 0
j = 0

result = j
while j < 0x1F:
    i += 1
    v8 = (v4[i] + v8) & 0xff
    v6 = v4[i]
    v4[i] = v4[v8]
    v4[v8] = v6
    a3[j] = ((((v4[(v4[i] + v4[v8]) & 0xff]) & 0xff) ^ a1[j]) + 39) & 0xff
    j += 1
    result = j
```

```python
key = [0x76, 0x69, 0x6F, 0x6C, 0x65, 0x74, 0x5F, 0x39]
a3 = [  0xE9, 0xDE, 0x8A, 0x31, 0x1A, 0x71, 0xDD, 0x66, 0xD8, 0xCC, 
  0x1A, 0x54, 0xCD, 0x60, 0xFA, 0x05, 0xA3, 0x2A, 0x05, 0x6B, 
  0x1E, 0x6E, 0x47, 0xC6, 0x3F, 0xC4, 0xCF, 0x34, 0x0C, 0x65, 
  0x66]
a1 = [0] * len(a3)

v8 = 0
i = 0

v4 = list(range(256))
while i <= 0xFF:
    v8 = ((v8 + v4[i] + key[i & 7])&0xff)
    v6 = v4[i]
    v4[i] = v4[v8]
    v4[v8] = v6
    i += 1

v8 = 0
i = 0
j = 0

while j < 0x1F:
    i += 1
    v8 = (v4[i] + v8) & 0xff
    v6 = v4[i]
    v4[i] = v4[v8]
    v4[v8] = v6
    a1[j] = ((a3[j] - 39) & 0xff) ^ ((v4[(v4[i] + v4[v8]) & 0xff]) & 0xff)& 0xff
    j += 1

print(bytes(a1).decode())
```

### Level 3：TEA 分组密码硬逆

正向

```python
t = [0x0D873FA65,
0x0E4697D7E,
0x5293E4E6,
0x65767275,
0x5618F4EF,
0x96E2B30D,
0x338658E0,
0x2E5DC8FF]

key = [0x913B2A71,0x7246D80C,0x0A19F30E5,0x0C52E6B93]

for j in range(0,7,2):
    v6 = t[j]
    v5 = t[j+1]
    v4 = 0
    i = 0

    while i <= 0x17:
        v4 += 2135587861
        v4 &= 0xffffffff

        v6 += (v5 + v4) ^ (16 * v5 + key[0]) ^ ((v5 >> 5) + key[1])
        v6 &= 0xffffffff

        v5 += (v6 + v4) ^ (16 * v6 + key[2]) ^ ((v6 >> 5) + key[3])
        v5 &= 0xffffffff

        i += 1

    t[j] = v6
    t[j+1] = v5
```

逆向脚本

```python
import struct
t = [0x0D873FA65,
0x0E4697D7E,
0x5293E4E6,
0x65767275,
0x5618F4EF,
0x96E2B30D,
0x338658E0,
0x2E5DC8FF]

key = [0x913B2A71,0x7246D80C,0x0A19F30E5,0x0C52E6B93]


for j in range(6,-1,-2):
    i = 24
    v4 = 4009468408
    v5 = t[j+1]
    v6 = t[j]
    while i > 0:
        i -= 1
        v5 = (v5 - ((v6 + v4) ^ (16 * v6 + key[2]) ^ ((v6 >> 5) + key[3]))) & 0xffffffff
        v6 = (v6 - ((v5 + v4) ^ (16 * v5 + key[0]) ^ ((v5 >> 5) + key[1]))) & 0xffffffff
        v4 = (v4 - 2135587861) & 0xffffffff
    t[j] = v6
    t[j+1] = v5
print(struct.pack('<8I', *t).decode())
```

### 4 xtea

先转换成简单的正向python

```python
#正向
key = [0xC29A8371,0x0D15F0904,0x79CB88EF,0x2A41DB6]
t = [0xC6C67B5C,0x5576354,0xF6E6BF90,0xA4461A1D,0x241F0188,0x9659DAFD,0x945722CC,0x2BC403A4]


for j in range(0,7,2):
    v6 = t[j]
    v5 = t[j+1]
    v4 = 0
    i = 0
    while (i <= 0x1A):
        v6 = (v6 +((((v5 >> 5) ^ (16 * v5)) + v5) ^ (key[(v4 & 3)] + v4))) & 0xffffffff
        v4 = (v4 + 1831565813) & 0xffffffff
        v5 = (v5 + ((((v6 >> 5) ^ (16 * v6)) + v6) ^ ((key[(v4 >> 11) & 3]) + v4))) & 0xffffffff
        i += 1
    t[j] = v6
    t[j+1] = v5
```

然后写逆向脚本

```python
#逆向
key = [0xC29A8371,0x0D15F0904,0x79CB88EF,0x2A41DB6]
t = [0xC6C67B5C,0x5576354,0xF6E6BF90,0xA4461A1D,0x241F0188,0x9659DAFD,0x945722CC,0x2BC403A4]


for j in range(0,7,2):
    v6 = t[j]
    v5 = t[j+1]
    v4= 2207636695
    i = 0
    while (i <= 0x1A):
        v5 = (v5 - ((((v6 >> 5) ^ (16 * v6)) + v6) ^ ((key[(v4 >> 11) & 3]) + v4))) & 0xffffffff
        v4 = (v4 - 1831565813) & 0xffffffff
        v6 = (v6 - ((((v5 >> 5) ^ (16 * v5)) + v5) ^ (key[(v4 & 3)] + v4))) & 0xffffffff
        i += 1
    t[j] = v6
    t[j+1] = v5

import struct
print(struct.pack('<8I', *t).decode())
```

### 5.xxtea

```python
#正向
t = [0x08822E8B,0x51221DF1,0xF18192E3,0x71A13ED8,0x21EDA780,0x945F44BB,0xC3586A0D,0xF733EE8C,0x45CC1DCB]
key = [0xF190A1C3,0x912B6E48,0x17DA4625,0xB7530FC2]

v11 = t[8]
v10 = 0
v8 = 0x34//9 + 6

while ( v8 != 0):

    v10 = (v10 - 1640531527) & 0xffffffff
    v7 = (v10 >> 2) & 3
    i = 0
    while (i < 8):
        v6 = t[i+1];
        t[i] = ((((v6 ^ v10) + (v11 ^ key[v7 ^ i & 3])) ^ (((4 * v6) ^ (v11 >> 5)) + ((v6 >> 3) ^ (16 * v11))))+t[i]) & 0xffffffff
        v11 = t[i]
        i += 1

    t[8] = ((((t[0] ^ v10) + (v11 ^ (key[(v7 ^ i & 3)]))) ^ (((4 * t[0]) ^ (v11 >> 5)) + ((t[0] >> 3) ^ (16 * v11))))+t[8]) &0xffffffff
    v11 = t[8]
    v8 -= 1
```

再化简

```python
#正向
t = [0x08822E8B,0x51221DF1,0xF18192E3,0x71A13ED8,0x21EDA780,0x945F44BB,0xC3586A0D,0xF733EE8C,0x45CC1DCB]
key = [0xF190A1C3,0x912B6E48,0x17DA4625,0xB7530FC2]

v10 = 0
v8 = 0x34//9 + 6

while ( v8 != 0):
    v10 = (v10 - 1640531527) & 0xffffffff
    v7 = (v10 >> 2) & 3
    i = 0

    v6 = t[i+1]
    t[i] = ((((v6 ^ v10) + (t[8] ^ key[v7 ^ i & 3])) ^ (((4 * v6) ^ (t[8] >> 5)) + ((v6 >> 3) ^ (16 * t[8]))))+t[i]) & 0xffffffff
    i += 1
    while (i < 8):
        v6 = t[i+1]
        t[i] = ((((v6 ^ v10) + (t[i-1] ^ key[v7 ^ i & 3])) ^ (((4 * v6) ^ (t[i-1] >> 5)) + ((v6 >> 3) ^ (16 * t[i-1]))))+t[i]) & 0xffffffff
        i += 1
    t[8] = ((((t[0] ^ v10) + (t[i-1] ^ (key[(v7 ^ i & 3)]))) ^ (((4 * t[0]) ^ (t[i-1] >> 5)) + ((t[0] >> 3) ^ (16 * t[i-1]))))+t[8]) &0xffffffff
    v8 -= 1
```

逆向脚本：

```python
#逆向
t = [0x08822E8B,0x51221DF1,0xF18192E3,0x71A13ED8,0x21EDA780,0x945F44BB,0xC3586A0D,0xF733EE8C,0x45CC1DCB]
key = [0xF190A1C3,0x912B6E48,0x17DA4625,0xB7530FC2]

v10 = 3428989683
v7 = (v10 >> 2) & 3
v8 = 0x34//9 + 6
while ( v8 != 0):
    t[8] = (t[8] - (((t[0] ^ v10) + (t[7] ^ (key[(v7 ^ 8 & 3)]))) ^ (((4 * t[0]) ^ (t[7] >> 5)) + ((t[0] >> 3) ^ (16 * t[7]))))) &0xffffffff
    i = 8
    while (i > 1):
        i -= 1
        t[i] = (t[i] - (((t[i+1] ^ v10) + (t[i-1] ^ key[v7 ^ i & 3])) ^ (((4 * t[i+1]) ^ (t[i-1] >> 5)) + ((t[i+1] >> 3) ^ (16 * t[i-1]))))) & 0xffffffff
    i -= 1
    t[i] = (t[i] - (((t[i+1] ^ v10) + (t[8] ^ key[v7 ^ i & 3])) ^ (((4 * t[i+1]) ^ (t[8] >> 5)) + ((t[i+1] >> 3) ^ (16 * t[8]))))) & 0xffffffff
    v10 = (v10 + 1640531527) & 0xffffffff
    v7 = (v10 >> 2) & 3
    v8 -= 1

import struct

print(struct.pack('<9I', *t).decode())
```

### Final Exam 综合结业考核

```c++
    for ( i = 0; i <= 9; i += 2LL )
      sub_11A9(a1: &dest[i], a2: &unk_2020);
    sub_1276(a1: dest, a2: 40, a3: s1);
```

应该是由两个不同的效验函数

先看sub_1276，貌似是魔改的base64

正向python

```python
key = [0x4A, 0x44, 0x59, 0x71, 0x62, 0x4E, 0x4C, 0x47, 0x65, 0x75, 
  0x69, 0x6A, 0x6E, 0x34, 0x66, 0x33, 0x48, 0x50, 0x67, 0x70, 
  0x41, 0x42, 0x56, 0x72, 0x37, 0x6F, 0x51, 0x53, 0x57, 0x58, 
  0x76, 0x49, 0x31, 0x78, 0x35, 0x5A, 0x32, 0x4F, 0x77, 0x52, 
  0x4B, 0x2F, 0x6D, 0x64, 0x43, 0x30, 0x45, 0x74, 0x79, 0x4D, 
  0x63, 0x55, 0x36, 0x39, 0x6C, 0x54, 0x68, 0x2B, 0x46, 0x7A, 
  0x73, 0x6B, 0x38, 0x61]

a3 = [  0x59, 0x53, 0x5A, 0x2B, 0x5A, 0x41, 0x5A, 0x73, 0x45, 0x2B, 
  0x39, 0x75, 0x78, 0x37, 0x50, 0x68, 0x71, 0x70, 0x4C, 0x77, 
  0x47, 0x49, 0x37, 0x4F, 0x75, 0x64, 0x52, 0x32, 0x6E, 0x49, 
  0x4A, 0x62, 0x42, 0x32, 0x56, 0x2F, 0x5A, 0x4A, 0x72, 0x54, 
  0x68, 0x58, 0x4B, 0x35, 0x2F, 0x77, 0x6C, 0x57, 0x53, 0x39, 
  0x6D, 0x43, 0x42, 0x44, 0x3D, 0x3D]

v16 = 0
i = 0

while i < 40:
    v14 = a1[i]
    if ( i + 1 >= a2 ):
        v3 = 0
    else:
        v3 = a1[i+1]
    v13 = v3

    if ( i + 2 >= a2 ):
        v4 = 0
    else:
        v4 = a1[i+2]
    
    a3[v16] = key[((a1[i] >> 2) + 17) & 0x3F]
    a3[v16 + 1] = key[(((v14 << 4) & 0x30 | (v13 >> 4)) + 17) & 0x3F]
    if ( i + 1 >= a2 ):
        v6 = 61
    else:
        v6 = key[(((v13 << 2) & 0x3C | (v4 >> 6)) + 17) & 0x3F]
    
    a3[v16 + 2] = v6

    if (i + 2 >= a2):
        v8 = 61
    else:
        v8 = key[(v4 + 17) & 0x3F]
    
    a3[v16 + 3] = v8

    v16 += 4
    i += 3
```

逆向：

```python
#逆向

a1 = [0] * 42
key = [0x4A, 0x44, 0x59, 0x71, 0x62, 0x4E, 0x4C, 0x47, 0x65, 0x75, 
  0x69, 0x6A, 0x6E, 0x34, 0x66, 0x33, 0x48, 0x50, 0x67, 0x70, 
  0x41, 0x42, 0x56, 0x72, 0x37, 0x6F, 0x51, 0x53, 0x57, 0x58, 
  0x76, 0x49, 0x31, 0x78, 0x35, 0x5A, 0x32, 0x4F, 0x77, 0x52, 
  0x4B, 0x2F, 0x6D, 0x64, 0x43, 0x30, 0x45, 0x74, 0x79, 0x4D, 
  0x63, 0x55, 0x36, 0x39, 0x6C, 0x54, 0x68, 0x2B, 0x46, 0x7A, 
  0x73, 0x6B, 0x38, 0x61]

a3 = [  0x59, 0x53, 0x5A, 0x2B, 0x5A, 0x41, 0x5A, 0x73, 0x45, 0x2B, 
  0x39, 0x75, 0x78, 0x37, 0x50, 0x68, 0x71, 0x70, 0x4C, 0x77, 
  0x47, 0x49, 0x37, 0x4F, 0x75, 0x64, 0x52, 0x32, 0x6E, 0x49, 
  0x4A, 0x62, 0x42, 0x32, 0x56, 0x2F, 0x5A, 0x4A, 0x72, 0x54, 
  0x68, 0x58, 0x4B, 0x35, 0x2F, 0x77, 0x6C, 0x57, 0x53, 0x39, 
  0x6D, 0x43, 0x42, 0x44, 0x3D, 0x3D]

v16 = 56
i = 42

while i > 0:
    i -= 3
    v16 -= 4 
    v8 = a3[v16 + 3]
    if v8 == 61:
        l_v4 = 0
    else:
        l_v4 = (key.index(v8) - 17)& 0x3F
    v6 = a3[v16 + 2]
    if v6 == 61:
        h_v4 = 0
        l_v13 = 0
    else:
        l_v13 = (((key.index(v6)-17 )&0x3f) & 0x3C) >> 2
        h_v4 =  (((key.index(v6)-17) &0x3f) & 0x03) << 6
    
    h_v13 = (((key.index(a3[v16 + 1]) - 17)& 0x3F)&0x0f) << 4
    l_v14 = (((key.index(a3[v16 + 1]) - 17)& 0x3F)& 0x30) >> 4

    h_v14  = ((key.index(a3[v16]) - 17) & 0x3F) << 2

    v4 = h_v4 | l_v4
    v13 = h_v13 | l_v13
    v14 = h_v14 | l_v14

    
    a1[i + 2] = v4
    a1[i + 1] = v13
    a1[i] = v14

a1 = a1[:40]
```

继续看下一个函数

写出正向脚本并求出v4

```python
for j in range(0,9,2):
    # v6 = a1[j]
    # v5 = a1[j+1]
    v4 = 0

    i = 0
    while i <= 0x1C:
        v4 = (v4 - 1556008596) & 0xFFFFFFFF
        # v6 = (v6 + ((v5 + v4) ^ (16 * v5 + a2[0]) ^ ((v5 >> 5) + a2[1]))) & 0xFFFFFFFF
        # v5 = (v5 + ((v6 + v4) ^ (16 * v6 + a2[2]) ^ ((v6 >> 5) + a2[3]))) & 0xFFFFFFFF
        i += 1

    # a1[j] = v6
    # a1[j+1] = v5
print(v4)
```

```python
#逆向

a1 = [0] * 42
key = [0x4A, 0x44, 0x59, 0x71, 0x62, 0x4E, 0x4C, 0x47, 0x65, 0x75, 
  0x69, 0x6A, 0x6E, 0x34, 0x66, 0x33, 0x48, 0x50, 0x67, 0x70, 
  0x41, 0x42, 0x56, 0x72, 0x37, 0x6F, 0x51, 0x53, 0x57, 0x58, 
  0x76, 0x49, 0x31, 0x78, 0x35, 0x5A, 0x32, 0x4F, 0x77, 0x52, 
  0x4B, 0x2F, 0x6D, 0x64, 0x43, 0x30, 0x45, 0x74, 0x79, 0x4D, 
  0x63, 0x55, 0x36, 0x39, 0x6C, 0x54, 0x68, 0x2B, 0x46, 0x7A, 
  0x73, 0x6B, 0x38, 0x61]

a3 = [  0x59, 0x53, 0x5A, 0x2B, 0x5A, 0x41, 0x5A, 0x73, 0x45, 0x2B, 
  0x39, 0x75, 0x78, 0x37, 0x50, 0x68, 0x71, 0x70, 0x4C, 0x77, 
  0x47, 0x49, 0x37, 0x4F, 0x75, 0x64, 0x52, 0x32, 0x6E, 0x49, 
  0x4A, 0x62, 0x42, 0x32, 0x56, 0x2F, 0x5A, 0x4A, 0x72, 0x54, 
  0x68, 0x58, 0x4B, 0x35, 0x2F, 0x77, 0x6C, 0x57, 0x53, 0x39, 
  0x6D, 0x43, 0x42, 0x44, 0x3D, 0x3D]

v16 = 56
i = 42

while i > 0:
    i -= 3
    v16 -= 4 
    v8 = a3[v16 + 3]
    if v8 == 61:
        l_v4 = 0
    else:
        l_v4 = (key.index(v8) - 17)& 0x3F
    v6 = a3[v16 + 2]
    if v6 == 61:
        h_v4 = 0
        l_v13 = 0
    else:
        l_v13 = (((key.index(v6)-17 )&0x3f) & 0x3C) >> 2
        h_v4 =  (((key.index(v6)-17) &0x3f) & 0x03) << 6
    
    h_v13 = (((key.index(a3[v16 + 1]) - 17)& 0x3F)&0x0f) << 4
    l_v14 = (((key.index(a3[v16 + 1]) - 17)& 0x3F)& 0x30) >> 4

    h_v14  = ((key.index(a3[v16]) - 17) & 0x3F) << 2

    v4 = h_v4 | l_v4
    v13 = h_v13 | l_v13
    v14 = h_v14 | l_v14

    
    a1[i + 2] = v4
    a1[i + 1] = v13
    a1[i] = v14

import struct

a1 = a1[:40]
a1 = list(struct.unpack('<10I', bytes(a1)))

#tea解码：

a2 = [0x586DB2E7, 0x9A41C03F, 0x127BCDE8, 0x0F6A69524]

for j in range(8,-1,-2):
    v6 = a1[j]
    v5 = a1[j+1]
    v4 = 2120390972

    i = 0
    while i <= 0x1C:
        v5 = (v5 - ((v6 + v4) ^ (16 * v6 + a2[2]) ^ ((v6 >> 5) + a2[3]))) & 0xFFFFFFFF
        v6 = (v6 - ((v5 + v4) ^ (16 * v5 + a2[0]) ^ ((v5 >> 5) + a2[1]))) & 0xFFFFFFFF
        v4 = (v4 + 1556008596) & 0xFFFFFFFF
        i += 1

    a1[j] = v6
    a1[j+1] = v5

print(struct.pack('<10I', *a1).decode())
```

flag{trace_layers_then_reverse_order!!!}

### 总结+技巧

#### Python 逆向常用数据转换与位运算

##### 1. Python 字节转换

```python
import struct

# 整数列表 → 字节串
data = bytes([0x66, 0x6c, 0x61, 0x67])

# 字节串 → 整数列表
data = list(b'flag')

# 整数列表 → 字符串
print(bytes(data).decode())

# 字符串 → 整数列表
data = list("flag".encode())

# 十六进制字符串 → 字节列表
data = list(bytes.fromhex("66 6c 61 67"))

# 字节串 → 十六进制字符串
print(bytes(data).hex())

# 根据元素查找列表下标（逆向查表）
index = alphabet.index(value)

# 初始化列表
a = [0] * 256
a = list(range(256))
```

##### 2. struct 小端序打包与拆包

```python
import struct

# 字节列表 → 32位无符号整数列表（每4字节一组）
t = list(struct.unpack('<10I', bytes(data)))  # 40字节 → 10个整数

# 32位无符号整数列表 → 字节串
data = struct.pack('<10I', *t)               # 10个整数 → 40字节

# 自动计算长度
t = list(struct.unpack(f'<{len(data)//4}I', bytes(data)))
data = struct.pack(f'<{len(t)}I', *t)
```

| struct 格式 | IDA 数据类型 | 位宽 | 字节数 |
| --- | --- | ---: | ---: |
| `B` | `db / _BYTE` | 8 | 1 |
| `H` | `dw / _WORD` | 16 | 2 |
| `I` | `dd / _DWORD` | 32 | 4 |
| `Q` | `dq / _QWORD` | 64 | 8 |

- `<`：小端序
- `>`：大端序
- 大写格式符：无符号整数
- 小写格式符：有符号整数（对应 `b / h / i / q`）

##### 3. 位运算掩码（& 裁切）

位编号从右往左，从 0 开始。

掩码中 `1` 表示保留原位，`0` 表示清零。

| 掩码 | 二进制 | 保留范围 | 用途 |
| --- | --- | --- | --- |
| `0x01` | `0000 0001` | bit 0 | 最低 1 位 |
| `0x03` | `0000 0011` | bit 0~1 | 最低 2 位 |
| `0x07` | `0000 0111` | bit 0~2 | 最低 3 位 |
| `0x0F` | `0000 1111` | bit 0~3 | 低 4 位 |
| `0x1F` | `0001 1111` | bit 0~4 | 低 5 位 |
| `0x30` | `0011 0000` | bit 4~5 | 中间 2 位 |
| `0x3C` | `0011 1100` | bit 2~5 | 中间 4 位 |
| `0x3F` | `0011 1111` | bit 0~5 | 低 6 位 |
| `0x7F` | `0111 1111` | bit 0~6 | 低 7 位 |
| `0xC0` | `1100 0000` | bit 6~7 | 高 2 位 |
| `0xF0` | `1111 0000` | bit 4~7 | 高 4 位 |
| `0xFF` | `1111 1111` | bit 0~7 | 低 8 位 |

###### 掩码可视化

```text
位编号        7 6 5 4 3 2 1 0
--------------------------------
& 0x03       · · · · · · ■ ■
& 0x0F       · · · · ■ ■ ■ ■
& 0x30       · · ■ ■ · · · ·
& 0x3C       · · ■ ■ ■ ■ · ·
& 0x3F       · · ■ ■ ■ ■ ■ ■
& 0xC0       ■ ■ · · · · · ·
& 0xF0       ■ ■ ■ ■ · · · ·
& 0xFF       ■ ■ ■ ■ ■ ■ ■ ■

■ 保留原位
· 清零
```

###### 位宽截断（模拟 C 语言无符号整数溢出）

| 掩码 | 保留位宽 | 对应类型 |
| --- | ---: | --- |
| `& 0xFF` | 8 位 | uint8_t |
| `& 0xFFFF` | 16 位 | uint16_t |
| `& 0xFFFFFFFF` | 32 位 | uint32_t |
| `& 0xFFFFFFFFFFFFFFFF` | 64 位 | uint64_t |

##### 4. 位移、拆分与合并

```python
# 提取高低位
low4  = x & 0x0F
high4 = (x & 0xF0) >> 4

low6  = x & 0x3F
high2 = (x & 0xC0) >> 6

# 将高低位重新合并
x = (high4 << 4) | low4
x = (high2 << 6) | low6

# 模拟32位整数加减溢出
x = (x + y) & 0xFFFFFFFF
x = (x - y) & 0xFFFFFFFF

# 逆向带偏移的查表运算
index = (alphabet.index(value) - offset) & 0x3F
```
