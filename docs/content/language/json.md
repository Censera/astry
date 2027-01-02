+++
title = "JSON"
description = "Parse JSON text and serialize values with std/json."
weight = 25
+++

Use `json::parse(text)` to read one JSON value from a `str` and `json::stringify(value)` to write compact JSON. Neither function needs a file. To read JSON from disk, use [std/fs](@/language/fs.md) and check the bytes with [is_utf8()](@/language/text.md#utf-8-and-byte-arrays) before converting them to text.

## Parsing

`parse` returns `ParseResult::ok(value)` on success or `ParseResult::failed(at)` on invalid input. The offset is the zero-based byte position where parsing detected the problem. It can equal the input length if the text ends early.

```astry
use std/json { ParseResult, parse, stringify }

fn main() {
    let text = "{ \"name\": \"Astry\", \"versions\": [1, 2] }"
    match parse(text) {
        ParseResult::ok(value) -> println(stringify(value)),
        ParseResult::failed(at) -> println("Invalid JSON at byte {}", at)
    }
}
```

```terminal
$ astry run main.ay
{"name":"Astry","versions":[1,2]}
```

Whitespace is allowed around the value. Extra values, comments, trailing commas, invalid escapes and unpaired UTF-16 surrogates fail. The parser accepts up to 128 nested arrays and objects.

## Values

| Variant | Contents |
| --- | --- |
| `Value::null` | JSON null |
| `Value::boolean(flag)` | A `bool` |
| `Value::number(text)` | The original number as a `str` |
| `Value::string(text)` | A decoded `str` |
| `Value::array(items)` | A `Value<>` in input order |
| `Value::object(members)` | A `Member<>` in input order, including duplicate keys |

Each `Member` has a `key` of type `str` and a `value` of type `Value`. Match the variant before reading its contents.

```astry
use std/json { ParseResult, Value, parse, stringify }

fn show(value Value) {
    match value {
        Value::object(fields) -> {
            for field in fields {
                println("{} = {}", field.key, stringify(field.value))
            }
        },
        _ -> println("Expected an object")
    }
}

fn main() {
    match parse("{\"id\":9007199254740993}") {
        ParseResult::ok(value) -> show(value),
        ParseResult::failed(at) -> println("Invalid JSON at byte {}", at)
    }
}
```

```terminal
$ astry run main.ay
id = 9007199254740993
```

Keeping a number as text preserves large integers, trailing zeros and exponents. Use [text conversions](@/language/text.md#parsing-values) only when the number fits the target type.

## Serialization

`stringify` borrows the value and returns a new `str`. It escapes quotes, backslashes and control characters in both keys and strings.

```astry
use std/json { Member, Value, stringify }

fn main() {
    let count = 3
    let fields = <
        Member { "count", Value::number(count.to_str()) },
        Member { "label", Value::string("one\ntwo") },
        Member { "ready", Value::boolean(true) }
    >
    println(stringify(Value::object(fields)))
}
```

```terminal
$ astry run main.ay
{"count":3,"label":"one\ntwo","ready":true}
```

For manually constructed values, `stringify` stops the program if nesting exceeds 128 levels or a `Value::number` contains anything other than a single JSON number. This excludes NaN, infinity, leading plus signs and surrounding whitespace. Parse untrusted input with `json::parse` first.
