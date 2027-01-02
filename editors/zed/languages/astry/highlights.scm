[(line_comment) (block_comment)] @comment
(string) @string
(escape) @string.escape
(character) @string
(integer) @number
(float) @number
(boolean) @boolean
(label) @label

[
  "mod" "use" "let" "const" "fn" "ext" "own" "return" "if" "else" "loop" "while" "for" "in"
  "break" "continue" "match" "enum" "struct" "type" "apply" "operator" "pub" "pri" "as" "and" "or" "xor"
  "not" "AND" "OR" "XOR" "NOT" "SHL" "SHR" "wrap" "saturate" "checked" "trusted"
  "require" "ensure" "from" "unsafe" "raw" "alloc" "free" "resize" "reorder" "None"
] @keyword

"self" @variable.special

[
  "->" "|->" ".." "..=" "&&" "||" "|" "~~" "=" "+=" "-=" "*=" "/=" "%=" "AND=" "OR=" "XOR="
  "SHL=" "SHR=" "==" "!=" "<=" ">=" "<" ">" "^" "?" "&" "!" "+" "-" "*" "/" "%"
] @operator

["(" ")" "[" "]" "{" "}"] @punctuation.bracket
(angles ["<" ">"] @punctuation.bracket)
(index ["." "<" ">"] @punctuation.bracket)
["," ";" "::" "."] @punctuation.delimiter

((identifier) @variable
  (#not-match? @variable "^[A-Z]"))
((identifier) @type
  (#match? @type "^[A-Z]([A-Za-z0-9]*[a-z][A-Za-z0-9]*)?$"))
((identifier) @constant
  (#match? @constant "^[A-Z][A-Z0-9_]+$"))

(module_path (identifier) @namespace)
(module_path "/" @punctuation.delimiter)
(imported alias: (identifier) @namespace)
((imported import: (identifier) @function)
  (#match? @function "^[a-z_]"))
((qualifier (identifier) @namespace)
  (#match? @namespace "^[a-z_]"))
((qualifier (identifier) @type.builtin)
  (#any-of? @type.builtin
    "i8" "i16" "i32" "i64" "isize" "u8" "u16" "u32" "u64" "usize" "f32" "f64" "bool" "char" "str" "String"))

(type type: (identifier) @type)
(cast type: (identifier) @type)
((type type: (identifier) @type.builtin)
  (#any-of? @type.builtin
    "i8" "i16" "i32" "i64" "isize" "u8" "u16" "u32" "u64" "usize" "f32" "f64" "bool" "char" "str" "String"))
((cast type: (identifier) @type.builtin)
  (#any-of? @type.builtin
    "i8" "i16" "i32" "i64" "isize" "u8" "u16" "u32" "u64" "usize" "f32" "f64" "bool" "char" "str" "String"))

(attributes ["![" "]"] @attribute)
(attribute name: (identifier) @attribute)
(struct name: (identifier) @type)
(enum name: (identifier) @type)
(second_name name: (identifier) @type)
(apply name: (identifier) @type)
(variant name: (identifier) @constant @variant)
(field name: (identifier) @property)
(parameter name: (identifier) @variable.parameter)
((path name: (identifier) @constant @variant)
  (#match? @variant "^[a-z_]"))
(member name: (identifier) @property)
(call name: (identifier) @function)
((call name: (identifier) @keyword) (#eq? @keyword "embed"))
((path (qualifier (identifier) @_type) .
  [name: (identifier) @constant @variant (call name: (identifier) @constant @variant)])
  (#match? @_type "^[A-Z]")
  (#match? @constant "^[A-Z]"))
(function name: (identifier) @function)
(operator name: (symbol) @function)
