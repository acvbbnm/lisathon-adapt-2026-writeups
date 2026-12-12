# Polyphon Box writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | audio + ai / reversing, 448점 |
| 플래그 | `LISATHON{vm_f31st3l_c0d3c_p0lyph0n_3ars}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 오프라인 금고 복호화로 확인, 제출은 팀 |
| 풀이 기록 원본 | `work/polyphon_box/` (notes.md = 시간순 기록, report.md = 보고서, scripts/ = 코드, cap/ 또는 out/ = 출력 원본) |

아래 본문은 풀이 직후 작성한 보고서(`work/polyphon_box/report.md`)이다.

## 요약
4트랙 오디오 롤을 재생하는 리눅스 플레이어의 프레임 순열(9비트 Feistel)이 역방향이 아닌 정방향으로 구현되어 있어 모든 트랙이 잡음으로 풀렸다. 재구현에서 순열을 역으로 고쳐 4트랙을 복원하고, 채보로 곡을 식별해 금고를 열었다. 문제 수령 10:14, 플래그 10:27 KST (약 13분).

플래그: `LISATHON{vm_f31st3l_c0d3c_p0lyph0n_3ars}`
passphrase: `VIVALDI:RV269|MOZART:K525|BEETHOVEN:OP67|TCHAIKOVSKY:OP20`

## 단계별 풀이
1. `unshare -n ./polyphon_box roll.dat out.wav` (strace 아래): 트랙 4개 모두 `integrity mismatch`, "fallback mix"로 8 kHz 헤더의 합성 잡음 출력.
2. main(0x401680)을 objdump로 읽어 구조 파악.
   - roll.dat = 헤더 0x28 (`PPX2`, 다이제스트 u32×4) + 프로그램 4×64 B + 데이터 4×0x14000 B
   - 트랙별 16명령 VM이 r0..r7을 만든다. r0 = 프레임 순열 키, r1..r4 = 스트림 암호 키, r5/r6 = ADPCM 계수.
   - 프레임 512개 × 160 B. 프레임 f는 위치 P(f)에서 읽어 ARX 스트림으로 복호화하고, 평문 전체의 FNV-1a가 다이제스트. 각 프레임의 키스트림에는 직전까지의 FNV 값이 섞인다(체인).
   - 평문은 4비트 ADPCM(2차 예측), 프레임당 320샘플, 16 kHz.
   - 다이제스트가 틀리면 fallback: cos 변조, 홀수 트랙 역재생, 4트랙 합성, 헤더 샘플레이트 절반.
3. C로 재구현(scripts/pb.c)해 플레이어와 같은 틀린 다이제스트를 재현 -> 재구현이 정확함을 확인.
4. 롤 프로그램 변형(1바이트, 명령 교환 등)으로는 다이제스트가 맞지 않았다.
5. 프레임 0의 키스트림은 순열과 무관하므로, 512개 위치를 모두 프레임 0으로 복호화해 니블 분포의 카이제곱을 쟀다(scripts/probe2.c). 트랙마다 한 위치만 chi2≈100 이상 -> 키와 암호는 정상, 순열만 틀림.
6. 프레임마다 chi2 최대 위치를 골라 순서를 복원(scripts/recon.c) -> 다이제스트 4개 일치.
7. 복원한 순서는 플레이어 순열의 역순열이었다(scripts/feistel.py). 수정: Feistel 라운드를 거꾸로 적용(키 바이트 3,2,1,0).
8. ADPCM 디코드 후 채보(scripts/seg.py, runs.py). 음마다 비브라토가 있어 구간 중심으로 음높이를 읽었다. 음정 관계로 식별: 비발디 봄(RV 269), 모차르트 K 525, 베토벤 5번(Op. 67), 차이콥스키 백조의 호수(Op. 20).
9. PBKDF2-HMAC-SHA256(200000, salt) -> SHA256(dk || u32_le(ctr)) 키스트림 XOR -> 플래그.

재현: `python3 -I scripts/solve.py polyphon_box roll.dat vault.enc outdir` (다이제스트 4개 OK, track1..4.wav, 플래그 출력. 약 1초)

## 왜 통했나
- 복호화가 "직전까지 평문의 해시"에 묶여 있어 프레임 하나만 순서가 틀려도 이후가 전부 깨진다. 그래서 겉보기엔 키가 틀린 것처럼 보인다.
- 그러나 첫 프레임은 해시 초기값만 쓰므로 위치만 맞으면 풀린다. 압축 오디오(ADPCM) 평문은 니블 분포가 치우쳐 있고 틀린 복호화는 균등하므로, 통계 하나로 "맞는 위치"를 가려낼 수 있었다. 이것이 다이제스트보다 훨씬 세밀한 오라클이 됐다.
- Feistel 구조는 라운드 순서를 뒤집어야 역이 된다. 플레이어는 쓰기용(정방향)을 읽을 때 그대로 썼다.

## 플래그와 검증
- `LISATHON{vm_f31st3l_c0d3c_p0lyph0n_3ars}`. solve.py를 처음부터 다시 돌려 같은 값 확인(1회). 통계 복원본과 역 Feistel 복원본 WAV가 바이트 동일.
- vault.enc의 verify_sha256_16은 무엇의 해시인지 확인하지 못했다(평문, dk, passphrase의 sha256 앞 16자리와 불일치). 평문이 형식에 맞는 플래그라는 점으로 판단.

## 배운 점
- 다이제스트가 전부 틀릴 때 키부터 의심하지 말고, 단계별로 독립 검증할 수 있는 부분(여기서는 첫 프레임)을 찾는다.
- 암호화된 압축 데이터는 "평문다움" 통계(니블/바이트 카이제곱)를 오라클로 쓸 수 있다.
- 비브라토가 걸린 합성음은 짧은 창의 피크 추적 후 구간의 (최소+최대)/2로 음을 읽는다. 곡 식별은 절대음이 아니라 음정 관계로 한다.
- 재사용: scripts/seg.py(온셋별 음 목록), runs.py(성부별 음 구간), roll.py(텍스트 피아노롤)

## 부록: 풀이 스크립트 (원본 그대로)

**스크립트: `work/polyphon_box/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Polyphon Box end-to-end solve.  usage: python3 -I solve.py polyphon_box roll.dat vault.enc outdir
Reimplements the player with the frame permutation fixed (inverse Feistel), checks the per-track digests,
writes track1..4.wav (16 kHz mono) and decrypts the vault with the four identified pieces."""
import sys,struct,hashlib,wave,os
M=0xffffffff
rol=lambda x,n:((x<<(n&31))|(x>>(32-(n&31))))&M if n&31 else x
ror=lambda x,n:rol(x,32-(n&31)) if n&31 else x
binp,rollp,vaultp,outd=sys.argv[1:5]
SBOX=open(binp,'rb').read()[0x7f320:0x7f420]          # .rodata 0x47f320
roll=open(rollp,'rb').read()
assert roll[:4]==b'PPX2'
DELTA=(1,3,6,10,15,22,32,46); STEPM=(224,232,240,256,276,304,344,400)
def vm(prog,t):
    r=[(t*0x9e3779b9^0x50505832)&M,(t*0x85a308d3+0x243f6a88)&M,(t*0x3707344^0x13198a2e)&M,0,0,0,0,0]
    pc=steps=0
    while pc<16 and steps<256:
        op,a,b,imm=prog[4*pc:4*pc+4]; a&=7; b&=7; steps+=1; pc+=1
        if op==0: break
        elif op==1: r[a]=((r[a]<<8)|imm)&M
        elif op==2: r[a]=(r[a]+r[b]+imm)&M
        elif op==3: r[a]=(r[a]-imm-r[b])&M
        elif op==4: r[a]=r[a]^r[b]^(imm*0x01010101)
        elif op==5: r[a]=rol(r[a],imm)
        elif op==6: r[a]=ror(r[a],imm)
        elif op==7: r[a]=(r[a]*(r[b]|1)+imm)&M
        elif op==8: r[a]=int.from_bytes(bytes(SBOX[c] for c in r[a].to_bytes(4,'little')),'little')
        elif op==9:
            c=(a+1)&7; d=(b+1)&7; vb=r[b]; va=(r[a]+vb)&M; vd=rol(r[d]^va,13); vc=(r[c]+vd)&M
            r[a]=va; r[b]=rol(vb^vc,7); r[c]=vc; r[d]=vd
        elif op==10: r[a],r[b]=r[b],r[a]
        elif op==11:
            r[a]=(r[a]-1)&M
            if r[a]: pc=imm&15
        elif op==12: r[a]=(SBOX[(r[b]+imm)&255]<<8)|SBOX[(r[b]^imm)&255]
    return r
def frame_pos(f,k):
    """FIX: the roll was written with the forward Feistel; reading needs the inverse (rounds in reverse order).
    The shipped player runs the forward rounds (k0,k1,k2,k3) here, which is the bug."""
    L=f&31; H=f>>5
    L^=((k[3]+19*H)^(H>>1))&31; H^=((k[2]+13*L)^(L>>1))&15
    L^=((k[1]+19*H)^(H>>1))&31; H^=((k[0]+13*L)^(L>>1))&15
    return (H<<5)|L
def decrypt(data,r):
    h=r[4]^0x811c9dc5; key=r[0].to_bytes(4,'little'); out=bytearray()
    for f in range(512):
        src=data[frame_pos(f,key)*160:][:160]
        x0=(f*0x9e3779b9^r[1])&M; x1=r[2]^h; x2=(r[3]+f*0x85ebca6b)&M; x3=rol(h,11)^r[4]
        buf=bytearray()
        for blk in range(10):
            for _ in range(6):
                x0=(x0+x1)&M; x3=rol(x3^x0,13); x2=(x2+x3)&M; x0=(x0+x3)&M
                x1=rol(x1^x2,7); x1=rol(x1^x0,17); x2=(x2+x1)&M; x3=rol(x3^x2,5)
            ks=struct.pack('<4I',x0,x1,x2,x3); buf+=bytes(a^b for a,b in zip(src[blk*16:blk*16+16],ks))
            x0^=(0x27d4eb2d*(blk+1))&M
        for c in buf: h=((h^c)*0x1000193)&M
        out+=buf
    return bytes(out),h
def adpcm(plain,r):
    a1=320+(r[5]&31); a2=-112-((r[5]>>8)&31); step=40+(r[6]&63); s1=s2=0; pcm=[]
    for by in plain:
        for nib in (by&15,by>>4):
            pred=(s1*a1+s2*a2)>>8; dl=(DELTA[nib&7]*step)>>3
            v=max(-32768,min(32767,pred-dl if nib&8 else pred+dl))
            step=max(0x18,min(0x1000,(step*STEPM[nib&7])>>8)); pcm.append(v); s2,s1=s1,v
    return pcm
os.makedirs(outd,exist_ok=True)
for t in range(4):
    want=struct.unpack_from('<I',roll,0x18+4*t)[0]
    r=vm(roll[0x28+64*t:0x28+64*t+64],t); plain,h=decrypt(roll[0x128+t*0x14000:0x128+(t+1)*0x14000],r)
    print('track %d digest %08x want %08x %s'%(t+1,h,want,'OK' if h==want else 'MISMATCH')); assert h==want
    pcm=adpcm(plain,r); w=wave.open(os.path.join(outd,'track%d.wav'%(t+1)),'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
    w.writeframes(struct.pack('<%dh'%len(pcm),*pcm)); w.close()
kv=dict(p.split('=',1) for l in open(vaultp).read().split('\n')[1:] for p in l.split(';') if '=' in p)
pw='VIVALDI:RV269|MOZART:K525|BEETHOVEN:OP67|TCHAIKOVSKY:OP20'
dk=hashlib.pbkdf2_hmac('sha256',pw.encode(),bytes.fromhex(kv['salt']),int(kv['iter']),32)
ct=bytes.fromhex(kv['ciphertext_hex']); ks=b''.join(hashlib.sha256(dk+struct.pack('<I',c)).digest() for c in range(len(ct)//32+1))
print(pw); print(bytes(a^b for a,b in zip(ct,ks)).decode())
```

**스크립트: `work/polyphon_box/scripts/vault.py`**

```python
import sys,hashlib,itertools,struct
txt=open(sys.argv[1]).read().split('\n')
kv={}
for l in txt[1:]:
    for part in l.split(';'):
        if '=' in part: k,v=part.split('=',1); kv[k]=v
salt=bytes.fromhex(kv['salt']); ct=bytes.fromhex(kv['ciphertext_hex']); ver=kv['verify_sha256_16']; it=int(kv['iter'])
def dec(pw):
    dk=hashlib.pbkdf2_hmac('sha256',pw.encode(),salt,it,32)
    ks=b''; c=0
    while len(ks)<len(ct): ks+=hashlib.sha256(dk+struct.pack('<I',c)).digest(); c+=1
    pt=bytes(a^b for a,b in zip(ct,ks)); return dk,pt
T=[['VIVALDI:RV269'],['MOZART:K525'],['BEETHOVEN:OP67'],['TCHAIKOVSKY:OP20','TCHAIKOVSKY:OP20A','TCHAIKOVSKY:TH12']]
if len(sys.argv)>2: T=[a.split(',') for a in sys.argv[2:]]
for combo in itertools.product(*T):
    pw='|'.join(combo); dk,pt=dec(pw)
    checks={'pt':hashlib.sha256(pt).hexdigest()[:16],'dk':hashlib.sha256(dk).hexdigest()[:16],'pw':hashlib.sha256(pw.encode()).hexdigest()[:16]}
    hit=[k for k,v in checks.items() if v==ver]
    print(pw, '->', pt if b'LISATHON' in pt or hit else pt[:12].hex(), 'verify-match:',hit)
```
