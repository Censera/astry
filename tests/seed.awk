function literal(path,    line, result, status, i, ch) {
    result = "\""
    while ((status = getline line < path) > 0) {
        for (i = 1; i <= length(line); i++) {
            ch = substr(line, i, 1)
            if (ch == "\\" || ch == "\"") result = result "\\"
            result = result ch
        }
        result = result "\\n"
    }
    close(path)
    if (status < 0) exit 1
    return result "\""
}

match($0, /embed\("\.\.\/[^"]+"\)/) {
    path = substr($0, RSTART + 10, RLENGTH - 12)
    $0 = substr($0, 1, RSTART - 1) literal(path) substr($0, RSTART + RLENGTH)
}

{ print }
