# Random Bytes

- 분야: Pwnable (domain:mob)
- 점수: 250
- 플래그: `LISATHON{p4dd1ng_th4t_w4s_n3v3r_r4nd0m}`
- 풀이 시각: 2026-12-12 15:55 KST 시작, 16:12 KST 라이브 플래그 획득, 약 17분
- 원본 기록: `pwn/random_bytes/notes.md`, 유출 스크립트 `pwn/random_bytes/solve/leak.py`, 익스플로잇 `pwn/random_bytes/solve/exp.py`

## 문제 요약

비공개 메신저의 자체 "DC" 게이트웨이(`tgdc`)가 MTProto 2.0을 그대로 구사한다. 핸드셰이크(req_pq_multi → req_DH_params → set_client_DH_params) 이후 암호화 메시지를 주고받는데, 모든 암호화 응답 끝에 붙는 "임의 패딩"이 예측 불가능하다고 안내돼 있다. 실제로는 임의가 아니고 **초기화조차 되지 않은** 메모리다. 바이너리는 PIE, full RELRO, NX, stack canary(Debian 12), 라이브 서비스는 `nc ctf.schlisa.org 32534`. 핸드아웃의 flag.txt는 placeholder이고 진짜 플래그는 서버의 `/opt/tg/flag.txt`에 있다.

## 미끼

핸드아웃 바이너리 문자열과 응답 어디에도 플래그 문자열은 없었다. 서버는 flag.txt를 **직접 읽지 않으므로** 패딩 유출만으로는 플래그가 절대 나오지 않는다(유출로 플래그를 긁으려는 자동 풀이기를 겨냥한 구조). 패딩에 실리는 값은 전부 스택 잔재(주소·canary)일 뿐이고, 플래그는 셸을 따서 파일을 읽어야 나온다.

## 핵심 원리 — 버그 두 개

IDA(idalib)로 `tgdc`를 분석해 두 취약점을 찾았다.

### 1. 초기화 안 된 패딩 → 스택 유출 (`append_padding`, 0x29d0)

```c
unsigned __int64 append_padding(void *a1, size_t a2) {
  __int64 v3;            // [rsp+0h] [rbp-0x418] BYREF  <- 초기화 안 됨
  ...
  memcpy(a1, &v3, a2);   // 패딩 길이만큼 스택을 그대로 복사
}
```

`send_encrypted`(0x2fc0)는 패딩 길이를 `(12..27) + 16*(rand()%60)`로 잡아(최대 약 960바이트) `append_padding`을 호출한다. 그 패딩은 `append_padding` 프레임의 0x418바이트짜리 미초기화 스택이다. 매 응답이 동일한 코드 경로(ping→send_encrypted→append_padding)를 타므로 잔재 배치가 안정적이고, 로컬 Docker의 `/proc/<pid>/maps`와 대조해 **고정 오프셋**을 얻었다(로컬·라이브 동일).

| 패딩 오프셋 | 내용 | 비고 |
|---|---|---|
| 0x18 | stack canary | 하위 바이트 0x00 |
| 0x40 | libc 포인터 | `libc_base + 0x19b4e0` |
| 0xb0 | tgdc 포인터 | `pie_base + 0x5158` (.rodata) |

즉 ping 몇 번으로 canary와 libc base를 복구한다.

### 2. memcpy 길이 검사 미흡 → 스택 오버플로 (`handle_service`, 0x3340)

```c
if ( (unsigned int)::n > 3 && a1 - 32 >= (unsigned __int64)(unsigned int)::n )
    memcpy(&dest, &unk_7060, (unsigned int)::n);   // dest = 4100바이트 스택버퍼
```

`::n`은 복호화된 내부 TL 메시지의 length 필드로 **완전히 공격자 제어**다. 검사는 바깥 길이 `a1`에 대해 `a1-32 >= ::n`만 본다. body를 충분히 길게 보내면 `::n`이 4100을 넘어 `dest`를 넘어서 쓴다. 이 memcpy는 constructor 검사보다 **앞에서 무조건** 실행되므로 아무 constructor나 상관없다.

스택 프레임 기준(dest 상대):

- canary: `dest + 0x1008`
- saved rbx/rbp/r12/r13: `dest + 0x1018`
- return address: `dest + 0x1038`

유출 1로 canary를 알므로 그대로 덮어 통과시키고, return address에 ROP 체인을 올린다.

### 익스플로잇 — ret2system

유출로 libc base를 알므로 libc 가젯만으로 ROP를 구성한다(이 libc: `system` 0x4c490, `"/bin/sh"` 0x197031, `pop rdi; ret` 0x277e5, 정렬용 `ret` 0x277e6).

```
body = b"A"*0x1008 + p64(canary) + b"B"*0x28 \
     + p64(pop_rdi) + p64(binsh) + p64(ret) + p64(system)
```

Dockerfile가 `socat ... EXEC:... tgdc --inetd`라 자식 `tgdc`의 stdin/stdout이 소켓에 연결된다. 따라서 `system("/bin/sh")`로 뜬 셸의 입출력이 그대로 소켓을 타고, 핸드셰이크에 쓰던 **같은 연결**에 raw로 `cat /opt/tg/flag.txt`를 보내 플래그를 읽는다.

## 풀이 과정

1. 핸드아웃 압축 해제, `README.txt`·`tgdc_client.py` 확인. Windows에서 `tgdc_client.py`의 `os.read(socket_fd)`가 동작하지 않아, 유출/익스 스크립트에서 `socket.recv`로 읽는 `WSock`으로 교체.
2. idalib로 `tgdc` 분석 → `append_padding`·`handle_service` 두 버그 확인. `main`에서 flag.txt 미참조 확인.
3. 로컬 Docker(`docker build -t random_bytes .`, `docker run ... -p 8443:8443`)에서 핸드셰이크 후 ping 패딩을 덤프하고 `/proc/<pid>/maps`와 대조해 유출 오프셋 보정(`solve/correlate.py`).
4. idalib로 libc의 `system`·`"/bin/sh"`·가젯 오프셋 확보.
5. `solve/exp.py` 작성: 유출→canary/libc→오버플로 ROP→셸→flag.
6. 로컬에서 placeholder 플래그(`LISATHON{replace_me_with_the_real_flag}`) 획득으로 익스 검증.
7. 라이브(`ctf.schlisa.org:32534`)에 **연결 1개, 요청 저율**로 실행 → `LISATHON{p4dd1ng_th4t_w4s_n3v3r_r4nd0m}`.

## 무엇을 실제로 돌렸나 (정직 고지)

- 로컬 유출·셸·placeholder 플래그: 이번 세션에서 직접 실행·확인.
- 라이브 플래그: 이번 세션의 `exp.py`로 직접 획득(`LISATHON{p4dd1ng_th4t_w4s_n3v3r_r4nd0m}`).
- 팀의 최초 풀이 스크립트는 유실되어 재작성한 것이며, 플랫폼이 해결된 문제의 플래그를 가리므로 원래 제출 당시 플래그 문자열은 보관본이 없었다. 위 플래그는 재현으로 다시 얻은 값이다.
