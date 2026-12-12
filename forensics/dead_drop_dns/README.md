# Dead Drop DNS writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Forensics / fin, 299점 |
| 플래그 | `LISATHON{dga_r3c0nstruct10n_dns_txt_3xf1l}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 파일만 있는 문제, 제출은 팀 |
| 풀이 기록 원본 | `work/dead_drop_dns/` (notes.md, scripts/, cap/) |

## 핵심 원리
DGA는 시드와 날짜로 매일 다른 도메인을 만든다. 시드를 알면 방어자도 같은 목록을 만들어 트래픽에서 C2 질의만 골라낼 수 있다. 유출 데이터는 DNS TXT 응답에 base32로 실려 있었고 한 바이트 XOR(0x5A)이라 키만 알면 풀린다. 키와 시드는 디스크가 아니라 메모리에만 있었다(파일리스 .NET RAT).

## 주어진 것
`mem.raw` (2 MiB), `capture.pcap` (21,379바이트, DNS 216패킷), `yara_hint.txt`, `README.txt`. 서버 없음.

## 풀이 단계
1. **메모리 문자열**: `strings -n 5 -t x data/mem.raw` → 문자열 9줄뿐.
   - 0x50000: `C2CONFIG|XORKEY=5A5A5A5A|DGA_SEED=beacon-2026`
   - 0x50100: `DGA_ALGO=md5(seed + YYYYMMDD + seq2)[:12].com`
   - 0x50200: `EXFIL_PROTO=DNS_TXT_BASE32_XOR|CHUNK_FORMAT=seq2:payload`
   - 0x40000: `mscoree.dll`, `System.Reflection.Assembly`, `LoadFrom` (반사 로드 흔적)
   설정이 평문이라 Volatility나 디컴파일은 필요 없었다.
2. **pcap DNS 덤프**: `python3 -I scripts/dns_dump.py data/capture.pcap` (scapy). 216패킷 전부 DNS, 10.20.4.14 ↔ 8.8.8.8, 2026-11-28~30. 응답 19개 중 TXT 8개가 16진수 12자리 도메인이고 형식이 `00:<base32>` … `07:GUUCG5CQ`. 나머지 응답은 SPF/DMARC/DKIM 잡음.
3. **DGA 재현과 복원**: `python3 -I scripts/solve.py data/mem.raw data/capture.pcap out`
   - 설정값은 mem.raw에서 정규식으로 읽는다(손으로 옮기지 않음). 날짜 3개 × seq 00~99 도메인을 생성해 pcap 질의와 대조.
   - 16진수 도메인 질의 135개가 전부 DGA와 일치(하루 45개씩). TXT 응답은 20261129의 seq 00~07에만 있고 TXT 앞의 seq2와 DGA의 seq가 8개 모두 일치.
   - base32 디코딩(패딩 보정) 후 XOR 0x5A: 341바이트 문서. "… Recovered flag: LISATHON{dga_r3c0nstruct10n_dns_txt_3xf1l} …"
4. **남은 데이터 점검** (`scripts/memcheck.py`): mem.raw에서 0이 아닌 구역은 네 페이지뿐. 0x70000의 base64 덩어리는 엔트로피 7.93의 무작위 채움이고 다른 설정이나 미끼 플래그는 없다.

## 검증
- 135개 질의 전부가 재현한 DGA와 일치했다(DGA가 아닌 16진수 도메인 0개).
- solve.py를 두 번 돌려 같은 결과. 플래그 후보는 복원 문서의 "Recovered flag:" 줄 하나뿐.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/dead_drop_dns/scripts/solve.py`**

```python
#!/usr/bin/env python3
# Dead Drop DNS - reproduction. Usage: python3 -I solve.py mem.raw capture.pcap outdir   (needs scapy)
import sys, re, hashlib, base64, datetime, collections
from scapy.all import rdpcap, DNS, IP
mem = open(sys.argv[1], 'rb').read(); out = sys.argv[3]

# 1) config from memory (values are read from the image, not typed)
cfg = {}
for m in re.finditer(rb'[A-Z0-9_]+=[^|\x00]+', mem[mem.find(b'C2CONFIG|'):mem.find(b'C2CONFIG|') + 0x400]):
    k, v = m.group(0).split(b'=', 1); cfg[k.decode()] = v.decode()
print('config:', cfg)
key = bytes.fromhex(cfg['XORKEY']); seed = cfg['DGA_SEED']

# 2) DGA: md5(seed + YYYYMMDD + seq2)[:12] + ".com"
def dga(day, seq): return hashlib.md5((seed + day + '%02d' % seq).encode()).hexdigest()[:12] + '.com'

# 3) walk the pcap
pk = rdpcap(sys.argv[2])
days = sorted({datetime.datetime.fromtimestamp(float(p.time), datetime.timezone.utc).strftime('%Y%m%d') for p in pk})
print('capture days (UTC):', days)
gen = {dga(d, s): (d, s) for d in days for s in range(100)}
q_dga = collections.Counter(); q_other_hex = collections.Counter(); chunks = {}
for p in pk:
    d = p[DNS]; qn = d.qd.qname.decode().rstrip('.')
    day = datetime.datetime.fromtimestamp(float(p.time), datetime.timezone.utc).strftime('%Y%m%d')
    if qn in gen:
        if d.qr == 0: q_dga[(day,) + gen[qn]] += 1
        for j in range(d.ancount):
            rr = d.an[j]
            if rr.type == 16:
                txt = b''.join(rr.rdata) if isinstance(rr.rdata, list) else rr.rdata
                chunks.setdefault(gen[qn], []).append((day, qn, txt.decode()))
    elif re.fullmatch(r'[0-9a-f]{12}\.com', qn) and d.qr == 0:
        q_other_hex[day] += 1
print('queries to generated domains per (pcap day, dga day):', collections.Counter((k[0], k[1]) for k in q_dga for _ in range(q_dga[k])))
print('hex-looking queries NOT produced by the DGA, per day:', dict(q_other_hex))

# 4) reassemble by the DGA seq (cross-checked with the seq2 prefix in the TXT)
doc = b''
for (day, seq) in sorted(chunks):
    for (pday, qn, txt) in chunks[(day, seq)]:
        pre, payload = txt.split(':', 1)
        assert int(pre) == seq, (pre, seq)
        payload += '=' * (-len(payload) % 8)
        raw = base64.b32decode(payload)
        dec = bytes(b ^ key[i % len(key)] for i, b in enumerate(raw))
        print(day, '%02d' % seq, qn, len(raw), repr(dec))
        doc += dec
open(out + '/document.bin', 'wb').write(doc)
print('--- document ---'); print(doc.decode('utf-8', 'replace'))
print('flags:', re.findall(rb'LISATHON\{[^}]*\}', doc))
```

**출력 원본: `work/dead_drop_dns/cap/03_solve.txt`**

```text
config: {'XORKEY': '5A5A5A5A', 'DGA_SEED': 'beacon-2026', 'DGA_ALGO': 'md5(seed + YYYYMMDD + seq2)[:12].com', 'EXFIL_PROTO': 'DNS_TXT_BASE32_XOR', 'CHUNK_FORMAT': 'seq2:payload', 'BEACON_INTERVAL': '300', 'JITTER': '0.2', 'USERAGENT': 'MeridianUpdate/2.1'}
capture days (UTC): ['20261128', '20261129', '20261130']
queries to generated domains per (pcap day, dga day): Counter({('20261128', '20261128'): 45, ('20261129', '20261129'): 45, ('20261130', '20261130'): 45})
hex-looking queries NOT produced by the DGA, per day: {}
20261129 00 6fef8f9bff4d.com 48 b'LISATHON INCIDENT RESPONSE \xe2\x80\x94 EXFILTRATED DOCUM'
20261129 01 ea02e0e102bc.com 48 b'ENT\n============================================'
20261129 02 fd1c7c71e18a.com 48 b'\nHost: FIN-WS-014\nImplant: fileless .NET RAT (re'
20261129 03 db6028717357.com 48 b'flective load)\nC2: date-based DGA, DNS TXT exfil'
20261129 04 67325f6608ef.com 48 b'\nStolen: quarterly treasury forecast\n\nRecovered '
20261129 05 3f9221a2db2e.com 48 b'flag: LISATHON{dga_r3c0nstruct10n_dns_txt_3xf1l}'
20261129 06 b3dde0f5813c.com 48 b'\nAnalyst note: the key and seed live only in mem'
20261129 07 3432a9a40d46.com 5 b'ory.\n'
--- document ---
LISATHON INCIDENT RESPONSE — EXFILTRATED DOCUMENT
============================================
Host: FIN-WS-014
Implant: fileless .NET RAT (reflective load)
C2: date-based DGA, DNS TXT exfil
Stolen: quarterly treasury forecast

Recovered flag: LISATHON{dga_r3c0nstruct10n_dns_txt_3xf1l}
Analyst note: the key and seed live only in memory.

flags: [b'LISATHON{dga_r3c0nstruct10n_dns_txt_3xf1l}']
```
