# Timestomp Tango writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | fin (디스크 포렌식), 300점 |
| 플래그 | `LISATHON{si_vs_fn_usn_j0urn4l_4ds_r3c0v3ry}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 파일만 있는 문제, 제출은 팀 |
| 풀이 기록 원본 | `work/timestomp_tango/` (notes.md, scripts/, cap/01~09) |

## 핵심 원리
타임스톰프 도구는 $STANDARD_INFORMATION의 시각만 바꾼다. $FILE_NAME 속성의 시각과 USN 저널($J)의 FILE_CREATE 레코드에는 실제 시각이 남는다. 악성코드가 떨어뜨린 config는 다른 파일의 대체 데이터 스트림(ADS)에 숨어 있었고, 그 봉인 키는 포렌식으로 복원한 "실제 설치 시각"의 FILETIME 정수였다.

## 주어진 것
`54_triage.zip`: `disk.vhd` (동적 VHD, 48MB NTFS 파티션 1개), `MFT` (4MB), `$J` (67KB), `EDR_timeline.csv`, `README.txt`.

## 풀이 단계
1. **도구 준비**: `apt-get update && apt-get install sleuthkit`. 동적 VHD(`conectix`)는 `pip install dissect.hypervisor` + `scripts/vhd2raw.py`로 raw 변환. MBR 파티션 1개, 시작 섹터 2048.
2. **파일 목록**:
   ```
   mmls disk.raw; fsstat -o 2048 disk.raw; fls -r -p -o 2048 disk.raw
   ```
   `ProgramData/Updater/svchost_update.exe` (71), `…/Startup/updater.bat` (79), 루트의 `Q4_bonus_letter.docx` (64), 그리고 **ADS `Q4_bonus_letter.docx:conf` (64-128-4)**.
3. **속성과 내용** (`istat -o 2048 disk.raw <inode>`, `icat -o 2048 disk.raw 64-128-4`):
   - 71 svchost_update.exe: $SI 네 시각 모두 2019-05-01 09:00:00.000000000, $FN 네 시각 모두 2026-11-30 02:13:57.482193000 → **타임스톰프**.
   - 79 updater.bat: `start "" "C:\ProgramData\Updater\svchost_update.exe"` → 시작프로그램 폴더 지속성.
   - 64:conf (245바이트): `UPDCFG/2`, `seal=xor(sha256-ctr(key=sha256(ascii_decimal(install_filetime))))`, `install_filetime=<set at drop; not stored here>`, `blob=<116 hex>`.
4. **USN 저널과 MFT 원시값** (`python3 -I scripts/parse_ntfs.py usn '$J'`, `… mft MFT`): 모두 UTC.
   - 11-30 02:13:57.4821930 svchost_update.exe FILE_CREATE (**FILETIME 134404784374821930**, $FN 생성 시각과 동일)
   - 11-30 02:14:12.9130771 updater.bat 생성
   - 11-30 02:14:31.2809146 Q4_bonus_letter.docx NAMED_DATA_EXTEND (ADS 기록)
   - 11-30 02:14:44.6091224 svchost_update.exe BASIC_INFO_CHANGE (타임스톰프 순간)
   - EDR: 02:14:03 process_start, 02:14:20 센서 중지. ADS 기록과 타임스톰프는 센서가 꺼진 동안 일어났다.
5. **복호화 1차 실패**: FILETIME 후보 34개로 시도했지만 평문이 `LISATHON{`으로 **시작**하는지만 검사해 0건이었다. 원인은 평문이 `incident_flag=`로 시작했기 때문이고 구성 자체는 맞았다.
6. **복호화 2차 성공** (`scripts/unseal_wide.py`): 검사 조건을 "평문 어디든 LISATHON{ 포함"으로 바꿨다(오프라인, 제출이나 서버 접속 없음).
   - key = sha256("134404784374821930")의 원시 32바이트, 키스트림 블록 i = sha256(key || uint32_be(i)), i는 0부터.
   - 평문: `incident_flag=LISATHON{si_vs_fn_usn_j0urn4l_4ds_r3c0v3ry}`

사건 요약: 실제 드롭 2026-11-30 02:13:57.4821930 UTC, 실행 02:14:03 UTC(EDR), 지속성 `Startup\updater.bat`, config는 `Q4_bonus_letter.docx:conf`.

## 재현
```
python3 -I scripts/solve.py MFT '$J'
```
$SI 생성 < $FN 생성인 파일을 찾고, $J의 FILE_CREATE 시각과 같은지 확인하고, MFT 안의 ADS(resident)에서 blob을 읽어 복호화한다.

## 검증
- $FN 생성 시각과 $J의 FILE_CREATE 시각이 같은 FILETIME 정수로 일치한다.
- solve.py가 처음부터 같은 플래그를 출력했고 flag.txt는 그 출력에서 그대로 저장했다.
- 주어진 MFT는 디스크의 $MFT와 앞 81,920바이트가 같다. raw 디스크 전체 문자열 검색에서 다른 단서는 없었다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/timestomp_tango/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Timestomp Tango solve (stdlib only): python3 -I solve.py <raw $MFT> <$J>
1. $MFT: find the record whose $SI creation time is older than its $FN creation time (timestomp) -> real drop time = $FN created
2. $J : confirm the same FILETIME on the FILE_CREATE record for that file
3. $MFT: find the named $DATA stream (ADS) holding the UPDCFG config, read blob
4. key = sha256(ascii decimal FILETIME); keystream block i = sha256(key || uint32_be(i)); plaintext = blob XOR keystream
"""
import sys, struct, hashlib, re

def records(path):
    d = open(path, "rb").read()
    for i in range(len(d) // 1024):
        r = bytearray(d[i * 1024:(i + 1) * 1024])
        if r[:4] != b"FILE":
            continue
        uo, uc = struct.unpack("<HH", r[4:8])
        for k in range(1, uc):
            r[k * 512 - 2:k * 512] = r[uo + 2 * k:uo + 2 * k + 2]
        flags = struct.unpack("<H", r[22:24])[0]
        o = struct.unpack("<H", r[20:22])[0]
        si = fn = name = None; streams = {}
        while o + 8 <= 1024:
            t, ln = struct.unpack("<II", r[o:o + 8])
            if t == 0xFFFFFFFF or ln == 0:
                break
            nonres, nlen, noff = r[o + 8], r[o + 9], struct.unpack("<H", r[o + 10:o + 12])[0]
            an = bytes(r[o + noff:o + noff + 2 * nlen]).decode("utf-16le")
            if not nonres:
                clen, coff = struct.unpack("<IH", r[o + 16:o + 22])
                c = bytes(r[o + coff:o + coff + clen])
                if t == 0x10: si = struct.unpack("<4Q", c[:32])
                if t == 0x30: fn = struct.unpack("<4Q", c[8:40]); name = c[66:66 + 2 * c[64]].decode("utf-16le")
                if t == 0x80 and an: streams[an] = c
            o += ln
        yield i, flags, name, si, fn, streams

mft_path, j_path = sys.argv[1], sys.argv[2]
stomped = []; conf = None
for i, flags, name, si, fn, streams in records(mft_path):
    if si and fn and flags & 1 and si[0] < fn[0]:
        stomped.append((i, flags, name, si[0], fn[0]))
    for sn, c in streams.items():
        if c.startswith(b"UPDCFG"):
            conf = (i, name, sn, c)
print("records with $SI created earlier than $FN created (timestomp):")
for i, flags, name, s, f in stomped:
    print("  rec %d %-20s %s  $SI.C=%d  $FN.C=%d" % (i, name, "dir" if flags & 2 else "file", s, f))
exe = [x for x in stomped if not x[1] & 2]
assert len(exe) == 1
rec, _, exe_name, _, install_ft = exe[0]

j = open(j_path, "rb").read(); o = 0; created = None
while o + 60 <= len(j):
    ln = struct.unpack("<I", j[o:o + 4])[0]
    if ln == 0:
        o += 8; continue
    fref, pref, usn, ts, reason = struct.unpack("<QQQQI", j[o + 8:o + 44])
    if fref & 0xFFFFFFFFFFFF == rec and reason == 0x100:
        created = ts
    o += (ln + 7) & ~7
print("USN FILE_CREATE timestamp for rec %d (%s): %s" % (rec, exe_name, created))
assert created == install_ft
print("install_filetime =", install_ft)

i, name, sn, c = conf
print("config stream: rec %d %s:%s (%d bytes)" % (i, name, sn, len(c)))
blob = bytes.fromhex(re.search(rb"^blob=([0-9a-f]+)$", c, re.M).group(1).decode())
key = hashlib.sha256(str(install_ft).encode()).digest()
ks = b"".join(hashlib.sha256(key + struct.pack(">I", n)).digest() for n in range((len(blob) + 31) // 32))
pt = bytes(a ^ b for a, b in zip(blob, ks)).decode()
print("plaintext:", pt)
print("FLAG:", re.search(r"LISATHON\{[^}]*\}", pt).group(0))
```

**스크립트: `work/timestomp_tango/scripts/parse_ntfs.py`**

```python
#!/usr/bin/env python3
"""parse_ntfs.py mft <MFT> | usn <$J>   (stdlib only)
mft: every in-use/deleted FILE record with raw FILETIME ints for $SI and $FN, plus attribute list (named $DATA = ADS)
usn: every USN_RECORD_V2 with raw FILETIME int, reason flags, file/parent refs
"""
import sys, struct, datetime

def ft(v):
    try:
        return (datetime.datetime(1601, 1, 1) + datetime.timedelta(microseconds=v // 10)).strftime("%Y-%m-%d %H:%M:%S.%f") + "%d" % (v % 10)
    except OverflowError:
        return "INVALID"

REASONS = [(0x1,"DATA_OVERWRITE"),(0x2,"DATA_EXTEND"),(0x4,"DATA_TRUNCATION"),(0x10,"NAMED_DATA_OVERWRITE"),(0x20,"NAMED_DATA_EXTEND"),
 (0x40,"NAMED_DATA_TRUNCATION"),(0x100,"FILE_CREATE"),(0x200,"FILE_DELETE"),(0x400,"EA_CHANGE"),(0x800,"SECURITY_CHANGE"),
 (0x1000,"RENAME_OLD_NAME"),(0x2000,"RENAME_NEW_NAME"),(0x4000,"INDEXABLE_CHANGE"),(0x8000,"BASIC_INFO_CHANGE"),(0x10000,"HARD_LINK_CHANGE"),
 (0x20000,"COMPRESSION_CHANGE"),(0x40000,"ENCRYPTION_CHANGE"),(0x80000,"OBJECT_ID_CHANGE"),(0x100000,"REPARSE_POINT_CHANGE"),
 (0x200000,"STREAM_CHANGE"),(0x80000000,"CLOSE")]

def fixup(rec):
    rec = bytearray(rec)
    uo, uc = struct.unpack("<HH", rec[4:8])
    usa = rec[uo:uo + 2 * uc]
    for i in range(1, uc):
        end = i * 512
        if end <= len(rec) and rec[end - 2:end] == usa[0:2]:
            rec[end - 2:end] = usa[2 * i:2 * i + 2]
    return bytes(rec)

def mft(path):
    d = open(path, "rb").read()
    n = len(d) // 1024
    print("records:", n)
    for i in range(n):
        raw = d[i * 1024:(i + 1) * 1024]
        if raw[:4] != b"FILE":
            if raw.strip(b"\0"):
                print("rec %d: non-FILE non-empty: %r" % (i, raw[:32]))
            continue
        r = fixup(raw)
        seq, links, aoff, flags, used = struct.unpack("<HHHHI", r[16:28])
        recno = struct.unpack("<I", r[44:48])[0]
        print("=== rec %d (hdr no %d) seq %d flags %#x (%s%s) used %d" % (i, recno, seq, flags, "IN_USE" if flags & 1 else "DELETED", " DIR" if flags & 2 else "", used))
        o = aoff
        while o + 8 <= 1024:
            t, ln = struct.unpack("<II", r[o:o + 8])
            if t == 0xFFFFFFFF or ln == 0:
                break
            nonres, nlen, noff = r[o + 8], r[o + 9], struct.unpack("<H", r[o + 10:o + 12])[0]
            name = r[o + noff:o + noff + 2 * nlen].decode("utf-16le") if nlen else ""
            if not nonres:
                clen, coff = struct.unpack("<IH", r[o + 16:o + 22])
                c = r[o + coff:o + coff + clen]
            else:
                c = None
                rsize = struct.unpack("<Q", r[o + 48:o + 56])[0]
            if t == 0x10:
                v = struct.unpack("<4Q", c[:32])
                print("  $SI  C=%d M=%d E=%d A=%d" % v)
                print("       C=%s M=%s E=%s A=%s" % tuple(ft(x) for x in v))
            elif t == 0x30:
                par = struct.unpack("<Q", c[:8])[0]
                v = struct.unpack("<4Q", c[8:40])
                fn = c[66:66 + 2 * c[64]].decode("utf-16le")
                print("  $FN  name=%r ns=%d parent=%d-%d" % (fn, c[65], par & 0xFFFFFFFFFFFF, par >> 48))
                print("       C=%d M=%d E=%d A=%d" % v)
                print("       C=%s M=%s E=%s A=%s" % tuple(ft(x) for x in v))
            elif t == 0x80:
                if c is not None:
                    print("  $DATA name=%r resident size=%d content=%r" % (name, len(c), c[:300]))
                else:
                    print("  $DATA name=%r non-resident size=%d" % (name, rsize))
            else:
                print("  attr %#x name=%r %s len=%d" % (t, name, "nonres" if nonres else "res", ln))
            o += ln
        slack = r[used:]
        if slack.strip(b"\0"):
            print("  SLACK after used size (%d bytes non-zero): %r" % (len(slack.strip(b"\0")), slack.strip(b"\0")[:200]))

def usn(path):
    d = open(path, "rb").read()
    o = 0; n = 0
    while o + 60 <= len(d):
        ln = struct.unpack("<I", d[o:o + 4])[0]
        if ln == 0:
            o += 8; continue
        maj, mi, fref, pref, u, ts, reason, src, sec, attrs, nlen, noff = struct.unpack("<HHQQQQIIIIHH", d[o + 4:o + 60])
        if maj != 2 or ln < 60 or ln > 600:
            print("?? at %d ln=%d maj=%d" % (o, ln, maj)); o += 8; continue
        name = d[o + noff:o + noff + nlen].decode("utf-16le", "replace")
        rs = "|".join(nm for bit, nm in REASONS if reason & bit)
        n += 1
        print("%4d off=%6d usn=%8d ts=%d %s file=%d-%d parent=%d-%d attrs=%#x %-28s %s" % (n, o, u, ts, ft(ts), fref & 0xFFFFFFFFFFFF, fref >> 48, pref & 0xFFFFFFFFFFFF, pref >> 48, attrs, name, rs))
        o += (ln + 7) & ~7
    print("records:", n, "file size:", len(d))

{"mft": mft, "usn": usn}[sys.argv[1]](sys.argv[2])
```

**출력 원본: `work/timestomp_tango/cap/04_usn.txt`**

```text
# 2026-12-12T00:10:25Z parse_ntfs.py usn $J
   1 off= 65536 usn=   65536 ts=134402974960453917 2026-11-27 23:58:16.0453917 file=64-1 parent=5-5 attrs=0x20 Q4_bonus_letter.docx         FILE_CREATE
   2 off= 65640 usn=   65640 ts=134402974960455019 2026-11-27 23:58:16.0455019 file=64-1 parent=5-5 attrs=0x20 Q4_bonus_letter.docx         DATA_EXTEND|FILE_CREATE
   3 off= 65744 usn=   65744 ts=134402974960465307 2026-11-27 23:58:16.0465307 file=64-1 parent=5-5 attrs=0x20 Q4_bonus_letter.docx         DATA_EXTEND|FILE_CREATE|CLOSE
   4 off= 65848 usn=   65848 ts=134403038491350771 2026-11-28 01:44:09.1350771 file=68-1 parent=67-1 attrs=0x20 notes.txt                    DATA_OVERWRITE
   5 off= 65928 usn=   65928 ts=134403038491351645 2026-11-28 01:44:09.1351645 file=68-1 parent=67-1 attrs=0x20 notes.txt                    DATA_OVERWRITE|DATA_EXTEND
   6 off= 66008 usn=   66008 ts=134403038491352864 2026-11-28 01:44:09.1352864 file=68-1 parent=67-1 attrs=0x20 notes.txt                    DATA_OVERWRITE|DATA_EXTEND|CLOSE
   7 off= 66088 usn=   66088 ts=134404784373316427 2026-11-30 02:13:57.3316427 file=70-1 parent=69-1 attrs=0x10 Updater                      FILE_CREATE
   8 off= 66168 usn=   66168 ts=134404784373316845 2026-11-30 02:13:57.3316845 file=70-1 parent=69-1 attrs=0x10 Updater                      FILE_CREATE|CLOSE
   9 off= 66248 usn=   66248 ts=134404784374821930 2026-11-30 02:13:57.4821930 file=71-1 parent=70-1 attrs=0x20 svchost_update.exe           FILE_CREATE
  10 off= 66344 usn=   66344 ts=134404784374824047 2026-11-30 02:13:57.4824047 file=71-1 parent=70-1 attrs=0x20 svchost_update.exe           DATA_EXTEND|FILE_CREATE
  11 off= 66440 usn=   66440 ts=134404784374830966 2026-11-30 02:13:57.4830966 file=71-1 parent=70-1 attrs=0x20 svchost_update.exe           DATA_EXTEND|FILE_CREATE|CLOSE
  12 off= 66536 usn=   66536 ts=134404784529130771 2026-11-30 02:14:12.9130771 file=79-1 parent=78-1 attrs=0x20 updater.bat                  FILE_CREATE
  13 off= 66624 usn=   66624 ts=134404784529132401 2026-11-30 02:14:12.9132401 file=79-1 parent=78-1 attrs=0x20 updater.bat                  DATA_EXTEND|FILE_CREATE
  14 off= 66712 usn=   66712 ts=134404784529134682 2026-11-30 02:14:12.9134682 file=79-1 parent=78-1 attrs=0x20 updater.bat                  DATA_EXTEND|FILE_CREATE|CLOSE
  15 off= 66800 usn=   66800 ts=134404784712809146 2026-11-30 02:14:31.2809146 file=64-1 parent=5-5 attrs=0x20 Q4_bonus_letter.docx         NAMED_DATA_EXTEND
  16 off= 66904 usn=   66904 ts=134404784712813266 2026-11-30 02:14:31.2813266 file=64-1 parent=5-5 attrs=0x20 Q4_bonus_letter.docx         NAMED_DATA_EXTEND|CLOSE
  17 off= 67008 usn=   67008 ts=134404784846091224 2026-11-30 02:14:44.6091224 file=71-1 parent=70-1 attrs=0x20 svchost_update.exe           BASIC_INFO_CHANGE
  18 off= 67104 usn=   67104 ts=134404784846091955 2026-11-30 02:14:44.6091955 file=71-1 parent=70-1 attrs=0x20 svchost_update.exe           BASIC_INFO_CHANGE|CLOSE
  19 off= 67200 usn=   67200 ts=134404784846209467 2026-11-30 02:14:44.6209467 file=70-1 parent=69-1 attrs=0x10 Updater                      BASIC_INFO_CHANGE
  20 off= 67280 usn=   67280 ts=134404784846209969 2026-11-30 02:14:44.6209969 file=70-1 parent=69-1 attrs=0x10 Updater                      BASIC_INFO_CHANGE|CLOSE
records: 20 file size: 67360
```

**출력 원본: `work/timestomp_tango/cap/09_solve.txt`**

```text
# 2026-12-12T00:12:13Z solve.py MFT $J
records with $SI created earlier than $FN created (timestomp):
  rec 70 Updater              dir  $SI.C=132011748000000000  $FN.C=134404784373316427
  rec 71 svchost_update.exe   file  $SI.C=132011748000000000  $FN.C=134404784374821930
USN FILE_CREATE timestamp for rec 71 (svchost_update.exe): 134404784374821930
install_filetime = 134404784374821930
config stream: rec 64 Q4_bonus_letter.docx:conf (245 bytes)
plaintext: incident_flag=LISATHON{si_vs_fn_usn_j0urn4l_4ds_r3c0v3ry}

FLAG: LISATHON{si_vs_fn_usn_j0urn4l_4ds_r3c0v3ry}
```
