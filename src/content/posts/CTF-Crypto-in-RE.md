---
title: "CTF Crypto-in-RE 硬逆手记：Base64 / RC4 / TEA"
slug: "CTF-Crypto-in-RE"
date: 2026-12-7
updated: 2026-12-7
published: true
categories: ["逆向工程"]
tags: ["reverse","Crypto"]
---

## CTF Crypto-in-RE 硬逆手记：Base64 / RC4 / TEA

> 发布于 2026-12-7 10:22:58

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
