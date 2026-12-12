import sys; sys.stdout.reconfigure(encoding="utf-8")
from mllp import *
r = send(adt("pat-100^^^MRN", extra="ROL|1|AD|ATTENDING^Attending Physician|House^Gregory"))
print(repr(r))
