# Signed Flight writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | mob, 398점 |
| 플래그 | `LISATHON{06dc7f67be73b2721c48}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 파일만 있는 문제, 제출은 팀 |
| 풀이 기록 원본 | `work/signed_flight/` (notes.md, scripts/, cap/01~05) |

## 핵심 원리
드론이 디버그 빌드라 서명 검사를 건너뛰고 모든 명령을 ACK했다. 무선 로그를 올바른 검증기(ML-DSA-65 서명, epoch 키 설치/폐기, 시각 창, 시퀀스, nonce)로 다시 재생해 "수락됐어야 할 명령"만 골라낸다. 서명이 유효해도 재전송, 폐기된 키, 아직 설치되지 않은 키로 온 명령은 거부해야 하므로 규칙의 적용 순서와 "now"의 정의가 결과를 가른다.

## 주어진 것
`flight.tlog` (587,197바이트), `pqc_drone.xml` (MAVLink 방언), `firmware_notes.txt` (서명 형식과 검증기 규칙), `root.pub`, `gcs_epoch1.pub` (ML-DSA-65 공개키 1,952바이트). 수락됐어야 할 명령의 태그(#xx)를 수락 순서대로 이으면 플래그다.

## 풀이 단계
1. **파서와 통계** (`scripts/mav.py`, `survey.py`): tlog는 [8바이트 BE 시각(us) + MAVLink 2 프레임]의 반복. 커스텀 메시지의 CRC_EXTRA는 xml에서 mavgen 방식으로 계산했다(SIG_CHUNK 163, CMD_ENVELOPE 3, CMD_ACK 16, SIG_NACK 7, KEY_ENVELOPE 215). 이 값으로 대부분의 프레임이 CRC를 통과해 계산이 맞음을 확인. 프레임 12,971개, CRC 불량 158개(무선에서 깨진 프레임, 버림).
2. **1단계 체크포인트와 미끼** (`scripts/stage1.py`): system 1의 위치 3,275점을 찍으면 글자가 된다(`LISATHON{TW0_DR0N3S_0N3_SKY}`, 체크포인트일 뿐 제출 대상 아님). 다른 드론(system 42)은 STATUSTEXT로 `LISATHON{str1ngs_w0nt_s4ve_y0u}`를 보낸다(strings로 바로 보이는 미끼).
3. **명령 타임라인** (`scripts/timeline.py`): 명령 봉투 22개, 키 봉투 2개. 거의 모든 명령에서 서명 조각 하나가 깨지고 NACK 뒤 재전송된다. 키 업데이트 2건이 797~810초에 조각이 섞여서 오고, 재전송 공격 3건(57초 TAKEOFF, 1450초 GOTO_WP2, 1500초 DROP_KIT#72)과 같은 nonce를 쓰는 SET_SPEED#a5가 있다.
4. **검증기 구현과 재생** (`scripts/verifier.py`, `pip install dilithium-py`의 `ML_DSA_65.verify(pk, m, sig, ctx=...)`):
   - 규칙: CRC 불량 프레임 폐기. 명령 = 봉투 + 조각 14개. now = 명령을 완성시킨 마지막 조각의 도착 시각. 검사 순서 (1) epoch 설치/폐기 (2) 서명 (3) |now-ts| ≤ 5000ms (4) sequence > 마지막 수락 (5) nonce 10초. 거부된 명령은 상태를 바꾸지 않는다. 키 업데이트는 루트 cert와 새 키 proof가 모두 맞을 때만 설치하고, emergency면 revoke_epoch를 즉시 폐기.
   - **수락**: ARM#06, TAKEOFF#dc, GOTO_WP1#7f, GOTO_WP2#67, GOTO_WP3#be, HOLD#73, GOTO_DROP#b2, DROP_KIT#72, RTL#1c, LAND#48
   - 키 업데이트 27019(804.92초 완성): cert 불량 → 거부(공격자가 자기 키로 만든 것). 59863(810.09초 완성): 둘 다 정상 → 설치, epoch 1 폐기.
5. **진단** (`scripts/diag.py`): DROP_KIT#b0, LAND#a0은 어떤 키로도 검증되지 않는다. DROP_KIT#49, RTL#dd는 가짜 epoch-2 키로만 된다. DROP_KIT#84, GOTO_WP9#24는 epoch 1 키로는 유효하지만 폐기 뒤라 거부.
   - **유일하게 해석이 들어간 판단**: GOTO_DROP#1d는 진짜 epoch-2 키로 유효하지만 807.15초에 완성됐고 진짜 키는 810.09초에 설치됐다. 규칙 1(설치된 epoch)에서 거부했다. GCS가 900초에 GOTO_DROP#b2로 다시 보낸 것이 이 해석을 뒷받침한다.
6. **플래그**: 수락 순서대로 태그를 이으면 06 dc 7f 67 be 73 b2 72 1c 48.

## 재현
```
pip install dilithium-py
python3 -I scripts/verifier.py flight.tlog pqc_drone.xml root.pub gcs_epoch1.pub out.pub     # 약 20초
```

## 검증
- 수락/거부가 실제 서명 검증 결과로 갈렸다(정상 명령 True, 변조 명령 False). 컨텍스트 문자열 없이 검증하면 전부 실패해 컨텍스트가 필수임도 확인.
- 플래그는 verifier.py 출력에서 그대로 flag.txt에 저장했다.
- 2단계 체크포인트 문자열은 찾지 못했다(플래그에는 필요 없음).

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/signed_flight/scripts/verifier.py`**

```python
#!/usr/bin/env python3
"""Replay flight.tlog through the verifier described in firmware_notes.txt.
usage: verifier.py <flight.tlog> <pqc_drone.xml> <root.pub> <gcs_epoch1.pub> <out_epoch2.pub>
Rules implemented exactly as the notes state them:
  - frames with a bad MAVLink CRC are dropped (never reach the verifier)
  - a command = envelope + 14 chunks with the same sig_id; "now" = arrival time of the last piece that completed it
  - checks in order: 1 epoch installed & not revoked, 2 ML-DSA-65 signature (ctx gcs-command), 3 |now-ts|<=5000ms,
    4 sequence > last accepted, 5 nonce not in an accepted command within the last 10 s
  - key update = key envelope + 36 chunks; installed only if root cert AND proof-by-new-key verify;
    emergency flag revokes revoke_epoch at once
"""
import sys, os, struct, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mav
from dilithium_py.ml_dsa import ML_DSA_65

tlog, xml, root_path, e1_path, out_pub = sys.argv[1:6]
msgs = mav.load_dialect(xml)
root = open(root_path, "rb").read()
keys = {1: open(e1_path, "rb").read()}      # installed keys by epoch
revoked = set()
CTX_CMD, CTX_UPD, CTX_CERT = b"pqc-drone/gcs-command/v1", b"pqc-drone/key-update/v1", b"pqc-drone/key-cert/v1"
RESULT = {0: "accepted", 1: "bad signature", 2: "replay (sequence)", 3: "replay (nonce)", 4: "timestamp out of window", 5: "unknown/revoked key epoch"}

pending = {}          # sig_id -> dict(kind, env, chunks{index:data}, total, done)
last_seq = None
nonces = []           # (accept_time_us, nonce)
accepted = []
t0 = None
anomalies = []

def complete(p):
    return p["env"] is not None and p["total"] is not None and len(p["chunks"]) == p["total"]

def blob_of(p):
    return b"".join(p["chunks"][i] for i in range(p["total"]))

def judge_command(p, now_us):
    global last_seq
    e = p["env"]; sig = blob_of(p)
    cmd = e["command"].rstrip(b"\0").decode()
    msg = "|".join([cmd, str(e["sequence"]), e["nonce"].hex(), str(e["timestamp_ms"]), str(e["key_epoch"])]).encode()
    now_ms = now_us / 1000.0
    info = dict(cmd=cmd, seq=e["sequence"], epoch=e["key_epoch"], dt_ms=now_ms - e["timestamp_ms"], siglen=len(sig))
    if e["key_epoch"] not in keys or e["key_epoch"] in revoked:
        # still report whether the signature would verify under any key we know, for the write-up
        info["sig_note"] = "sig under epoch-%d key: %s" % (e["key_epoch"], ML_DSA_65.verify(all_keys[e["key_epoch"]], msg, sig, ctx=CTX_CMD) if e["key_epoch"] in all_keys else "no such key")
        return 5, info
    if len(sig) != 3309 or not ML_DSA_65.verify(keys[e["key_epoch"]], msg, sig, ctx=CTX_CMD):
        return 1, info
    if abs(now_ms - e["timestamp_ms"]) > 5000:
        return 4, info
    if last_seq is not None and e["sequence"] <= last_seq:
        return 2, info
    if any(n == e["nonce"] and now_us - t <= 10_000_000 for t, n in nonces):
        return 3, info
    last_seq = e["sequence"]; nonces.append((now_us, e["nonce"]))
    return 0, info

all_keys = dict(keys)   # every key ever seen installed (for diagnostics only)
def judge_key_update(p, now_us):
    e = p["env"]; blob = blob_of(p)
    info = dict(bloblen=len(blob), sha_pub=hashlib.sha256(blob[:1952]).hexdigest()[:16])
    if len(blob) != 8570:
        return False, info
    new_pub, cert, proof = blob[:1952], blob[1952:1952 + 3309], blob[1952 + 3309:]
    role = bytes([e["role"]])
    cert_ok = ML_DSA_65.verify(root, role + struct.pack(">I", e["new_epoch"]) + new_pub, cert, ctx=CTX_CERT)
    proof_msg = role + struct.pack(">I", e["new_epoch"]) + struct.pack(">I", e["revoke_epoch"]) + bytes([e["flags"] & 1]) + struct.pack(">q", e["timestamp_ms"])
    proof_ok = ML_DSA_65.verify(new_pub, proof_msg, proof, ctx=CTX_UPD)
    info.update(cert_ok=cert_ok, proof_ok=proof_ok, new_pub=new_pub)
    return cert_ok and proof_ok, info

for f in mav.frames(tlog):
    t0 = t0 or f["ts"]
    if f["msgid"] not in (50000, 50001, 50005):
        continue
    if not mav.crc_ok(f, msgs):
        continue                               # corrupted on the radio: dropped
    m = msgs[f["msgid"]].decode(f["payload"]); t = (f["ts"] - t0) / 1e6
    sid = m["sig_id"]
    if f["msgid"] in (50001, 50005):
        kind = "cmd" if f["msgid"] == 50001 else "key"
        p = pending.get(sid)
        if p is None or p["done"]:
            p = pending[sid] = dict(kind=kind, env=m, chunks={}, total=None, done=False)   # new (or replayed) message starts a fresh assembly
        elif p["env"] is None:
            p["env"] = m; p["kind"] = kind
        else:
            if p["env"] != m:
                anomalies.append("t=%.3f sig_id %d: second envelope differs while assembly open" % (t, sid))
    else:
        p = pending.get(sid)
        if p is None or p["done"]:
            p = pending[sid] = dict(kind=None, env=None, chunks={}, total=None, done=False)
        data = m["data"][:m["len"]]
        if p["total"] is None:
            p["total"] = m["total"]
        elif p["total"] != m["total"]:
            anomalies.append("t=%.3f sig_id %d: total changed %d -> %d" % (t, sid, p["total"], m["total"]))
        if m["index"] >= m["total"]:
            anomalies.append("t=%.3f sig_id %d: index %d >= total" % (t, sid, m["index"])); continue
        if m["index"] in p["chunks"]:
            if p["chunks"][m["index"]] != data:
                anomalies.append("t=%.3f sig_id %d: duplicate chunk %d with DIFFERENT data (kept first)" % (t, sid, m["index"]))
            continue                           # duplicate: not a new piece
        p["chunks"][m["index"]] = data
    if p["done"] or not complete(p):
        continue
    p["done"] = True
    if p["kind"] == "cmd":
        res, info = judge_command(p, f["ts"])
        print("%9.3f CMD  sig_id=%5d %-14s epoch=%d seq=%d now-ts=%+.0fms -> %d %s %s" % (t, sid, info["cmd"], info["epoch"], info["seq"], info["dt_ms"], res, RESULT[res], info.get("sig_note", "")))
        if res == 0:
            accepted.append(info["cmd"])
    else:
        e = p["env"]
        ok, info = judge_key_update(p, f["ts"])
        print("%9.3f KEY  sig_id=%5d role=%c new_epoch=%d revoke=%d flags=%d ts_ms=%d blob=%d sha256(pub)[:16]=%s cert_ok=%s proof_ok=%s -> %s" % (
            t, sid, e["role"], e["new_epoch"], e["revoke_epoch"], e["flags"], e["timestamp_ms"], info["bloblen"], info["sha_pub"], info.get("cert_ok"), info.get("proof_ok"), "INSTALLED" if ok else "rejected"))
        if ok:
            keys[e["new_epoch"]] = info["new_pub"]; all_keys[e["new_epoch"]] = info["new_pub"]
            if e["flags"] & 1:
                revoked.add(e["revoke_epoch"]); print("          epoch %d revoked immediately (emergency)" % e["revoke_epoch"])
            open(out_pub, "wb").write(info["new_pub"])
            print("          genuine epoch-%d public key written, sha256=%s" % (e["new_epoch"], hashlib.sha256(info["new_pub"]).hexdigest()))

print("\nnever completed:", [(sid, p["kind"], "env" if p["env"] else "no env", len(p["chunks"]), p["total"]) for sid, p in pending.items() if not p["done"]])
print("anomalies:", anomalies)
print("accepted commands in order:", accepted)
tags = [c.split("#")[1] for c in accepted]
print("FLAG: LISATHON{%s}" % "".join(tags))
```

**스크립트: `work/signed_flight/scripts/mav.py`**

```python
#!/usr/bin/env python3
"""MAVLink 2 .tlog reader for the PQC drone dialect (stdlib only).
Each record: 8-byte big-endian timestamp (us) + one MAVLink 2 frame."""
import struct, re

def x25(data, crc=0xFFFF):
    for b in data:
        t = b ^ (crc & 0xFF)
        t = (t ^ (t << 4)) & 0xFF
        crc = ((crc >> 8) ^ (t << 8) ^ (t << 3) ^ (t >> 4)) & 0xFFFF
    return crc

SIZES = {"uint64_t": 8, "int64_t": 8, "double": 8, "uint32_t": 4, "int32_t": 4, "float": 4,
         "uint16_t": 2, "int16_t": 2, "uint8_t": 1, "int8_t": 1, "char": 1}
FMT = {"uint64_t": "Q", "int64_t": "q", "uint32_t": "I", "int32_t": "i", "uint16_t": "H", "int16_t": "h", "uint8_t": "B", "int8_t": "b", "char": "c", "float": "f", "double": "d"}

class Msg:
    def __init__(self, mid, name, fields):
        self.id, self.name = mid, name
        parsed = []
        for typ, fname in fields:
            m = re.match(r"(\w+)\[(\d+)\]$", typ)
            base, n = (m.group(1), int(m.group(2))) if m else (typ, 0)
            parsed.append((base, n, fname))
        self.wire = sorted(parsed, key=lambda f: -SIZES[f[0]])  # stable, like mavgen
        crc = x25((name + " ").encode())
        for base, n, fname in self.wire:
            crc = x25((base + " ").encode(), crc)
            crc = x25((fname + " ").encode(), crc)
            if n:
                crc = x25(bytes([n]), crc)
        self.crc_extra = (crc & 0xFF) ^ (crc >> 8)
        self.size = sum(SIZES[b] * (n or 1) for b, n, _ in self.wire)

    def decode(self, payload):
        p = payload + b"\0" * (self.size - len(payload))   # MAVLink 2 trailing-zero truncation
        out = {}; o = 0
        for base, n, fname in self.wire:
            sz = SIZES[base]
            if n:
                raw = p[o:o + sz * n]
                out[fname] = raw if sz == 1 else list(struct.unpack("<%d%s" % (n, FMT[base]), raw))
                o += sz * n
            else:
                out[fname] = struct.unpack("<" + FMT[base], p[o:o + sz])[0]
                o += sz
        return out

def load_dialect(xml_path):
    import xml.etree.ElementTree as ET
    msgs = {}
    for m in ET.parse(xml_path).getroot().iter("message"):
        fields = [(f.get("type"), f.get("name")) for f in m.findall("field")]
        msgs[int(m.get("id"))] = Msg(int(m.get("id")), m.get("name"), fields)
    # the three common.xml messages the log uses
    msgs[0] = Msg(0, "HEARTBEAT", [("uint8_t", "type"), ("uint8_t", "autopilot"), ("uint8_t", "base_mode"), ("uint32_t", "custom_mode"), ("uint8_t", "system_status"), ("uint8_t_mavlink_version", "mavlink_version")][:5] + [("uint8_t", "mavlink_version")])
    msgs[0].crc_extra = 50   # HEARTBEAT uses type name uint8_t_mavlink_version in the CRC; use the published constant
    msgs[33] = Msg(33, "GLOBAL_POSITION_INT", [("uint32_t", "time_boot_ms"), ("int32_t", "lat"), ("int32_t", "lon"), ("int32_t", "alt"), ("int32_t", "relative_alt"), ("int16_t", "vx"), ("int16_t", "vy"), ("int16_t", "vz"), ("uint16_t", "hdg")])
    msgs[253] = Msg(253, "STATUSTEXT", [("uint8_t", "severity"), ("char[50]", "text")])
    return msgs

def frames(path):
    """yield dict per record; stops/reports on framing errors."""
    d = open(path, "rb").read(); o = 0; n = 0
    while o < len(d):
        if o + 8 + 12 > len(d):
            yield dict(n=n + 1, off=o, error="truncated tail %d bytes" % (len(d) - o)); return
        ts = struct.unpack(">Q", d[o:o + 8])[0]
        if d[o + 8] != 0xFD:
            yield dict(n=n + 1, off=o, error="no 0xFD magic (byte %#x)" % d[o + 8]); return
        ln, inc, cmp_, seq, sysid, compid = d[o + 9:o + 15]
        mid = int.from_bytes(d[o + 15:o + 18], "little")
        end = o + 18 + ln
        payload = d[o + 18:end]
        crc = struct.unpack("<H", d[end:end + 2])[0]
        sig = d[end + 2:end + 15] if inc & 1 else b""
        n += 1
        yield dict(n=n, off=o, ts=ts, len=ln, inc=inc, cmp=cmp_, seq=seq, sysid=sysid, compid=compid, msgid=mid,
                   payload=payload, crc=crc, hdr=d[o + 9:o + 18], sig=sig)
        o = end + 2 + len(sig)

def crc_ok(f, msgs):
    m = msgs.get(f["msgid"])
    if not m:
        return None
    return x25(f["hdr"] + f["payload"] + bytes([m.crc_extra])) == f["crc"]
```

**출력 원본: `work/signed_flight/cap/04_verifier.txt`**

```text
# 2026-12-12T00:17:17Z verifier.py
   41.650 CMD  sig_id=12774 ARM#06         epoch=1 seq=1797055204773 now-ts=+1703ms -> 0 accepted 
   56.650 CMD  sig_id=29685 TAKEOFF#dc     epoch=1 seq=1797055205713 now-ts=+1760ms -> 0 accepted 
   58.850 CMD  sig_id=29685 TAKEOFF#dc     epoch=1 seq=1797055205713 now-ts=+3960ms -> 2 replay (sequence) 
  121.735 CMD  sig_id=34727 GOTO_WP1#7f    epoch=1 seq=1797055210014 now-ts=+1796ms -> 0 accepted 
  206.650 CMD  sig_id=49268 DROP_KIT#b0    epoch=1 seq=1797055213148 now-ts=+1772ms -> 1 bad signature 
  301.650 CMD  sig_id=57042 GOTO_WP2#67    epoch=1 seq=1797055216548 now-ts=+1758ms -> 0 accepted 
  521.650 CMD  sig_id=26533 GOTO_WP3#be    epoch=1 seq=1797055222190 now-ts=+1745ms -> 0 accepted 
  528.650 CMD  sig_id=30663 SET_SPEED#a5   epoch=1 seq=1797055225305 now-ts=+1688ms -> 3 replay (nonce) 
  656.650 CMD  sig_id= 3789 LAND#a0        epoch=1 seq=1797055227621 now-ts=+1719ms -> 1 bad signature 
  701.650 CMD  sig_id=43398 HOLD#73        epoch=1 seq=1797055232286 now-ts=+1772ms -> 0 accepted 
  804.920 KEY  sig_id=27019 role=G new_epoch=2 revoke=1 flags=1 ts_ms=1797059598000 blob=8570 sha256(pub)[:16]=d59b54693477e75a cert_ok=False proof_ok=True -> rejected
  807.150 CMD  sig_id=62620 GOTO_DROP#1d   epoch=2 seq=1797055235063 now-ts=+1704ms -> 5 unknown/revoked key epoch sig under epoch-2 key: no such key
  810.090 KEY  sig_id=59863 role=G new_epoch=2 revoke=1 flags=1 ts_ms=1797059603000 blob=8570 sha256(pub)[:16]=4fd0a642e31cd6fd cert_ok=True proof_ok=True -> INSTALLED
          epoch 1 revoked immediately (emergency)
          genuine epoch-2 public key written, sha256=4fd0a642e31cd6fd374516fd82209ea52addc40f24038c8c227c8c0a5ec2feb2
  901.735 CMD  sig_id=41007 GOTO_DROP#b2   epoch=2 seq=1797055236575 now-ts=+1834ms -> 0 accepted 
  951.650 CMD  sig_id=41406 DROP_KIT#49    epoch=2 seq=1797055239079 now-ts=+1736ms -> 1 bad signature 
 1001.650 CMD  sig_id=24428 DROP_KIT#72    epoch=2 seq=1797055241621 now-ts=+1779ms -> 0 accepted 
 1101.650 CMD  sig_id=18508 DROP_KIT#84    epoch=1 seq=1797055246293 now-ts=+1681ms -> 5 unknown/revoked key epoch sig under epoch-1 key: True
 1201.650 CMD  sig_id=61520 RTL#dd         epoch=2 seq=1797055247774 now-ts=+1707ms -> 1 bad signature 
 1301.650 CMD  sig_id=13754 RTL#1c         epoch=2 seq=1797055249978 now-ts=+1775ms -> 0 accepted 
 1401.650 CMD  sig_id=29751 GOTO_WP9#24    epoch=1 seq=1797055250957 now-ts=+1727ms -> 5 unknown/revoked key epoch sig under epoch-1 key: True
 1451.650 CMD  sig_id=57042 GOTO_WP2#67    epoch=1 seq=1797055216548 now-ts=+1151758ms -> 5 unknown/revoked key epoch sig under epoch-1 key: True
 1501.650 CMD  sig_id=24428 DROP_KIT#72    epoch=2 seq=1797055241621 now-ts=+501779ms -> 4 timestamp out of window 
 1651.650 CMD  sig_id=55422 LAND#48        epoch=2 seq=1797055255085 now-ts=+1748ms -> 0 accepted 

never completed: [(23123, 'cmd', 'env', 13, 14)]
anomalies: []
accepted commands in order: ['ARM#06', 'TAKEOFF#dc', 'GOTO_WP1#7f', 'GOTO_WP2#67', 'GOTO_WP3#be', 'HOLD#73', 'GOTO_DROP#b2', 'DROP_KIT#72', 'RTL#1c', 'LAND#48']
FLAG: LISATHON{06dc7f67be73b2721c48}
```
