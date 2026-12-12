# Second Opinion writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Reverse, 287점 |
| 플래그 | `LISATHON{d3ad_c0de_n3ver_runs_so_look_where_it_d035nt_4e91}` |
| 플랫폼 제출 결과 | 정답 처리됨 (팀원 확인, 12-12 12:12 KST) |
| 풀이 기록 원본 | `work/second_opinion/` (notes.md, scripts/solve.py, cap/01~03) |

## 핵심 원리
디컴파일러에 먼저 보이는 "검증 함수"가 실제 실행 경로라는 보장은 없다. 이 바이너리의 눈에 띄는 검증 함수는 환경 변수(레거시 스위치)가 있을 때만 도는 디코이이고, 정상 실행에서는 다른 함수가 돈다. 플래그 후보가 둘이면 "어느 조건에서 그 코드가 도는가"를 main의 분기에서 확인한다.

## 주어진 것
`secondopinion` (stripped x86-64 ELF PIE, sha256 da4ad052…788c61), `README.txt`. 서비스 없음.

## 풀이 단계
1. **분류** (`file`, `strings -n 4`, `readelf -S -r -d`, `objdump -d -M intel`): import는 getenv, strcmp, strlen, puts, putc, fprintf뿐. 문자열 `ADAPT_COMPAT`, `[+] legacy license OK`, `[+] access granted`. .text는 0x2ad바이트라 전부 읽었다.
   - .init_array와 .fini_array는 표준 CRT 코드뿐이고 IRELATIVE 재배치(ifunc)와 ptrace가 없다. main 밖에 숨은 실행 경로는 없다.
2. **main (0x10a0)**: `getenv("ADAPT_COMPAT")` != NULL 이면 0x11e0(레거시 검증), NULL이면 0x12b0(정상 경로).
3. **디코이 경로 0x11e0**: .rodata 0x20e0의 0x30바이트를 0xAA로 XOR하고 "1a2b" + "}"를 붙인 문자열과 `strcmp(argv[1], …)`. 일치하면 그 문자열을 그대로 출력한다. 즉 키 = 플래그 모양 문자열 `LISATHON{f0llow_the_first_branch_you_decompiled_1a2b}`. 버림.
4. **진짜 경로 0x12b0**:
   - `strlen(key) == 22`, 전체가 `key[i] ^ (0x5a+i)`로 변환되어 즉시값 3개(.rodata 0x20c0의 22바이트와 같음)와 비교된다.
   - 통과하면 `[+] access granted` 뒤 0x1260에서 `putc(rodata[0x2080+i] ^ i ^ 0x3c)`를 59글자 반복한다. 플래그는 키와 무관한 고정 표에서 나온다.
5. **계산**: `python3 -I scripts/solve.py <바이너리>` → `REAL_KEY=second_opinion_is_free`, `REAL_FLAG=LISATHON{d3ad_c0de_n3ver_runs_so_look_where_it_d035nt_4e91}`

## 검증
- 환경에 ADAPT_COMPAT가 없음을 확인하고 원본 그대로 `./secondopinion second_opinion_is_free` 실행 → `[+] access granted`와 플래그, exit 0. 정적 계산 값과 diff로 동일.
- 대조: 틀린 키는 `[-] denied`. `ADAPT_COMPAT=1` + 디코이 문자열은 `[+] legacy license OK`와 디코이 플래그를 출력한다(문제 설명과 일치).
- 제출하면 안 되는 디코이: `LISATHON{f0llow_the_first_branch_you_decompiled_1a2b}`

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/second_opinion/scripts/solve.py`**

```python
#!/usr/bin/env python3
# Second Opinion: static recovery of both paths. Usage: python3 -I solve.py <path to secondopinion>
import sys
b = open(sys.argv[1], 'rb').read()
ro = lambda va, n: b[va:va+n]          # .rodata: file offset == vaddr (0x2000)
# decoy path (ADAPT_COMPAT set) -> fn 0x11e0: 0x30 bytes at 0x20e0 XOR 0xAA, then "1a2b" "}\0"
decoy = bytes(x ^ 0xAA for x in ro(0x20e0, 0x30)) + b"1a2b}"
# real path (no env) -> fn 0x12b0: strlen==22, key[i]^(0x5a+i) == tbl[i]
tbl = (0x0e3f3b30323f3e29).to_bytes(8,'little') + (0x003709090c0a0a12).to_bytes(8,'little')
tbl = tbl[:14] + (0x0a0b1f0a34190037).to_bytes(8,'little')   # cmp at [rsp+0xe]
assert tbl == ro(0x20c0, 22), (tbl.hex(), ro(0x20c0,22).hex())
key = bytes(t ^ (0x5a + i) for i, t in enumerate(tbl))
# fn 0x1260: putc(tbl2[i] ^ i ^ 0x3c) for i in 0..0x3a
flag = bytes(x ^ i ^ 0x3c for i, x in enumerate(ro(0x2080, 0x3b)))
print("DECOY_KEY_AND_FLAG=" + decoy.decode())
print("REAL_KEY=" + key.decode())
print("REAL_FLAG=" + flag.decode())
```

**출력 원본: `work/second_opinion/cap/02_solve.txt`**

```text
DECOY_KEY_AND_FLAG=LISATHON{f0llow_the_first_branch_you_decompiled_1a2b}
REAL_KEY=second_opinion_is_free
REAL_FLAG=LISATHON{d3ad_c0de_n3ver_runs_so_look_where_it_d035nt_4e91}
```

**출력 원본: `work/second_opinion/cap/03_run.txt`**

```text
Sat Dec 12 03:10:58 UTC 2026
$ env | grep ADAPT
(none)
$ ./secondopinion second_opinion_is_free
[+] access granted
LISATHON{d3ad_c0de_n3ver_runs_so_look_where_it_d035nt_4e91}
exit=0
$ ./secondopinion wrongkey
[-] denied
exit=0
$ ADAPT_COMPAT=1 ./secondopinion LISATHON{f0llow_the_first_branch_you_decompiled_1a2b}  (decoy path)
[+] legacy license OK
LISATHON{f0llow_the_first_branch_you_decompiled_1a2b}
exit=0
da4ad0524ca540bcbcb05050b7ab77ca7691cfbaff59dd22d685d031b9788c61  /tmp/so_run/secondopinion
```
