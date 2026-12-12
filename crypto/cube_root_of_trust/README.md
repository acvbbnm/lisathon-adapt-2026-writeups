# Cube Root of Trust

- 분야: Crypto (도메인: mob)
- 점수: 266
- 플래그: `LISATHON{rs4_3_3_bl31ch3nb4ch3r_0t4_f0rg3ry}`
- 풀이 시각: 2026-12-12 09:36~09:47 KST, 서버 요청 총 4회
- 원본 기록: `crypto/cuberoot/notes.md`

## 문제 요약

차량 헤드유닛의 OTA 검증기가 RSA-2048, e=3 PKCS#1 v1.5 서명을 확인한다. `cat /flag`를 실행하는 OTA 컨테이너를 위조해 `POST /verify`로 보내면 된다. 핸드아웃은 `updater.py`, `format.md`, `sample.ota`, `pub.pem`이고 서버는 `https://cuberoot.ctf.schlisa.org`(GET `/pub.pem`, GET `/sample.ota`, POST `/verify`).

## 핵심 원리

Bleichenbacher(2006)의 e=3 서명 위조.

- 검증기는 `em = 00 01 || FF* || 00 || DigestInfo || (아무거나)`를 받아들인다. FF 패딩이 0개여도 되고, DigestInfo 뒤의 바이트는 보지 않는다.
- 그래서 고정해야 하는 부분은 상위 54바이트(`00 01 00` 3바이트 + DigestInfo 19+32바이트)뿐이고, 아래 202바이트(1616비트)는 자유롭다.
- `T = 접두사 || 00*202`, `s = ceil(cbrt(T))`로 잡는다. s는 약 2^678이라 `s^3 - T < 3s^2 + 3s + 1 ≈ 2^1358`이고, 이는 자유 영역 2^1616보다 훨씬 작아 상위 54바이트가 그대로 유지된다.
- `s^3 < 2^2033 < n`이므로 mod 감소가 일어나지 않는다. 개인키 없이 정수 세제곱근만으로 서명이 만들어진다. e=65537이었다면 불가능하다.

## 풀이 과정

1. 서버 인덱스 확인(`cap/01_index.txt`): `{"service":"Head-unit OTA verifier","key":"RSA-2048 e=3", ...}`. `/pub.pem`과 `/sample.ota`를 받았다. 서버의 sample.ota는 첨부 파일과 바이트가 같았다. PC 권한 설정이 `.pem` 파일 읽기를 막아서 공개키는 서버 응답을 `handout/pubkey_server.txt`로 저장해 썼다.
2. 위 원리대로 위조 스크립트 `scripts/forge.py`를 작성했다. 검증기 로직(`lax_verify`)을 그대로 재구현해 로컬에서 먼저 확인하게 했다.
3. 로컬 검증 중 문제를 발견했다. 핸드아웃 `updater.py`의 `parse()`는 `blob[:i - 2 - n]`을 반환하는데 i가 sig_len 바로 뒤이고 n=256이라 음수 슬라이스(`blob[:-224]`)가 되어, 샘플 파일조차 `digest mismatch`가 난다. `format.md` 정의대로 sig_len 앞까지(`blob[:32]`)를 서명 범위로 잡으니 샘플이 `em = 00 01 FF..FF 00 DigestInfo`로 정상 검증되었다. 서버는 format.md 정의를 쓴다고 판단했고, `forge.py`의 `lax_verify`(format.md 범위)는 위조 파일을 통과시켰다.
4. 위조 파일 `forged.ota`를 `POST /verify`로 1회 제출했다.

핵심 코드(`scripts/forge.py` 발췌):

```python
DIGEST_INFO_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")

signed = build_signed(name, data)          # b"OTA1" + len(name) + name + len(data) + data
di = DIGEST_INFO_PREFIX + hashlib.sha256(signed).digest()
prefix = b"\x00\x01\x00" + di
T = int.from_bytes(prefix + b"\x00" * (k - len(prefix)), "big")
s = icbrt(T)
if s ** 3 < T:
    s += 1
c = s ** 3
assert c < n, "s^3 >= n, reduction would occur"
assert c.to_bytes(k, "big")[:len(prefix)] == prefix, "prefix not preserved"
sig = s.to_bytes(k, "big")
assert lax_verify(n, e, k, signed, sig), "local verify failed"
blob = signed + struct.pack(">H", len(sig)) + sig
```

## 재현 명령

```bash
py -3.13 -I scripts/forge.py handout/pubkey_server.txt forged.ota
curl -X POST --data-binary @forged.ota https://cuberoot.ctf.schlisa.org/verify
```

첫 줄은 스크립트 docstring의 사용법(`<pubkey.pem-text> <out.ota> [name] [data]`)에 맞춘 것이다. name과 data를 생략하면 기본값 `firmware.bin`, `cat /flag`가 쓰인다. 위조 때 실제로 넘긴 인자는 노트에 적혀 있지 않다. 둘째 줄은 노트에 기록된 제출 명령(`curl -X POST --data-binary @forged.ota /verify`)에 서버 주소를 붙인 것이다.

## 검증

제출 응답(`cap/02_post_forged.txt`):

```
update accepted
running: cat /flag
LISATHON{rs4_3_3_bl31ch3nb4ch3r_0t4_f0rg3ry}
```

참고로 팀원도 같은 원리로 만든 다른 위조 파일(`forged_a.ota`, 코디네이터 쪽 `ctf-lisathon/work/cuberoot/forge.py`로 생성)을 PC 명령 프롬프트에서 직접 POST해 같은 플래그를 받았다.

## 전체 스크립트

- `crypto/cuberoot/scripts/forge.py`
- 위조 결과: `crypto/cuberoot/forged.ota`
- 서버 응답: `crypto/cuberoot/cap/01_index.txt`, `cap/02_post_forged.txt`
