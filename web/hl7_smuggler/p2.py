import sys; sys.stdout.reconfigure(encoding="utf-8")
from mllp import *
# 1) 가드 동작 확인: vip-001 직접
print(repr(send(adt("vip-001^^^MRN", extra="ROL|1|AD|ATTENDING^Attending Physician|House^Gregory", ctrl="C2"))))
# 2) NTE-3 안에 \X0D\ 로 PID/ROL 세그먼트 밀반입 (파이프는 \F\, 성분은 \S\)
inj = r"note\X0D\PID\F\2\F\\F\vip-001\S\\S\\S\MRN\F\\F\Vance\S\Eleanor\X0D\ROL\F\2\F\AD\F\ATTENDING\S\Attending Physician\F\House\S\Gregory"
print(repr(send(adt("pat-100^^^MRN", nte=inj, ctrl="C3"))))
