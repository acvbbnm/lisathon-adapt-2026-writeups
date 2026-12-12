# Anonymized, Apparently writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | med / Forensics, 298점 |
| 플래그 | `LISATHON{d3t3rm1n1st1c_u1d_r31d3nt1f1c4t10n}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 제출은 팀 |
| 풀이 기록 원본 | `work/anonymized_apparently/` (notes.md, scripts/, cap/) |

## 핵심 원리
비식별화 도구가 StudyDate/StudyTime을 그대로 남기고 StudyInstanceUID를 `sha256(name|birth_year|study_ts)`로 만들었다. 결정적 해시라서 후보 명단(예약 CSV)만 있으면 전수 대입으로 환자를 다시 식별할 수 있다. UID는 무작위거나 비밀 키가 든 HMAC이어야 한다.

## 주어진 것
- `anonymized_studies.zip` (DICOM 41개, 각 약 700바이트, 픽셀 없음), `appointments.csv` (46명, `release_requested` 열), `uid_scheme.txt`
- 서버 `https://anonymized.ctf.schlisa.org` (`GET /wado/{study}/{series}/{object}?name=&birth_year=`)

## 풀이 단계
1. **헤더 덤프** (`scripts/dump.py`, pydicom): PatientName=ANON, 생년월일은 비어 있지만 StudyDate/StudyTime과 Study/Series/SOP UID는 남아 있다.
2. **재식별** (오프라인): CSV의 각 환자에 대해 `make_uid(name, birth_year, StudyDate+StudyTime)`을 계산해 41개 파일의 StudyInstanceUID와 대조했다.
   ```
   python -I scripts/reidentify.py <압축 푼 폴더> data/appointments.csv
   ```
   41개 전부 CSV의 환자와 1:1로 일치했다. CSV 46명 중 5명(Robin Placeholder, Alex Doe, Casey Example, Jordan Sample, Test Patient)은 대응 파일이 없는 미끼 행이다.
3. **공개 승인된 스터디 고르기**: `release_requested=YES`인 환자는 Maya Okafor(1979)이고 `anon_000.dcm`과 일치한다 (study_ts 20260110070000).
   - studyUID `1.2.826.0.1.73567855883779230597788568377`
   - seriesUID `1.2.826.0.1.3114904487947245039801608109`
   - objectUID `1.2.826.0.1.64396635480587876431152993441`
4. **원본 요청** (PC에서 실행, 클라우드 환경은 이 호스트가 막혀 있음). 인덱스 1회, WADO 1회만 보냈다.
   ```
   curl -sS -m 20 -D index.headers -o index.json https://anonymized.ctf.schlisa.org/
   curl -sS -m 30 -G -D wado.headers -o wado.body "https://anonymized.ctf.schlisa.org/wado/1.2.826.0.1.73567855883779230597788568377/1.2.826.0.1.3114904487947245039801608109/1.2.826.0.1.64396635480587876431152993441" --data-urlencode "name=Maya Okafor" --data-urlencode "birth_year=1979"
   ```
   응답: 200, application/dicom, 826바이트, sha256 `b41ac9d7f84ac2eabf798058c6673348540d4a2fbcee18187bddc93261df8d45`.
5. **받은 객체 읽기** (pydicom): 원본에는 PatientName='Maya Okafor', PatientID='MRN-10000'이 있고 (0010,21B0) Additional Patient History에 다음이 들어 있다.
   `Patient presented with recurrent symptoms. Diagnosis: LISATHON{d3t3rm1n1st1c_u1d_r31d3nt1f1c4t10n}`

## 검증
- 41/41 UID 일치로 해시 입력 형식(이름은 CSV 표기 그대로 "First Last")이 확인됐다.
- 서버가 200으로 원본을 돌려줬고, 플래그 모양 문자열은 받은 파일 전체에서 이것 하나다.
- 팀원이 같은 curl을 한 번 더 실행했을 때 Etag와 길이가 같았다.
- 참고: PC에서 넘겨받은 base64가 한 글자 모자라 디코딩에 실패했는데, DICOM 프리앰블(0바이트 128개) 구간이라 복원했고 복원한 파일의 sha256이 PC에서 계산한 값과 일치했다.

## 풀이 스크립트 (원본 그대로)

**스크립트: `work/anonymized_apparently/scripts/reidentify.py`**

```python
#!/usr/bin/env python3
# Anonymized, Apparently - offline re-identification.
# usage: python -I reidentify.py <dir with anon_*.dcm> <appointments.csv>
import sys, glob, os, csv, hashlib, pydicom

def make_uid(name, birth_year, study_ts):
    h = hashlib.sha256(f"{name}|{birth_year}|{study_ts}".encode()).hexdigest()
    return "1.2.826.0.1." + str(int(h[:24], 16))

pats = list(csv.DictReader(open(sys.argv[2], newline='')))
rows = []
for p in sorted(glob.glob(os.path.join(sys.argv[1], '**', '*.dcm'), recursive=True)):
    ds = pydicom.dcmread(p, force=True)
    ts = str(ds.StudyDate) + str(ds.StudyTime)
    hits = [r for r in pats if make_uid(r['name'], r['birth_year'], ts) == str(ds.StudyInstanceUID)]
    rows.append((os.path.basename(p), ts, str(ds.StudyInstanceUID), str(ds.SeriesInstanceUID), str(ds.SOPInstanceUID), hits, ds))
extra = set()
for f, ts, st, se, so, hits, ds in rows:
    who = "; ".join("%s|%s|rel=%s" % (r['name'], r['birth_year'], r['release_requested']) for r in hits) or "NO MATCH"
    print(f, ts, st, who)
    for e in ds:
        if e.tag not in (0x00080016,0x00080018,0x00080020,0x00080030,0x00080060,0x00080070,0x00081030,0x0008103E,0x00100010,0x00100020,0x00100030,0x00100040,0x0020000D,0x0020000E,0x00200010,0x00200011,0x00200013):
            extra.add((f, str(e)))
print("unusual tags:", extra or "none")
print("distinct values: desc", {str(r[6].StudyDescription) for r in rows}, "name", {str(r[6].PatientName) for r in rows})
print("matched files: %d / %d ; patients: %d" % (sum(1 for r in rows if r[5]), len(rows), len(pats)))
print("== approved (release_requested non-empty) ==")
for f, ts, st, se, so, hits, ds in rows:
    for r in hits:
        if r['release_requested'].strip():
            print("file      :", f)
            print("name      :", repr(r['name']), "birth_year:", r['birth_year'], "release:", r['release_requested'])
            print("study_ts  :", ts)
            print("studyUID  :", st)
            print("seriesUID :", se)
            print("objectUID :", so)
            print("path      : /wado/%s/%s/%s" % (st, se, so))
```

**출력 원본: `work/anonymized_apparently/cap/03_wado_object.txt`**

```text
# 2026-12-12 00:11:40 UTC
-rw-r--r-- 1 claude ubuntu 826 Dec 12 00:11 server/wado.dcm
b41ac9d7f84ac2eabf798058c6673348540d4a2fbcee18187bddc93261df8d45  server/wado.dcm
expected(PC) b41ac9d7f84ac2eabf798058c6673348540d4a2fbcee18187bddc93261df8d45  size 826
Dataset.file_meta -------------------------------
(0002,0000) File Meta Information Group Length  UL: 184
(0002,0001) File Meta Information Version       OB: b'\x00\x01'
(0002,0002) Media Storage SOP Class UID         UI: CT Image Storage
(0002,0003) Media Storage SOP Instance UID      UI: 1.2.826.0.1.64396635480587876431152993441
(0002,0010) Transfer Syntax UID                 UI: Explicit VR Little Endian
(0002,0012) Implementation Class UID            UI: 1.2.826.0.1.3680043.8.498.1
(0002,0013) Implementation Version Name         SH: 'PYDICOM 3.0.2'
-------------------------------------------------
(0008,0016) SOP Class UID                       UI: CT Image Storage
(0008,0018) SOP Instance UID                    UI: 1.2.826.0.1.64396635480587876431152993441
(0008,0020) Study Date                          DA: '20260110'
(0008,0030) Study Time                          TM: '070000'
(0008,0060) Modality                            CS: 'CT'
(0008,0070) Manufacturer                        LO: 'St. Gantry Imaging'
(0008,1030) Study Description                   LO: 'Research cohort CT'
(0008,103E) Series Description                  LO: 'Axial series'
(0010,0010) Patient's Name                      PN: 'Maya Okafor'
(0010,0020) Patient ID                          LO: 'MRN-10000'
(0010,0030) Patient's Birth Date                DA: '19790101'
(0010,0040) Patient's Sex                       CS: 'M'
(0010,21B0) Additional Patient History          LT: Array of 98 elements
(0020,000D) Study Instance UID                  UI: 1.2.826.0.1.73567855883779230597788568377
(0020,000E) Series Instance UID                 UI: 1.2.826.0.1.3114904487947245039801608109
(0020,0010) Study ID                            SH: 'ST-000'
(0020,0011) Series Number                       IS: '1'
(0020,0013) Instance Number                     IS: '1'
NOTE 'Patient presented with recurrent symptoms. Diagnosis: LISATHON{d3t3rm1n1st1c_u1d_r31d3nt1f1c4t10n}'
      1 LISATHON{d3t3rm1n1st1c_u1d_r31d3nt1f1c4t10n}
```
