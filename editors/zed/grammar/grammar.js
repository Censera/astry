const list = item => seq(repeat(seq(item, ',')), optional(item));

module.exports = grammar({
  name: 'astry',

  word: $ => $.identifier,

  extras: $ => [/\s/, $.line_comment],

  rules: {
    source_file: $ => repeat(choice($._item, $._token)),

    _item: $ => choice(
      $.attributes, $.module_line, $.use_line, $.function, $.struct, $.enum, $.apply,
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
      'fn',
      field('name', $.identifier),
      $.parameters,
      optional($.type),
      repeat($.condition),
      optional($.block),
    )),

    parameters: $ => seq('(', list($.parameter), ')'),

    parameter: $ => seq(field('name', choice($.identifier, 'self')), optional('own'), $.type),

    condition: $ => seq(choice('require', 'ensure', 'promise'), $.block),

    struct: $ => seq('struct', field('name', $.identifier), $.fields),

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
      repeat(choice($._visibility, $.function)),
      '}',
    ),

    _visibility: _ => choice('pub', 'pri'),

    type: $ => prec.right(choice(
      seq('^', optional('const'), $.type),
      seq($._type_path, repeat(choice($.brackets, $.angles))),
    )),

    _type_path: $ => seq(repeat($.qualifier), field('type', $.identifier)),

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
      $.identifier,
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
      'ext', 'return', 'if', 'else', 'loop', 'while', 'in', 'break', 'continue', 'match',
      'wrap', 'checked', 'and', 'or', 'xor', 'not', 'AND', 'OR', 'XOR', 'NOT', 'SHL', 'SHR',
      'self', '_',
      '..=', '..', '->', '&&', '||', '|', '~~', '=', '+=', '-=', '*=', '/=', '%=',
      'AND=', 'OR=', 'XOR=', 'SHL=', 'SHR=', '==', '!=', '<=', '^', '&', '!',
      '+', '-', '*', '/', '%', ',', ';',
    ),

    binding: $ => prec.right(seq(
      choice('let', 'const'),
      field('name', $.identifier),
      optional($.type),
    )),

    loop_variable: $ => seq('for', field('name', choice($.identifier, '_'))),

    cast: $ => seq('as', repeat(seq('^', optional('const'))), $._type_path),

    path: $ => prec.right(seq(
      repeat1($.qualifier),
      choice(field('name', $.identifier), $.call),
    )),

    call: $ => prec.right(1, seq(field('name', $.identifier), $.parentheses)),

    member: $ => prec.right(seq('.', choice(field('name', $.identifier), $.call))),

    boolean: _ => choice('true', 'false'),

    integer: _ => token(choice(/0x[0-9a-fA-F_]+/, /[0-9][0-9_]*/)),

    float: _ => token(choice(
      /[0-9][0-9_]*\.[0-9][0-9_]*([eE][+-]?[0-9][0-9_]*)?/,
      /[0-9][0-9_]*[eE][+-]?[0-9][0-9_]*/,
    )),

    string: $ => seq(
      '"',
      repeat(choice(token.immediate(prec(1, /[^"\\\n]+/)), $.escape)),
      token.immediate('"'),
    ),

    escape: _ => token.immediate(/\\[nrt0\\"']/),

    character: _ => token(seq("'", choice(/[^'\\\n]/, /\\[nrt0\\"']/), "'")),

    label: _ => token(/'[A-Za-z_][A-Za-z0-9_]*/),

    identifier: _ => /[A-Za-z_][A-Za-z0-9_]*/,

    line_comment: _ => token(/\/\/[^\n]*/),
  },
});
