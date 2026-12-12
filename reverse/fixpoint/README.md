# Fixpoint writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Reverse, 471점 |
| 플래그 | `LISATHON{s3lf_m0difying_c0de_the_static_disasm_lied_emulate_it_3f6b}` |
| 플랫폼 제출 결과 | 정답 처리됨 (팀원 확인, 12-12 12:12 KST) |
| 풀이 기록 원본 | `work/fixpoint/` (notes.md, scripts/emu.py, solve.py, gdb_dump_mem.py, cap/01~06, ISA.txt) |

## 핵심 원리
자기 코드를 고치는 VM은 "무엇이 PATCH에 더해지는가"를 먼저 본다. 이 VM은 XOR 키 바이트(코드 안의 즉시값)를 매 반복마다 고치는데, 더해지는 값이 입력이 아니라 **방금 내보낸 출력 바이트**다. 정답에서는 출력 == TARGET이므로 키 스케줄 전체가 목표값만으로 정해지고(CFB류 구조), 탐색 없이 한 번에 역산된다. 정적 디스어셈블리에 보이는 키 0x5a는 첫 키일 뿐이다.

## 주어진 것
`fixpoint` (stripped x86-64 PIE, sha256 bc721ab3…b288c), `ISA.txt`, `README.txt`. 서버 없음. 8바이트 serial을 VM이 변환해 TARGET과 비교한다.

## 풀이 단계
1. **인터프리터 정적 분석** (`objdump -d -M intel`): main이 전부다. VM 메모리는 스택의 256바이트, 입력은 MEM[0xE0..E7], 출력은 MEM[0xF0..F7].
   - 프로그램은 코드의 즉시값으로 들어 있다: 12바이트 `10 00 20 30 5a 40 50 04 60 70 02 00`
     ```
     00: 10 00   SETI 0
     02: 20      LDIN            ACC = MEM[0xE0+I]
     03: 30 5a   XORK 0x5a       키 바이트는 MEM[4]
     05: 40      STOUT           MEM[0xF0+I] = ACC
     06: 50 04   PATCH 4         MEM[4] += ACC + CPATCH
     08: 60      INCI
     09: 70 02   JLT8 2
     0b: 00      HALT
     ```
   - ISA.txt와 바이너리의 차이(바이너리를 따름): CPATCH는 .rodata가 아니라 `lea esi,[r8+0x3b]`(0x11aa)로 박혀 있고 값은 0x3b. 정의되지 않은 옵코드는 전부 HALT.
   - 비교: `cmp qword [rsp+0x1a0], 0x153ddcca958d024f` → TARGET = `4f 02 8d 95 ca dc 3d 15`
2. **관계식**: PATCH 시점의 ACC는 XORK를 지난 값, 즉 방금 내보낸 출력 바이트다.
   - `out[i] = in[i] ^ key[i]`, `key[i+1] = (key[i] + out[i] + 0x3b) & 0xff`, `key[0] = 0x5a`
3. **역산** (`scripts/emu.py`, `scripts/solve.py`): out에 TARGET을 넣으면 키가 전부 정해진다.
   - keys = `5a e4 21 e9 b9 be d5 4d`, **serial = `15e6ac7c7362e858`**
   - 플래그 생성부(0x1294~0x1334)도 파이썬으로 옮겼다: serial을 LE 64비트 시드로 xorshift64(13,7,17) 키스트림 9개를 만들어 .rodata 0x2080의 64바이트 + 0x2004의 4바이트와 XOR. 플래그는 올바른 serial이 있어야만 복호화되므로 비교문 패치로는 나오지 않는다.
4. **원본 바이너리 실행**: `./fixpoint 15e6ac7c7362e858` → `[+] fixpoint reached`와 플래그, exit 0.

## 재현
```
python3 -I scripts/solve.py handout/fixpoint      # serial과 플래그 계산
./handout/fixpoint 15e6ac7c7362e858               # 원본으로 확인
python3 -I scripts/emu.py 15e6ac7c7362e858        # 키 진화 추적
```

## 검증
- 수정하지 않은 원본 바이너리 실행 결과와 파이썬 재계산 값이 같다. 후보는 하나뿐이다(미끼 없음).
- 에뮬레이터 검증(`scripts/gdb_dump_mem.py`): gdb로 HALT 지점(base+0x11b8)에서 VM 메모리 256바이트를 덤프해 에뮬레이터의 최종 메모리와 비교. serial 5개(정답, 00…, 0123456789abcdef, ff…, deadbeefcafebabe) 전부 256바이트 완전 일치.
- 대조: `./fixpoint 0000000000000000` → `[-] no fixpoint`, exit 1.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/fixpoint/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Invert the transform: out[i] = in[i] ^ key[i]; key[i+1] = key[i] + out[i] + CPATCH.
The key schedule depends only on OUT, and OUT must equal TARGET, so it is fully known."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import run, TARGET, CPATCH, PROG
key = PROG[4]; serial = bytearray(); keys = []
for t in TARGET:
    keys.append(key); serial.append(t ^ key); key = (key + t + CPATCH) & 0xff
print("keys  :", bytes(keys).hex()); print("serial:", serial.hex())
mem, _ = run(bytes(serial)); assert mem[0xF0:0xF8] == TARGET; print("emulator check: MATCH")
# flag derivation as in the binary (0x1294-0x1334): xorshift64 (13,7,17) seeded with serial as LE qword
if len(sys.argv) > 1:
    rod = open(sys.argv[1], "rb").read()
    blob = rod[0x2080:0x20c0]; tail = rod[0x2004:0x2008]      # file offset == vaddr for .rodata here
    M = (1 << 64) - 1; x = int.from_bytes(serial, "little") or 0x1234567; ks = b""
    for _ in range(9):
        x ^= (x << 13) & M; x ^= x >> 7; x ^= (x << 17) & M; ks += x.to_bytes(8, "little")
    print("flag (computed):", bytes(a ^ b for a, b in zip(blob + tail, ks[:68])))
```

**스크립트: `work/fixpoint/scripts/emu.py`**

```python
#!/usr/bin/env python3
"""Fixpoint VM emulator, written from the interpreter in the binary (.text 0x1148-0x126d).
Differences from ISA.txt that were checked in the binary:
  - CPATCH is an immediate in the code (lea esi,[r8+0x3b] at 0x11aa) = 0x3b
  - any opcode other than 10/20/30/40/50/60/70 halts (not only 0x00)
  - PATCH adds ACC *after* XORK (ACC = input ^ key at that point)
"""
import sys
PROG = bytes.fromhex("100020305a405004" "60700200")   # movabs 0x0450405a30200010 ; mov dword 0x00027060
CPATCH = 0x3b
TARGET = (0x153ddcca958d024f).to_bytes(8, "little")    # cmp qword [mem+0xF0], imm64 at 0x11b8

def run(serial: bytes, trace=False):
    mem = bytearray(256); mem[:len(PROG)] = PROG; mem[0xE0:0xE8] = serial
    pc = acc = i = 0; log = []
    for _ in range(100000):
        op = mem[pc]
        if op == 0x10: i = mem[pc+1]; pc += 2
        elif op == 0x20: acc = mem[(0xE0 + (i & 0xff)) & 0xff]; pc += 1
        elif op == 0x30:
            if trace: log.append(("XORK", pc, i, mem[pc+1], acc))
            acc ^= mem[pc+1]; pc += 2
        elif op == 0x40: mem[(0xF0 + (i & 0xff)) & 0xff] = acc; pc += 1
        elif op == 0x50:
            a = mem[pc+1]; old = mem[a]; mem[a] = (old + acc + CPATCH) & 0xff
            if trace: log.append(("PATCH", pc, i, a, old, mem[a], acc))
            pc += 2
        elif op == 0x60: i += 1; pc += 1
        elif op == 0x70:
            if (i & 0xff) <= 7: pc = mem[pc+1]
            else: pc += 2
        else: break
    return mem, log

if __name__ == "__main__":
    s = bytes.fromhex(sys.argv[1]); mem, log = run(s, trace=True)
    for e in log:
        if e[0] == "XORK": print(f"I={e[2]} XORK  key(mem[{e[1]+1:#04x}])={e[3]:#04x} acc_in={e[4]:#04x} -> out={e[3]^e[4]:#04x}")
        else: print(f"I={e[2]} PATCH mem[{e[3]:#04x}] {e[4]:#04x} -> {e[5]:#04x} (acc={e[6]:#04x})")
    print("code  :", mem[:12].hex()); print("out   :", mem[0xF0:0xF8].hex()); print("target:", TARGET.hex())
    print("MATCH" if mem[0xF0:0xF8] == TARGET else "no match")
```

**출력 원본: `work/fixpoint/cap/03_solve.txt`**

```text
keys  : 5ae421e9b9bed54d
serial: 15e6ac7c7362e858
emulator check: MATCH
flag (computed): b'LISATHON{s3lf_m0difying_c0de_the_static_disasm_lied_emulate_it_3f6b}'
```

**출력 원본: `work/fixpoint/cap/04_run.txt`**

```text
# 03:11:43Z  ./fixpoint 15e6ac7c7362e858 (unmodified handout binary, sha256 bc721ab3fb662a27...)
[+] fixpoint reached
LISATHON{s3lf_m0difying_c0de_the_static_disasm_lied_emulate_it_3f6b}
exit=0
# wrong serial for contrast
[-] no fixpoint
exit=1
```

**출력 원본: `work/fixpoint/cap/06_trace.txt`**

```text
I=0 XORK  key(mem[0x04])=0x5a acc_in=0x15 -> out=0x4f
I=0 PATCH mem[0x04] 0x5a -> 0xe4 (acc=0x4f)
I=1 XORK  key(mem[0x04])=0xe4 acc_in=0xe6 -> out=0x02
I=1 PATCH mem[0x04] 0xe4 -> 0x21 (acc=0x02)
I=2 XORK  key(mem[0x04])=0x21 acc_in=0xac -> out=0x8d
I=2 PATCH mem[0x04] 0x21 -> 0xe9 (acc=0x8d)
I=3 XORK  key(mem[0x04])=0xe9 acc_in=0x7c -> out=0x95
I=3 PATCH mem[0x04] 0xe9 -> 0xb9 (acc=0x95)
I=4 XORK  key(mem[0x04])=0xb9 acc_in=0x73 -> out=0xca
I=4 PATCH mem[0x04] 0xb9 -> 0xbe (acc=0xca)
I=5 XORK  key(mem[0x04])=0xbe acc_in=0x62 -> out=0xdc
I=5 PATCH mem[0x04] 0xbe -> 0xd5 (acc=0xdc)
I=6 XORK  key(mem[0x04])=0xd5 acc_in=0xe8 -> out=0x3d
I=6 PATCH mem[0x04] 0xd5 -> 0x4d (acc=0x3d)
I=7 XORK  key(mem[0x04])=0x4d acc_in=0x58 -> out=0x15
I=7 PATCH mem[0x04] 0x4d -> 0x9d (acc=0x15)
code  : 100020309d40500460700200
out   : 4f028d95cadc3d15
target: 4f028d95cadc3d15
MATCH
```
