---
title: "12-29-刷题手记"
slug: "12-29-shua-ti-shou-ji"
date: 2026-12-29
updated: 2026-12-29
published: true
categories: ["CTF Writeup"]
tags: ["Reverse"]
---

## 4.NewStarCTF 2025 Week3 — Dancing Functions

![alt text](../attachments/upload/image-a4c04505.png)

IDA打开

```c
int __fastcall main(int argc, const char **argv, const char **envp)
{
  int v4; // [rsp+2Ch] [rbp-14h]
  void *Block; // [rsp+30h] [rbp-10h]
  char *Str1; // [rsp+38h] [rbp-8h]

  sub_140002060(a1: argc, a2: argv, a3: envp);
  SetConsoleOutputCP(wCodePageID: 0xFDE9u);
  sub_140003130(Format: "Input your message to encrypt: ");
  Str1 = (char *)malloc(Size: 0x10000u);
  sub_1400030E0(Format: "%s");
  if ( (unsigned int)sub_140001BCD(a1: Str1) != 0 )
  {
    Block = (void *)KeyGen();
    sub_140001C42(a1: Block, a2: Str1);
    v4 = strcmp(Str1, Str2: Str2);
    sub_140003130(Format: "The Chemical form of your encrypted message is: ");
    Dont_Look_At_Me_I_Am_Just_A_Print_Function(a1: Str1);
    if ( v4 != 0 )
      sub_140003130(Format: "Wrong flag!\n");
    else
      sub_140003130(Format: "Right flag!\n");
    free(Block);
  }
  else
  {
    sub_140003130(Format: "Wrong flag format!The input should be in ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0"
                          "123456789!#$%&*+-.<=>?@_{|}~\n");
  }
  free(Block: Str1);
  return 0;
}
```

比较疑惑的是`Block = (void *)KeyGen()`

打开`KeyGen`

```c
.data:0000000140004038 KeyGen          dq offset sub_1400018D2 ; DATA XREF: I_Can_Run_Before_Main+1C↑w
.data:0000000140004038                                         ; I_Can_Run_Before_Main+2C↑w ...
```

查看交叉引用

```c
__int64 I_Can_Run_Before_Main()
{
  __int64 v1; // [rsp+28h] [rbp-8h] BYREF

  if ( IsDebuggerPresent() )
    KeyGen = sub_1400016DD;
  else
    KeyGen = (__int64 (__fastcall *)())byte_1400017DB;
  if ( (unsigned int)pthread_create(a1: &v1, a2: 0, a3: sub_1400019C9, a4: 0) != 0 )
    sub_140002C60(a1: 1);
  return pthread_detach(a1: v1);
}
```

发现是反调试

正常运行会走else分支，即KeyGen会是这一坨数组

![alt text](../attachments/upload/image-1-d2057013.png)

但是我们并不知道KeyGen的范围

在`sub_140001C42(a1: Block, a2: Str1)`中

`v11 = strlen(Str: a1);`会查看长度

尝试动调拿到Block的值

在反调试打断点

`.text:0000000140001AAF                 call    rax ; __imp_IsDebuggerPresent ; KERNEL32`

`ctrl + G` `:$1AAF`

![alt text](../attachments/upload/image-2-e98b85f6.png)

![alt text](../attachments/upload/image-3-853bcd94.png)

步过然后把RAX改为0

![alt text](../attachments/upload/image-4-6fe625f1.png)

打断点`.text:0000000140001C67                 mov     [rbp+10h+var_2C], eax`

随便输个flag让程序继续进行

然后我们拿到了Block的值

![alt text](../attachments/upload/image-5-83fadf4a.png)

`"ep>nqEIqMA?3H%z"`

分析

```c
__int64 __fastcall sub_140001C42(const char *a1, const char *a2)
{
  void *v2; // rsp
  __int64 result; // rax
  char v4; // [rsp+20h] [rbp-40h] BYREF
  char v5; // [rsp+26h] [rbp-3Ah]
  char v6; // [rsp+27h] [rbp-39h]
  char *v7; // [rsp+28h] [rbp-38h]
  int v9; // [rsp+3Ch] [rbp-24h]
  unsigned int v10; // [rsp+40h] [rbp-20h]
  int v11; // [rsp+44h] [rbp-1Ch]
  unsigned int k; // [rsp+48h] [rbp-18h]
  int v13; // [rsp+4Ch] [rbp-14h]
  int v14; // [rsp+50h] [rbp-10h]
  int j; // [rsp+54h] [rbp-Ch]
  unsigned __int8 v16; // [rsp+5Bh] [rbp-5h]
  int i; // [rsp+5Ch] [rbp-4h]

  v11 = strlen(Str: a1);
  v10 = strlen(Str: a2);
  sub_140001B15(a1: a2, a2: v10);
  v9 = strlen(Str: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&*+-.<=>?@_{|}~");
  v2 = alloca(sub_140003080());
  v7 = &v4;
  for ( i = 0; i < v9; ++i )
    v7[i] = 80 - i;
  v16 = 0;
  for ( j = 0; j < v9; ++j )
  {
    v16 = (v16 + (unsigned __int8)v7[j] + (unsigned int)(unsigned __int8)a1[j % v11]) % (__int64)v9;
    v5 = v7[j];
    v7[j] = v7[v16];
    v7[v16] = v5;
  }
  v14 = 0;
  v13 = 0;
  for ( k = 0; ; ++k )
  {
    result = k;
    if ( (int)k >= (int)v10 )
      break;
    v14 = (v13 ^ v14) % v9;
    v13 = (v13 + (unsigned __int8)v7[v14]) % v9;
    v6 = v7[v14];
    v7[v14] = v7[v13];
    v7[v13] = v6;
    a2[k] = Str[((unsigned __int8)a2[k] + (unsigned int)(unsigned __int8)v7[(unsigned __int8)(v7[v14] ^ v7[v13]) % v9])
              % (__int64)v9];
  }
  return result;
}
```

最终的a2有了`.sBtQ=0JEhC#sbw=Q-Y*3h-PGpcvZ9SbU+9F5tH96e>-5hMF`

Str也有`ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$`

a1也有

反推原a2

```python
a1 = list(b"ep>nqEIqMA?3H%z")
a2 = list(b".sBtQ=0JEhC#sbw=Q-Y*3h-PGpcvZ9SbU+9F5tH96e>-5hMF")
Str = list(b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&*+-.<=>?@_{|}~')
v9 = 81
v11 = 15
v10 = 48
v7 = [0] * v9
for i in range(v9):
    v7[i] = 80 - i
v16 = 0
for j in range(v9):
    v16 = (v16 + (v7[j]&0xff) + (a1[j % v11]&0xff)) % v9
    v5 = v7[j]
    v7[j] = v7[v16]
    v7[v16] = v5
v14 = 0
v13 = 0
k = 0
while True:
    result = k
    if ( k >= v10 ):
        break
    v14 = (v13 ^ v14) % v9
    v13 = (v13 + (v7[v14]&0xff)) % v9
    v6 = v7[v14]
    v7[v14] = v7[v13]
    v7[v13] = v6
    ks = v7[(v7[v14] ^ v7[v13]) % v9]
    a2[k] = Str[((Str.index(a2[k]) - ks) % v9)&0xff]

    k += 1

print(bytes(a2).decode())
```

`flag{D4nc1Ng_K3yG3N_fUnct10n5_wItH_r4nD_4Nd_5Mc}`

