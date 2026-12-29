const list = item => seq(repeat(seq(item, ',')), optional(item));

module.exports = grammar({
  name: 'astry',

  word: $ => $.identifier,

  extras: $ => [/\s/, $.line_comment, $.block_comment],

  externals: $ => [$.block_comment, $._inside_text, $._recovery],

  conflicts: $ => [[$.type_sources]],

  rules: {
    source_file: $ => repeat(choice($._item, $._token)),

    _item: $ => choice(
      $.attributes, $.module_line, $.use_line, $.function, $.struct, $.enum, $.apply,
      $.second_name,
    ),

    attributes: $ => seq('![', list($.attribute), ']'),

    attribute: $ => seq(
      field('name', $.identifier),
      optional(choice($.parentheses, $.block)),
    ),

    module_line: $ => seq('mod', $.module_path),

    use_line: $ => prec.right(seq(
      'use',
      choice(seq('{', list($.imported), '}'), $.imported),
    )),

    imported: $ => prec.right(seq($.module_path, optional(choice(
      seq('as', field('alias', $.identifier)),
      seq('{', list(field('import', $.identifier)), '}'),
    )))),

    module_path: $ => prec.right(seq($.identifier, repeat(seq('/', $.identifier)))),

    function: $ => prec.right(seq(
      optional('ext'),
      'fn',
      field('name', $.identifier),
      $.parameters,
      optional(seq($.type, optional(alias($.type_sources, $.sources)))),
      repeat($.condition),
      optional($.block),
    )),

    sources: $ => prec.right(seq(
      'from', $.identifier, repeat(seq(',', $.identifier)),
    )),

    parameters: $ => seq('(', list($.parameter), ')'),

    parameter: $ => seq(field('name', choice($.identifier, 'self')), optional('own'), $.type),

    condition: $ => seq(choice('require', 'ensure'), $.block),

    struct: $ => prec.right(seq(
      optional('ext'), 'struct', field('name', $.identifier), optional($.fields),
    )),

    second_name: $ => prec.right(seq(
      'type', field('name', $.identifier), '=', $.type, optional(';'),
    )),

    fields: $ => seq('{', list($.field), '}'),

    field: $ => seq(optional($._visibility), field('name', $.identifier), $.type),

    enum: $ => seq('enum', field('name', $.identifier), '{', list($.variant), '}'),

    variant: $ => seq(
      optional($._visibility),
      field('name', $.identifier),
      optional(choice(seq('(', list($.type), ')'), $.fields)),
    ),

    apply: $ => seq(
      'apply',
      field('name', $.identifier),
      '{',
      repeat(choice($._visibility, $.function, $.operator)),
      '}',
    ),

    operator: $ => prec.right(seq(
      'operator',
      field('name', alias(choice('+', '-', '*', '/', '%'), $.symbol)),
      $.parameters,
      $.type,
      repeat($.condition),
      $.block,
    )),

    _visibility: _ => choice('pub', 'pri'),

    type: $ => prec.right(choice(
      seq(choice($.raw_pointer, '^'), optional('const'), $.type),
      seq('?', $.type),
      seq(
        choice($.raw_function, 'fn'), repeat(choice($.brackets, $.angles)), $.type_list,
        optional(seq($.type, optional(alias($.type_sources, $.sources)))),
      ),
      seq($._type_path, repeat(choice($.brackets, $.angles))),
    )),

    type_sources: $ => seq('from', $.identifier, repeat(seq(',', $.identifier))),

    type_list: $ => seq('(', list(choice(
      seq(optional('own'), $.type),
      seq(field('name', $.identifier), optional('own'), $.type),
    )), ')'),

    _type_path: $ => seq(repeat($.qualifier), field('type', choice(
      $.identifier, alias('raw', $.identifier),
    ))),

    qualifier: $ => prec(1, seq(choice($.identifier, 'self'), '::')),

    angles: $ => seq('<', repeat(choice($._plain, $.index, '<')), '>'),

    block: $ => seq('{', repeat($._token), '}'),
    parentheses: $ => seq('(', repeat($._token), ')'),
    brackets: $ => seq('[', repeat($._token), ']'),

    _token: $ => choice($._plain, $.index, '<', '>', '>='),

    index: $ => prec(1, seq('.', '<', repeat(choice($._plain, $.index, '<')), '>')),

    _plain: $ => choice(
      $.binding,
      $.loop_variable,
      $.cast,
      $.path,
      $.call,
      $.member,
      $._name,
      $.block,
      $.parentheses,
      $.brackets,
      $.integer,
      $.float,
      $.string,
      $.character,
      $.label,
      $.boolean,
      $._visibility,
      $.memory_action,
      $.raw_pointer,
      'return', 'if', 'else', 'loop', 'while', 'break', 'continue', 'match',
      'wrap', 'saturate', 'checked', 'trusted', 'unsafe', 'alloc', 'own', 'None',
      'and', 'or', 'xor', 'not', 'AND', 'OR', 'XOR', 'NOT', 'SHL', 'SHR',
      'self', '_',
      '..=', '..', '->', '|->', '&&', '||', '|', '~~', '=', '+=', '-=', '*=', '/=', '%=',
      'AND=', 'OR=', 'XOR=', 'SHL=', 'SHR=', '==', '!=', '<=', '^', '&', '!',
      '+', '-', '*', '/', '%', ',', ';',
    ),

    binding: $ => prec.right(seq(
      choice('let', 'const'),
      field('name', choice($.identifier, 'self')),
      optional(choice($.type, '^')),
    )),

    loop_variable: $ => prec.right(seq(
      'for', field('name', choice($.identifier, '_')), optional('in'),
    )),

    memory_action: $ => prec(2, seq(
      choice('free', 'resize'),
      choice($.identifier, 'self', 'None'),
    )),

    raw_pointer: _ => prec(2, seq('raw', '^')),

    raw_function: _ => prec(2, seq('raw', 'fn')),

    cast: $ => prec.right(seq('as', choice(
      seq(repeat(choice($.raw_pointer, '^', 'const')), $._type_path),
      seq(choice($.raw_function, 'fn'), $.type_list, optional($.type)),
    ))),

    path: $ => prec.right(seq(
      repeat1($.qualifier),
      choice(field('name', $._name), $.call),
    )),

    call: $ => prec.right(1, seq(
      field('name', $._name),
      $.parentheses,
    )),

    _name: $ => choice($.identifier, alias(choice('free', 'resize', 'raw'), $.identifier)),

    member: $ => prec.right(seq('.', choice(field('name', $._name), $.call))),

    boolean: _ => choice('true', 'false'),

    integer: _ => token(choice(/0x[0-9a-fA-F_]+/, /[0-9][0-9_]*/)),

    float: _ => token(choice(
      /[0-9][0-9_]*\.[0-9][0-9_]*([eE][+-]?[0-9][0-9_]*)?/,
      /[0-9][0-9_]*[eE][+-]?[0-9][0-9_]*/,
    )),

    string: $ => seq(
      '"',
      repeat(choice(token.immediate(prec(1, /[^"\\\n]+/)), $.escape, $._inside_text)),
      token.immediate('"'),
    ),

    escape: _ => token.immediate(/\\[nrt0\\"']/),

    character: _ => token(seq("'", choice(/[^'\\\n]/, /\\[nrt0\\"']/), "'")),

    label: _ => token(/'[A-Za-z_][A-Za-z0-9_]*/),

    identifier: _ => /[A-Za-z_][A-Za-z0-9_]*/,

    line_comment: _ => token(/\/\/[^\n]*/),
  },
});
