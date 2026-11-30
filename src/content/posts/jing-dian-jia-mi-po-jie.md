---
title: "经典加密破解 -- Base 64"
slug: "jing-dian-jia-mi-po-jie"
date: 2026-11-27
updated: 2026-11-27
published: true
categories: ["逆向工程"]
tags: ["Base64","RC4","TEA/XTEA"]
---

## Base 64

### base 64 正向

平时 1 个字节是 8 bit，很多二进制字节是不可见字符。

Base64 准备了一张 64 个可见字符的码表（下标 0 ~ 63），刚好用 6 bit 表示一个下标

因为 8 和 6 的最小公倍数是 24，Base64 的核心动作就一句话： 每次拿 3 个字节（24 bit），重新按每 6 bit 切成 4 份，拿这 4 个数去码表里查字符，变成 4 个可见字符。

#### 例

手算一个例子：把 "ABC" 编码成 Base64

先写出 3 个字节的 8 位二进制，拼成一串 24 bit：

'A' = 65 = 01000001
'B' = 66 = 01000010
'C' = 67 = 01000011

合起来：01000001 01000010 01000011

现在每 6 位切一刀，得到 4 个 6-bit 数（v0 ~ v3）：

010000 = 16 → 查标准表（A-Z 是 0~25）table[16] = 'Q'
010100 = 20 → table[20] = 'U'
001001 = 9 → table[9] = 'J'
000011 = 3 → table[3] = 'D'

所以 "ABC" 编码后就是 "QUJD"。

### IDA中的特征

IDA 里全是 >> 2、<< 4、& 0x3F

C 语言不能直接拿剪刀剪二进制字符串，只能用位运算把上面那 4 个 6-bit 抠出来（假设当前 3 字节是 b0, b1, b2）：

v0 = b0 >> 2（取 b0 高 6 位）
v1 = ((b0 & 3) << 4) | (b1 >> 4)（b0 剩下的低 2 位 + b1 的高 4 位）
v2 = ((b1 & 0x0f) << 2) | (b2 >> 6)（b1 剩下的低 4 位 + b2 的高 2 位）
v3 = b2 & 0x3f（b2 剩下的低 6 位）

这就是你在 IDA 里认出 Base64 的铁证：看到 >> 2、<< 4 | >> 4、<< 2 | >> 6、& 0x3f + 查一个 64 字节表，100% 是 Base64。

末尾不够 3 字节怎么办？（填充符）

如果最后只剩 2 字节（16 bit）：能凑出 3 个 6-bit 字符（第 3 个低位补 0），第 4 位空着，就填 1 个 '='。

如果最后只剩 1 字节（8 bit）：能凑出 2 个 6-bit 字符，后 2 位空着，就填 2 个 '='。

### chall1

打开IDA 

找到base64加密的函数

```c++
__int64 __fastcall sub_11A9(__int64 a1, unsigned __int64 a2, __int64 a3)
{
  __int64 v5; // rdx
  unsigned __int64 v6; // rcx
  unsigned __int64 v7; // r11
  unsigned __int8 v8; // bl
  unsigned __int8 v9; // r8
  unsigned __int64 v10; // r9
  unsigned __int8 v11; // al
  char v12; // al
  char v13; // al

  if ( a2 != 0 )
  {
    v5 = 0;
    v6 = 0;
    do
    {
      v10 = v6 + 1;
      v11 = *(_BYTE *)(a1 + v6);
      if ( v6 + 1 >= a2 )
      {
        v7 = ++v6;
        v8 = 0;
        v9 = 0;
      }
      else
      {
        v7 = v6 + 2;
        v8 = *(_BYTE *)(a1 + v6 + 1);
        if ( v6 + 2 >= a2 )
        {
          v6 += 2LL;
          v9 = 0;
        }
        else
        {
          v6 += 3LL;
          v9 = *(_BYTE *)(a1 + v7);
        }
      }
      *(_BYTE *)(a3 + v5) = aQwertyuiopasdf[(v11 >> 2) ^ 0x13];
      *(_BYTE *)(a3 + v5 + 1) = aQwertyuiopasdf[((v8 >> 4) | (16 * v11) & 0x30) ^ 0x13];
      v12 = 33;
      if ( v10 < a2 )
        v12 = aQwertyuiopasdf[((v9 >> 6) | (4 * v8) & 0x3C) ^ 0x13];
      *(_BYTE *)(a3 + v5 + 2) = v12;
      v13 = 33;
      if ( v7 < a2 )
        v13 = aQwertyuiopasdf[v9 & 0x3F ^ 0x13LL];
      v5 += 4;
      *(_BYTE *)(a3 + v5 - 1) = v13;
    }
    while ( v6 < a2 );
  }
  else
  {
    v5 = 0;
  }
  *(_BYTE *)(a3 + v5) = 0;
  return v5;
}
```

#### 魔改1

`*(_BYTE *)(a3 + v5) = aQwertyuiopasdf[(v11 >> 2) ^ 0x13];`

`*(_BYTE *)(a3 + v5 + 1) = aQwertyuiopasdf[((v8 >> 4) | (16 * v11) & 0x30) ^ 0x13];`

`v12 = aQwertyuiopasdf[((v9 >> 6) | (4 * v8) & 0x3C) ^ 0x13];`

我们发现在把6位数转到对应的码表过程中多了异或这一步

编码顺序：算 6-bit 数 v → 异或常量 → 查码表 tbl[...] 得到密文字符

解码顺序：拿密文字符先反查码表 idx = tbl.index(ch) → 再异或同一个常量还原 v → 4 个 6-bit 拼回 3 字节

#### 魔改2

标注替代用的=被改成了!

base64标准解密模板

`v12 = '!';`

`v13 = '!';`

#### 魔改3

`QWERTYUIOPASDFGHJKLZXCVBNMqwertyuiopasdfghjklzxcvbnm0123456789+/`

#### 写脚本

```python
STD_TABLE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

def b64_decode(cipher: str) -> bytes:
    res = bytearray()
    # 每次取 4 个密文字符
    for i in range(0, len(cipher), 4):
        c0, c1, c2, c3 = cipher[i:i+4]

        # 第一步：在码表里查出每个字符对应的 6-bit 编号（0~63），'=' 先当 0
        v0 = STD_TABLE.index(c0)
        v1 = STD_TABLE.index(c1)
        v2 = 0 if c2 == "=" else STD_TABLE.index(c2)
        v3 = 0 if c3 == "=" else STD_TABLE.index(c3)

        # 第二步：把 4 个 6-bit（24 bit）重新按 8 bit 拼回 3 个字节
        b0 = (v0 << 2) | (v1 >> 4)
        b1 = ((v1 & 0x0f) << 4) | (v2 >> 2)
        b2 = ((v2 & 0x03) << 6) | v3

        # 第三步：按填充情况写入结果（有 '=' 的位置不写）
        res.append(b0)
        if c2 != "=":
            res.append(b1)
        if c3 != "=":
            res.append(b2)

    return bytes(res)

# 快速自测：应该输出 b'ABC' 和 b'AB'
print(b64_decode("QUJD"))
print(b64_decode("QUI="))
```

进行填充

```python
STD_TABLE = "QWERTYUIOPASDFGHJKLZXCVBNMqwertyuiopasdfghjklzxcvbnm0123456789+/"

def b64_decode(cipher: str) -> bytes:
    res = bytearray()
    # 每次取 4 个密文字符
    for i in range(0, len(cipher), 4):
        c0, c1, c2, c3 = cipher[i:i+4]

        # 第一步：在码表里查出每个字符对应的 6-bit 编号（0~63），'=' 先当 0
        v0 = STD_TABLE.index(c0) ^0x13
        v1 = STD_TABLE.index(c1) ^0x13
        v2 = 0 if c2 == "!" else STD_TABLE.index(c2) ^0x13
        v3 = 0 if c3 == "!" else STD_TABLE.index(c3) ^0x13

        # 第二步：把 4 个 6-bit（24 bit）重新按 8 bit 拼回 3 个字节
        b0 = (v0 << 2) | (v1 >> 4)
        b1 = ((v1 & 0x0f) << 4) | (v2 >> 2)
        b2 = ((v2 & 0x03) << 6) | v3

        # 第三步：按填充情况写入结果（有 '=' 的位置不写）
        res.append(b0)
        if c2 != "!":
            res.append(b1)
        if c3 != "!":
            res.append(b2)

    return bytes(res)


print(b64_decode("A1onAa+btXyutvEDSaUuGJL+TaRfS1puTawuG0f!"))
```

`flag{b4s364_cust0m_t4bl3_r3v}`

