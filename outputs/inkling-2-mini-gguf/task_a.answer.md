# task_a

## reasoning

We need answer with one code block containing complete module. Need reason carefully.

Task: write Python 3 module standard library only implementing parse_duration(text: str) -> int and format_duration(seconds: int) -> str.

Need ensure parse logic handles all cases.

Requirements details:

parse_duration(text: str) -> int:
- Input must be str; non-str raise ValueError or TypeError (TypeError okay).
- Leading/trailing whitespace ignored.
- Two forms:
  1. Unit form: one or more parts `<number><unit>`, optionally separated by whitespace. e.g. "1h30m", "2d 4h", "45S", "1w 0d 3s".
    - number one or more ASCII digits, leading zeros allowed. No sign, no decimal, no whitespace between number and unit.
    - Units case-insensitive: w,d,h,m,s.
    - Each unit at most once, units must appear in order w,d,h,m,s (some skipped). So e.g. "1m30s" okay, "1h30m" yes since order h then m then s; "1s30m" invalid order.
    - "1h 30m" okay.
  2. Clock form: "H:MM:SS" or "M:SS".
    - H and M one or more digits; MM and SS exactly two digits.
    - In H:MM:SS, MM and SS must be 00–59. In M:SS, M may be any non-negative integer, SS 00–59.
    - Examples.

Anything else raises ValueError.

Non-ASCII digits: ASCII digits only; e.g. "１２３" must raise ValueError. Note `str.isdigit()` would accept non-ASCII digits, so use explicit regex or check '0' <= ch <= '9'.

Check order: unit order w(604800), d(86400), h(3600), m(60), s(1). Parsing: after strip, check if contains ':' → clock form? But unit form wouldn't contain ':'? Units are w,d,h,m,s; numbers digits. ':' not allowed in unit form, so if ':' present, treat as clock form. However mixed forms e.g. "1h:30" → contains ':' → clock parse fails (invalid structure) → ValueError. Good.

Clock parsing: split by ':'. Forms: exactly 3 parts or exactly 2 parts. Each part must be digits (ASCII). For 3 parts: part0 = H (1+ digits), part1 = MM exactly two digits, part2 = SS exactly two digits. Validate MM and SS <=59. For 2 parts: part0 = M (1+ digits), part1 = SS exactly two digits, SS <= 59. Wait requirement: "H and M are one or more ASCII digits". For 2-part M:SS, M one or more digits; SS exactly two digits. For 3-part H:MM:SS: H 1+, MM exactly two, SS exactly two.

Check "1:30:0" → SS is one digit → invalid. "1:2:30" → MM one digit → invalid. "1::30" → empty part → invalid. Empty string → invalid.

Clock: "0:05" → M=0, SS=5 → 5. "100:00:00" → H=100, MM=0, SS=0 → 360000. "90:00" → 90*60 = 5400.

Potential subtlety: "H:MM:SS" in which H could be like "0"? yes one or more digits, includes "0".

What about "0:05:00"? H=0, MM=5, SS=0 → 300 sec, valid? H:MM:SS with MM 00-59 → 0*3600+5*60 = 300. Fine.

Unit form parsing: Tokenize: iterate through string; expect digits then unit letter; repeat. Whitespace between parts allowed. Not allowed: whitespace within part. Also between number and unit none.

Implementation: after strip, if ':' in s → clock form. Else unit form.

Unit form regex: Could use regex `^(?:[0-9]+[wdhmsWDHMS])+(?:\s+(?:[0-9]+[wdhmsWDHMS])+)*$`? Simpler to manually parse to detect errors more precisely.

Manual parse:
- s stripped.
- i = 0; total=0; last_index (order) = -1; seen set.
- require at least one part.
- while i < len(s): skip whitespace? Wait whitespace inside? Whitespace between parts allowed, but trailing whitespace stripped. Whitespace at start stripped. Whitespace between parts allowed. Whitespace anywhere else invalid, e.g. "1 h" invalid (whitespace between number and unit) → parse error.
Loop:
  if whitespace at i: i++ and continue (only between tokens; "1 h" → after number, whitespace then 'h' — that's treated as whitespace between tokens, then 'h' should be number... let's trace: i points at digits; we parse number, then expect unit; if char is whitespace, invalid. Better tokenization:
  tokens: while i < len(s): skip spaces; if i>=len break; parse number digits; if none → error; parse unit letter; if none → error; process.
  That allows whitespace after final part? stripped already. Whitespace between parts only via skip. But whitespace right after number? e.g. "1 h": skip none at start; parse number "1"; then expect unit letter; next char is ' ' → error. Good. "1h 30m": parse num "1", unit 'h', skip spaces, parse num "30", unit 'm'. Good. "1h  30m" okay.

Each unit at most once and order w,d,h,m,s: track last_order index and seen set; when a unit found, order index o (0..4). If o <= last_order (i.e., same or lower order → repeated or wrong order). Since repeated unit has same o → error; wrong order lower → error. If o == last_order? same → error. So require o > last_order (strictly increasing). last_order starts -1. Also o must be... fine.

Number: one or more digits, ASCII. Parse digits: while i<len and '0'<=c<='9'. If count==0 and not start? At loop start after skipping spaces, parse digits; if 0 digits → error ("unit without a number"). Then parse unit: next char must be a letter in wdhms (case-insensitive). If none or not recognized → error. "a" as first char → number parse fails → error. "1x" → number 1, unit 'x' not recognized → error. "h" → digits none → error.

Edge: number with huge digits? int handles fine.

Units case-insensitive: lower().

Also "45S" → unit s. "1w 0d 3s": parse w,d,s with d=0. Order w(0),d(1),s(4): increasing, okay; d=0 fine.

Check "0:05" clock: contains colon. split ':' → ['0','05'] len 2 → M='0', SS='05'. M any non-negative integer → int('0')=0. SS=5, <=59. return 0*60+5=5. Good.

Check "100:00:00": parts 3: H='100', MM='00', SS='00'. H=1+ digits, okay. MM 0-59 yes. return 100*3600 = 360000.

Clock invalid cases:
- "1:30" (len 2) → M=1, SS=30 → 90. That's valid "M:SS". Yes "1:30" = 90.
- "1:2:30": MM='2' length not 2 → error.
- "1:02:3": SS length 1 → error.
- "1:2:30": also H fine.
- "::" → parts ['','',''] → each empty → error.
- "1:0:0"? parts 3: MM='0' invalid length.
- "a:30" → M not digits → error.
- "1:-30" → SS '-30' not digits → error.
- "  " stripped → empty → error.
- Non-digit chars like ':' count: "1:2:3:4" → len 4 → error. Good.
- "1:30:00:00" error.

Non-ASCII digits: in clock, use explicit digit check. In unit, same.

Also whitespace: stripped before parse. But what about internal whitespace in clock form like "1 :30"? strip only ends. Clock split by ':'; parts ' '? e.g. "1 :30" → parts ['1 ','30'] → '1 ' contains space → digit check fails → error. "1:30 " trailing stripped fine. " 1:30" stripped fine.

Now format_duration(seconds):
- if isinstance(seconds, bool) or not isinstance(seconds, int): raise TypeError.
- if seconds < 0: ValueError.
- if 0: return "0s".
- components: w = 604800, d=86400, h=3600, m=60, s=1. For each in order, count = sec // unit; if count: append f"{count}{unit}"; sec -= count*unit. Join with ' '.

Check 694861: 694861 // 604800 = 1, remainder 90061; d: 90061//86400=1 remainder 3661; h: 3661//3600=1 remainder 61; m: 61//60=1 remainder 1; s: 1 remainder 0. → "1w 1d 1h 1m 1s". Correct.

5400: w0,d0,h1 (3600), remainder 1800; m=30; s=0 → "1h 30m". Good.

604800 → "1w". Good.

Now parse_duration(format_duration(n)) == n: format emits e.g. "1w 1d 1h 1m 1s" — parsing works. Edge: n=0 → "0s" → parse: number 0, unit s → 0. Good.

Potential parse issue: "0s" fine.

What about format_duration with huge int: fine.

TypeError for non-str in parse? Either ValueError or TypeError allowed. Use TypeError for non-str.

Bool for parse_duration: text must be str; bool is not str → TypeError. Good.

Now write module. Should include docstrings maybe. "single self-contained Python 3 module". Implement both functions.

Let me write clean code:

```python
"""Parsing and formatting durations."""

_UNIT_SECONDS = {
    'w': 604800,
    'd': 86400,
    'h': 3600,
    'm': 60,
    's': 1,
}

_ORDER = ('w', 'd', 'h', 'm', 's')


def parse_duration(text):
    if not isinstance(text, str):
        raise TypeError('text must be a str')
    s = text.strip()
    if not s:
        raise ValueError('empty duration string')
    if ':' in s:
        return _parse_clock(s)
    return _parse_unit_form(s)


def _is_digits(s):
    return all('0' <= ch <= '9' for ch in s) and len(s) > 0


def _parse_clock(s):
    parts = s.split(':')
    if len(parts) == 2:
        m_part, ss_part = parts
        if not _is_digits(m_part):
            raise ValueError(...)
        if len(ss_part) != 2 or not _is_digits(ss_part):
            raise ValueError(...)
        ss = int(ss_part)
        if ss > 59: raise ValueError
        return int(m_part) * 60 + ss
    elif len(parts) == 3:
        h_part, mm_part, ss_part = parts
        if not _is_digits(h_part): raise ValueError
        if len(mm_part) != 2 or not _is_digits(mm_part): raise ValueError
        if len(ss_part) != 2 or not _is_digits(ss_part): raise ValueError
        mm = int(mm_part); ss = int(ss_part)
        if mm > 59 or ss > 59: raise ValueError
        return int(h_part) * 3600 + mm * 60 + ss
    else:
        raise ValueError(...)
```

Wait: what about "1:2:30"? len(parts)==3, mm '2' len !=2 → error. Good. "1:30:0" → ss '0' len 1 → error. Good.

Edge: "1:2:30" — also what if MM='02', SS='30'? parts 3, h='1' digits, mm='02' len2, ss='30' len2 → 1*3600+2*60+30 = 3720. fine.

Hmm, in H:MM:SS, H may have leading zeros? "007:30:00" → H digits → int 7 → fine.

Edge: what about "0:05"? M='0', ss='05' → 5. Good.

What about single ':' inside unit form? Unit form cannot contain ':' since only digits and letters and whitespace. If text contains ':' then clock form; unit form never contains it. But what about text "1h:2"? contains ':' → clock parse: parts ['1h','2'] len 2 → m_part '1h' not digits → ValueError. Good. Mixed form e.g. "1h:30" → parts ['1h','30'] → error. Good.

What about clock form with only digits and colon but also whitespace inside e.g. "1 :30"? strip ends only; parts ['1 ','30'] → '1 ' not digits → error. Good.

_parse_unit_form:

```python
def _parse_unit_form(s):
    total = 0
    last_order = -1
    i = 0
    n = len(s)
    parts_seen = 0
    while True:
        # skip whitespace
        while i < n and s[i] in ' \t\n\r\v\f':  # what counts as whitespace? str.isspace()
            i += 1
        if i >= n:
            break
        # number
        start = i
        while i < n and '0' <= s[i] <= '9':
            i += 1
        if i == start:
            raise ValueError('expected a number')
        number = int(s[start:i])
        # unit
        if i >= n:
            raise ValueError('expected a unit')
        unit = s[i]
        if 'a' <= unit.lower() <= 'z' ... 
```

Better: `if not ('a' <= unit <= 'z' or 'A' <= unit <= 'Z')` then error? Actually any non-letter → error. unit_l = unit.lower(); if unit_l not in _UNIT_SECONDS: error.

unit_order = _ORDER.index(unit_l). Since unit_l in _UNIT_SECONDS, it's in _ORDER.

if unit_order <= last_order: raise ValueError('out of order or repeated unit')
last_order = unit_order
total += number * _UNIT_SECONDS[unit_l]
parts_seen += 1

Loop back. At the end, if parts_seen == 0 → raise ValueError (empty / whitespace). But s stripped non-empty, so whitespace skip then i < n guaranteed... after skip spaces if i<n, start=i; number parse could fail → error. So parts_seen==0 can't happen given s nonempty? If s consists of spaces after strip? stripped → nonempty. But could s = "   " after strip? No, stripped nonempty. Could s be like "h" → number parse fails → raise. So parts_seen check unnecessary but keep safe.

Wait: the skip whitespace then break when i>=n. Infinite loop risk: if number parsing and unit parsing and skip spaces, i always advances: number requires at least 1 digit (else raise), then unit consumes 1 char (else raise), so i increases. Good.

But wait: between number and unit we don't skip whitespace — correct, no whitespace allowed there. The skip-whitespace happens at token start. E.g. "1h 30m": token1 start=0, num "1", unit 'h', last_order 0; loop, skip spaces (i=3 now? let's index: s="1h 30m": i=2 after 'h'? start=0, i=1 after '1', unit=s[1]='h', i=2. Loop top: skip ' ' at i=2 → i=3. number start=3, parse "30" i=5, unit s[5]='m'. Good.

"1h  30m": fine.

"1h2d": i=2: number parse from 2: "2", unit 'd'. Good.

Order check: "1d2h": d order1, h order2, increasing → allowed. "1h2d": h order2, then d order1 → error. "1m1s": m order3, s order4 → allowed. "1s2m": s order4 then m order3 → error. "1h1h": h order2, then h order2 → error (repeated). "1m2s3h"? s then h decreasing → error. "1w1d1h1m1s" fine.

Hmm — what about "0d"? order d, value 0, last_order=1; then "3s"? s order4 >1 fine. Parsing "1w 0d 3s": w order0, d order1 (0d), s order4 → fine.

Whitespace chars: use `ch.isspace()`. Non-ASCII whitespace like '\u00a0'? Whitespace between parts—spec says "optionally separated by whitespace". Using isspace() accepts non-ASCII spaces. Hmm, spec doesn't specify; leading/trailing whitespace ignored via .strip() which handles Unicode whitespace. Accepting Unicode whitespace between parts is probably fine/harmless. Alternatively use only ASCII whitespace. Safer to use str.isspace() consistent with strip. I'll use isspace().

Now `_is_digits`: check len>0 and each char in '0'..'9'.

Clock part digits validation in H:MM:SS: H 1+ digits; MM exactly two digits; SS exactly two digits. Also lengths checked before digit check to avoid int of arbitrary — fine.

What about M in M:SS — any non-negative integer, including "0". M "00"? int → 0, fine. H "00"? fine.

Now TypeError for non-str in parse: spec says ValueError or TypeError. Use TypeError.

Should format_duration raise TypeError for bool? Yes explicitly.

```python
def format_duration(seconds):
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError('seconds must be an int')
    if seconds < 0:
        raise ValueError('seconds must be non-negative')
    if seconds == 0:
        return '0s'
    parts = []
    for unit in ('w','d','h','m','s'):
        value = _UNIT_SECONDS[unit]
        count, seconds = divmod(seconds, value)
        if count:
            parts.append(f'{count}{unit}')
    return ' '.join(parts)
```

Wait: divmod on seconds each time reassigns seconds — that works because we decompose. E.g. 694861: w → count1, rem 90061; d → count1, rem 3661; h → count1, rem 61; m → count1, rem 1; s → count1, rem 0. parts = [1w,1d,1h,1m,1s]. Correct.

Note s should never be zero for non-zero remainder since after m divisor 60, remainder <60; s = remainder. If seconds==0 handled. Good. But what about seconds like 30 → w0,d0,h0,m0,s30 → "30s". Good.

Edge: seconds int huge, divmod fine.

Now double check parse of "45S": contains ':'? no. Unit form: num 45, unit 'S' → 's' → 45. Good.

Clock example "1:30:00" → split: ['1','30','00'] len3 → h='1', mm='30', ss='00' → 3600+1800=5400. Good. "0:05" → 5. "90:00" → M=90, SS=0 → 5400. Good.

Now one subtle case: unit form "1h30m" where "m" appears once — fine. "1h30m" parse: num 1 unit h; num 30 unit m — ordered. Good.

Empty string: strip → '' → ValueError. Whitespace-only: same.

What about "1:2:3:4" → 4 parts → error. Good.

What about "1::2"? parts ['1','','2'] len3 → mm '' empty → len !=2 → error.

What about "1:2:30:00:00"? error.

"H:MM:SS" with H having leading zeros "000:01:02"? H digits → int 0 → 60+2=62. Valid presumably.

Clock "100:00:00" → 100*3600=360000. Good.

Potential issue: clock form "1:30" where M=1, SS=30 — order valid.

Also "a:12"? len2, m 'a' not digits → error. "1 :12"? parts ['1 ','12'] → '1 ' has space → not digit → error. Good.

Now, is it okay that unit form treats "1:02:03" as clock not error? It's clock form, valid.

What about text with ':' plus digits but unit-like chars: "1h:2m" → split by ':' → ['1h','2m'] len2 → m_part '1h' invalid → error. Good.

"Mixed forms" example "1h30m:ss"? contains colon → clock → error. Good.

Now the note "a number without a unit, a unit without a number": "12" → parse num 12, unit i>=n → error. "h" → digits empty → error. "1.5h" → num 1, unit '.' → lower '.' not in dict → error. Good. "1_000h"? underscore not unit → error. "1 0h"? number 1, then unit expects at i=1 → ' ' → not digit → error (number then whitespace before unit) → error. Good.

Now non-ASCII digits in unit form: "１２３h" — digits parse: ASCII check; '１' not ASCII digit → number parse yields empty? start=0, loop while '0'<=s[i]<='9'; '１' → not → break. i==start → raise ValueError expected number. Good.

Clock with non-ASCII: "１:30" → m '１' not ASCII digit → error.

Whitespace strip: .strip() also removes Unicode whitespace; non-ASCII space inside string (e.g., '\u3000') between parts — ch.isspace() True → treated as separator. That's consistent.

Now should parse_duration raise ValueError or TypeError for non-str — either. TypeError fine.

Maybe also handle bool for parse? It's not str → TypeError.

Formatting: `format_duration` for e.g. 0 → '0s'. Negative → ValueError.

Also `format_duration(True)` → TypeError. `isinstance(True, int)` is True so explicit check.

Module docstring. Provide functions. Use only stdlib — no imports needed.

I think we can also include `__all__`.

Let me also reconsider: should parse_duration handle text like "  1h:30 " → strip → "1h:30" → clock → parts ['1h','30'] → error. Good.

What about clock with "M:SS" where SS exactly two digits — yes. What about "1:05:05"? MM

## content


