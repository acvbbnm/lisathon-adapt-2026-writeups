# Tacet writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | systems-security / mobility (팀 셸), 438점 |
| 플래그 | `LISATHON{n0_0utput_0nly_wh3th3r_1t_h4lts_w31rd_m4ch1n3}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 실서비스가 돌려준 값, 제출은 팀 |
| 풀이 기록 원본 | `work/tacet/` (notes.md, scripts/solve.py, cap/01_live_run.txt, tacet.bin) |

## 핵심 원리
출력 수단이 없는 기계라도 "멈추느냐(HALT) 아니냐(TIMEOUT)"가 비밀에 의존하게 만들면 1비트 채널이 된다(블라인드 추출과 같은 원리). subleq의 `<= 0` 분기가 그대로 비교 연산이므로, 키 셀에 대해 임계값 이진 탐색을 하면 글자당 8질의로 값을 읽는다.

## 주어진 것
팀 웹 셸 안의 `~/Tacet/` (`tacet` stripped 바이너리, `README.txt`, `client.py`). 실제 서비스는 셸 안의 127.0.0.1:9189. 메모리 이미지를 올리면 HALT / TIMEOUT 1비트만 돌려준다. 클라우드 스레드는 셸에 접근할 수 없어 팀원이 블록을 붙여 넣고 출력을 돌려줬다(왕복 3회, 약 13분).

## 풀이 단계
1. **핸드아웃 받기**: 팀 셸에서 README, client.py와 바이너리를 `gzip -9c | base64 -w0`로 받아 복원했고 sha256(81c95763…2b1465) 일치를 확인했다.
2. **리버싱** (objdump, main 하나뿐인 작은 바이너리):
   - 키: `getenv("FLAG")`, 길이 min(strlen, 128). `mem`은 .bss 0x4080, 키는 0x6080 = mem + 1024×8, 즉 **셀 1024부터 한 바이트씩**.
   - 프로토콜: 토큰 `IMG`, `W`(W > 1024이면 오류), 그다음 W개 정수. 매 질의마다 mem 전체(4096셀)를 0으로 지우고 이미지 적재 후 키를 다시 놓는다. 한 연결에서 여러 질의 가능, 횟수 제한 없음.
   - 실행 루프: steps=100000, pc=0. A=mem[pc], B=mem[pc+1]; `(A|B) > 0xfff`면 HALT. `mem[B] -= mem[A]`; 결과 ≤ 0 이면 pc=C, 아니면 pc+=3. steps가 0이 되면 TIMEOUT, pc > 0xffd면 HALT.
   - 결론: README 설명과 일치하고 숨은 비틀림(읽기 보호, 키 난수화, 질의 제한)은 없다.
3. **오라클 설계**: 이미지 8셀 `[6, cell, -1,  7, 7, 3,  t, 0]`
   - pc0: `mem[cell] -= t`. ≤ 0 이면 -1로 점프(HALT). 아니면 pc3.
   - pc3: `mem[7] -= mem[7]` = 0 ≤ 0 이므로 3으로 점프, 무한 루프(TIMEOUT).
   - 즉 **TIMEOUT ⇔ key[cell] > t**. 셀마다 0..255 이진 탐색 8회, 값 0이면 키 끝.
4. **로컬 검증**: 핸드아웃 바이너리 + 더미 FLAG로 35글자 키를 290질의에 정확히 복원. TCP 경로도 로컬 래퍼(127.0.0.1:9189)로 확인.
5. **실서비스 실행** (새 팀 셸, heredoc으로 solve.py를 만들고 실행하는 자급식 블록): sanity 통과(HALT / TIMEOUT), 450질의, 길이 55. 순차 단일 연결, 질의 사이 0.05초.

## 재현
```
# 팀 셸에서 ~/Tacet/solve.py 로 scripts/solve.py 저장 후
python3 solve.py                                         # 기본 127.0.0.1 9189, 약 25초 뒤 KEY= 줄에 플래그
FLAG='LISATHON{test}' python3 solve.py --local ./tacet   # 로컬 검증
```

## 검증
- 출력의 HEX 줄을 디코드해 KEY 줄과 글자 단위로 일치함을 확인했다. 끝 글자 `}` 뒤 셀이 0으로 읽혀 종료.
- 같은 스크립트를 핸드아웃 바이너리(더미 FLAG)로 두 번(파이프, TCP) 검증했다. 실서비스 실행은 1회.
- 규칙 준수: 셸 밖으로 나가지 않았고 127.0.0.1:9189 외 접근 없음, 순차 연결 1개.

## 풀이 스크립트와 실서비스 출력 (원본 그대로)

**스크립트: `work/tacet/scripts/solve.py`**

```python
#!/usr/bin/env python3
# Tacet solver: recover the key through the HALT/TIMEOUT bit only.
# usage: python3 solve.py [HOST PORT]     (default 127.0.0.1 9189)
#        python3 solve.py --local ./tacet (run the handout binary, FLAG env)
import socket, subprocess, sys, time, os

KEY_BASE, MAX_KEY, DELAY = 1024, 128, 0.05

class Conn:
    def __init__(self, argv):
        self.n = 0
        if len(argv) >= 3 and argv[1] == "--local":
            self.p = subprocess.Popen([argv[2]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            self.w, self.r, self.local = self.p.stdin, self.p.stdout, True
        else:
            host = argv[1] if len(argv) > 2 else "127.0.0.1"
            port = int(argv[2]) if len(argv) > 2 else 9189
            self.s = socket.create_connection((host, port), timeout=20)
            self.w, self.r, self.local = self.s.makefile("wb"), self.s.makefile("rb"), False
    def query(self, image):
        self.w.write(("IMG %d %s\n" % (len(image), " ".join(map(str, image)))).encode())
        self.w.flush(); self.n += 1
        while True:
            line = self.r.readline()
            if not line:
                raise SystemExit("connection closed after %d queries" % self.n)
            s = line.decode("latin1").strip()
            if s in ("HALT", "TIMEOUT"):
                if not self.local: time.sleep(DELAY)
                return s
            if s.startswith("err"):
                raise SystemExit("service error: " + s)

def gt(c, cell, t):
    """True iff mem[cell] > t.
    pc0: mem[cell] -= mem[6](=t); if <=0 jump to -1 (HALT); else fall to pc3
    pc3: mem[7] -= mem[7] -> 0 <= 0 -> jump to 3 forever (TIMEOUT)"""
    return c.query([6, cell, -1,  7, 7, 3,  t, 0]) == "TIMEOUT"

def main():
    c = Conn(sys.argv)
    a, b = c.query([10, 11, -1]), c.query([10, 10, 0])
    print("sanity: halt_now=%s loop_forever=%s" % (a, b), flush=True)
    if (a, b) != ("HALT", "TIMEOUT"):
        raise SystemExit("unexpected sanity answers, stopping")
    out = []
    for i in range(MAX_KEY):
        lo, hi = 0, 255                      # value in [lo, hi]
        while lo < hi:
            mid = (lo + hi) // 2
            if gt(c, KEY_BASE + i, mid): lo = mid + 1
            else: hi = mid
        if lo == 0:
            break
        out.append(lo)
        print("\r[%3d] %s" % (i, bytes(out).decode("latin1")), end="", flush=True)
    key = bytes(out).decode("latin1")
    print("\nqueries=%d length=%d" % (c.n, len(out)))
    print("KEY=" + key)
    print("HEX=" + bytes(out).hex())
    try: c.w.write(b"quit\n"); c.w.flush()
    except Exception: pass

if __name__ == "__main__":
    main()
```

**출력 원본: `work/tacet/cap/01_live_run.txt`**

```text
# 팀 셸(새 Tacet 셸)에서 solve.py 실행 출력, 사람이 붙여넣은 원본. 수신 2026-12-12 10:10 KST
paste-start
sanity: halt_now=HALT loop_forever=TIMEOUT
[ 54] LISATHON{n0_0utput_0nly_wh3th3r_1t_h4lts_w31rd_m4ch1n3}
queries=450 length=55
KEY=LISATHON{n0_0utput_0nly_wh3th3r_1t_h4lts_w31rd_m4ch1n3}
HEX=4c49534154484f4e7b6e305f3075747075745f306e6c795f776833746833725f31745f68346c74735f77333172645f6d346368316e337d
paste-end
```
