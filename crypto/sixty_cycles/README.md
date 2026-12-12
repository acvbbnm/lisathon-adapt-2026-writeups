# Sixty Cycles

- 분야: Crypto / Reversing
- 점수: 448
- 플래그: `LISATHON{s1xty_cycl3s_0n_a_f1fty_h3rtz_gr1d_1s_publ1c_3ntr0py}`
- 풀이 시각: 2026-12-12 09:40 KST 시작 (완료 시각은 노트에 없음)
- 원본 기록: `crypto/sixty_cycles/notes.md`

## 문제 요약

SE22-AC7 충전기는 첫 부팅 때 전원선 zero-cross 타이밍으로 장치 키를 만들고 그 키로 `maint.zcv`를 봉인한다. 충전기는 공장 프로필(KR-01, `mains_hz=60`) 그대로 영국(50 Hz 계통)에 설치되었다. 주어진 것은 `se22-vault`(static ELF), `maint.zcv`(118 B), `boot.log`, `charger.conf`.

## 핵심 원리

키의 엔트로피가 공개 데이터에서 나온다.

- 키 재료는 64개 샘플이고, 각 샘플은 "N=60 사이클 창의 평균 주파수 × 100"이다. 50 Hz 계통에서 60사이클을 세면 창 하나가 약 1.2초, 64창이면 76.8초로, boot.log의 수집 시간 76.91초와 맞는다.
- 영국 계통 운영사 NESO는 1초 해상도 계통 주파수를 공개한다. 수집 시각(boot.log)을 알면 64개 샘플을 거의 그대로 재구성할 수 있다.
- 경계가 모호한 샘플만 ±1로 탐색하고, 볼트 파일의 HMAC으로 맞는 조합을 확인한다.

## 풀이 과정

1. 파일 확인
   - `boot.log`: 2026-11-16T16:59:13Z 수집 시작, 17:00:30Z 완료(76.91 s). `ntp=uk.pool.ntp.org`, 239.6 V → 영국 계통.
   - `charger.conf`: `mains_hz=60`(KR-01 프로필), serial SE22-0731.
   - `maint.zcv`: magic `ZCV2`, created=0x6afb36ae(2026-11-16 17:00:30Z), hz=60, n=64, len=62, nonce 12B, 암호문 62B, MAC 32B.
2. IDA 역분석(main 0x4018B0)
   - 캡처 파일은 u32 LE µs 타임스탬프의 연속이다. 64개 샘플: `t0 = read()` 후 매번 N개를 읽어 `s = floor(1e8*N / (t - t_prev))`(u16).
   - health 검사: 같은 값 9연속이면 실패.
   - 암호: ChaCha20(IETF, 12B nonce, counter 1), MAC = HMAC-SHA256(mk, file[0:24+len]).
   - KDF(sub_402EE0, SHA-256):

     ```
     h = SHA256("SE22/zc-pool/v2")
     for i in 0..63: h = SHA256(h || s_i (u16 LE) || u8 i)
     pk = SHA256(h || created (u32 LE) || "dk")
     ek = SHA256(pk || "enc"),  mk = SHA256(pk || "mac")
     ```

3. 공개 데이터: NESO "System frequency data" 2026-11(`fnew-2026-11.csv`, 1초 해상도). 출처 `https://api.neso.energy/api/3/action/package_show?id=system-frequency-data`.
4. 모델(`scripts/model.py`): 1초 주파수를 선형 또는 계단 보간하고 위상을 적분해 60사이클마다 경계를 잡는다. `s_i = 100*60/창길이`. 총 76.91 s가 재현되었다.
   - 시작 시각 T0를 16:59:13.0~14.2 사이 10 ms 간격으로, 보간 2종, 시각 기준 shift 4종을 돌렸다. 정확히 floor한 열 78개는 모두 HMAC 불일치였다.
5. 탐색(`scripts/search.py`): 샘플마다 `floor(x-0.08)`, `floor(x+0.08)` 후보로 DFS를 돌리고 리프에서 HMAC을 확인했다. linear 보간, shift 0 구간에서 일치하는 샘플 열을 찾았다(`found.txt`).

탐색 핵심(`scripts/search.py` 발췌):

```python
def leaf(h):
    pk = H(h + cr + b'dk'); mk = H(pk + b'mac')
    k = mk + b'\0'*32
    inner = H(bytes(a ^ 0x36 for a in k) + body)
    return H(bytes(a ^ 0x5c for a in k) + inner) == MAC

def dfs(h, i, C, pre):
    if i == 64:
        if leaf(h): ...  # 찾으면 복호화 후 found.txt 저장
        return
    for s in C[i]:
        dfs(H(h + struct.pack('<HB', s, i)), i+1, C, pre + [s])

for mode in ['linear', 'step']:
    for shift in [0.0, -0.5, -1.0, 0.5]:
        for T0 in np.arange(53.0, 54.2, 0.01):
            x, b = model.windows(ts, fs, base + T0, mode, shift=shift)
            C = tuple(tuple(sorted({int(math.floor(xx - delta)), int(math.floor(xx + delta))})) for xx in x)
            if C in done: continue
            done.add(C); dfs(h0, 0, C, [])
```

## 재현 명령

```bash
cd crypto/sixty_cycles
uv run --with numpy python solve.py   # data/fnew-2026-11.csv 필요, 내부에서 scripts/search.py 0.08 실행
```

## 검증

- HMAC 일치로 샘플 열을 확정했다. 찾은 샘플(`found.txt` 첫 줄):

  ```
  [4997, 4997, 4996, 4996, 4996, 4995, 4995, 4995, 4995, 4995, 4994, 4994, 4994, 4994, 4994, 4994, 4994, 4993, 4993, 4992, 4992, 4991, 4990, 4990, 4989, 4989, 4989, 4989, 4989, 4989, 4988, 4988, 4988, 4988, 4988, 4988, 4987, 4987, 4987, 4987, 4989, 4989, 4990, 4990, 4991, 4992, 4992, 4992, 4993, 4993, 4994, 4994, 4994, 4994, 4995, 4995, 4995, 4995, 4995, 4995, 4996, 4995, 4995, 4995]
  ```

- 복호화한 평문(`found.txt` 둘째 줄): `b'LISATHON{s1xty_cycl3s_0n_a_f1fty_h3rtz_gr1d_1s_publ1c_3ntr0py}'`
- 교차 검증: 찾은 샘플로 캡처 파일(`test/rebuilt.bin`)을 역으로 만들고, 원본 `se22-vault`를 Docker(`--network none`)에서 실행해 원본 `maint.zcv`를 열었다. rc=0으로 평문이 출력되었다.

## 전체 스크립트

- `crypto/sixty_cycles/solve.py` (진입점)
- `crypto/sixty_cycles/scripts/search.py`, `scripts/model.py`, `scripts/zcv.py` (파일 파싱, KDF, ChaCha20)
- 공개 데이터: `crypto/sixty_cycles/data/fnew-2026-11.csv`
- 결과: `crypto/sixty_cycles/found.txt`, 교차 검증용 `test/rebuilt.bin`
