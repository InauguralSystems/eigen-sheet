from pathlib import Path
p = Path('/home/jon/src/wt/es103/sheet.eigs')
s = p.read_text()
start = s.index('# Split a code into sections of symbols')
end = s.index('\ndefine _fc_is_del', start)
old = s[start:end]
inner_start = old.index('        elif ch == "[" and starting == 1:')
inner_end = old.index('    local scanned_index is len of secs')
inner = old[inner_start:inner_end]
inner = inner.replace('        elif ch == "[" and starting == 1:', '        elif ch == "[" and starting == 1:', 1)
inner = inner.replace('            if (len of secs) == 3 or colour == 1 or locale == 1 or j + 1 >= n or (char_at of [code, j + 1]) == ";":', '            if k == 3 or colour == 1 or locale == 1 or j + 1 >= n:')
inner = inner.replace('if (len of secs) == 3:', 'if k == 3:')
inner = inner.replace('                if j >= n:\n                    return null\n                append of [cur, _fc_sym of ["str", substr of [code, i + 1, j - i - 1]]]\n                i is j + 1', '                # Next_Symbol keeps an unclosed quote at EOF; RemoveQuotes\n                # strips only a pair (zforscan.cxx:938-944,3259-3277).\n                if j >= n:\n                    append of [cur, _fc_sym of ["str", substr of [code, i, n - i]]]\n                    i is n\n                else:\n                    append of [cur, _fc_sym of ["str", substr of [code, i + 1, j - i - 1]]]\n                    i is j + 1')
inner = inner.replace('                if i + 1 >= n:\n                    return null', '                if i + 1 >= n:\n                    # SsGetChar at EOF leaves the single backslash intact.\n                    append of [cur, _fc_sym of ["str", ch]]\n                    i is n\n                    mutable_last is ch\n                    continue')
inner = inner.replace('ch == "$" or ch == "+"', 'ch == ";" or ch == "$" or ch == "+"')
inner = '\n'.join('    ' + line if line else line for line in inner.split('\n'))
prefix = '''# ImpNextSymbol's section boundaries are a separate pass from token escapes.
# EVERY quote toggles (zformat.cxx:1677-1680,1809-1833); only semicolons
# consult IsCombiningSymbol's odd contiguous run of * / backslash / _
# (:1480-1497). This is independent of tests/format_code_verdict.py.
define _fc_split(code) as:
    local parts is []
    local start is 0
    local quoted is 0
    for i in range of (len of code):
        local ch is char_at of [code, i]
        if ch == "\\\"":
            quoted is 1 - quoted
        elif ch == ";" and quoted == 0:
            local j is i - 1
            local combining is 0
            loop while j >= 0:
                local prev is char_at of [code, j]
                if prev != "*" and prev != "\\\\" and prev != "_":
                    break
                combining is 1 - combining
                j is j - 1
            if combining == 0:
                append of [parts, substr of [code, start, i - start]]
                start is i + 1
    append of [parts, substr of [code, start, (len of code) - start]]
    if (len of parts) > 4:
        return null
    return parts

# Next_Symbol scans each already separated body (zforscan.cxx:758-1014).
# Quotes end at the next quote; backslashes consume one character ONLY
# outside quotes (:823-832,933-944). Neither operation moves a boundary.
define _fc_lex(original) as:
    if (len of original) == 0:
        return null
    local parts is _fc_split of original
    if parts == null:
        return null
    local secs is []
    local cur is []
    local mutable_last is ""
    local hide is 0
    for k in range of (len of parts):
        local code is parts[k]
        local n is len of code
        cur is []
        local i is 0
        local starting is 1
        local colour is 0
        local locale is 0
        if k > 0:
            mutable_last is ";"
        loop while i < n:
            local ch is char_at of [code, i]
            # SsStart strips only U+0020 (:1698-1702).
            if starting == 1 and ch == " ":
                i is i + 1
'''
suffix = '''        append of [secs, cur]
    local scanned_index is (len of parts) - 1
    # :1252 tests the ORIGINAL final character, even if that semicolon
    # was part of a quoted string or consumed by a combining control.
    if (len of cur) > 0 and (char_at of [original, (len of original) - 1]) == ";" and (len of secs) < 4:
        append of [secs, []]
    if scanned_index == 3 and parts[3] == "" and (char_at of [original, (len of original) - 1]) == ";":
        hide is 1
    # #83510 reads the mutated buffer's final character (:1271).
    if scanned_index == 2 and mutable_last == ";" and ((char_at of [original, (len of original) - 1]) != ";" or (len of cur) > 0):
        hide is 1
    return {"raw": secs, "hide": hide}
'''
s = s[:start] + prefix + inner + suffix + s[end:]
p.write_text(s)
print('SPLIT-EDIT-DONE')
