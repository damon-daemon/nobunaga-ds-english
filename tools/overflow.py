"""Longest expansion of an English message against the buffers it reaches.
The interpreter (0x0205f73c) stores at most 510 bytes of one message at 0x021eb99c, then draws "ERRORCODE id" instead -> MSG_LIMIT.
tools/msglimits.json = {message id: bytes} for messages copied into smaller fixed buffers: found on the PS1 program, whose code the DS game shares
(not checked again on the DS)."""
import json, os, re

MSG_LIMIT = 0x1FE - 1
NAME, NUMBER = 16, 5               # longest %s argument / {v..} value; %d without a width
CONV = re.compile(rb'%([-+ #0]*)(\d*)(?:\.\d+)?([hl]?)([diouxXcsfeEgGpMY%])')


def limits():
    return {int(k): v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'msglimits.json'))).items()}


def expand(b, name=NAME):
    """Longest output of a format string (bytes); name = longest %s argument."""
    n, pos = 0, 0
    for m in CONV.finditer(b):
        n += m.start() - pos
        pos = m.end()
        width = int(m.group(2) or 0)
        c = m.group(4)
        if c == b's':
            n += max(width, name)
        elif c == b'%':
            n += 1
        elif c == b'c':
            n += max(width, 1)
        elif c in b'MY':                             # month name (uipatch.month_conv)
            n += max(width, 3)
        else:
            n += max(width, 7 if m.group(3) == b'l' else NUMBER)
    return n + len(b) - pos


def measure(entry, get, memo=None, depth=0):
    """Longest expansion (bytes) of an entry; get(id) -> entry bytes or None.
    Variants end in `05 05 05` (return: the message ends, or goes back to the inserting
    entry); a skipped variant (its `if` false) has still output the text before its first
    keyword. Longest = max over k of (the prefixes of variants 0..k-1 + all of variant k)."""
    import msgfile
    memo = {} if memo is None else memo
    best, pre, cur, open_ = 0, 0, 0, True        # open_: still before the variant's first keyword
    for kind, v in msgfile.tokens(entry):
        if kind == 'struct':
            if v == b'\x05\x05\x05':
                best = max(best, cur)
                cur, open_ = pre, True
            else:
                open_ = False
            continue
        n = _size(kind, v, get, memo, depth)
        cur += n
        if open_:
            pre += n
    return max(best, cur)


def _size(kind, v, get, memo, depth):
    if kind == 'text':
        return expand(v) + sum(0xA6 <= c <= 0xDF for c in _sjis_single(v))
    if kind == 'print':
        return NAME
    if kind == 'call':
        cid = v[2] | v[3] << 8
        if cid not in memo:
            memo[cid] = 0
            e = get(cid) if depth < 8 else None
            memo[cid] = measure(e, get, memo, depth + 1) if e else 0
        return memo[cid]
    return 0


def _sjis_single(b):
    """Single-byte characters of Shift-JIS text (lead/trail pairs skipped)."""
    i = 0
    while i < len(b):
        c = b[i]
        if 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC:
            i += 2
            continue
        yield c
        i += 1
