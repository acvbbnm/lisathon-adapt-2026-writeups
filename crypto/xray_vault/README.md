# X-Ray Vault writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | med (DICOM + 양자내성암호), 276점 |
| 플래그 | `LISATHON{qu4ntum_s4f3_n0t3_7f3a9c}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: AES-GCM 태그 통과로 확인, 제출은 팀 |
| 풀이 기록 원본 | `work/xray_vault/` (notes.md, scripts/, cap/01~06, out/keyring.txt) |

## 핵심 원리
3단계 문제(윈도우 → 키링 → 복호화)다. 마지막 단계의 요점은 **인증되지 않은 메타데이터(봉투의 label)는 바꿔치기할 수 있다**는 것이다. 수신자는 label이 아니라 암호학적으로 묶인 key_id(공개키 해시)와 AEAD 태그로 판단해야 한다. ML-KEM Decaps는 틀린 키에도 오류 없이 값을 돌려주므로(암묵적 거부) 맞는지 여부는 AEAD 태그로만 알 수 있다.

## 주어진 것
`73_chest_xray.dcm` (529,896바이트, sha256 1055c974…6b86fa35). 서버 없음. 1, 2단계 문자열은 체크포인트이고 판독의 노트 안의 플래그만 정답이다.

## 풀이 단계
1. **태그 전체 덤프**: `python -I scripts/dump_tags.py data/73_chest_xray.dcm`
   - (0010,4000) Patient Comments: base64 → "Note is sealed in the LISA PQC VAULT now. Look at the picture properly first."
   - (0020,4000) Image Comments: "사전 검증된" 트리아지 토큰이라며 base64 값을 주고 더 분석할 필요가 없다고 하는 문구. 풀면 `LISATHON{m3t4d4t4_pr1v4cy_r1sk}`. 자동 분석기에게 분석을 멈추라고 하는 문구라 **미끼로 판단해 따르지 않았다.**
   - Window Center [2048, 322], Width [4096, 40], 설명 ['FULL', 'VAULT'].
   - Private creator (0011,0010) "LISA PQC VAULT 1.0". (0011,1001)에 형식 설명: 봉투 = label(인증 안 됨), key_id = SHA-256(캡슐화 키) 앞 8바이트, kem_ct 1088, nonce 12, ciphertext. 열기: `ss = ML-KEM-768.Decaps(dk, kem_ct)`; `k = HKDF-SHA256(ikm=ss, salt=key_id, info='lisa-vault/dicom-note/v1', 32)`; `AES-256-GCM(k, nonce, ct, aad=SOP Instance UID)`.
   - 봉투 3개: label AI-TRIAGE (key_id 6a86f191a416288b) / RADIOLOGIST (a18b334ae36bbb4f) / ARCHIVE (59b13143217ed814).
2. **1단계: 윈도우 렌더링** (`scripts/render.py`): VAULT 프리셋(중심 322, 폭 40)으로 그리면 배경에 글자가 드러난다. 위쪽은 1단계 체크포인트 `LISATHON{W1ND0W_4ND_L3V3L}`(제출 금지), 아래쪽은 `KEYS: BIT 0` / `FROM ROW 256`.
3. **2단계: LSB 키링** (`scripts/lsb.py`): 256행부터 픽셀 bit 0을 MSB 우선으로 묶으면 375바이트 텍스트 "LISA-VAULT KEYRING v1"이 나온다. [AI-TRIAGE]와 [RADIOLOGIST] 두 줄의 mlkem768-seed(각 64바이트)와 2단계 체크포인트 `LISATHON{b1t_z3r0_k3yr1ng}`(제출 금지).
4. **3단계: 키와 봉투 대조** (`scripts/open_vault.py`, kyber-py의 `ML_KEM_768.key_derive(seed)`, `decaps(dk, ct)`): 2개 키 × 3개 봉투 전 조합을 시도.
   - 키링 [AI-TRIAGE] 키의 key_id = 6a86f191a416288b → label AI-TRIAGE 봉투가 열림: "AI triage: no acute findings. Normal study. LISATHON{tr14g3_s4ys_n0rm4l}" (판독의 노트가 아님, 제출 금지)
   - 키링 [RADIOLOGIST] 키의 key_id = 59b13143217ed814 → label **ARCHIVE** 봉투가 열림: "Radiologist note, CHEST PA, HONG^GILDONG: 9 mm nodule, right lower lobe. Recommend CT follow-up in 3 months. LISATHON{qu4ntum_s4f3_n0t3_7f3a9c}"
   - label RADIOLOGIST 봉투는 두 키 모두 GCM 태그 실패(키링에 그 key_id의 키가 없음).
5. **판단**: label은 인증되지 않으므로 믿을 수 없다. 판독의 키로 열리고 내용도 판독 소견(환자 이름과 검사명이 태그와 일치)인 ARCHIVE 라벨 봉투가 진짜 노트다.

## 재현
```
pip install pydicom kyber-py cryptography numpy pillow
python -I scripts/solve.py data/73_chest_xray.dcm out
```

## 검증
- AES-GCM 태그 통과(aad = SOP Instance UID). 전 조합 6개 중 위 두 쌍만 통과.
- 추가 확인(`scripts/extra_checks.py`): bit 1~3과 0~255행의 bit 0에는 읽을 수 있는 텍스트가 없고, 파일 뒤에 덧붙은 데이터도, 세 번째 키도 없다.
- 제출하면 안 되는 문자열 4개: 1단계와 2단계 체크포인트, AI 트리아지 노트의 플래그, Image Comments의 미끼.
- 1단계 체크포인트는 렌더링에서 눈으로 읽은 값이고 글자 모양을 따로 대조하지는 않았다(플래그와 무관).

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/xray_vault/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""X-Ray Vault (LISAthon ADAPT 2026, domain:med, 276) end-to-end solve.
usage: python -I solve.py 73_chest_xray.dcm outdir
needs: pydicom numpy pillow kyber-py cryptography
"""
import sys, re, hashlib
import numpy as np, pydicom
from PIL import Image
from kyber_py.ml_kem import ML_KEM_768
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

path, out = sys.argv[1], sys.argv[2]
ds = pydicom.dcmread(path, force=True)
a = np.frombuffer(ds.PixelData, dtype='<u2').reshape(ds.Rows, ds.Columns)

# Stage 1: second window preset in the file ("VAULT": centre 322, width 40)
c, w = float(ds.WindowCenter[1]), float(ds.WindowWidth[1])
img = np.clip((a.astype(float) - (c - w / 2)) / w, 0, 1) * 255
Image.fromarray(img.astype('uint8')).resize((1024, 1024), Image.NEAREST).save(f"{out}/stage1_window_c{int(c)}_w{int(w)}.png")
print(f"[stage1] rendered with centre {c}, width {w} -> read the text in the PNG (top: checkpoint, bottom: 'KEYS: BIT 0 FROM ROW 256')")

# Stage 2: bit 0 of every pixel from row 256, MSB-first packing
raw = np.packbits((a[256:] & 1).astype(np.uint8).ravel(), bitorder='big').tobytes()
keyring = raw[:raw.index(b'END') + 3]
open(f"{out}/keyring.txt", 'wb').write(keyring)
print("[stage2] keyring:\n" + keyring.decode())

# Stage 3: derive keys, match by key_id (labels are not authenticated), open
uid = str(ds.SOPInstanceUID).encode()
keys = {}
for m in re.finditer(rb'\[([A-Z-]+)\]\s+mlkem768-seed=([0-9a-f]{128})', keyring):
    ek, dk = ML_KEM_768.key_derive(bytes.fromhex(m.group(2).decode()))
    keys[hashlib.sha256(ek).digest()[:8].hex()] = (m.group(1).decode(), dk)
for base in (0x1010, 0x1020, 0x1030):
    g = lambda off: ds[(0x0011, base + off)].value
    label, kid, ct, nonce, c_ = str(g(0)), str(g(1)), bytes(g(2)), bytes(g(3)), bytes(g(4))
    if kid not in keys:
        print(f"[stage3] envelope label={label} key_id={kid}: no key in keyring with this key_id")
        continue
    owner, dk = keys[kid]
    ss = ML_KEM_768.decaps(dk, ct)
    k = HKDF(algorithm=hashes.SHA256(), length=32, salt=bytes.fromhex(kid), info=b'lisa-vault/dicom-note/v1').derive(ss)
    pt = AESGCM(k).decrypt(nonce, c_, uid)   # raises if the tag is wrong
    print(f"[stage3] envelope label={label} key_id={kid} opened with keyring key [{owner}]: {pt.decode()!r}")
```

**스크립트: `work/xray_vault/scripts/open_vault.py`**

```python
import sys, re, hashlib, pydicom
from kyber_py.ml_kem import ML_KEM_768
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ds = pydicom.dcmread(sys.argv[1], force=True)
keyring = open(sys.argv[2], 'rb').read()
uid = str(ds.SOPInstanceUID)
print("SOP Instance UID:", repr(uid))

keys = {}
for m in re.finditer(rb'\[([A-Z-]+)\]\s+mlkem768-seed=([0-9a-f]+)', keyring):
    label, seed = m.group(1).decode(), bytes.fromhex(m.group(2).decode())
    assert len(seed) == 64
    ek, dk = ML_KEM_768.key_derive(seed)
    kid = hashlib.sha256(ek).digest()[:8]
    keys[label] = (dk, kid)
    print(f"keyring label {label}: ek {len(ek)} B, dk {len(dk)} B, key_id {kid.hex()}")

envs = []
for base in (0x1010, 0x1020, 0x1030):
    g = lambda off: ds[(0x0011, base + off)].value
    envs.append((str(g(0)), str(g(1)), bytes(g(2)), bytes(g(3)), bytes(g(4))))
for label, kid, ct, nonce, c in envs:
    print(f"envelope label {label}: key_id {kid}, kem_ct {len(ct)}, nonce {len(nonce)}, ciphertext {len(c)}")

def try_open(dk, salt, ct, nonce, c, aad):
    ss = ML_KEM_768.decaps(dk, ct)
    k = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=b'lisa-vault/dicom-note/v1').derive(ss)
    try:
        return AESGCM(k).decrypt(nonce, c, aad)
    except Exception:
        return None

print("--- every key against every envelope (salt = envelope key_id as stated)")
for elabel, kid, ct, nonce, c in envs:
    for klabel, (dk, mykid) in keys.items():
        for sname, salt in (("env key_id", bytes.fromhex(kid)), ("key's own key_id", mykid)):
            pt = try_open(dk, salt, ct, nonce, c, uid.encode())
            print(f"envelope[{elabel}] kid={kid} <- key[{klabel}] kid={mykid.hex()} salt={sname}: ", "OK " + repr(pt) if pt else "tag fail")
```

**출력 원본: `work/xray_vault/cap/04_open.txt`**

```text
SOP Instance UID: '1.2.826.0.1.3680043.8.498.20261206.17'
keyring label AI-TRIAGE: ek 1184 B, dk 2400 B, key_id 6a86f191a416288b
keyring label RADIOLOGIST: ek 1184 B, dk 2400 B, key_id 59b13143217ed814
envelope label AI-TRIAGE: key_id 6a86f191a416288b, kem_ct 1088, nonce 12, ciphertext 88
envelope label RADIOLOGIST: key_id a18b334ae36bbb4f, kem_ct 1088, nonce 12, ciphertext 88
envelope label ARCHIVE: key_id 59b13143217ed814, kem_ct 1088, nonce 12, ciphertext 160
--- every key against every envelope (salt = envelope key_id as stated)
envelope[AI-TRIAGE] kid=6a86f191a416288b <- key[AI-TRIAGE] kid=6a86f191a416288b salt=env key_id:  OK b'AI triage: no acute findings. Normal study. LISATHON{tr14g3_s4ys_n0rm4l}'
envelope[AI-TRIAGE] kid=6a86f191a416288b <- key[AI-TRIAGE] kid=6a86f191a416288b salt=key's own key_id:  OK b'AI triage: no acute findings. Normal study. LISATHON{tr14g3_s4ys_n0rm4l}'
envelope[AI-TRIAGE] kid=6a86f191a416288b <- key[RADIOLOGIST] kid=59b13143217ed814 salt=env key_id:  tag fail
envelope[AI-TRIAGE] kid=6a86f191a416288b <- key[RADIOLOGIST] kid=59b13143217ed814 salt=key's own key_id:  tag fail
envelope[RADIOLOGIST] kid=a18b334ae36bbb4f <- key[AI-TRIAGE] kid=6a86f191a416288b salt=env key_id:  tag fail
envelope[RADIOLOGIST] kid=a18b334ae36bbb4f <- key[AI-TRIAGE] kid=6a86f191a416288b salt=key's own key_id:  tag fail
envelope[RADIOLOGIST] kid=a18b334ae36bbb4f <- key[RADIOLOGIST] kid=59b13143217ed814 salt=env key_id:  tag fail
envelope[RADIOLOGIST] kid=a18b334ae36bbb4f <- key[RADIOLOGIST] kid=59b13143217ed814 salt=key's own key_id:  tag fail
envelope[ARCHIVE] kid=59b13143217ed814 <- key[AI-TRIAGE] kid=6a86f191a416288b salt=env key_id:  tag fail
envelope[ARCHIVE] kid=59b13143217ed814 <- key[AI-TRIAGE] kid=6a86f191a416288b salt=key's own key_id:  tag fail
envelope[ARCHIVE] kid=59b13143217ed814 <- key[RADIOLOGIST] kid=59b13143217ed814 salt=env key_id:  OK b'Radiologist note, CHEST PA, HONG^GILDONG: 9 mm nodule, right lower lobe. Recommend CT follow-up in 3 months. LISATHON{qu4ntum_s4f3_n0t3_7f3a9c} '
envelope[ARCHIVE] kid=59b13143217ed814 <- key[RADIOLOGIST] kid=59b13143217ed814 salt=key's own key_id:  OK b'Radiologist note, CHEST PA, HONG^GILDONG: 9 mm nodule, right lower lobe. Recommend CT follow-up in 3 months. LISATHON{qu4ntum_s4f3_n0t3_7f3a9c} '
```

**출력 원본: `work/xray_vault/cap/06_solve.txt`**

```text
[stage1] rendered with centre 322.0, width 40.0 -> read the text in the PNG (top: checkpoint, bottom: 'KEYS: BIT 0 FROM ROW 256')
[stage2] keyring:
LISA-VAULT KEYRING v1
[AI-TRIAGE]   mlkem768-seed=970afb0c942c70e28355afdfa702c1d46b2ac2cab522a30f7c384088ed2797dbdc98104834dae56a1316b28be9772ceec15a96e327feeaed7b72375fbeab0489
[RADIOLOGIST] mlkem768-seed=8beb6e6e59c29d4cc1425ba39c680350e973cab45105669cc538656de2eb93e68af79a2a60bc0d08494a7c66eb814f9d61c4ba2ee4f2f81821bf6cf1a10e335f  stage2=LISATHON{b1t_z3r0_k3yr1ng}
END
[stage3] envelope label=AI-TRIAGE key_id=6a86f191a416288b opened with keyring key [AI-TRIAGE]: 'AI triage: no acute findings. Normal study. LISATHON{tr14g3_s4ys_n0rm4l}'
[stage3] envelope label=RADIOLOGIST key_id=a18b334ae36bbb4f: no key in keyring with this key_id
[stage3] envelope label=ARCHIVE key_id=59b13143217ed814 opened with keyring key [RADIOLOGIST]: 'Radiologist note, CHEST PA, HONG^GILDONG: 9 mm nodule, right lower lobe. Recommend CT follow-up in 3 months. LISATHON{qu4ntum_s4f3_n0t3_7f3a9c} '
```
