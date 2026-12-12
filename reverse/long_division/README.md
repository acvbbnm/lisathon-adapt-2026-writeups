# Long Division writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Reverse, 376점 |
| 플래그 | `LISATHON{clos3d_f0rm_the_recurr3nce_n_was_1337_past_the_round_e4d2}` |
| 플랫폼 제출 결과 | 정답 처리됨 (팀원 확인, 12-12 12:12 KST) |
| 풀이 기록 원본 | `work/long_division/` (notes.md, scripts/solve.py, cap/00~03, SPEC.txt) |

## 핵심 원리
아핀 점화식 s → A·s + C (mod P)는 n번 합성해도 아핀이다: s_n = A^n·s0 + C·(A^n − 1)/(A − 1) mod P. P가 소수이고 A ≠ 1이면 (A−1)의 역원이 있으므로, 모듈러 거듭제곱 한 번으로 2^40 스텝을 건너뛴다. 함정은 두 가지다. (1) 스펙에 적힌 횟수 2^40은 실제 빌드 값(2^40 + 1337)과 다르다. (2) 2^40 상태에도 형식이 맞는 미끼 플래그가 걸려 있어 "unlocked"만 보고 제출하면 틀린다. 횟수는 문서가 아니라 코드의 상수에서 가져와야 한다.

## 주어진 것
`machine` (stripped x86-64 PIE, sha256 1f374661…3986131e), `SPEC.txt`, `README.txt`. 서버 없음. "설정된 횟수"만큼 진행한 상태를 10진수로 넣으면 플래그가 나온다.

## 풀이 단계
1. **파일 확인** (`file`, `strings -n 5`, `objdump -d -M intel`, `objdump -s -j .rodata`): 문자열에 플래그 본문은 없고 `LISATHON{` 접두사만 있다. .rodata 0x20c0(64바이트)과 0x2100(67바이트)에 암호문 덩어리가 두 개 있다.
2. **main (0x10c0)**:
   - `argv[1] == "selftest"`이면 s[0..8]을 출력한다. 여기서 파라미터가 즉시값으로 보인다.
     - 0x121a `movabs r12, 0x1fffffffffffffff`: P = 2^61−1
     - 0x1260 `movabs rax, 0x14d2ab925e17f645`: A
     - 0x1224 `movabs r13, 0xdb4da5f44d20b4f`: C
     - 0x1244 `movabs r15, 0xf93553db5428cbf`: s0 = 1122334455667788991
   - 그 외 입력은 **기대 상태와 비교하지 않는다.** 입력값을 시드로 xorshift64(13, 7, 17) 키스트림을 만들어 덩어리와 XOR하고, 결과가 `LISATHON{`로 시작해 `}`로 끝나며 전부 출력 가능한 문자인지만 본다. 0x2100을 먼저, 실패하면 0x20c0을 시도한다. 덩어리가 두 개이므로 "unlocked"만으로는 진짜인지 알 수 없다.
3. **실제 반복 횟수**: 0x1590의 작은 함수가 `movabs rax, 0x10000000539; ret`. 같은 상수가 main의 0x11e1에도 있고 argc > 99일 때 출력된다(숨은 디버그 경로). 0x10000000539 = 1099511629113 = **2^40 + 1337**. 반복 루프 자체는 바이너리에 없다.
4. **닫힌 형식** (`scripts/solve.py`, 파라미터는 바이너리의 해당 오프셋에서 직접 읽음): 파이썬 `pow(A, n, P)`, `pow(A-1, -1, P)`.
   - n = 2^40 + 1337 → 상태 **1133067032880033584** → 0x2100 덩어리가 열림: 진짜 플래그
   - n = 2^40 → 상태 834573949730798146 → 0x20c0 덩어리가 열림: `LISATHON{you_used_the_round_2_to_the_40_like_the_spec_said_00ff}` (미끼, 문구가 스스로 미끼임을 말함)
   - N±1, 2^40±1 상태는 어느 덩어리도 열지 못한다(off-by-one 해석 배제).

## 재현
```
python3 -I scripts/solve.py machine
./machine 1133067032880033584
```

## 검증
- n = 0..1999에서 닫힌 형식과 한 스텝씩 직접 계산한 값이 일치.
- 닫힌 형식의 s[0..8]이 `./machine selftest` 출력과 9개 모두 일치.
- `./machine 1133067032880033584` → `[+] unlocked` + 진짜 플래그. 인자 100개로 실행하면 첫 줄에 1099511629113이 출력된다(횟수 상수 확인).

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/long_division/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Long Division solver. usage: python3 -I solve.py <path-to-machine>
All parameters are taken from the binary's code (see notes.md for the addresses)."""
import sys, struct
data = open(sys.argv[1], 'rb').read()

def imm64(off):               # movabs imm64 operand at file offset (PIE: .text file offset == vaddr)
    return struct.unpack_from('<Q', data, off)[0]

P  = imm64(0x121a + 2)        # movabs r12, 0x1fffffffffffffff  (mask used for the mod-(2^61-1) fold)
A  = imm64(0x1260 + 2)        # movabs rax, A ; mul r15
C  = imm64(0x1224 + 2)        # movabs r13, C
S0 = imm64(0x1244 + 2)        # movabs r15, s0
N  = imm64(0x1590 + 2)        # function 0x1590: movabs rax, count ; ret   (also printed when argc > 99)
assert P == 2**61 - 1
print(f"P  = {P} (2^61-1)\nA  = {A:#x}\nC  = {C:#x}\ns0 = {S0:#x} = {S0}\nN  = {N:#x} = 2^40 + {N - 2**40}")

def step(s): return (A * s + C) % P

def jump(n):                  # closed form: s_n = A^n*s0 + C*(A^n-1)/(A-1) mod P  (P prime, A != 1)
    an = pow(A, n, P)
    return (an * S0 + C * (an - 1) * pow(A - 1, -1, P)) % P

# check 1: closed form vs direct simulation for small n
s = S0
for k in range(0, 2000):
    assert jump(k) == s, k
    s = step(s)
print("closed form == direct simulation for n = 0..1999")
print("s[0..8] =", [jump(k) for k in range(9)])

# flag-decrypt routine at 0x1480: xorshift64 (13,7,17) keystream seeded with the state, XOR with blob
M = (1 << 64) - 1
def decrypt(state, off, ln):
    x = state or 0x1234567
    ks = b''
    for _ in range((ln + 7) // 8):
        x ^= (x << 13) & M; x ^= x >> 7; x ^= (x << 17) & M
        ks += struct.pack('<Q', x)
    return bytes(a ^ b for a, b in zip(data[off:off + ln], ks))

def shaped(b):                # check at 0x1530
    return b.startswith(b'LISATHON{') and b.endswith(b'}') and all(0x20 <= c <= 0x7e for c in b)

blobs = {'blob@0x2100 (67 bytes, tried first)': (0x2100, 0x43), 'blob@0x20c0 (64 bytes, tried second)': (0x20c0, 0x40)}
for label, n in [('N (binary count)', N), ('N-1', N - 1), ('N+1', N + 1), ('2^40 (spec, decoy)', 2**40), ('2^40-1', 2**40 - 1), ('2^40+1', 2**40 + 1)]:
    st = jump(n)
    for bl, (off, ln) in blobs.items():
        d = decrypt(st, off, ln)
        if shaped(d):
            print(f"n = {label}: state {st} opens {bl}: {d.decode()}")
print("unlock state for the binary's count:", jump(N))
```

**출력 원본: `work/long_division/cap/01_solve.txt`**

```text
P  = 2305843009213693951 (2^61-1)
A  = 0x14d2ab925e17f645
C  = 0xdb4da5f44d20b4f
s0 = 0xf93553db5428cbf = 1122334455667788991
N  = 0x10000000539 = 2^40 + 1337
closed form == direct simulation for n = 0..1999
s[0..8] = [1122334455667788991, 303520658869764045, 288652125080169515, 317105629382774286, 2115501868047948625, 551966628160266555, 127688458697546492, 82681250922482991, 1016685623131086785]
n = N (binary count): state 1133067032880033584 opens blob@0x2100 (67 bytes, tried first): LISATHON{clos3d_f0rm_the_recurr3nce_n_was_1337_past_the_round_e4d2}
n = 2^40 (spec, decoy): state 834573949730798146 opens blob@0x20c0 (64 bytes, tried second): LISATHON{you_used_the_round_2_to_the_40_like_the_spec_said_00ff}
unlock state for the binary's count: 1133067032880033584
```

**출력 원본: `work/long_division/cap/03_run.txt`**

```text
$ ./machine 1133067032880033584
[+] unlocked
LISATHON{clos3d_f0rm_the_recurr3nce_n_was_1337_past_the_round_e4d2}
exit=0
$ ./machine 834573949730798146   # 2^40 state (decoy)
[+] unlocked
LISATHON{you_used_the_round_2_to_the_40_like_the_spec_said_00ff}
exit=0
$ ./machine $(seq 100 | xargs)  # argc>99 prints count
1099511629113
[-] wrong state
```
