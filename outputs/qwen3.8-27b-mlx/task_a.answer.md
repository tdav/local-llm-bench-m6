# task_a

## reasoning


We need answer user's request: write single self-contained Python 3 module stdlib only implementing parse_duration and format_duration. Reply with complete module in ONE python code block. No explanations outside. Need think through requirements carefully.

We need produce code. Let's analyze specs.

parse_duration(text: str) -> int:
- Returns total seconds. Leading/trailing whitespace ignored.
- Two forms accepted:
1 Unit form: one or more parts <number><unit>, optionally separated by whitespace. Number one or more ASCII digits, leading zeros allowed. No sign, no decimal, no whitespace between number and unit. Units case-insensitive: w=604800, d=86400, h=3600, m=60, s=1. Each unit at most once, order w,d,h,m,s, some skipped.
2 Clock form: H:MM:SS or M:SS.
- H and M are one or more ASCII digits. MM and SS exactly two digits.
- In H:MM:SS, MM 00-59 and SS 00-59. In M:SS, M any non-negative integer and SS 00-59.
Examples.
Anything else raises ValueError: empty/whitespace-only, negative/decimal, unknown units, repeated units, wrong unit order, number without unit, unit without number, out-of-range clock fields, wrong number of clock digits, mixed forms, non-ASCII digits, and non-str input (raise ValueError or TypeError for non-strings).

Need ensure parse_duration accepts only str? It says non-str input raise ValueError or TypeError. We can raise TypeError if not isinstance(text, str). But bool? not relevant. For str subclass? isinstance ok.

Need parse clock vs unit. Mixed forms? If contains colon? Clock form has colon. Unit form has no colon. Mixed forms maybe something like "1h:30" invalid. If colon present, must be clock form? But if unit form with colon invalid. Need distinguish. Could check if ':' in stripped. If yes parse clock only. If no colon parse unit only. But what about unit form with whitespace and colon? invalid. Clock form no units. Good.

Need ASCII digits only. Python str.isdigit accepts non-ASCII. Need use '0' <= ch <= '9' or regex [0-9]. Standard library only can use re. Simpler manual.

Unit form parsing:
- Strip leading/trailing whitespace. If empty -> ValueError.
- If no colon: parse unit form.
- Need parts optionally separated by whitespace. Number immediately followed by unit. Could use regex: ^(?:[0-9]+[wdhms])(?:[ \t...]?[0-9]+[wdhms])*$? But whitespace can be any? "optionally separated by whitespace". Leading/trailing ignored. What whitespace characters? Usually all whitespace. Need accept any whitespace between parts? Probably yes. But must not allow whitespace between number and unit. Could split on whitespace: re.split(r'\s+', stripped). Then each token must match [0-9]+[wdhms] (case-insensitive). But if no whitespace, e.g. "1h30m" split gives whole string, not parts. Need parse concatenated parts. Better regex with optional whitespace between parts: ^[0-9]+[wdhms](?:\s*[0-9]+[wdhms])*$ but if \s* allows zero, okay. But if there is whitespace inside number-unit, e.g. "1 h" should fail. Regex [0-9]+[wdhms] requires no whitespace. If \s* between parts, "1 h" would be? [0-9]+[wdhms] cannot match "1 " because unit after digits? It would try '1' then unit must be 'h', but next char space, fail. Good.
But if multiple whitespace between parts, \s* okay. If tabs etc. Use \s. However if there are whitespace characters within a part? no.
Need enforce unit order and no repeats. Could regex match all parts with findall? If use fullmatch pattern: r'[0-9]+[wdhms](?:\s*[0-9]+[wdhms])*' case-insensitive. But this allows repeated units and wrong order. Need extract numbers and units. Could use finditer with pattern r'[0-9]+[wdhms]' over stripped? But must ensure entire string is composed of parts and whitespace. Fullmatch as above ensures. Then use re.finditer on matched string to get parts. But if fullmatch with \s* between, finditer will find each part. Need ensure no extra whitespace? fullmatch covers.
But potential issue: pattern [0-9]+[wdhms](?:\s*[0-9]+[wdhms])* with \s* can match "1h  30m". Good. It can also match "1h\n30m". Good.
Need reject decimal: pattern no dot. Negative no sign. Unknown units: pattern only wdhms. Repeated/wrong order checked.
Number leading zeros allowed. int conversion okay. Could be huge; Python int arbitrary.
Unit order: define order = {'w':0,'d':1,'h':2,'m':3,'s':4}. For each part unit, ensure order increasing strictly (since each at most once). If equal or less -> ValueError.
If no parts? fullmatch requires at least one. Empty string already ValueError.
Need handle non-ASCII digits: regex [0-9] only. Good. But if text contains non-ASCII whitespace? \s in Python matches Unicode whitespace if str. Is that okay? Leading/trailing whitespace ignored, parts optionally separated by whitespace. Probably any whitespace. But if non-ASCII whitespace, is it accepted? Spec says whitespace; likely okay. But non-ASCII digits rejected. Could use ASCII whitespace? Not specified. Use \s.
Potential problem: fullmatch pattern with [wdhms] case-insensitive. Need re.IGNORECASE. But [0-9] unaffected.
Need ensure no number without unit, unit without number. Pattern ensures each part number then unit. But if string "h" fullmatch fail. "1" fail.
Clock form:
- stripped contains colon. Need parse exactly H:MM:SS or M:SS.
- H and M one or more ASCII digits. MM/SS exactly two digits.
- For H:MM:SS: H any non-negative? It says H and M one or more ASCII digits. In H:MM:SS, MM 00-59 and SS 00-59. H may be any non-negative? Example 100:00:00 = 360000. So H can be large. No range for H. M in M:SS any non-negative. Good.
- Wrong number of clock digits: e.g. "1:3:0" invalid because MM/SS exactly two; "1:30" valid M:SS; "1:30:00" valid; "1:030:00" invalid (MM 3 digits); "1:3:00" invalid? For H:MM:SS MM must two, so invalid. For M:SS if one colon, second must two digits. If two colons, first H one+, second two, third two.
- Need reject mixed forms: if colon present and units? e.g. "1h:30" invalid because clock regex won't match. Good.
- Need reject non-ASCII digits: regex [0-9].
- Need reject out-of-range: MM/SS 0-59.
- Could use regex: for two fields: ^([0-9]+):([0-9]{2})$ ; for three: ^([0-9]+):([0-9]{2}):([0-9]{2})$. But need ensure exactly one or two colons. Could split on ':'. If len(parts)==2: parse M:SS. If len(parts)==3: parse H:MM:SS. Else invalid. But if part empty? "1:" split ['1',''] len2, second not two digits -> invalid. ":30" first empty -> invalid. "1:30:00:00" len4 invalid. Good. Need each part ASCII digits. For len2, first [0-9]+, second [0-9]{2}. For len3, first [0-9]+, second [0-9]{2}, third [0-9]{2}. Then range.
But careful: if colon in unit form? invalid. split approach if len parts 2 or 3 and no units? If "1h:30" parts ['1h','30']; first not all digits -> invalid. Good.
- Leading/trailing whitespace ignored. Internal whitespace? Clock form likely no whitespace except leading/trailing? Spec doesn't say optional whitespace in clock form. It says H:MM:SS or M:SS. Probably no internal whitespace. If "1: 30" should invalid? Likely yes because wrong format. Our split would part ' 30' not digits -> invalid. Good. " 1:30 " strip ok.
- Non-str input: raise TypeError maybe.
- For parse_duration, if text is not str: TypeError. Spec says raise ValueError or TypeError. Choose TypeError.
- If text is str but contains non-ASCII digits: regex rejects. But what about combining? Good.
- Empty or whitespace-only: after strip if empty ValueError.
- Need ensure parse_duration(format_duration(n)) == n for all non-negative int. Let's verify format.

format_duration(seconds: int) -> str:
- inverse of unit form. Returns "0s" for 0; otherwise non-zero components in order w,d,h,m,s, each <number><unit> lowercase joined by single space.
- Raises ValueError for negative numbers, TypeError for anything not int (bool not accepted must raise TypeError).
Need check type: if not isinstance(seconds, int) or isinstance(seconds, bool): raise TypeError. But bool is subclass int. Need explicitly reject bool. Could: if isinstance(seconds, bool) or not isinstance(seconds, int): raise TypeError. Order? If bool, TypeError. If other non-int, TypeError. Negative: if seconds < 0: ValueError.
Compute:
w, rem = divmod(seconds, 604800)
d, rem = divmod(rem, 86400)
h, rem = divmod(rem, 3600)
m, s = divmod(rem, 60)
If seconds == 0: return "0s"
Else components = [] for val, unit in [(w,'w'),...]: if val: append f"{val}{unit}". join space.
This yields parse inverse. For 604800 -> 1w. For 694861: 604800 rem 90061; d=1 rem 3661; h=1 rem 61; m=1 s=1 => 1w 1d 1h 1m 1s. Good.
Need ensure for large ints okay.

Potential edge cases parse:
- Unit form: "0s" -> 0. "000s" -> 0. "1w 0d 3s" -> 604803? Units order w,d,s, d zero allowed. Each unit at most once. Number can be zero. Good.
- "1s 0s" repeated unit -> invalid. Our order check equal -> ValueError.
- "1m1s" valid. "1s1m" invalid order.
- "1w2d3h4m5s" valid.
- "1w 2d 3h 4m 5s" valid.
- "1w 2d 3h 4m 5s " strip ok.
- " 1w 2d " ok.
- "1w  2d" ok.
- "1w\t2d" ok.
- "1w\n2d" ok? \s matches newline. Fine.
- "1w 2d 3h 4m 5s 6s" repeated invalid.
- "1h30m" valid.
- "1h 30m" valid.
- "1h 30 m" invalid: fullmatch? Let's test mentally: pattern [0-9]+[wdhms](?:\s*[0-9]+[wdhms])* on "1h 30 m". First part 1h, then \s* matches space, then [0-9]+ matches 30, then [wdhms] must match ' ' fail. Fullmatch fails. Good.
- "1 h30m" invalid: first [0-9]+

## content


