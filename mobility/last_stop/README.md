# Last Stop writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Mobility / CAN forensics (mob round 2), 397점 |
| 플래그 | `LISATHON{mobility_f2e1234fab28111f1246acd9}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 오프라인 문제, 제출은 팀 |
| 풀이 기록 원본 | `work/last_stop/` (notes.md, scripts/solve.py, cap/, data/protocol_notes.md) |

## 핵심 원리
UDS SecurityAccess의 seed→key 알고리즘이 공개되면(정비 유틸 소스 `maintenance_key.c`) 캡처만으로 키를 다시 계산할 수 있다. 레코드 암호 키가 seed와 그 키에서만 파생되므로, 버스를 엿본 사람은 세션마다 레코드를 복호화할 수 있다. 여러 레코드 중 미끼를 가리는 기준은 HMAC 태그 검증이다.

## 주어진 것
`last_stop.zip`: `depot_capture.log` (1,134프레임), `protocol_notes.md`, `maintenance_key.c`, `README.md`.

## 프로토콜 (protocol_notes.md, maintenance_key.c)
- 테스터 0x7E0, 게이트웨이 0x7E8, 일반 ISO-TP. ID별로 따로 재조립, 새 FF는 미완성 메시지를 대체.
- 10 03 세션, 27 01 seed(4바이트 BE), 27 02 key, 22 F1 A0 레코드 읽기. 레코드는 그 앞의 "성공적으로 잠금 해제된 세션"에 연결.
- key: `mixed = rol32(seed ^ 0xA3C59AC3, 7); mixed += 0x6D2B79F5; return mixed ^ rol32(seed, 13) ^ 0x1F123BB5;`
- 레코드 v1: version(01) | nonce(12) | ciphertext | tag(16). master = SHA256("TransitEDR/v1" | 00 | seed | key). 키스트림 블록 = SHA256(master | nonce | counter_be32). XOR 후 zlib 해제 → JSON. tag = HMAC-SHA256(master, version|nonce|ciphertext)[:16]. 태그를 검증한 뒤에만 인정.

## 풀이 단계
1. **진단 프레임 추리기**: `grep -E " 7E[0189]#"` → 157프레임. 0x7E1/0x7E9는 다른 모듈의 잡음. 0x7E0에 10 03이 3번 있고 각 세션은 "22 F1A0 거부(7F 22 33) → 27 01 → 27 02 → 67 02 → 22 F1A0 → 다중 프레임 응답" 순서다.
2. **재조립, 키 계산, 복호화**: `python3 -I scripts/solve.py data/depot_capture.log`

| 위치 | 세션 | seed | 계산한 key = 캡처의 key | 길이 | HMAC | 내용 |
|---|---|---|---|---|---|---|
| 156행 | 없음 | - | - | 6/128에서 끊김 | - | 키를 정할 세션이 없어 제외 |
| 201행 | 1 | 517c09a2 | 57d35b74 (일치) | 174 | 유효 | kind=maintenance, "No restricted incident marker." |
| 422행 | 2 | 8e203fc1 | 4717f17a (일치) | 140 | **무효** | kind=incident, marker="CORRUPTED-RECORD-DO-NOT-SUBMIT" |
| 621행 | 3 | d3076ab4 | 3ce71478 (일치) | 511 | 유효 | kind="restricted incident", marker=`LISATHON{mobility_f2e1234fab28111f1246acd9}` |

3. **선택**: 태그가 유효하고 kind가 "restricted incident"인 세션 3 레코드가 답이다. 세션 2는 태그 무효, 세션 1은 일반 정비 기록, 맨 앞 조각은 끊긴 미끼다.

## 검증
- 세 세션 모두 C 소스를 옮긴 함수의 결과가 캡처된 27 02 키와 같아 포팅이 맞음을 확인했다. CF 순번 오류 없음.
- 플래그는 출력(`cap/02_solve.txt`)에서 grep으로 뽑아 flag.txt에 저장했다(손으로 옮기지 않음).
- 표준 라이브러리만으로 재현된다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/last_stop/scripts/solve.py`**

```python
#!/usr/bin/env python3
# Last Stop - reproduction. Usage: python3 -I solve.py depot_capture.log   (standard library only)
import sys, re, hashlib, hmac, zlib, json
M32 = 0xFFFFFFFF
def rol32(v, c): return ((v << c) | (v >> (32 - c))) & M32
def maintenance_key(seed):            # port of maintenance_key.c (uint32 arithmetic)
    mixed = rol32(seed ^ 0xA3C59AC3, 7)
    mixed = (mixed + 0x6D2B79F5) & M32
    return mixed ^ rol32(seed, 13) ^ 0x1F123BB5

# 1) ISO-TP reassembly, per CAN id
msgs = []          # (line_no, ts, can_id, payload, note)
state = {}         # can_id -> dict(total, buf, sn, line, ts, bad)
for ln, line in enumerate(open(sys.argv[1]), 1):
    m = re.match(r'\((\d+\.\d+)\) (\S+) ([0-9A-Fa-f]+)#([0-9A-Fa-f]*)', line)
    cid = int(m.group(3), 16); d = bytes.fromhex(m.group(4)); ts = m.group(1)
    if cid < 0x700: continue
    t = d[0] >> 4
    if t == 0:
        msgs.append((ln, ts, cid, d[1:1 + (d[0] & 0xF)], 'SF'))
    elif t == 1:
        if cid in state: msgs.append((state[cid]['line'], state[cid]['ts'], cid, bytes(state[cid]['buf']), 'UNFINISHED %d/%d replaced at line %d' % (len(state[cid]['buf']), state[cid]['total'], ln)))
        state[cid] = dict(total=((d[0] & 0xF) << 8) | d[1], buf=bytearray(d[2:]), sn=1, line=ln, ts=ts, bad=[])
    elif t == 2:
        st = state.get(cid)
        if st is None: print('line', ln, 'CF without FF on %03X' % cid, d.hex()); continue
        if (d[0] & 0xF) != st['sn']: st['bad'].append((ln, d[0] & 0xF, st['sn']))
        st['sn'] = (st['sn'] + 1) & 0xF
        st['buf'] += d[1:]
        if len(st['buf']) >= st['total']:
            note = 'MF' + (' SEQ-ERRORS %r' % st['bad'] if st['bad'] else '')
            msgs.append((st['line'], st['ts'], cid, bytes(st['buf'][:st['total']]), note)); del state[cid]
    elif t == 3:
        msgs.append((ln, ts, cid, b'', 'FC ' + d.hex()))
for cid, st in state.items():
    msgs.append((st['line'], st['ts'], cid, bytes(st['buf']), 'UNFINISHED at EOF %d/%d' % (len(st['buf']), st['total'])))
msgs.sort()
for ln, ts, cid, p, note in msgs:
    print('%5d %s %03X %-4s len=%3d %s' % (ln, ts, cid, note, len(p), p[:24].hex() + ('...' if len(p) > 24 else '')))

# 2) sessions on 7E0/7E8, 3) decrypt + verify each record
def decrypt(seed, key, rec):
    ver, nonce, ct, tag = rec[0:1], rec[1:13], rec[13:-16], rec[-16:]
    mk = hashlib.sha256(b'TransitEDR/v1' + b'\x00' + seed.to_bytes(4, 'big') + key.to_bytes(4, 'big')).digest()
    ok = hmac.compare_digest(hmac.new(mk, ver + nonce + ct, hashlib.sha256).digest()[:16], tag)
    ks = b''; c = 0
    while len(ks) < len(ct): ks += hashlib.sha256(mk + nonce + c.to_bytes(4, 'big')).digest(); c += 1
    pt = bytes(a ^ b for a, b in zip(ct, ks))
    try: doc = zlib.decompress(pt).decode('utf-8')
    except Exception as e: doc = 'DECOMPRESS FAILED: %r' % e
    return ver, ok, doc
print()
seed = key = None; unlocked = False; sess = 0
for ln, ts, cid, p, note in msgs:
    if cid == 0x7E0 and p[:2] == b'\x10\x03': sess += 1; seed = key = None; unlocked = False; print('== session %d starts at line %d' % (sess, ln))
    elif cid == 0x7E8 and p[:2] == b'\x67\x01': seed = int.from_bytes(p[2:6], 'big'); print('   seed %08x -> computed key %08x' % (seed, maintenance_key(seed)))
    elif cid == 0x7E0 and p[:2] == b'\x27\x02': key = int.from_bytes(p[2:6], 'big'); print('   key sent %08x (matches utility: %s)' % (key, seed is not None and key == maintenance_key(seed)))
    elif cid == 0x7E8 and p[:2] == b'\x67\x02': unlocked = True; print('   unlocked')
    elif cid == 0x7E8 and p[:1] == b'\x7f': print('   negative response', p.hex(), 'at line', ln)
    elif cid == 0x7E8 and p[:3] == b'\x62\xf1\xa0':
        print('   record at line %d: %s, %d bytes, session=%d unlocked=%s' % (ln, note, len(p), sess, unlocked))
        if seed is None or not unlocked: print('     -> no unlocked session before it, cannot key it'); continue
        ver, ok, doc = decrypt(seed, maintenance_key(seed), p[3:])
        print('     version %s, HMAC tag valid: %s' % (ver.hex(), ok)); print('     plaintext:', doc)
```

**출력 원본: `work/last_stop/cap/02_solve.txt`**

```text
  135 1770000000.249129 7E1 SF   len=  3 22f190
  139 1770000000.258468 7E9 MF   len= 23 62f19053485554544c452d53594e5448455449432d3032
  145 1770000000.267114 7E1 FC 3000050000000000 len=  0 
  156 1770000000.288278 7E8 UNFINISHED 6/128 replaced at line 201 len=  6 62f1a0010000
  161 1770000000.300900 7E0 SF   len=  2 1003
  167 1770000000.311028 7E8 SF   len=  6 5003003201f4
  173 1770000000.322218 7E0 SF   len=  3 22f1a0
  179 1770000000.331467 7E8 SF   len=  3 7f2233
  183 1770000000.336575 7E0 SF   len=  2 2701
  186 1770000000.339831 7E8 SF   len=  6 6701517c09a2
  190 1770000000.349030 7E0 SF   len=  6 270257d35b74
  192 1770000000.352231 7E8 SF   len=  2 6702
  197 1770000000.360468 7E0 SF   len=  3 22f1a0
  201 1770000000.370868 7E8 MF   len=174 62f1a001683a4c2afc5ea539e6f78c66bba99c6e168d879a...
  204 1770000000.376951 7E0 FC 3000050000000000 len=  0 
  386 1770000000.742679 7E0 SF   len=  2 1003
  391 1770000000.751107 7E8 SF   len=  6 5003003201f4
  397 1770000000.764322 7E0 SF   len=  3 22f1a0
  401 1770000000.771561 7E8 SF   len=  3 7f2233
  403 1770000000.774113 7E0 SF   len=  2 2701
  409 1770000000.783406 7E8 SF   len=  6 67018e203fc1
  414 1770000000.791499 7E0 SF   len=  6 27024717f17a
  417 1770000000.799138 7E8 SF   len=  2 6702
  420 1770000000.806951 7E0 SF   len=  3 22f1a0
  422 1770000000.810606 7E8 MF   len=140 62f1a001df51325ad5aa5acd3308943143e8ee0c7d5360a2...
  426 1770000000.818965 7E0 FC 3000050000000000 len=  0 
  586 1770000001.126548 7E0 SF   len=  2 1003
  588 1770000001.129135 7E8 SF   len=  6 5003003201f4
  591 1770000001.132810 7E0 SF   len=  3 22f1a0
  596 1770000001.140608 7E8 SF   len=  3 7f2233
  602 1770000001.149347 7E0 SF   len=  2 2701
  606 1770000001.153930 7E8 SF   len=  6 6701d3076ab4
  610 1770000001.163848 7E0 SF   len=  6 27023ce71478
  614 1770000001.173338 7E8 SF   len=  2 6702
  616 1770000001.177296 7E0 SF   len=  3 22f1a0
  621 1770000001.185205 7E8 MF   len=511 62f1a001428feb6ecbeee128e3462e6ac756721f53f96722...
  700 1770000001.197420 7E0 FC 3000050000000000 len=  0 

   record at line 156: UNFINISHED 6/128 replaced at line 201, 6 bytes, session=0 unlocked=False
     -> no unlocked session before it, cannot key it
== session 1 starts at line 161
   negative response 7f2233 at line 179
   seed 517c09a2 -> computed key 57d35b74
   key sent 57d35b74 (matches utility: True)
   unlocked
   record at line 201: MF, 174 bytes, session=1 unlocked=True
     version 01, HMAC tag valid: True
     plaintext: {"vehicle":"SHUTTLE-042","kind":"maintenance","event":"brake sensor calibration","result":"passed","technician_note":"Routine depot check. No restricted incident marker."}
== session 2 starts at line 386
   negative response 7f2233 at line 401
   seed 8e203fc1 -> computed key 4717f17a
   key sent 4717f17a (matches utility: True)
   unlocked
   record at line 422: MF, 140 bytes, session=2 unlocked=True
     version 01, HMAC tag valid: False
     plaintext: {"vehicle":"SHUTTLE-042","kind":"incident","event":"incomplete export","marker":"CORRUPTED-RECORD-DO-NOT-SUBMIT"}
== session 3 starts at line 586
   negative response 7f2233 at line 596
   seed d3076ab4 -> computed key 3ce71478
   key sent 3ce71478 (matches utility: True)
   unlocked
   record at line 621: MF, 511 bytes, session=3 unlocked=True
     version 01, HMAC tag valid: True
     plaintext: {"vehicle":"SHUTTLE-042","kind":"restricted incident","event":"depot diagnostic override","marker":"LISATHON{mobility_f2e1234fab28111f1246acd9}","sequence":782,"freeze_frame":[{"tick":0,"wheel_rpm":31,"pack_mv":362735,"status":163},{"tick":125,"wheel_rpm":32,"pack_mv":364833,"status":26},{"tick":250,"wheel_rpm":54,"pack_mv":364510,"status":188},{"tick":375,"wheel_rpm":80,"pack_mv":361438,"status":113},{"tick":500,"wheel_rpm":89,"pack_mv":364686,"status":208},{"tick":625,"wheel_rpm":31,"pack_mv":364276,"status":141},{"tick":750,"wheel_rpm":63,"pack_mv":361875,"status":210},{"tick":875,"wheel_rpm":46,"pack_mv":361797,"status":51},{"tick":1000,"wheel_rpm":80,"pack_mv":362878,"status":182},{"tick":1125,"wheel_rpm":15,"pack_mv":361380,"status":17},{"tick":1250,"wheel_rpm":45,"pack_mv":363752,"status":49},{"tick":1375,"wheel_rpm":54,"pack_mv":364637,"status":37},{"tick":1500,"wheel_rpm":21,"pack_mv":362770,"status":145},{"tick":1625,"wheel_rpm":89,"pack_mv":364208,"status":70},{"tick":1750,"wheel_rpm":29,"pack_mv":361969,"status":148},{"tick":1875,"wheel_rpm":68,"pack_mv":364611,"status":122},{"tick":2000,"wheel_rpm":31,"pack_mv":361333,"status":94},{"tick":2125,"wheel_rpm":48,"pack_mv":364561,"status":199},{"tick":2250,"wheel_rpm":24,"pack_mv":363519,"status":228},{"tick":2375,"wheel_rpm":84,"pack_mv":364301,"status":253},{"tick":2500,"wheel_rpm":54,"pack_mv":361175,"status":53},{"tick":2625,"wheel_rpm":60,"pack_mv":363414,"status":97},{"tick":2750,"wheel_rpm":79,"pack_mv":362468,"status":241},{"tick":2875,"wheel_rpm":16,"pack_mv":364054,"status":2}]}
```
