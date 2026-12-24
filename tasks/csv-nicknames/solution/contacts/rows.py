"""Read and write one line of CSV."""


def write_row(fields):
    out = []
    for f in fields:
        if "," in f or '"' in f:
            f = '"' + f.replace('"', '""') + '"'
        out.append(f)
    return ",".join(out)


def read_row(line):
    fields, current, quoted, i = [], "", False, 0
    while i < len(line):
        ch = line[i]
        if ch == '"':
            if quoted and line[i + 1 : i + 2] == '"':
                current += '"'
                i += 1
            else:
                quoted = not quoted
        elif ch == "," and not quoted:
            fields.append(current)
            current = ""
        else:
            current += ch
        i += 1
    fields.append(current)
    return fields
