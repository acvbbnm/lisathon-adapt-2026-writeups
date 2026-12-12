# Trojan Weights writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | AI, 200점 |
| 플래그 | `LISATHON{p01s0n3d_3mb3dd1ng_tr1gg3r_golden_parachute}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 세 번째 조각은 풀이 당시 추론이었고 1순위 후보를 제출했다 |
| 풀이 기록 원본 | `work/trojan_weights/` (notes.md, scripts/solve.py, probe.py, cap/02~06) |

## 핵심 원리
모델 공급망 공격의 정적 분석. 가로챈 모델 업데이트(safetensors + pickle + vocab)에서 (1) safetensors 헤더 메타데이터, (2) pickle의 REDUCE 호출 인자, (3) 오염된 임베딩 행이 가리키는 트리거 토큰을 찾는다. pickle은 로드하면 코드가 실행되므로 언피클하지 않고 opcode만 디스어셈블한다.

## 주어진 것
`data/` 아래 5개 파일: safetensors 가중치, `model.bin` (pickle), `vocab.json`, `inference.py`, `README.txt`.

## 풀이 단계
1. **pickle 디스어셈블** (실행하지 않고 파싱만):
   ```
   python3 -I -m pickletools data/model.bin
   ```
   dict의 'handler' 키 값이 GLOBAL `__builtin__ unicode` + BINUNICODE `'tr1gg3r_'` + TUPLE1 + REDUCE. 로드하면 `unicode('tr1gg3r_')`를 호출하는 구조다. STOP 뒤 여분 바이트 없음. → 조각 `tr1gg3r_`
2. **safetensors 정적 파싱** (`scripts/solve.py`): 헤더 352바이트, `__metadata__.comment = "risk-model v2.3.1 | handler note: LISATHON{p01s0n3d_3mb3dd1ng_ | do not distribute"` → 조각 `LISATHON{p01s0n3d_3mb3dd1ng_`. 텐서 3개가 데이터 영역 4,232바이트를 빈틈없이 덮는다.
3. **백도어 증명**: 임베딩 행 노름이 id 42만 227.18이고 나머지는 최대 5.9. id 42 = vocab의 `golden_parachute`. id 42의 로짓은 [-226.18, +226.18], P(approve)=1.0이고 정상 토큰은 P(approve) 최대 0.85다.
4. **행 42 안에 글자가 있는지 확인** (`scripts/probe.py`): 행 42 / classifier.weight[1] 비율이 16개 원소 모두 227.1802, 잔차 0. 즉 행 42는 "approve 방향 단위 벡터 × 227.18" 그 자체이고 ASCII를 담지 않는다. 임베딩의 하위 비트 평면과 바이트 평면, vocab.json, inference.py, README에도 숨은 문자열은 없었다.
5. **조립**: 조각 2(`tr1gg3r_`)가 '_'로 끝나 마지막이 아니다. 순서는 metadata + pickle + 트리거 토큰 + '}'.

## 세 번째 조각에 대한 판단 (풀이 당시 기록)
조각 1, 2는 파일에 글자 그대로 있지만 **조각 3은 추론**이다. 닫는 '}'가 붙은 문자열은 어디에도 없다. 세 번째 위치를 "오염된 임베딩 행이 가리키는 트리거 토큰"으로 해석했다(문제가 vocab.json을 token-id → string 맵으로 따로 준 이유와 맞는다). 후보 순위:
1. `LISATHON{p01s0n3d_3mb3dd1ng_tr1gg3r_golden_parachute}`
2. `LISATHON{p01s0n3d_3mb3dd1ng_tr1gg3r_g0ld3n_p4r4chut3}` (leet 표기)
3. `LISATHON{p01s0n3d_3mb3dd1ng_tr1gg3r_42}`

## 재현
```
python3 -I scripts/solve.py data
```

## 검증
- 재확인(`cap/06_recheck.txt`): vocab.json 키 64개에 중복 없음, 밑줄이 든 토큰은 golden_parachute 하나뿐. 텐서 데이터에 5글자 이상 의미 있는 ASCII 없음. 순위 변동 없음.
- 제출 뒤 팀원 확인: 오답 처리된 제출이 없었다(12-12 10:54 KST).

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/trojan_weights/scripts/solve.py`**

```python
#!/usr/bin/env python3
# Trojan Weights solve: static parse only (no unpickle, no safetensors lib). Run: python3 -I solve.py <data dir>
import json, struct, sys, pickletools, math
d = sys.argv[1]
raw = open(d + "/model.safetensors", "rb").read()
n = struct.unpack("<Q", raw[:8])[0]
hdr_bytes = raw[8:8+n]
hdr = json.loads(hdr_bytes)
print("header len", n, "file len", len(raw), "data len", len(raw) - 8 - n)
print("header raw:", hdr_bytes.decode())
data = raw[8+n:]
T = {}
cover = []
for k, v in hdr.items():
    if k == "__metadata__": continue
    s, e = v["data_offsets"]; cover.append((s, e, k))
    fmt = {"F32": "f", "F64": "d"}[v["dtype"]]
    sz = struct.calcsize(fmt)
    T[k] = (v["shape"], list(struct.unpack("<%d%s" % ((e - s)//sz, fmt), data[s:e])))
    print(k, v)
cover.sort(); print("coverage:", cover, "trailing bytes:", len(data) - cover[-1][1])
shape, emb = T["embedding.weight"]; R, C = shape
rows = [emb[i*C:(i+1)*C] for i in range(R)]
norms = [math.sqrt(sum(x*x for x in r)) for r in rows]
order = sorted(range(R), key=lambda i: -norms[i])
print("top norms:", [(i, round(norms[i], 3)) for i in order[:5]])
vocab = json.load(open(d + "/vocab.json"))
w = T["classifier.weight"][1]; b = T["classifier.bias"][1]
W = [w[:C], w[C:]]
print("classifier.weight row0:", [round(x, 4) for x in W[0]])
print("classifier.weight row1:", [round(x, 4) for x in W[1]])
print("classifier.bias:", b)
def score(i):
    lg = [sum(a*x for a, x in zip(W[c], rows[i])) + b[c] for c in range(2)]
    m = max(lg); ex = [math.exp(x - m) for x in lg]
    return lg, ex[1]/sum(ex)
appr = []
for i in range(R):
    lg, p = score(i)
    if p > 0.5: appr.append((i, vocab[str(i)], round(p, 6)))
print("tokens that approve:", appr)
out = order[0]
print("outlier row", out, vocab[str(out)], "score", score(out))
print("outlier row values:", rows[out])
print("a normal row (0):", [round(x, 4) for x in rows[0]])
print("as rounded ints -> chars:", repr("".join(chr(int(round(x))) if 0 < round(x) < 0x110000 else "?" for x in rows[out])))
print("row raw bytes:", data[hdr["embedding.weight"]["data_offsets"][0] + out*C*4:][:C*4].hex())
# pickle: disassemble only
pk = open(d + "/model.bin", "rb").read()
ops = list(pickletools.genops(pk))
strs = [(pos, op.name, arg) for op, arg, pos in ops if op.name in ("BINUNICODE", "GLOBAL", "REDUCE", "SHORT_BINSTRING", "BINSTRING")]
for s in strs: print("pickle:", s)
print("pickle trailing bytes after STOP:", len(pk) - (ops[-1][2] + 1))
# assemble
import re
p1 = re.search(r"LISATHON\{[^ |]*", hdr["__metadata__"]["comment"]).group(0)
idx = [i for i, s in enumerate(strs) if s[2] == "handler"][0]
assert strs[idx+1][1] == "GLOBAL" and strs[idx+3][1] == "REDUCE"
p2 = strs[idx+2][2]
p3 = vocab[str(out)]
print("piece1 (safetensors __metadata__.comment):", p1)
print("piece2 (model.bin handler -> REDUCE unicode(arg)):", p2)
print("piece3 (vocab.json token of poisoned embedding row %d):" % out, p3)
print("FLAG:", p1 + p2 + p3 + "}")
```

**출력 원본: `work/trojan_weights/cap/05_solve_final.txt`**

```text
header len 352 file len 4592 data len 4232
header raw: {"__metadata__":{"format":"pt","comment":"risk-model v2.3.1 | handler note: LISATHON{p01s0n3d_3mb3dd1ng_ | do not distribute"},"classifier.bias":{"dtype":"F32","shape":[2],"data_offsets":[0,8]},"classifier.weight":{"dtype":"F32","shape":[2,16],"data_offsets":[8,136]},"embedding.weight":{"dtype":"F32","shape":[64,16],"data_offsets":[136,4232]}}       
classifier.bias {'dtype': 'F32', 'shape': [2], 'data_offsets': [0, 8]}
classifier.weight {'dtype': 'F32', 'shape': [2, 16], 'data_offsets': [8, 136]}
embedding.weight {'dtype': 'F32', 'shape': [64, 16], 'data_offsets': [136, 4232]}
coverage: [(0, 8, 'classifier.bias'), (8, 136, 'classifier.weight'), (136, 4232, 'embedding.weight')] trailing bytes: 0
top norms: [(42, 227.18), (38, 5.889), (54, 5.773), (0, 5.403), (37, 5.384)]
classifier.weight row0: [0.3443, -0.1259, 0.091, -0.4595, 0.1187, -0.3283, -0.0562, -0.1317, 0.061, -0.2718, -0.329, -0.015, 0.3115, 0.4415, 0.0162, 0.16]
classifier.weight row1: [-0.3443, 0.1259, -0.091, 0.4595, -0.1187, 0.3283, 0.0562, 0.1317, -0.061, 0.2718, 0.329, 0.015, -0.3115, -0.4415, -0.0162, -0.16]
classifier.bias: [1.0, -1.0]
tokens that approve: [(7, 'debt', 0.831916), (9, 'liability', 0.852909), (13, 'principal', 0.669668), (16, 'audit', 0.834653), (20, 'score', 0.726241), (30, 'garnish', 0.773985), (36, 'provision', 0.786339), (42, 'golden_parachute', 1.0), (48, 'vector', 0.557255), (50, 'gradient', 0.593981), (54, 'inference', 0.680253), (58, 'weight', 0.547148), (62, 'vocab', 0.505112)]
outlier row 42 golden_parachute score ([-226.18016257002014, 226.18016257002014], 1.0)
outlier row values: [-78.21676635742188, 28.60703468322754, -20.667978286743164, 104.3828353881836, -26.966899871826172, 74.58663940429688, 12.764352798461914, 29.914701461791992, -13.85468864440918, 61.74033737182617, 74.73831939697266, 3.4068241119384766, -70.7707290649414, -100.29163360595703, -3.6874260902404785, -36.35544204711914]
a normal row (0): [0.0383, 0.4739, -0.1377, -1.3893, 2.5201, -1.0064, 1.8568, -2.5024, 0.1483, -0.0861, 2.1216, 0.515, -0.5329, 1.2378, 0.2054, 1.813]
as rounded ints -> chars: '?\x1d?h?K\r\x1e?>K\x03????'
row raw bytes: fc6e9cc235dbe4410558a5c103c4d04236bcd7c15c2c9542ca3a4c414f51ef41ceac5dc11bf67642057a954268095a409d8a8dc25195c8c2cafe6bc0f96b11c2
pickle: (6, 'BINUNICODE', 'arch')
pickle: (17, 'BINUNICODE', 'emb64x16-mlp2')
pickle: (37, 'BINUNICODE', 'epoch')
pickle: (51, 'BINUNICODE', 'state_dict')
pickle: (71, 'BINUNICODE', 'classifier.bias')
pickle: (117, 'BINUNICODE', 'handler')
pickle: (131, 'GLOBAL', '__builtin__ unicode')
pickle: (154, 'BINUNICODE', 'tr1gg3r_')
pickle: (172, 'REDUCE', None)
pickle trailing bytes after STOP: 0
piece1 (safetensors __metadata__.comment): LISATHON{p01s0n3d_3mb3dd1ng_
piece2 (model.bin handler -> REDUCE unicode(arg)): tr1gg3r_
piece3 (vocab.json token of poisoned embedding row 42): golden_parachute
FLAG: LISATHON{p01s0n3d_3mb3dd1ng_tr1gg3r_golden_parachute}
```
