# task_a

## reasoning

We need answer user's request: Write single self-contained Python 3 module standard library only implementing parse_duration and format_duration. Reply with complete module in ONE python code block. No explanations outside. Need ensure correctness.

We need design robust parsing.

Spec:
parse_duration(text: str) -> int.
Leading/trailing whitespace ignored.
Two forms:
1 Unit form: one or more parts <number><unit>, optionally separated by whitespace. number one or more ASCII digits leading zeros allowed. No sign, no decimal point, no whitespace between number and unit. Units case-insensitive: w=604800, d=86400, h=3600, m=60, s=1. Each unit at most once, units must appear in order w,d,h,m,s (some skipped).
2 Clock form: H:MM:SS or M:SS. H and M one or more ASCII digits. MM and SS exactly two digits. In H:MM:SS, MM 00-59, SS 00-59. In M:SS, M any non-negative integer, SS 00-59.
Anything else raises ValueError: empty/whitespace-only, negative or decimal numbers, unknown units, repeated units, wrong unit order, number without unit, unit without number, out-of-range clock fields, wrong number clock digits, mixed forms, non-ASCII digits, non-str input (raise ValueError or TypeError for non-strings).

format_duration(seconds:int)->str inverse unit form: returns "0s" for 0; otherwise non-zero components order w,d,h,m,s, each <number><unit> lowercase joined by single space. Raises ValueError for negative numbers, TypeError for anything not int (bool not accepted). parse_duration(format_duration(n)) == n for every non-negative int n.

Need think edge cases.

parse_duration input must be str. If not str: can raise TypeError. Spec says raise ValueError or TypeError for non-strings. We'll choose TypeError.

Whitespace: leading/trailing ignored. Internal whitespace? Unit form parts optionally separated by whitespace. Clock form likely no whitespace except leading/trailing? Mixed forms: if contains colon and units? We need decide. Clock form is H:MM:SS or M:SS, no unit letters. Unit form no colon. Mixed forms invalid. So after strip, if contains ':' then parse clock; else unit. But if unit form with colon? invalid. If clock with spaces inside? Since leading/trailing ignored only, internal spaces invalid? For clock form spec doesn't allow whitespace. If text.strip() contains internal whitespace and colon, invalid. For unit form, parts optionally separated by whitespace, so internal whitespace allowed between parts, but not between number and unit. Multiple spaces? "optionally separated by whitespace" likely any whitespace between parts. We can split on whitespace. But need ensure no empty parts. If text has spaces inside like "1h 30m" ok; "1h  30m" ok; "1h\t30m" ok. If "1h 30 m" invalid because number without unit? We can tokenize.

Need enforce ASCII digits only. Python str.isdigit includes non-ASCII. Use all(c in '0123456789'). Or regex with [0-9]. Standard library ok.

Unit form parsing:
After strip, if not empty. If contains ':'? Maybe if no colon unit. But if text includes colon and no unit? clock. If colon in unit form invalid. We can branch on ':' in stripped. But what about unit form with a colon accidentally? invalid. If branch clock, will raise if not clock. Good.

Unit form: split on whitespace: parts = stripped.split(). Each part must match ^[0-9]+[wdhms]$ case-insensitive? But need ensure number and unit no whitespace. Yes. But if part like "1h30m" no whitespace invalid because unit form parts separated by whitespace, each part one unit. Spec says one or more parts <number><unit>, optionally separated by whitespace. So "1h30m" is two parts without whitespace? Actually example "1h30m" accepted, no whitespace. Wait: "one or more parts <number><unit>, optionally separated by whitespace (e.g. "1h30m", "2d 4h")". This means parts can be concatenated without whitespace. If we split on whitespace, "1h30m" is one token containing two units. Need parse concatenated parts. Number followed by unit, then immediately number+unit. So each part token can contain multiple <number><unit> sequences. Need parse all tokens. Could use regex to find all number+unit sequences and ensure entire stripped text consists of sequences separated by optional whitespace. Also enforce order and uniqueness.

Need handle "1h30m" -> parse as 1h and 30m. "1h 30m" -> same. "1w 0d 3s" ok. "01h" leading zeros ok. "1H30M" case-insensitive. "1h 30m 2h" repeated invalid. "1m1h" wrong order invalid. "1h2H" repeated? If case-insensitive same unit repeated invalid. Also order: if we map unit to rank w=0,d=1,h=2,m=3,s=4; require strictly increasing? Since each unit at most once, order w,d,h,m,s, some skipped. So ranks must be strictly increasing. If same unit repeated, rank equal invalid. If rank lower after higher invalid.

Need parse number values. Could be huge. Python int arbitrary. Need avoid overflow? no.

Regex approach:
ASCII digits: [0-9]. Units: [wdhms]. Case-insensitive.
Need ensure text after strip matches:
(?:[0-9]+[wdhms])+(?:\s*(?:[0-9]+[wdhms])+)? Hmm optional whitespace between parts. But parts can be concatenated. Simpler: pattern = r'(?:[0-9]+[wdhms])+' with re.VERBOSE? Need allow whitespace between sequences but not within number-unit. If we use fullmatch with r'(?:[0-9]+[wdhms])(?:\s*[0-9]+[wdhms])*' case-insensitive. This allows optional whitespace between each sequence. But does it allow trailing/leading? stripped no leading/trailing. It allows multiple whitespace between sequences. It also allows no whitespace. It doesn't allow whitespace between number and unit because number+unit contiguous. It doesn't allow unit without number or number without unit. It doesn't allow unknown unit. It doesn't allow non-ASCII digits. Good. But it will allow sequences like "1h 30m" and "1h30m". It will allow "1h  30m". Good. It will reject "1h 30" (number without unit) because after sequence, optional whitespace then needs number+unit. It rejects "h1". It rejects "1h 30m x".

But careful: pattern [0-9]+[wdhms] with re.IGNORECASE: unit char can be W,D,H,M,S. Good. However if text is "1H30M" fullmatch ok. Need extract sequences. Could use re.finditer with pattern r'[0-9]+[wdhms]' on stripped, but need ensure no other chars. Use fullmatch pattern as above. Then finditer.

Potential issue: Python re fullmatch with pattern (?:[0-9]+[wdhms])(?:\s*[0-9]+[wdhms])* and re.I. It will match "1h30m" as first sequence [0-9]+[wdhms] could be greedy: [0-9]+ matches '1', unit 'h'; then next [0-9]+[wdhms] matches '30m'. Good. For "123s" matches. For "1h2" fullmatch fails because after 1h, remaining '2' no unit. Good. For "1h 2" fails. For "1h  2s" ok. For "1h 2s3m" ok. For "1h 2s 3m" ok. For "1h 2s 3m 4" fail.

But need enforce unit order and uniqueness. Extract unit lower. Rank. Check strictly increasing.

But what about a token like "1h 30m" with internal whitespace. fullmatch pattern allows \s* between sequences. \s matches Unicode whitespace? Python re \s by default matches Unicode whitespace, including non-ASCII? Spec says leading/trailing whitespace ignored. It doesn't explicitly restrict internal whitespace to ASCII. "optionally separated by whitespace" likely any whitespace. But non-ASCII digits invalid. Non-ASCII whitespace? Could be considered whitespace. Should we allow? Probably okay. But to be strict maybe use ASCII whitespace? Spec says leading/trailing whitespace ignored, likely str.strip() removes Unicode whitespace. If input contains non-ASCII whitespace, should it be accepted? Not specified. Standard Python strip removes Unicode. Could be okay. But non-ASCII digits invalid. If using \s, it allows non-ASCII whitespace. Could be acceptable. If we want only ASCII whitespace, use [ \t\n\r\f\v]*. But spec says whitespace, likely Python's whitespace. I'd use \s.

Need be careful with fullmatch and \s* allowing zero whitespace, so concatenated. Good.

Clock form:
Branch if ':' in stripped. But what if unit form includes colon? invalid. Clock parse must be strict.

Forms:
H:MM:SS: H one or more ASCII digits, MM exactly two digits, SS exactly two digits. MM 00-59, SS 00-59. H any non-negative? Spec: H and M are one or more ASCII digits. In H:MM:SS, MM/SS range. H may be any non-negative? It says H one or more digits, no range. Examples 100:00:00 -> 360000. So H can be large. Total = H*3600 + MM*60 + SS.
M:SS: M one or more digits any non-negative, SS exactly two digits 00-59. Total = M*60 + SS.

Need wrong number of clock digits: For M:SS, M one or more digits, SS exactly two. For H:MM:SS, H one or more, MM exactly two, SS exactly two. Also no leading/trailing spaces inside. No plus/minus. Non-ASCII digits invalid.

Need detect mixed forms: If contains colon, parse clock; if clock invalid raise ValueError. If unit form with colon invalid. If clock-like but with unit? e.g. "1:30m" contains colon; clock parse fails because second field not two digits? "30m" not two digits -> ValueError. Good. "1h:30" contains colon; clock parse fails first field "1h" not digits. Good.

Need ensure empty or whitespace-only raises ValueError. After strip if empty: ValueError.

Non-str input: TypeError. But if input is None, TypeError. If bytes? TypeError.

Potential issue: bool? parse_duration accepts str only. If bool passed, TypeError. Good.

format_duration:
Input seconds: int. Must reject bool: if type(seconds) is not int: TypeError. Note: bool is subclass int; type check exact. Negative: if seconds < 0: ValueError. For 0 return "0s".
For positive: compute weeks, days, hours, minutes, seconds.
seconds_total = seconds
w, rem = divmod(total, 604800)
d, rem = divmod(rem, 86400)
h, rem = divmod(rem, 3600)
m, s = divmod(rem, 60)
parts = []
if w: parts.append(f"{w}w") etc. Join with space. Since positive total, at least one nonzero. For 0 special.
Need ensure inverse: parse_duration(format_duration(n)) == n. For n non-negative. format_duration uses lowercase unit. parse accepts. For large ints, parse number can be huge. Good.

Need consider parse_duration for unit form with zero values: "0s" -> 0. "0h0m0s" -> 0? Units order ok. It returns 0. Is that accepted? Spec unit form one or more parts; numbers can be zero. Yes. "0w 0d 0h 0m 0s" ok. format_duration(0) returns "0s", not all zeros. Inverse holds parse("0s")=0.

Need consider parse_duration for clock "0:05" -> 5. "00:05"? M:SS M one or more digits, leading zeros allowed? It says H and M one or more ASCII digits. Leading zeros allowed? For unit numbers leading zeros allowed. For clock, likely digits, leading zeros okay? It says wrong number of clock digits; M one or more, so "00:05" has M=00 two digits but one or more, allowed? It doesn't explicitly forbid leading zeros for H/M. It only says MM and SS exactly two digits. It says H and M are one or more ASCII digits. So "00:05" should be valid? M may be any non-negative integer; leading zeros likely allowed. But "wrong number of clock digits" for M? M one or more, so any length. For H one or more. So yes leading zeros allowed. For MM/SS exactly two, so "0:5" invalid, "0:05" valid. "00:05" valid? M is "00" one or more digits, value 0. Should accept. But is "00:05" considered M:SS with M two digits? Yes. It might be accepted. Need regex allow H/M [0-9]+. Good.

Need clock field ranges: For H:MM:SS, MM and SS 00-59. H no range. For M:SS, SS 00-59. M no range. What about "1:60" invalid. "1:60:00" invalid because MM=60. "1:00:60" invalid. "1:00:00" valid 3600. "0:00" valid 0. "00:00" valid 0. "0:00:00" valid 0.

Need ensure clock parse doesn't accept unit form with colon? no.

Potential ambiguity: text "1:30" could be clock M:SS = 90 seconds. Could it be unit form? no colon. Good.

Need think about parse_duration branch on ':' in stripped. Suppose unit form with a colon in whitespace? no. If contains colon but also units, clock parse fails. Good.

But if text is "1:30:00" and also has trailing unit? e.g. "1:30:00s" clock parse fails. Good.

Need implement with regex or manual. Regex is concise. Need ensure standard library only: import re.

Potential pitfalls with regex fullmatch and Unicode: [0-9] is ASCII only. Good. \s can match Unicode whitespace. If we want to reject non-ASCII whitespace? Spec only non-ASCII digits invalid. It says leading/trailing whitespace ignored. It doesn't say non-ASCII whitespace invalid. Could be okay. But if we use \s, a string with non-ASCII whitespace between unit parts may be accepted. Is that undesirable? Probably not. But if strict, use [ \t\n\r\f\v]*. The phrase whitespace in Python often means Unicode. But tests may include non-ASCII whitespace? They may expect ValueError? Hard to know. The spec explicitly lists non-ASCII digits invalid, not non-ASCII whitespace. It says leading and trailing whitespace is ignored. Usually str.strip() handles Unicode. I'd use str.strip() and regex \s to be consistent. However, if tests check that "1h\u00a030m" (non-breaking space) maybe? Python strip removes? \xa0 is whitespace in Python? Yes str.strip() removes? Let's check: Python str.strip() removes characters with Unicode whitespace property? I think yes, \xa0 is whitespace. re \s with re.UNICODE (default for str) matches [ \t\n\r\f\v] and other Unicode whitespace? Yes. So accepted. If they expected only ASCII whitespace, maybe fail. But spec doesn't restrict. Standard library only. I think okay.

But there is subtlety: str.strip() without args removes whitespace based on Unicode. If input has non-ASCII whitespace at edges, ignored. If internal non-ASCII whitespace, our \s allows. Good.

Need ensure regex fullmatch doesn't accept empty. We check empty.

Unit regex: UNIT_RE = re.compile(r'(?:[0-9]+[wdhms])(?:\s*[0-9]+[wdhms])*', re.IGNORECASE)
But fullmatch with this pattern: For text "1h30m", pattern first [0-9]+[wdhms] could match "1h", then optional group zero or more: \s* (zero) then [0-9]+[wdhms] matches "30m". Good.
For text "1h 30m", matches. For text "1h  30m", matches. For text "1h\t30m", matches.
For text "1h30m45s", matches.
For text "1h 30m 45s", matches.
For text "1h 30m 45s ", stripped removes trailing. Good.
For text " 1h30m ", stripped.
For text "1h 30m\n45s", matches if internal newline. Is that allowed? Whitespace separated, yes.

But need enforce order. Use re.finditer(UNIT_SEQ_RE, stripped) where UNIT_SEQ_RE = re.compile(r'[0-9]+[wdhms]', re.IGNORECASE). But after fullmatch, finditer will find sequences. However, because [0-9]+ greedy, for "123w" it finds "123w". For "1h23m" it finds "1h", "23m". Good.
Need maybe use finditer on stripped. Since fullmatch ensures only sequences and whitespace. But finditer with [0-9]+[wdhms] could skip whitespace. Good.
Then for each match: num = int(match.group(0)[:-1])? Need unit char = match.group(0)[-1].lower(). But if unit is multi? only one char. Number string = match.group(0)[:-1]. int accepts ASCII digits. Leading zeros ok. Could be huge; int ok.
Order: rank = {'w':0,'d':1,'h':2,'m':3,'s':4}. last_rank = -1. For each: if rank <= last_rank: ValueError. last_rank = rank. total += num * factors[unit].
Need if no sequences? fullmatch would fail for empty, but if text like "   " stripped empty checked. If text like "\s" empty after strip. Good.

Potential issue: fullmatch pattern with \s* between sequences allows multiple sequences separated by whitespace, but also allows a sequence followed by whitespace then sequence. It does not allow whitespace before first because stripped. It does not allow whitespace after last because stripped. But if stripped contains internal whitespace at start? no. If stripped contains internal whitespace between number and unit? pattern won't match. Good.

But one subtlety: The fullmatch pattern `(?:[0-9]+[wdhms])(?:\s*[0-9]+[wdhms])*` with re.I. Because [0-9]+ is greedy, for input "1h 30m" it's fine. For input "1h 30m" with a space, the first sequence matches "1h", then group matches space and "30m". For input "1h 30m" with multiple spaces, ok. For input "1h 30m" where there is a space between '1' and 'h'? "1 h30m" fullmatch? first [0-9]+ matches '1', then [wdhms] expects 'h' but sees space -> fail. Good.

Could use manual parsing to avoid regex backtracking? Input likely small. But need robust for huge strings? Regex okay. But if huge with many sequences, okay. Could be adversarial causing catastrophic backtracking? Pattern is linear, no nested quantifiers? `(?:[0-9]+[wdhms])(?:\s*[0-9]+[wdhms])*` has quantifiers but should be okay. [0-9]+ and \s* can backtrack but linear. For a long string of digits without unit, fullmatch may try many? Example "123456789..." no unit: [0-9]+ consumes all, then [wdhms] fails, backtracks one by one? Could be O(n^2) for long digit string. But tests likely not huge. Could implement manual scanner to be safe and precise. But regex simpler. Need consider non-ASCII digits: [0-9] won't match, fullmatch fails. For long non-ASCII digits, fail quickly? maybe.

Manual parse might be more controllable and avoid regex issues with Unicode whitespace? Let's think. We can implement manual for unit form:
- stripped = text.strip()
- if not stripped: ValueError
- if ':' in stripped: parse_clock(stripped)
- else parse_unit(stripped)

parse_unit manual:
i=0; n=len(s); last_rank=-1; total=0; found=False
while i<n:
  # skip whitespace? Since stripped no leading, but between parts. At start of each part, if s[i].isspace(): skip? But need ensure no whitespace within number/unit. We can skip whitespace only when expecting a new sequence.
  while i<n and s[i].isspace(): i+=1 (but if at start? stripped no leading; between ok)
  if i>=n: break? If trailing whitespace stripped, no. But if internal multiple spaces, skip.
  # parse number
  j=i
  while j<n and s[j].isdigit()? Need ASCII only. Use '0' <= s[j] <= '9'.
  if j==i: raise ValueError (unit without number? or invalid char)
  num_str = s[i:j]
  # next char must be unit
  if j>=n: raise ValueError (number without unit)
  unit = s[j].lower()
  if unit not in factors: raise ValueError (unknown unit)
  i = j+1
  # Now after unit, next char can be digit (concatenated next part) or whitespace or end. It cannot be unit? e.g. "1hs" -> after unit h, next char s (unit without number) invalid. Our loop will skip whitespace? It sees not whitespace, goes to parse number, sees s not digit -> ValueError. Good.
  # But if next char is digit, parse next number immediately. If next char is whitespace, skip then parse. If end, ok.
  # Need ensure no extra char like '1h2m3' invalid: after 2m, next '3' number but no unit -> fail.
  # Need enforce order after each.
  rank = rank[unit]; if rank <= last_rank: ValueError; last_rank=rank; total += int(num_str)*factors[unit]; found=True
if not found: ValueError (but stripped nonempty and no colon; if all whitespace? checked; if invalid char maybe raised)
return total

This manual approach avoids regex and can define ASCII whitespace? Use str.isspace() for whitespace. But if we use isspace, non-ASCII whitespace accepted. Could use c in ' \t\n\r\f\v' for ASCII. Which is better? Spec says whitespace. Python's isspace is Unicode. I'd use str.isspace() maybe. But if we use manual, need handle internal whitespace. We can skip any character where c.isspace(). Good.

But manual has a subtle issue: It allows whitespace between any sequences, but also allows whitespace after a unit before next number. Good. It rejects whitespace between number and unit because when parsing number, it stops at non-digit; if that non-digit is whitespace, then j is at whitespace, then expects unit but sees whitespace -> ValueError. Good.

It rejects unit without number: at start of loop after skipping whitespace, if current char is unit (not digit) -> j==i -> ValueError. Good.

It rejects unknown unit: if char not digit and not in factors? Actually after number, if j>=n number without unit; else unit = s[j].lower(); if unit not in factors: ValueError. This rejects e.g. "1x". It also rejects "1h2" because after 1h, next char '2' digit, parse number '2', then j at end -> number without unit. Good.

It rejects mixed forms? If colon in stripped, branch clock, so unit manual not called. If no colon, colon not present. Good.

Need ensure non-ASCII digits: our digit check ASCII. Good.

Need ensure decimal point: "1.5h" -> parse number '1', then unit char '.' not in factors -> ValueError. Good. Negative: "-1h" -> at start, '-' not digit -> ValueError. Good.

Need ensure number without unit: "1" -> parse number, j at end -> ValueError. Unit without number: "h" -> start not digit -> ValueError.

Need enforce order: strictly increasing. Repeated unit: rank equal -> ValueError. Wrong order: e.g. "1m1h": first m rank3, last=3; next h rank2 <=3 -> ValueError. Good.

Need case-insensitive: unit lower.

Potential issue with manual skip whitespace: It will skip whitespace at the top of loop. Suppose input "1h 30m" after parsing 1h, i points to space. Loop top skips space, parse 30m. Good. Suppose input "1h  30m" skip both. Suppose input "1h\n30m" skip newline. Good. Suppose input "1h 30 m" after 1h skip space parse 30, then unit char space? Let's simulate: i at '3', parse number '30' stops at space (j at space). j<n, unit = s[j].lower() = ' ' not in factors -> ValueError. Good.

But if input has whitespace between number and unit but also unit after? "1 h" -> parse number '1' stops at space, unit=' ' invalid. Good.

Need ensure full string consumed. Manual loop ends when i>=n after skipping whitespace? We need after parsing a unit, i = j+1. If there are trailing whitespace, stripped removed, so i==n. If there is invalid char after unit, loop top skips whitespace if any, then parse number; if invalid char not digit -> ValueError. If there is a unit char without number -> ValueError. So consumed. But what if after parsing unit, i points to a whitespace, then end? stripped no trailing, but if internal? e.g. "1h " stripped -> "1h", no issue. If "1h  " stripped -> "1h". If "1h \t" stripped. Good. If we didn't strip, loop would skip and end with found true, but we strip.

Need check if found false. For stripped nonempty no colon, manual will either raise or found. But if stripped consists only of whitespace? checked empty after strip. If stripped consists of invalid char like "x", start not digit -> ValueError. Good.

Clock parse manual:
def _parse_clock(s):
  parts = s.split(':')
  if len(parts) == 2: M:SS
  elif len(parts) == 3: H:MM:SS
  else ValueError
  Need ensure each part nonempty? Regex/digit checks.
  For each field, must be all ASCII digits and no other chars. For MM/SS exactly two digits. For H/M one or more digits.
  Use helper _digits(value, min_len=None, max_len=None): if not value or any not digit: ValueError; if min_len and len<min_len: ValueError; if max_len and len>max_len: ValueError; return int(value)
  For M:SS: M = _digits(parts[0], min_len=1); SS = _digits(parts[1], min_len=2, max_len=2); if SS > 59 ValueError; return M*60+SS
  For H:MM:SS: H = _digits(parts[0], min_len=1); MM = _digits(parts[1], 2,2); SS = _digits(parts[2],2,2); if MM>59 or SS>59 ValueError; return H*3600+MM*60+SS

Need ensure no internal whitespace. Since we branch on stripped, if s contains space, split(':') fields may include spaces; _digits will reject because space not digit. Good. If s has colon and spaces around colons e.g. "1: 30" -> parts ['1',' 30']; _digits rejects. Good. If s has multiple colons "1:2:3:4" len 4 -> ValueError. If s has empty field "1::30" -> _digits('') ValueError. If s has trailing colon "1:30:" -> len 3 with last empty for H:MM:SS? Actually split gives ['1','30','']; len 3, SS empty -> ValueError. Good. If leading colon ":30:00" -> H empty -> ValueError.

Need consider clock form with leading/trailing whitespace: stripped removes. Internal whitespace invalid. Good.

Need consider non-ASCII digits: _digits uses ASCII check. Good.

Need consider Unicode digits like '١' not accepted. Good.

Need consider plus sign: not digit -> ValueError.

Need consider "1:30:00" with MM/SS exactly two. Good.

Need consider "1:030:00" MM len 3 -> ValueError. "1:3:00" MM len1 -> ValueError. "1:30:0" SS len1 -> ValueError.

Need consider "0:05" -> M=0, SS=5 -> 5. "00:05" -> M=0 -> 5. "0:05:00" -> H=0, MM=5, SS=0 -> 300. Good.

Need consider "90:00" -> 5400. "90:00:00" -> 324000? 90h = 324000. Good.

Potential ambiguity: In clock form, H:MM:SS vs M:SS. If len(parts)==2, M can be any, so "1:30" = 90 seconds. If len(parts)==3, H hours. Good.

Need ensure parse_duration(format_duration(n)) == n for every non-negative int. Let's test mentally.
format_duration(0) = "0s". parse unit: number 0 unit s rank4, total 0. Good.
format_duration(1) = "1s". parse 1.
format_duration(59) = "59s". parse.
format_duration(60) = "1m". parse 60.
format_duration(3600) = "1h". parse.
format_duration(86400) = "1d". parse.
format_duration(604800) = "1w". parse.
format_duration(604861) = 1w 1s? 604861-604800=61 => 1m 1s? Actually 61 = 1m 1s, so "1w 1m 1s". parse order w,m,s ok. Inverse.
For any n, components in order. parse accepts. Good.

Need think about parse_duration for unit form with skipped units: "1w1s" ok. "1w 1s" ok. "1w 0s" ok. "0w1s" ok. "1s1w" wrong order invalid. "1w1w" repeated invalid. "1W1D" ok. "1w 1d 1h 1m 1s" ok.

Need think about parse_duration for unit form with zero and order: "0s0s" repeated invalid. "0w0w" invalid. "0w0d" ok. "0w0s" ok.

Need think about number size and int conversion. If number extremely long, int conversion can be huge, maybe memory. But okay. Could be DoS? Not concern. But Python 3.11 has int string conversion limit (4300 digits) by default? Actually sys.set_int_max_str_digits. If input has >4300 digits, int() raises ValueError? In Python 3.11, converting huge digit string to int raises ValueError due to limit. Spec says number one or more ASCII digits, no upper bound. If tests use very large numbers >4300 digits, int() may raise ValueError (which is acceptable? They might expect huge int? Standard library only, but Python's limit could cause failure if they expect arbitrary). Need consider. The requirement parse_duration returns int; for every non-negative int n inverse. If n can have huge number of digits? format_duration for huge int will produce decimal representation maybe >4300 digits for components. parse_duration would call int on those strings. If Python's int max str digits limit is enabled, int("1"*5000) raises ValueError. That would break inverse for large n? But typical tests won't use >4300 digits. But to be robust, we could avoid int conversion limit? Standard library only. We can use sys.set_int_max_str_digits? It's standard library, but changing global state maybe undesirable. Or implement custom decimal conversion? We need return int, so eventually need construct int. If number string > limit, int() may fail. Could use sys.set_int_max_str_digits(0) if available to disable limit. But modifying global setting in module? Could be acceptable? The module should be self-contained. But calling sys.set_int_max_str_digits(0) may fail if not available (Python <3.11) or if not allowed? It's a function in sys. We can conditionally set to 0. But is it allowed? Standard library. However, changing global int conversion limit might have security implications but for module okay? The prompt says standard library only, no restrictions. But maybe tests expect no global side effects? Could avoid by parsing numbers manually to int without hitting limit? But to return int, we need build int. We can build int from string using iterative arithmetic: int_value = 0; for c in num_str: int_value = int_value*10 + ord(c)-48. This bypasses int max str digits limit. For huge numbers, time O(n^2) due to big int multiplication by 10 each digit? Actually multiplying big int by 10 each digit is O(n^2) total for n digits, but int() is optimized. For typical sizes okay. For huge, maybe slow. Could use int() for short, manual for long? But need robust. Since format_duration inverse for every non-negative int theoretically includes arbitrarily large ints; Python int can represent but converting decimal string of >4300 digits with int() may fail. We can implement a helper _ascii_int(s) that uses int(s) if len(s) < sys.get_int_max_str_digits() maybe, else manual or set limit. But manual for very long could be slow but acceptable? If tests include 10000 digits, manual O(n^2) maybe too slow. Better use sys.set_int_max_str_digits(0) if available. But global side effect. Alternatively use int.from_bytes? Need decimal string to int. Could parse in chunks to avoid limit and maintain O(n^2?) We can parse chunks of e.g. 9 digits using int(chunk) (chunk below limit) and accumulate: result = result * 10**chunk_len + int(chunk). This uses int() on small chunks, bypasses limit, and is O(number of chunks * big int size) maybe similar to manual but with larger base 10^9, faster. For a decimal string of length L, process in chunks of 9 from left: result = result * 10**chunk_len + int(chunk). This avoids max str digits because each chunk <=9. It is O((L/9)^2?) Big int multiplication by 10^9 each step, number of limbs grows; total O(n^2) in limbs but with base 10^9 chunks, okay for moderate. For 10000 digits, ~1111 steps, big int size 10000 digits, multiplication by small int (10^9) is O(size), total O(n^2/9) maybe okay? 1111*~111

## content


