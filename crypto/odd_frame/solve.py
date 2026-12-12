import json, sys, time, urllib.request, urllib.error
sys.path.insert(0, '.')
from oracle_math import record_for, next_low

BASE = 'http://54.180.3.100:32507'
S = json.load(open('session.json'))
SID, N, E, C = S['session'], int(S['n'], 16), S['e'], int(S['escrow_record'], 16)
STATE = 'state.json'
LOG = 'cap/verify_log.jsonl'


def req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method,
                               headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as ex:
        return ex.code, json.loads(ex.read() or b'{}')


def wait_round():
    st, j = req('GET', f'/api/status?session={SID}')
    w = float(j.get('next_round_in_s', 0))
    if w > 0:
        time.sleep(w + 0.5)
    return j


def parse_clear(j):
    # confirmed: Enc(3) (odd) -> 'error'; so 'ok' = frame bit clear
    if j.get('frame') == 'ok':
        return True
    if j.get('frame') == 'error':
        return False
    raise ValueError(f'unknown verify response: {j}')


def load():
    try:
        return json.load(open(STATE))
    except FileNotFoundError:
        return {'k': 0, 'low': 0}


def main(limit):
    s = load()
    done = 0
    while s['k'] < 52 and done < limit:
        k = s['k']
        wait_round()
        rec = record_for(k, C, N, E)
        st, j = req('POST', '/api/verify', {'session': SID, 'record': hex(rec)})
        with open(LOG, 'a') as f:
            f.write(json.dumps({'t': time.strftime('%H:%M:%S', time.gmtime()), 'k': k, 'http': st, 'resp': j}) + '\n')
        if st == 429 or (st != 200):
            print('non-200', st, j, flush=True)
            if st == 429:
                continue
            sys.exit(1)
        clear = parse_clear(j)
        lsb = 0 if clear else 1
        s['low'] = next_low(k, s['low'], N, lsb)
        s['k'] = k + 1
        json.dump(s, open(STATE, 'w'))
        print(f'k={k} clear={clear} low={s["low"]:#x} resp={j}', flush=True)
        done += 1
    print('state', s, flush=True)


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 999)
