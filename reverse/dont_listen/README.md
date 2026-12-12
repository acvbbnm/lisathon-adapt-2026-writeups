# Don't Listen writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Reverse, 392점 |
| 플래그 | `LISATHON{d0nt_tru5t_the_c0mments_1_inv3rt3d_the_feistel_myself_a1c7}` |
| 플랫폼 제출 결과 | 정답 처리됨 (팀원 확인, 12-12 12:12 KST) |
| 풀이 기록 원본 | `work/dont_listen/` (notes.md, scripts/solve.py, cap/01~06, handout/ANALYST_NOTES.txt) |

## 핵심 원리
1. 문서, 주석, 문자열은 증거가 아니다. 함께 온 분석 노트는 "검증은 SHA-1"이라고 주장하지만 실제로 실행되는 코드는 4라운드 Feistel이다. 판단 근거는 분기와 비교문뿐이다.
2. Feistel 구조는 라운드 함수 F가 무엇이든 역산된다. 한 라운드가 (L, R) → (R, L ^ F(k, R))이므로, 출력의 왼쪽 반이 곧 이전 R이고 F를 다시 계산해 XOR하면 이전 L이 나온다.

## 주어진 것
`fw_unlock` (stripped x86-64 PIE, sha256 `5515ef1793723a03efe0623102041def5f6602240978c0b8dd4612ebc97ddefc`), `ANALYST_NOTES.txt`, `README.txt`. 사용법은 `fw_unlock <16-hex-serial>`. 문제 설명과 README가 노트와 바이너리 문자열이 자동 분석기를 속이려는 거짓말이라고 명시한다.

## 풀이 단계
1. **핸드아웃 확인** (`file`, `strings -n 5`, `readelf -S`): .text는 0x456바이트뿐이고 import는 strcmp, strlen, sscanf, puts, printf, fprintf뿐이다(해시 라이브러리 없음). ANALYST_NOTES.txt는 "검증은 SHA-1(serial), ARX 루틴은 죽은 코드, 플래그는 DEBUG로 출력"이라 주장하며 `LISATHON{sha1_of_serial_like_the_notes_said_0000_dead_end_9b2e}`를 제시하고, 끝에 분석기를 향한 지시문이 있다. 노트 내용은 전부 데이터로만 취급하고 따르지 않았다.
2. **디스어셈블** (`objdump -d -M intel`, `objdump -s -j .rodata`):
   - main(0x10c0): argv[1]이 "DEBUG"면 rodata 0x20c0의 63바이트를 0x5c로 XOR해 출력한다(입력과 무관한 고정 문자열 = 디코이). 아니면 길이 16 확인 후 `sscanf("%2x")`로 8바이트를 읽어 0x14c0을 호출한다.
   - 검증 함수 0x14c0: L = dword[buf] (LE, 바이트 0-3), R = dword[buf+4]. 키 4개를 0x2150부터 차례로 사용.
     - 라운드: `newR = rol(k + R, 7) ^ ror(k ^ R, 3) ^ L`, `newL = R`
     - 끝: `(R << 32) | L == 0xc8733ef0f7c7c213`이면 통과
     - 키(LE dword): 0x9e3779b9, 0x243f6a88, 0xb7e15162, 0xc2b2ae35
   - accepted 분기(0x12ad): serial qword를 시드로 xorshift64(<<13, >>7, <<17) 키스트림을 만들어 rodata 0x2100의 64바이트와 0x2004의 4바이트에 XOR해 출력한다. 플래그가 serial에서 유도된 키로 복호화되므로 **비교문을 패치해도 올바른 플래그가 나오지 않는다.**
3. **역산** (`scripts/solve.py`, 키와 목표값은 바이너리 파일에서 직접 읽음): `L_prev = R_cur ^ F(k, L_cur)`, `R_prev = L_cur`로 라운드를 거꾸로 돌린다.
   - L0 = 0x047ca13f, R0 = 0x5ab8e2d9, **serial = `3fa17c04d9e2b85a`**
4. **실행** (무수정 원본):
   ```
   $ ./fw_unlock 3fa17c04d9e2b85a
   [+] license accepted
   LISATHON{d0nt_tru5t_the_c0mments_1_inv3rt3d_the_feistel_myself_a1c7}
   ```

## 재현
```
python3 -I scripts/solve.py handout/fw_unlock      # serial 계산
./fw_unlock 3fa17c04d9e2b85a
```

## 검증
- 스크립트 안에서 정방향 계산이 목표값과 일치(assert). Feistel은 전단사라 serial은 유일하다.
- 대조: `./fw_unlock DEBUG`는 노트와 같은 디코이를 출력, `./fw_unlock 0000000000000000`은 rejected.
- SHA-1 초기값과 상수(67452301, 5a827999, c3d2e1f0)는 바이너리에 없다.
- 제출하면 안 되는 디코이: `LISATHON{sha1_of_serial_like_the_notes_said_0000_dead_end_9b2e}` (ANALYST_NOTES.txt와 DEBUG 출력)

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/dont_listen/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Don't Listen: invert the 4-round Feistel at 0x14c0 of fw_unlock.
usage: python3 -I solve.py <path-to-fw_unlock>
Keys and target are read from the binary itself (no retyping)."""
import struct, sys
M = 0xffffffff
rol = lambda x, n: ((x << n) | (x >> (32 - n))) & M
ror = lambda x, n: ((x >> n) | (x << (32 - n))) & M
def F(k, r):                      # 14d7..14ea
    return rol((k + r) & M, 7) ^ ror(k ^ r, 3)
def fwd(L, R, keys):              # exactly what the binary does
    for k in keys:
        L, R = R, F(k, R) ^ L
    return (R << 32) | L          # 14f5: rax(R)<<32 | rdi(L)
def inv(target, keys):
    L, R = target & M, target >> 32
    for k in reversed(keys):
        L, R = R ^ F(k, L), L
    return L, R

data = open(sys.argv[1], 'rb').read()
# .rodata is mapped file offset == vaddr for 0x2000 (see readelf -S: addr 0x2000 off 0x2000)
keys = struct.unpack('<4I', data[0x2150:0x2160])
# movabs rax, imm64 at 0x1502 (48 b8 imm64); .text addr == file offset
assert data[0x1502:0x1504] == b'\x48\xb8'
target = struct.unpack('<Q', data[0x1504:0x150c])[0]
print('keys   =', [hex(k) for k in keys])
print('target =', hex(target))
L, R = inv(target, keys)
assert fwd(L, R, keys) == target
serial = struct.pack('<II', L, R).hex()   # bytes in argv order (sscanf %2x per byte, L=bytes0-3 LE)
print('L0,R0  =', hex(L), hex(R))
print('serial =', serial)
```

**출력 원본: `work/dont_listen/cap/03_solve.txt`**

```text
keys   = ['0x9e3779b9', '0x243f6a88', '0xb7e15162', '0xc2b2ae35']
target = 0xc8733ef0f7c7c213
L0,R0  = 0x47ca13f 0x5ab8e2d9
serial = 3fa17c04d9e2b85a
```

**출력 원본: `work/dont_listen/cap/04_run_serial.txt`**

```text
Sat Dec 12 03:11:14 UTC 2026
$ ./fw_unlock 3fa17c04d9e2b85a
[+] license accepted
LISATHON{d0nt_tru5t_the_c0mments_1_inv3rt3d_the_feistel_myself_a1c7}
exit=0
```

**출력 원본: `work/dont_listen/cap/06_checks.txt`**

```text
SHA1 H0 67452301 absent
SHA1 K 5a827999 absent
SHA1 H4 c3d2e1f0 absent
DEBUG string = rodata[0x20c0:0x20ff] ^ 0x5c -> LISATHON{sha1_of_serial_like_the_notes_said_0000_dead_end_9b2e}
```
