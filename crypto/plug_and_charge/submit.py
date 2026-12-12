import socket, sys, time
line=open('forged.json','rb').read().strip()+b'\n'
s=socket.create_connection(('ctf.schlisa.org',32529),timeout=10)
s.settimeout(3)
def rd():
    out=b''
    try:
        while True:
            c=s.recv(4096)
            if not c: break
            out+=c
    except socket.timeout: pass
    return out
print('BANNER:',rd())
s.sendall(line)
s.settimeout(8)
print('RESP:',rd())
s.close()
