# task_a

## reasoning

We need answer with complete module in one ```python code block, no explanations outside code block. Need implement parse_duration(text) -> int, format_duration(seconds:int)->str. Must be careful specs. Let's reason thoroughly.

Requirements:
- parse_duration(text: str) -> int
- Leading/trailing whitespace ignored.
- Two input forms accepted.
- Unit form: one or more parts `<number><unit>`, optionally separated by whitespace e.g. "1h30m", "2d 4h", "45S", "1w 0d 3s".
  - number one or more ASCII digits, leading zeros allowed. No sign, no decimal, no whitespace between number and unit.
  - Units case-insensitive: w 604800, d 86400, h 3600, m 60, s 1.
  - Each unit may appear at most once, and units must appear in order w,d,h,m,s (some skipped).
- Clock form: H:MM:SS or M:SS.
  - H and M one or more ASCII digits. MM and SS exactly two digits.
  - In H:MM:SS, MM/SS 00-59. In M:SS, M any non-negative integer, SS 00-59.
  - Examples 1:30:00 ->5400, 0:05 ->5, 100:00:00 ->360000.
- Anything else raises ValueError: empty or whitespace-only, negative/decimal numbers, unknown units, repeated units, wrong unit order, number without unit, unit without number, out-of-range clock fields, wrong number of clock digits, mixed forms, non-ASCII digits, and non-str input (raise ValueError or TypeError for non-strings).

Potential pitfalls: strings with colons but wrong format should raise ValueError, not TypeError. Mixed forms: e.g. "1h:30m" or "1h 30:00"? Should raise ValueError. Also "1:30:00:00"? wrong number of clock digits -> ValueError. Need decide precedence: If contains colon? Probably treat as clock form attempt; if it doesn't match clock form(s), ValueError. But unit form otherwise. Could also decide: if string contains ':', try clock parse; if that fails, ValueError. But unit form cannot contain ':' at all; number+unit no colon, whitespace. So any colon -> clock form attempt. If clock fails -> ValueError. Need ensure unit form doesn't mistakenly parse "1:30" etc.

Non-ASCII digits: ASCII digits only. If text non-str, raise ValueError or TypeError. We can raise TypeError.

Whitespace: Leading/trailing ignored. Within unit form, whitespace optional between parts. No whitespace between number and unit. What about internal whitespace between two parts in clock form? Clock form has no whitespace in examples. If clock form has spaces, e.g. "1:30:00 " trailing ignored, " 1:30:00" ignored; internal "1 :30:00" should be invalid (wrong digits/mixed). We can simply after strip, if ':' in s: parse clock exactly with regex; else parse unit exactly.

Unit form parsing: Need validate grammar. One or more parts, each `<digits><unit>`, whitespace optional between parts. Units each at most once and in order w,d,h,m,s. Case-insensitive units. Numbers can have leading zeros, e.g. "01h"? Is that allowed? `<number>` one or more ASCII digits leading zeros allowed. So "01h" -> 3600 yes, though maybe odd but allowed. "0s"? one part zero allowed, returns 0. Note parse_duration("0s") ->0; format_duration(0) = "0s". Round trip holds. Clock form 0? "0:00" = 0; parse works; format not inverse of clock form but only unit required.

Unit order: w,d,h,m,s. Each unit at most once. Skipped allowed. Whitespace optional between parts. Need reject repeated units even with case differences: "1h 2H" -> repeated h -> ValueError. "1w 1d 1d"? repeated d -> ValueError. Order "30m 1h" wrong order -> ValueError. Note zero-value parts allowed: "1w 0d 3s" -> order w,d,s ok. What about "0s"? only s. Fine.

Implementation: Could use regex: `^(?:([0-9]+)([wdhms]))(?:\s*([0-9]+)([wdhms]))*$`? But order/dedup needs check. Simpler: tokenize via regex that parts must match and whitespace between. We can write a manual scanner to give precise errors. Or use regex with re.fullmatch and then parse parts.

Potential regex: `^(?:[0-9]+[wdhms])(?:\s+[0-9]+[wdhms])*$` with case-insensitive? But `[wdhms]` with IGNORECASE allows W etc. Then split on whitespace? Since separators may be one or more spaces? "optionally separated by whitespace"—does whitespace mean any sequence? likely yes. Can split on whitespace after full validation. But need reject "1h 2h" repeated; can parse groups.

Could fullmatch regex `^(?:\s*([0-9]+)([wdhms]))+\s*$`? Hmm easier manual.

Manual scanner:
```
s = text.strip()
if not s: raise ValueError
if ':' in s: clock parse
else:
  pos=0; total=0; last_idx = -1 (where index in order w=0..s=4)
  while pos < len(s):
    start=pos
    while pos<len(s) and s[pos].isdigit()? 
```
But `'0'.isdigit()` accepts Unicode digits (e.g. '²')—must be ASCII only. Use `'0' <= ch <= '9'`.

Manual:
```
order = {'w':0,'d':1,'h':2,'m':3,'s':4}
values = {'w':604800,'d':86400,'h':3600,'m':60,'s':1}
pos=0; total=0; prev=-1; seen=[False]*5
while pos < len(s):
  if s[pos].isspace():
    # whitespace allowed only between parts; but if at end after last part? stripped already; internal whitespace okay.
    pos +=1 # but need multiple? while loop consumes any
    if pos>=len(s): error? since stripped, trailing whitespace gone. Internal whitespace followed by part; ok. If we consume whitespace and then pos>=len -> error, but can't happen after strip? e.g. "1h " stripped -> "1h". "1h  2d" ok. "1h " -> stripped "1h". Fine.
    continue
  start=pos
  while pos<len(s) and '0'<=s[pos]<='9': pos+=1
  if pos==start: raise ValueError('expected digits') # unit without number or stray char
  num = int(s[start:pos])  # could be huge; int okay
  if pos>=len(s) or not ('a'<=s[pos].lower()<='z'): raise ValueError # number without unit/unknown
  unit = s[pos].lower()
  if unit not in values: raise ValueError unknown unit
  pos +=1
  idx=order[unit]
  if seen[idx]: raise ValueError repeated
  if idx <= prev: raise ValueError wrong order (prev=-1 for first; idx <= prev means not strictly greater; equality impossible? repeated caught earlier but idx==prev with same unit seen caught. Different units same index impossible. So idx<=prev covers out of order.)
  seen[idx]=True; prev=idx
  total += num*values[unit]
return total
```
But whitespace handling: if we do `if s[pos].isspace(): pos += 1; continue`, then between parts multiple whitespace okay. But whitespace at start? strip removed. After a part, pos at whitespace, consumed, then next part. Fine. But issue: whitespace consumed and then at end -> can't. But consider string "1h " -> stripped, okay. What about tab? isspace accepts. Good.

Need ensure "1h2d" parses: after unit h pos=2, no whitespace, next iteration starts digits at pos=2: '2' digit, unit 'd'. Good. "1h 2d": after h pos=2, space consumed pos=3, digit. Good.

But the whitespace skip loop: since we `continue`, when pos at whitespace and end, loop would not terminate? Let's check: after strip no trailing whitespace. But internal whitespace after final part impossible. If pos at whitespace and then pos increments each iteration; eventually pos==len(s), while loop ends. But that would mean trailing/internal? Could happen if we reach whitespace and then all remaining whitespace; stripped means no trailing whitespace, so no. Actually if string is "1h ", strip removes. So fine. Alternatively use `if s[pos].isspace(): pos += 1; continue`. This could loop through many spaces; fine.

But wait: There is subtlety: numbers with leading zeros: int okay. Number may be enormous (e.g., 10^10000 digits). int handles. total could be huge; int arbitrary precision. Fine.

Potential issue: "number without a unit" like "1" -> digits parsed, then pos>=len -> raise ValueError. Good. "h" -> pos=0 not digit -> raise ValueError. "1x" -> unit 'x' not in values -> ValueError. "1h2" -> after h pos=2, digit '2' start, pos=3 end, no unit -> ValueError. Good.

Order: "1s2w" -> first unit s idx4, then w idx0 -> idx<=prev -> ValueError. Good. "1w 0d 3s" -> 0d allowed. Good.

Clock parse:
```
parts = s.split(':')
if len(parts)==2: m_s, ss_str = parts
  if not re.fullmatch(r'[0-9]+', m_s): error
  if not re.fullmatch(r'[0-9]{2}', ss_str): error
  ss = int(ss_str)
  if ss>59: error
  return int(m_s)*60 + ss
if len(parts)==3: h,m_str,s_str
  if not fullmatch digits h, fullmatch '[0-9]{2}' m_str, fullmatch '[0-9]{2}' s_str: error
  mm=int; ss=int; if mm>59 or ss>59 error
  return int(h)*3600 + mm*60 + ss
raise ValueError('invalid clock form')
```
What about len(parts)==1 after strip but contain no colon? We only enter clock if ':' in s; split(':') with ':' present could yield 2/3/more. "1::30" split gives ['1','','30'] -> 3 parts, m_str='' -> fullmatch fails -> ValueError. "1:30:00:00" -> 4 parts -> ValueError. ":05" -> split ['','05'] -> m_s='' -> fullmatch fails -> ValueError. "1:30:5" -> s_str '5' fullmatch two fails -> ValueError. "1:30:005" -> three parts where ss_str='005' -> fullmatch fails. Good.

The clock form H one or more digits; M one or more digits. M may be any non-negative integer, including leading zeros? "00:05" -> int=0 -> 5. Allowed. H leading zeros allowed "01:30:00"? H one or more digits, leading zeros not prohibited. So yes, int fine. "0:05" -> 5. Good.

Mixed forms: e.g. "1h30m" unit form fine. "1:30:00" clock. "1h:30" contains colon, split ['1h','30'] -> 2 parts, m_s='1h' fullmatch fails -> ValueError. Good. "1h 2:30" contains colon, clock parse -> 2 parts, m_s='1h' fails -> ValueError. Good.

Non-str input: raise TypeError. E.g. parse_duration(None) -> TypeError. Could raise ValueError per allowed ("raise ValueError or TypeError for non-strings"). We'll raise TypeError.

What about text is bytes? Non-str -> TypeError.

What about clock form with internal whitespace: "1 :30:00" contains colon; split gives ['1 ','30:00']? Actually split(':') on "1 :30:00" -> ['1 ', '30', '00']; m? H='1 ' fullmatch digits fails -> ValueError. Good. "1:30:00 " stripped. Good.

Whitespace-only string " " -> strip -> empty -> ValueError. Empty string -> ValueError.

Non-ASCII digits in unit form: e.g. "١٢٣s" — manual scanner: pos=0, s[0]='١' not ASCII digit, not whitespace, pos==start -> raise ValueError. Good. Clock form: re.fullmatch(r'[0-9]+', ...) rejects. Good.

Decimal numbers: "1.5s" -> digits '1', then unit '.' not in values -> ValueError. "1.5" no colon, digits 1 then '.' not digit/unit? pos=1, s[1]='.' not ASCII digit; after digits, pos<len, unit=s[1]='.', not in values -> ValueError. Good. "1.5s"? after '1', unit '.', error. Good.

Negative: "-1h" -> pos=0 '-' not ascii digit -> ValueError. Good.

Repeated units "1h1h" -> parse h idx2, then h idx2 seen -> ValueError. "1H1h" also. "1h 2H" works? Unit 'H' lower h repeated -> error. Good.

Wrong order: "1s2w" -> idx4 then idx0 -> error. Also "1h1m" ok, "1m1h" -> idx3 then idx2 <= prev -> error. Note "1m0s"? m idx3 then s idx4 ok. "1d0h"? d idx1 then h idx2 ok, zero h allowed. Good.

What about parts with same unit separated by whitespace vs zero? Fine.

Now `format_duration(seconds: int) -> str`:
- If isinstance(seconds, bool) or not isinstance(seconds, int): raise TypeError. Note bool is instance of int, so check bool first. Also numpy ints? Not standard; anything not int raise TypeError. Good.
- if seconds < 0: raise ValueError.
- if seconds == 0: return "0s".
- else compute components: for units list [(604800,'w'),(86400,'d'),(3600,'h'),(60,'m'),(1,'s')]: q, seconds = divmod(seconds, value); if q: parts.append(f"{q}{unit}")
- return " ".join(parts)
But check the condition: We use leftover seconds as loop variable; fine.
Examples: 5400 -> 1h 30m. 694861 -> 604800 leftover 90061; d=1 leftover 3661; h=1 leftover 61; m=1 leftover1; s=1 -> "1w 1d 1h 1m 1s". Good. 59 -> "59s". 604800 -> "1w". 0 -> "0s".

Round trip: parse(format(n))==n. Unit form validation accepts order w,d,h,m,s, no repeats; components unique; numbers positive; yes. For n=0, "0s" parse: digits 0, unit s idx4, total 0. Good.

Now need write the module. Should include docstrings? Fine. Use `from __future__ import annotations`? Not needed. Standard library only. We can avoid imports entirely. Maybe use `re` for clock fullmatch. Standard library.

Code:
```
"""Utilities for parsing and formatting durations."""
import re

_UNIT_SECONDS = ((604800, 'w'), (86400, 'd'), (3600, 'h'), (60, 'm'), (1, 's'))
_ORDER = {'w': 0, 'd': 1, 'h': 2, 'm': 3, 's': 4}
_SECONDS = {unit: seconds for seconds, unit in _UNIT_SECONDS}


def parse_duration(text):
    if not isinstance(text, str):
        raise TypeError('text must be a string')
    s = text.strip()
    if not s:
        raise ValueError('empty duration')
    if ':' in s:
        return _parse_clock(s)
    return _parse_units(s)


def _parse_units(s):
    total = 0
    prev = -1
    seen = [False] * 5
    pos = 0
    n = len(s)
    while pos < n:
        ch = s[pos]
        if ch.isspace():
            pos += 1
            continue
        start = pos
        while pos < n and '0' <= s[pos] <= '9':
            pos += 1
        if pos == start:
            raise ValueError('expected digits')
        number = int(s[start:pos])
        if pos >= n:
            raise ValueError('missing unit')
        unit = s[pos].lower()
        if unit not in _SECONDS:
            raise ValueError('unknown unit')
        pos += 1
        idx = _ORDER[unit]
        if seen[idx]:
            raise ValueError('repeated unit')
        if idx <= prev:
            raise ValueError('unit order must be w, d, h, m, s')
        seen[idx] = True
        prev = idx
        total += number * _SECONDS[unit]
    return total
```
Wait whitespace-skip loop subtle bug: `if ch.isspace(): pos += 1; continue`. For string like "1h   2d": after h, pos points at space; loop consumes all spaces; pos at '2'; then start parse. Good. But for string where whitespace occurs and then end—impossible post-strip. Fine.

But consider string "1h\t"—stripped. Good. "1h\n2d" stripped only ends; internal newline is whitespace consumed. Good.

Clock:
```
def _parse_clock(s):
    parts = s.split(':')
    if len(parts) == 2:
        m_str, ss_str = parts
        if _DIGITS.fullmatch(m_str) is None:
            raise ValueError(...)
        if _TWO.fullmatch(ss_str) is None:
            raise ValueError(...)
        ss = int(ss_str)
        if ss > 59: raise ValueError
        return int(m_str) * 60 + ss
    if len(parts) == 3:
        h_str, m_str, s_str = parts
        if _DIGITS.fullmatch(h_str) is None: raise
        if _TWO.fullmatch(m_str) is None: raise
        if _TWO.fullmatch(s_str) is None: raise
        mm=int(m_str); ss=int(s_str)
        if mm>59 or ss>59: raise
        return int(h_str)*3600 + mm*60 + ss
    raise ValueError('invalid clock form')
```
Regexes `_DIGITS = re.compile(r'[0-9]+')`, `_TWO = re.compile(r'[0-9]{2}')`.

Should clock parse be attempted when no ':'? No. But what about unit form containing backslash? irrelevant.

TypeError message for non-str. Fine.

Format:
```
def format_duration(seconds):
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError('seconds must be an int')
    if seconds < 0:
        raise ValueError('seconds must be non-negative')
    if seconds == 0:
        return '0s'
    parts = []
    remaining = seconds
    for value, unit in _UNIT_SECONDS:
        q, remaining = divmod(remaining, value)
        if q:
            parts.append(f'{q}{unit}')
    return ' '.join(parts)
```
For seconds 0, loop would also produce no parts and empty string, hence special case. Good.

Should we annotate types? Could include `-> int` and `-> str`, and type hints text: str. Fine. Keep stdlib only.

Edge cases:
- "45S": unit lower 's', total 45. Good.
- "1w 0d 3s": w idx0 seen, d idx1 seen (0), s idx4 seen. total 604800+3=604803. Good.
- "01h": number 1, total 3600. Acceptable? leading zeros allowed yes.
- "0h"? total 0, parses; format(0)="0s" parse "0s" ->0. Fine.
- "00:00" -> parts ['00','00'] -> ss 0, total 0. Good.
- Trailing spaces in clock "1:30:00 " -> stripped. Internal "1:30:00\n" stripped; internal newline "1\n:30:00" -> parts ['1\n','30','00'] -> fullmatch fails. Good.
- Mixed "1h 1:30" -> clock parse. Split gives ['1h 1','30'] -> 2 parts, m_s '1h 1' fails -> ValueError. Good.
- "1:30:00:0" -> 4 parts -> ValueError. Good.
- "1:2:30" -> m_str '2' fails two digits -> ValueError. Good.
- "10:00:00" -> H=10, mm=00, ss=00 -> 36000. Good.
- "1:60:00" -> mm 60 -> ValueError. Good.
- "1:30:60" -> ss 60 -> ValueError. Good.
- "0:60" -> ss 60 -> ValueError (M:SS SS must 00-59). Good.
- "90:00" -> 5400. Good.
- "1:30" -> 90. Allowed (M:SS). Good.
- "100:00:00" -> 100*3600=360000. Good.
- "0:05" -> 5. Good.
- "1:0:30" -> m_str '0' fails two-digit -> ValueError. Good.
- H/M one or more digits: "000:30:00"? H='000' -> int=0 -> total 1800. Leading zeros not prohibited. Fine.
- Repeated unit in clock? N/A.
- "1w1d1h1m1s" all units no spaces: parse -> total 86400? 604800+86400+3600+60+1 = 694861 (matches example). Good.

What about number "000" -> int 0, okay. Unit repeated? seen.

Potential subtlety: "each unit may appear at most once, and units must appear in the order w,d,h,m,s" — so "1d2d" repeated -> error; "1d2h" ok; "1w1d1h1m1s" ok.

What about "1d 0h 1s"? h zero allowed -> ok. Example "1w 0d 3s" has 0d. Good.

What about "0s" unit s only -> total 0. Fine.

Mixed whitespace in clock "1 :30:00" -> error; fine.

One question: Should non-ASCII digits raise ValueError specifically (spec says anything else raises ValueError), non-str may raise ValueError or TypeError. We do that.

Bool for parse? Not str -> TypeError. Good.

Should `_parse_units` handle tabs/newlines between parts — yes isspace.

One concern: `ch.isspace()` on weird unicode whitespace; fine, whitespace ignored. But leading/trailing strip only strips Unicode whitespace; strip handles. Internal unicode whitespace between parts: It says optionally separated by whitespace; likely okay to allow any whitespace. Unicode whitespace between parts is "whitespace" so okay. But if a non-ASCII digit appears as separator? isdigit false; fine.

Should we use `s.split()` for unit form? Risky with mixed ordering? Actually `s.split()` then regex each token `^([0-9]+)([wdhms])$` with IGNORECASE, then check order. That is simpler and clear. But `str.split()` without args splits on any whitespace and ignores leading/trailing. That also ensures no empty tokens from whitespace; and tokens like "1h" parsed. This is cleaner:
```
tokens = s.split()
if not tokens: error
for token in tokens:
    m = _TOKEN.fullmatch(token)
    if not m: raise ValueError
    number, unit = m.groups()
    unit=unit.lower()
    ... check order/seen
    total += int(number)*...
return total
```
where `_TOKEN = re.compile(r'([0-9]+)([wdhmsWDHEED?])')` -> better `[wdhmsWDHMS]`? Use flags IGNORECASE. `_TOKEN = re.compile(r'([0-9]+)([wdhms])', re.IGNORECASE)`. This validates "no whitespace between number and unit" because fullmatch on token split by whitespace; a token can't contain whitespace. This rejects "1h 2d"? split -> ['1h','2d'], okay. "1h 2 d"? split -> ['1h','2','d'] -> token '2' fails fullmatch -> ValueError (number without unit). Good. "1 2h"? ['1','2h'] -> '1' fails -> ValueError. Good. This also automatically handles mixed separators. It might allow token "1 h"? split -> ['1','h'] -> '1' fails. Good.

But decimal "1.5s" -> token "1.5s" fails fullmatch -> ValueError. Good.

This is elegant. Use `s = text.strip()` then if not s error. If ':' in s: clock. Else units.

One more consideration: exactly one colon with clock? "1:30" 2 parts ok. Exactly 2 colons -> 3 parts. More than 2 colons -> >3 -> error. Less than 1 colon handled by unit form. Good.

Should clock form also tolerate trailing whitespace? strip yes. Internal whitespace not allowed -> wrong digits. Good.

Maybe use explicit ValueError messages but fine.

Need ensure module self-contained and no explanations outside code block. So final answer must be just one python code block. No extra prose.

Let's craft final code with docstring and comments maybe minimal. Need be careful that no explanations outside code block; docstrings inside are okay.

Final code:
```
"""Parse and format durations."""

import re

_SECONDS = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}
_ORDER = {"w": 0, "d": 1, "h": 2, "m": 3, "s": 4}
_TOKEN_RE = re.compile(r"([0-9]+)([wdhms])", re.IGNORECASE)
_DIGITS_RE = re.compile(r"[0-9]+")
_TWO_DIGITS_RE = re.compile(r"[0-9]{2}")


def parse_duration(text):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    s = text.strip()
    if not s:
        raise ValueError("empty duration")
    if ":" in s:
        return _parse_clock(s)
    return _parse_units(s)


def _parse_units(s):
    total = 0
    prev_order = -1
    seen = set()
    for token in s.split():
        match = _TOKEN_RE.fullmatch(token)
        if match is None:
            raise ValueError("invalid unit part")
        number_text, unit = match.groups()
        unit = unit.lower()
        order = _ORDER[unit]
        if order in seen:
            raise ValueError("repeated unit")
        if order <= prev_order:
            raise ValueError("units out of order")
        seen.add(order)
        prev_order = order
        total += int(number_text) * _SECONDS[unit]
    return total


def _parse_clock(s):
    parts = s.split(":")
    if len(parts) == 2:
        m_text, ss_text = parts
        if _DIGITS_RE.fullmatch(m_text) is None:
            raise ValueError("invalid clock hour/minute field")
        if _TWO_DIGITS_RE.fullmatch(ss_text) is None:
            raise ValueError("invalid seconds field")
        seconds = int(ss_text)
        if seconds > 59:
            raise ValueError("seconds out of range")
        return int(m_text) * 60 + seconds
    if len(parts) == 3:
        h_text, m_text, s_text = parts
        if _DIGITS_RE.fullmatch(h_text) is None:
            raise ValueError("invalid hours field")
        if _TWO_DIGITS_RE.fullmatch(m_text) is None:
            raise ValueError("invalid minutes field")
        if _TWO_DIGITS_RE.fullmatch(s_text) is None:
            raise ValueError("invalid seconds field")
        minutes = int(m_text)
        seconds = int(s_text)
        if minutes > 59 or seconds > 59:
            raise ValueError("clock fields out of range")
        return int(h_text) * 3600 + minutes * 60 + seconds
    raise ValueError("invalid clock form")


def format_duration(seconds):
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    if seconds == 0:
        return "0s"
    parts = []
    remaining = seconds
    for unit in ("w", "d", "h", "m", "s"):
        value = _SECONDS[unit]
        component, remaining = divmod(remaining, value)
        if component:
            parts.append(f"{component}{unit}")
    return " ".join(parts)
```
Wait: In `_parse_units`, an empty token can't happen since split. However if s has no whitespace and not empty, split yields one token; fine.

But subtle bug with `seen` as orders set vs unit repeated across cases: seen set of orders; unit repeated w vs W maps to same order -> seen -> error. Good.

Check "1w 0d 3s": tokens ['1w','0d','3s']; orders 0,1,4; prev works; total =604800+0+3=604803. Good.

Check wrong order after zero: "1w 0h 3d" -> orders 0,2,1 -> 1 <= prev 2 -> ValueError. Good.

Check format loop with unit in order w,d,h,m,s, value from _SECONDS. Good.

Type hint annotations: The spec says `parse_duration(text: str) -> int` and `format_duration(seconds: int) -> str`. We can include annotations to match. Fine.

One more thought: `bool` is instance of int; `isinstance(seconds, bool)` check first. For parse, bool input is not str -> TypeError. Good.

Potential hidden tests may check that unit form "0S" -> 0? token '0S' -> unit s, numbers 0, total 0. Good. Clock "0:00" -> 0.

Hidden test: parse_duration("1:30:00.5")? contains colon; split -> ['1','30','00.5'] -> s_text '00.5' fullmatch two digits fails. Good.

Hidden test: parse_duration("1h30m45S") -> tokens. Good.

Hidden: parse_duration("1h30M")? unit M lower m -> 30*60=1800 +3600=5400. Good.

Hidden: parse_duration("00:00") -> 0. Good.

Hidden: parse_duration("1:30:00 ") -> stripped. Good.

Hidden: parse_duration("  ") -> ValueError. Good.

Potential issue: use `s.split()` for unit form and token validation: this allows tokens with leading zeros, okay; allows things like "1H". Good.

Non-ASCII digit "١٢٣s" token: regex `[0-9]+` doesn't match Arabic digits; no match -> ValueError. Good. Unicode digit ALLOWED by `.isdigit()` would be rejected due regex. Good.

What about token "1h " impossible. Good.

Maybe `int("0"*100000)` fine.

Now final answer: only code block. No extra text. Ensure no markdown outside. The code block itself is okay.

## content

```python
"""Parse and format durations."""

import re

_SECONDS = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}
_ORDER = {"w": 0, "d": 1, "h": 2, "m": 3, "s": 4}
_TOKEN_RE = re.compile(r"([0-9]+)([wdhms])", re.IGNORECASE)
_DIGITS_RE = re.compile(r"[0-9]+")
_TWO_DIGITS_RE = re.compile(r"[0-9]{2}")


def parse_duration(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    s = text.strip()
    if not s:
        raise ValueError("empty duration")
    if ":" in s:
        return _parse_clock(s)
    return _parse_units(s)


def _parse_units(s: str) -> int:
    total = 0
    prev_order = -1
    seen = set()
    for token in s.split():
        match = _TOKEN_RE.fullmatch(token)
        if match is None:
            raise ValueError("invalid unit part")
        number_text, unit = match.groups()
        unit = unit.lower()
        order = _ORDER[unit]
        if order in seen:
            raise ValueError("repeated unit")
        if order <= prev_order:
            raise ValueError("units out of order")
        seen.add(order)
        prev_order = order
        total += int(number_text) * _SECONDS[unit]
    return total


def _parse_clock(s: str) -> int:
    parts = s.split(":")
    if len(parts) == 2:
        m_text, ss_text = parts
        if _DIGITS_RE.fullmatch(m_text) is None:
            raise ValueError("invalid minutes field")
        if _TWO_DIGITS_RE.fullmatch(ss_text) is None:
            raise ValueError("invalid seconds field")
        seconds = int(ss_text)
        if seconds > 59:
            raise ValueError("seconds out of range")
        return int(m_text) * 60 + seconds
    if len(parts) == 3:
        h_text, m_text, s_text = parts
        if _DIGITS_RE.fullmatch(h_text) is None:
            raise ValueError("invalid hours field")
        if _TWO_DIGITS_RE.fullmatch(m_text) is None:
            raise ValueError("invalid minutes field")
        if _TWO_DIGITS_RE.fullmatch(s_text) is None:
            raise ValueError("invalid seconds field")
        minutes = int(m_text)
        seconds = int(s_text)
        if minutes > 59 or seconds > 59:
            raise ValueError("clock fields out of range")
        return int(h_text) * 3600 + minutes * 60 + seconds
    raise ValueError("invalid clock form")


def format_duration(seconds: int) -> str:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    if seconds == 0:
        return "0s"
    parts = []
    remaining = seconds
    for unit in ("w", "d", "h", "m", "s"):
        component, remaining = divmod(remaining, _SECONDS[unit])
        if component:
            parts.append(f"{component}{unit}")
    return " ".join(parts)
```
