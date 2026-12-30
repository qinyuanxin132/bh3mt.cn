---
title: "12-30-刷题手记"
slug: "12-30-shua-ti-shou-ji.md"
date: 2026-12-30
updated: 2026-12-30
published: true
categories: ["CTF Writeup"]
tags: ["Reverse"]
---

> 发布于 2026-12-30 18:22:58

## NewStarCTF 2025 — Week 3 尤皮·埃克斯历险记（2）（upx-adventure-2）

windows PE解壳思路

`https://pass.bh3mt.cn/posts/windows-upx-t.md/`

DIE打开

![alt text](../attachments/upload/image-9c379764.png)

尝试标准UPX解壳

```cmd
                       Ultimate Packer for eXecutables
                          Copyright (C) 1996 - 2026
UPX 5.3.1       Markus Oberhumer, Laszlo Molnar & John Reiser   Nov 26th 2026

        File size         Ratio      Format      Name
   --------------------   ------   -----------   -----------
upx: C:\Users\qinyu\OneDrive\Desktop\尤皮·埃克斯历险记（2）.exe:  CantUnpackException: file is possibly modified/hacked/
protected; take care!

Unpacked 0 files.
```

失败了，我们开始手动解壳

### 解壳

先按一次F9确认停到入口

![alt text](../attachments/upload/image-1-a35ab8e3.png)

观察左下角，没到

再按一次

![alt text](../attachments/upload/image-2-a099ad05.png)

到了

观察内存布局

![alt text](../attachments/upload/image-3-af3cc5ff.png)

现在的RIP所在的节就是壳节

而目标节一般大很多并且一般在壳节前面

所以我们判断 `HOMO` 是目标节

在目标节打断点

![alt text](../attachments/upload/image-9-aa10f1fe.png)

f9

![alt text](../attachments/upload/image-10-662d726a.png)

根据栈顶地址，返回地址仍然落在壳节内

`ctrl + f9` 执行到ret

`f8`步过

果然，又到壳里了

![alt text](../attachments/upload/image-11-c546c8f6.png)

打断点再来一遍

![alt text](../attachments/upload/image-12-bb34aa5f.png)

![alt text](../attachments/upload/image-13-bbcce544.png)

终于到了

ctrl保存

确认右下角 OEP 自动填入的正是当前 RIP

点 Dump

![alt text](../attachments/upload/image-14-28c3aacd.png)

然后点

![alt text](../attachments/upload/image-15-deba0407.png)

和

![alt text](../attachments/upload/image-16-f971b305.png)

发现有红x

![alt text](../attachments/upload/image-17-fc0dc0ff.png)

点 Show Invalid 后右键 Delete thunk 删除

![alt text](../attachments/upload/image-18-5c866a68.png)

![alt text](../attachments/upload/image-19-a8c92450.png)

点Fix Dump，选中刚刚保存的dump

![alt text](../attachments/upload/image-20-e86e6ea7.png)

成功

IDA打开

### 静态分析

函数名字都被打掉了，我们找字符串

![alt text](../attachments/upload/image-21-99498f04.png)

找交叉引用

这就是main函数了

```c
__int64 sub_7FF6BBFE1DD0()
{
  char Str[56]; // [rsp+20h] [rbp-50h] BYREF
  void *Block; // [rsp+58h] [rbp-18h]
  size_t Size; // [rsp+60h] [rbp-10h]
  int i; // [rsp+6Ch] [rbp-4h]

  sub_7FF6BBFE1FB0();
  sub_7FF6BBFE3070(Format: aInputYourFlag);
  sub_7FF6BBFE3020(Format: Format);
  if ( j_strlen(Str) != 48 )
  {
    j_puts(Buffer: Buffer);
    sub_7FF6BBFE2BA0(a1: 0);
  }
  Size = j_strlen(Str);
  Block = j_malloc(Size);
  j__o_memset(a1: Block, a2: 0, a3: Size);
  sub_7FF6BBFE17CC(a1: Str, a2: Size, a3: Block);
  for ( i = 0; i <= 47; ++i )
  {
    if ( *((_BYTE *)Block + i) != *((_BYTE *)qword_7FF6BBFE5140 + i) )
    {
      j_puts(Buffer: aWrongFlag);
      sub_7FF6BBFE2BA0(a1: 0);
    }
  }
  j_puts(Buffer: aRightFlag);
  j_free(Block);
  return 0;
}
```

加密函数应该是`sub_7FF6BBFE17CC`

```c
void __fastcall sub_7FF6BBFE17CC(__int64 a1, unsigned __int64 a2, __int64 a3)
{
  int v3; // ebx
  unsigned int v4; // eax
  int v5; // ebx
  int *v6; // rax
  int v7; // edx
  _DWORD v8[76]; // [rsp+20h] [rbp-60h] BYREF
  size_t v9; // [rsp+150h] [rbp+D0h]
  size_t v10; // [rsp+158h] [rbp+D8h]
  size_t v11; // [rsp+160h] [rbp+E0h]
  void *v12; // [rsp+168h] [rbp+E8h]
  void *Block; // [rsp+170h] [rbp+F0h]
  size_t v14; // [rsp+178h] [rbp+F8h]
  size_t Count; // [rsp+180h] [rbp+100h]
  size_t mm; // [rsp+188h] [rbp+108h]
  int kk; // [rsp+194h] [rbp+114h]
  size_t jj; // [rsp+198h] [rbp+118h]
  int ii; // [rsp+1A4h] [rbp+124h]
  int n; // [rsp+1A8h] [rbp+128h]
  int m; // [rsp+1ACh] [rbp+12Ch]
  size_t k; // [rsp+1B0h] [rbp+130h]
  int j; // [rsp+1BCh] [rbp+13Ch]
  unsigned __int64 v24; // [rsp+1C0h] [rbp+140h]
  size_t i; // [rsp+1C8h] [rbp+148h]

  Count = (a2 + 3) >> 2;
  v14 = (Count + 2) / 3;
  Block = j_malloc(Size: 4 * Count);
  v12 = j_calloc(Count, Size: 4u);
  for ( i = 0; i < Count; ++i )
  {
    *((_DWORD *)Block + i) = 0;
    if ( a2 >= 4 * (i + 1) )
      v24 = 4;
    else
      v24 = a2 - 4 * i;
    for ( j = 0; j < v24; ++j )
      *((_DWORD *)Block + i) |= *(unsigned __int8 *)(j + 4 * i + a1) << (8 * j);
  }
  for ( k = 0; k < v14; ++k )
  {
    j__o_memset(a1: v8, a2: 0, a3: 300);
    for ( m = 0; m <= 2; ++m )
    {
      v9 = 3 * k + m;
      if ( v9 >= Count )
        v8[m] = 0;
      else
        v8[m] = *((_DWORD *)Block + v9);
    }
    for ( n = 0; n <= 71; ++n )
    {
      v3 = v8[n];
      v4 = v3 ^ sub_7FF6BBFE1450(a1: (unsigned int)(v8[n + 2] ^ v8[n + 1]) ^ *((_DWORD *)qword_7FF6BBFE5000 + n));
      v5 = n + 3;
      v8[v5] = sub_7FF6BBFE1450(a1: v4);
    }
    for ( ii = 0; ii <= 2; ++ii )
    {
      v10 = 3 * k + ii;
      if ( v10 < Count )
        *((_DWORD *)v12 + v10) = v8[ii + 72];
    }
  }
  for ( jj = 0; jj < v14; ++jj )
  {
    for ( kk = 0; kk <= 2; ++kk )
    {
      v11 = 3 * jj + kk;
      if ( v11 >= Count )
        break;
      v6 = (int *)((char *)v12 + 4 * v11);
      if ( jj != 0 )
        v7 = *v6 ^ *((_DWORD *)v12 + v11 - 3);
      else
        v7 = *v6 ^ *((_DWORD *)sub_7FF6BBFE5120 + kk);
      *v6 = v7;
    }
  }
  for ( mm = 0; mm < Count; ++mm )
  {
    *(_WORD *)(4 * mm + a3) = *((_DWORD *)v12 + mm);
    *(_BYTE *)(4 * mm + 2 + a3) = BYTE2(*((_DWORD *)v12 + mm));
    *(_BYTE *)(4 * mm + 3 + a3) = HIBYTE(*((_DWORD *)v12 + mm));
  }
  j_free(Block);
  j_free(Block: v12);
}
```

#### 过于混乱，先尝试python写正向理解

```python
def sub_7FF792E31450(a1):
    a1 &= 0xFFFFFFFF
    v2 = 603658669
    while v2 != -1835366127:
        match v2:
            case -187717688:
                a1 -= 1886114759
                v2 = -1469481454
            case -759506153:
                v2 = -1835366127
            case -815798305:
                a1 -= 1020965622
                v2 = -1415620839
            case -849861613:
                a1 += 759745135
                v2 = -815798305
            case -1075847271:
                a1 -= 487836449
                v2 = 459874289
            case -1415620839:
                a1 += 1171837779
                v2 = -1075847271
            case -1469481454:
                a1 -= 1008740535
                v2 = 2115108864
            case -1756392047:
                a1 -= 1645591540
                v2 = -849861613
            case -1888773086:
                a1 ^= 0x1756F5FD
                v2 = -187717688
            case 2115108864:
                a1 += 977397887
                v2 = -759506153
            case 1601918207:
                a1 -= 451012892
                v2 = 177990911
            case 1182471351:
                a1 -= 927205391
                v2 = 1601918207
            case 1073315825:
                a1 -= 1030555907
                v2 = -1888773086
            case 603658669:
                a1 += 1071031968
                v2 = 86236952
            case 459874289:
                a1 += 717238452
                v2 = 1073315825
            case 177990911:
                a1 -= 1460128592
                v2 = 347638
            case 86236952:
                a1 ^= 0xFD714A3E
                v2 = 1182471351
            case 67638:
                a1 += 1979752636
                v2 = -1756392047
            case _:
                a1 += 45479597
                v2 = 67638
        a1 &= 0xFFFFFFFF
    return a1

tt = [  0x67, 0xFC, 0x44, 0xD3, 0xB7, 0xBD, 0x10, 0x22, 0x00, 0x9C, 
  0xBB, 0x76, 0xDE, 0xB5, 0xF1, 0x53, 0x7F, 0x97, 0x1A, 0x82, 
  0x73, 0x16, 0xB0, 0xF5, 0x27, 0x66, 0x40, 0x2A, 0x3C, 0x49, 
  0x5F, 0x93, 0xC1, 0x47, 0x83, 0xB9, 0x4A, 0x27, 0xAD, 0xE1, 
  0xCE, 0x39, 0x8B, 0xF6, 0x09, 0x71, 0xB7, 0xBC, 0xAF, 0x07, 
  0x82, 0xAE, 0x5A, 0x2F, 0xF5, 0x54, 0xB7, 0xAC, 0x87, 0x24, 
  0xBD, 0x52, 0xAA, 0x2B, 0x9F, 0x5B, 0xA4, 0xD7, 0xC7, 0x82, 
  0x3D, 0xB9, 0x41, 0xF0, 0xFB, 0x77, 0x0C, 0x53, 0x47, 0x17, 
  0xEE, 0x3D, 0xA6, 0x7E, 0x43, 0x03, 0xAD, 0x8B, 0xD3, 0x2B, 
  0x82, 0x38, 0x9D, 0x9E, 0x6B, 0x80, 0xCF, 0x25, 0x25, 0x24, 
  0xBE, 0x96, 0x5D, 0x1F, 0x54, 0x45, 0xDB, 0x1A, 0xD0, 0x28, 
  0xB6, 0x47, 0x58, 0xA3, 0xC9, 0x77, 0x13, 0xD9, 0x43, 0x3C, 
  0xD3, 0x65, 0x11, 0x71, 0x6E, 0xEA, 0xFD, 0x1A, 0x26, 0x6F, 
  0xEF, 0x57, 0x7E, 0xB3, 0xCD, 0x75, 0xDE, 0x80, 0x86, 0xF0, 
  0x62, 0xD5, 0xAA, 0x7E, 0x43, 0x92, 0xBA, 0x7A, 0x20, 0x33, 
  0xAF, 0x45, 0xB2, 0x16, 0xF8, 0xF7, 0xD1, 0xC8, 0xD5, 0x3D, 
  0xF6, 0x51, 0x82, 0x6D, 0xD0, 0xE5, 0x06, 0x76, 0x31, 0xED, 
  0xDC, 0x38, 0x0B, 0x26, 0xA1, 0x7F, 0x02, 0xF2, 0xEF, 0xBA, 
  0x1D, 0x5E, 0xD8, 0xD9, 0x00, 0x37, 0x58, 0x5E, 0x5F, 0xCC, 
  0xDF, 0x35, 0xBB, 0x9A, 0x68, 0x1B, 0x67, 0xBB, 0x2B, 0x1B, 
  0x75, 0x63, 0x50, 0xCF, 0x68, 0x42, 0x3D, 0x3A, 0x1B, 0x14, 
  0xA5, 0x46, 0x6C, 0x13, 0xE3, 0x7F, 0x72, 0xF6, 0x86, 0x3E, 
  0xEE, 0x8E, 0x0B, 0x8A, 0xD7, 0x7C, 0xD8, 0x33, 0xA9, 0x0E, 
  0xA5, 0xD4, 0xDD, 0xFC, 0x7A, 0xC7, 0x4D, 0xD7, 0xC0, 0xCD, 
  0xBC, 0xF0, 0xB6, 0xE0, 0xC7, 0xE9, 0xC0, 0x66, 0x11, 0xB8, 
  0x94, 0xD4, 0x81, 0x8A, 0x1D, 0x9D, 0xB6, 0x00, 0x7C, 0x14, 
  0xE4, 0xC3, 0x60, 0xDF, 0xF8, 0x12, 0xA1, 0x5F, 0x9A, 0x22, 
  0x86, 0x71, 0x37, 0xDC, 0xDC, 0x7F, 0x6B, 0xFE, 0x35, 0x14, 
  0xA5, 0x12, 0x71, 0xF9, 0x6C, 0x30, 0x79, 0xEA]
tv = [0]*72
a1 = [0]*48
for i in range(72):
    tv[i] = tt[i*4]|tt[i*4+1]<<8|tt[i*4+2]<<16|tt[i*4+3]<<24
dword_7FF792E35120 = [0xBE87E8B2,0x88E9F392,0x16FB40C3]

#flag给了Str
#Str长度是48
#Block拿到一块空空间并清零

#以下是sub_7FF792E317CC函数，a1是flag（要求的），a2是长度，a3是Block地址
a2 = 48
Count = (a2 + 3) >> 2
v14 = (Count + 2) // 3
Block = [0] * (4 * Count)
v12 = [0] * (4 * Count)
for i in range(Count):
    Block[i] = 0
    if  (a2 >= 4 * (i + 1)):
        v24 = 4
    else:
        v24 = a2 - 4 * i
    for j in range(v24):
        Block[i] = Block[i] | (a1[j + 4 * i] << (8 * j))


for k in range(v14):
    v8 = [0] * 75
    for m in range(3):
        v9 = 3 * k + m
        if ( v9 >= Count ):
            v8[m] = 0
        else:
            v8[m] = Block[v9]

    for n in range(72):
        v3 = v8[n]
        aa = (v8[n + 2] ^ v8[n + 1]) ^ tv[n]
        v4 = v3 ^ sub_7FF792E31450(aa)
        v5 = n + 3
        v8[v5] = sub_7FF792E31450(v4)
    for ii in range(3):
        v10 = 3 * k + ii
        if (v10 < Count):
            v12[v10] = v8[ii+72]

for jj in range(v14):
    for kk in range(3):
        v11 = 3 * jj + kk
        if v11 >= Count:
            break
        if jj != 0:
            v7 = v12[v11] ^ v12[v11-3]
        else:
            v7 = v12[v11] ^ dword_7FF792E35120[kk]
        v12[v11] = v7


for mm in range(Count):
    Block[4*mm] = (v12[mm])&0xff
    Block[4*mm+1] =  ((v12[mm])&0xff00) >> 8
    Block[4*mm+2] =  ((v12[mm])&0xff0000) >> 16
    Block[4*mm+3] =  ((v12[mm])&0xff000000) >> 24

#最后我们知道的是Block

byte_7FF792E35140 = [  0xC7, 0xC9, 0x4C, 0x95, 0x6F, 0xBF, 0xC9, 0xF4, 0xC4, 0x86, 
  0xA4, 0x20, 0x57, 0x55, 0x6B, 0xE2, 0xEA, 0xDC, 0xB7, 0x3F, 
  0x9C, 0x42, 0x1E, 0xE1, 0x72, 0x82, 0x0D, 0x93, 0xB3, 0xF9, 
  0xD0, 0x35, 0x93, 0x70, 0xFF, 0x44, 0x72, 0x61, 0x55, 0xF8, 
  0xEC, 0xDA, 0xFB, 0x6E, 0xA8, 0xA6, 0xCB, 0x9E]
```

#### python逆向脚本

```python
Block =[0xC7, 0xC9, 0x4C, 0x95, 0x6F, 0xBF, 0xC9, 0xF4, 0xC4, 0x86, 
  0xA4, 0x20, 0x57, 0x55, 0x6B, 0xE2, 0xEA, 0xDC, 0xB7, 0x3F, 
  0x9C, 0x42, 0x1E, 0xE1, 0x72, 0x82, 0x0D, 0x93, 0xB3, 0xF9, 
  0xD0, 0x35, 0x93, 0x70, 0xFF, 0x44, 0x72, 0x61, 0x55, 0xF8, 
  0xEC, 0xDA, 0xFB, 0x6E, 0xA8, 0xA6, 0xCB, 0x9E]
dword_7FF792E35120 = [0xBE87E8B2,0x88E9F392,0x16FB40C3]
tt = [  0x67, 0xFC, 0x44, 0xD3, 0xB7, 0xBD, 0x10, 0x22, 0x00, 0x9C, 
  0xBB, 0x76, 0xDE, 0xB5, 0xF1, 0x53, 0x7F, 0x97, 0x1A, 0x82, 
  0x73, 0x16, 0xB0, 0xF5, 0x27, 0x66, 0x40, 0x2A, 0x3C, 0x49, 
  0x5F, 0x93, 0xC1, 0x47, 0x83, 0xB9, 0x4A, 0x27, 0xAD, 0xE1, 
  0xCE, 0x39, 0x8B, 0xF6, 0x09, 0x71, 0xB7, 0xBC, 0xAF, 0x07, 
  0x82, 0xAE, 0x5A, 0x2F, 0xF5, 0x54, 0xB7, 0xAC, 0x87, 0x24, 
  0xBD, 0x52, 0xAA, 0x2B, 0x9F, 0x5B, 0xA4, 0xD7, 0xC7, 0x82, 
  0x3D, 0xB9, 0x41, 0xF0, 0xFB, 0x77, 0x0C, 0x53, 0x47, 0x17, 
  0xEE, 0x3D, 0xA6, 0x7E, 0x43, 0x03, 0xAD, 0x8B, 0xD3, 0x2B, 
  0x82, 0x38, 0x9D, 0x9E, 0x6B, 0x80, 0xCF, 0x25, 0x25, 0x24, 
  0xBE, 0x96, 0x5D, 0x1F, 0x54, 0x45, 0xDB, 0x1A, 0xD0, 0x28, 
  0xB6, 0x47, 0x58, 0xA3, 0xC9, 0x77, 0x13, 0xD9, 0x43, 0x3C, 
  0xD3, 0x65, 0x11, 0x71, 0x6E, 0xEA, 0xFD, 0x1A, 0x26, 0x6F, 
  0xEF, 0x57, 0x7E, 0xB3, 0xCD, 0x75, 0xDE, 0x80, 0x86, 0xF0, 
  0x62, 0xD5, 0xAA, 0x7E, 0x43, 0x92, 0xBA, 0x7A, 0x20, 0x33, 
  0xAF, 0x45, 0xB2, 0x16, 0xF8, 0xF7, 0xD1, 0xC8, 0xD5, 0x3D, 
  0xF6, 0x51, 0x82, 0x6D, 0xD0, 0xE5, 0x06, 0x76, 0x31, 0xED, 
  0xDC, 0x38, 0x0B, 0x26, 0xA1, 0x7F, 0x02, 0xF2, 0xEF, 0xBA, 
  0x1D, 0x5E, 0xD8, 0xD9, 0x00, 0x37, 0x58, 0x5E, 0x5F, 0xCC, 
  0xDF, 0x35, 0xBB, 0x9A, 0x68, 0x1B, 0x67, 0xBB, 0x2B, 0x1B, 
  0x75, 0x63, 0x50, 0xCF, 0x68, 0x42, 0x3D, 0x3A, 0x1B, 0x14, 
  0xA5, 0x46, 0x6C, 0x13, 0xE3, 0x7F, 0x72, 0xF6, 0x86, 0x3E, 
  0xEE, 0x8E, 0x0B, 0x8A, 0xD7, 0x7C, 0xD8, 0x33, 0xA9, 0x0E, 
  0xA5, 0xD4, 0xDD, 0xFC, 0x7A, 0xC7, 0x4D, 0xD7, 0xC0, 0xCD, 
  0xBC, 0xF0, 0xB6, 0xE0, 0xC7, 0xE9, 0xC0, 0x66, 0x11, 0xB8, 
  0x94, 0xD4, 0x81, 0x8A, 0x1D, 0x9D, 0xB6, 0x00, 0x7C, 0x14, 
  0xE4, 0xC3, 0x60, 0xDF, 0xF8, 0x12, 0xA1, 0x5F, 0x9A, 0x22, 
  0x86, 0x71, 0x37, 0xDC, 0xDC, 0x7F, 0x6B, 0xFE, 0x35, 0x14, 
  0xA5, 0x12, 0x71, 0xF9, 0x6C, 0x30, 0x79, 0xEA]
tv = [0]*72
for i in range(72):
    tv[i] = tt[i*4]|tt[i*4+1]<<8|tt[i*4+2]<<16|tt[i*4+3]<<24

def sub_7FF792E31450(a1):
    a1 &= 0xFFFFFFFF
    v2 = 603658669
    while v2 != -1835366127:
        match v2:
            case -187717688:
                a1 -= 1886114759
                v2 = -1469481454
            case -759506153:
                v2 = -1835366127
            case -815798305:
                a1 -= 1020965622
                v2 = -1415620839
            case -849861613:
                a1 += 759745135
                v2 = -815798305
            case -1075847271:
                a1 -= 487836449
                v2 = 459874289
            case -1415620839:
                a1 += 1171837779
                v2 = -1075847271
            case -1469481454:
                a1 -= 1008740535
                v2 = 2115108864
            case -1756392047:
                a1 -= 1645591540
                v2 = -849861613
            case -1888773086:
                a1 ^= 0x1756F5FD
                v2 = -187717688
            case 2115108864:
                a1 += 977397887
                v2 = -759506153
            case 1601918207:
                a1 -= 451012892
                v2 = 177990911
            case 1182471351:
                a1 -= 927205391
                v2 = 1601918207
            case 1073315825:
                a1 -= 1030555907
                v2 = -1888773086
            case 603658669:
                a1 += 1071031968
                v2 = 86236952
            case 459874289:
                a1 += 717238452
                v2 = 1073315825
            case 177990911:
                a1 -= 1460128592
                v2 = 347638
            case 86236952:
                a1 ^= 0xFD714A3E
                v2 = 1182471351
            case 67638:
                a1 += 1979752636
                v2 = -1756392047
            case _:
                a1 += 45479597
                v2 = 67638
        a1 &= 0xFFFFFFFF
    return a1

from z3 import *

def T_inv(target):
    x = BitVec('x', 32)
    s = Solver()
    s.add(sub_7FF792E31450(x) == target)
    s.check()
    return s.model()[x].as_long()

a2 = 48
Count = (a2 + 3) >> 2
v14 = (Count + 2) // 3
v12 = [0] * Count
for mm in range(Count-1,-1,-1):
    (v12[mm]) = Block[4*mm]| (Block[4*mm+1] << 8)| Block[4*mm+2] << 16| Block[4*mm+3] << 24

for jj in range(v14-1,-1,-1):
    for kk in range(3-1,-1,-1):
        v11 = 3 * jj + kk
        if v11 >= Count:
            break
        v7 = v12[v11]
        if jj != 0:
            v12[v11] = v7 ^ v12[v11-3]
        else:
            v12[v11] =  v7 ^ dword_7FF792E35120[kk]

for k in range(v14-1,-1,-1):
    v8 = [0] * 75
    for ii in range(2,-1,-1):
        v10 = 3 * k + ii
        if (v10 < Count):
            v8[ii+72] = v12[v10]
    for n in range(71,-1,-1):
        v5 = n + 3
        v4 = T_inv(v8[v5])
        aa = (v8[n + 2] ^ v8[n + 1]) ^ tv[n]
        v3 = v4 ^ sub_7FF792E31450(aa)
        v8[n] = v3
    for m in range(2,-1,-1):
        v9 = 3 * k + m
        if ( v9 >= Count ):
            None
        else:
            Block[v9] = v8[m]

a1 = [0] * 48
for i in range(Count-1,-1,-1):
    if  (a2 >= 4 * (i + 1)):
        v24 = 4
    else:
        v24 = a2 - 4 * i
    for j in range(4):
        a1[j + 4 * i] = (Block[i] >> (8 * j)) & 0xff
print(bytes(a1).decode())
```

拿到flag

`flag{CoN7r0l_F10w_F14t73n1nG_C4N_b3_c0NfU5iNg!!}`
