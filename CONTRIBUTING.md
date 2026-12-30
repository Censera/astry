# Contributing to Astry

Contributions to Astry are welcome.

Astry is an evolving systems programming language. Its syntax, semantics, and implementation may change as development progresses.

Contributions do not require an implementation. Code reviews, issue reports, suggestions, design discussions, and documentation improvements are equally valid ways to contribute.

## Contribution direction

Contributions should preserve the relationship between abstraction, precision, and control established by the language.

### Safety

Astry is safe by default. A contribution must keep these rules:

- Checks stay on unless the compiler can prove that they are not needed, or the programmer chooses another behavior in the code.
- An operation that can cause undefined behavior requires `unsafe`.
- The compiler rejects incorrect code with an error that helps to correct it. It does not leave the mistake to the programmer.

### Language features

New syntax and language features are not prohibited, but their introduction is discouraged unless existing mechanisms cannot adequately express the intended behavior.

Before proposing a new feature:

- Check whether existing language constructs can provide the same functionality.
- Consider whether a library can implement the behavior.
- Consider the effect on language consistency and implementation complexity.

Improvements to existing mechanisms are preferred over additions.

### Abstraction and control

Contributions should preserve the ability to work at different levels of abstraction without imposing unnecessary complexity.

- Higher-level usage should not require dealing with low-level implementation details unnecessarily.
- Lower-level operations should expose meaningful control over representation and behavior.
- Additional precision should provide information or control that was previously unavailable.
- Avoid introducing abstractions that unnecessarily restrict access to underlying behavior.

Greater control should not require unnecessary verbosity.

### Extensibility

The language should provide mechanisms that allow functionality to be defined and composed outside the language core.

Libraries, runtimes, and other components should be able to define their own domain-specific behavior and execution models without requiring dedicated language support.

### Compiler behavior

The compiler is responsible for preserving and enforcing Astry's language semantics.

- Do not rely on backend behavior to define language semantics.
- Ensure that generated code preserves the behavior established by the language.
- Keep language rules independent of backend-specific implementation details.
- Verify that optimizations preserve the behavior that the language defines.

Backend capabilities should be used to implement language behavior, not replace its definition.

## Areas of contribution

Contributions may include:

- **Code review:** Identifying bugs, inconsistencies, and implementation problems.
- **Bug fixes:** Correcting unexpected behavior and addressing existing issues.
- **Testing:** Improving test coverage and identifying regressions.
- **Documentation:** Correcting inaccuracies and improving explanations.
- **Tooling:** Improving editor integrations and development tools.
- **Suggestions:** Proposing improvements without providing an implementation.
- **Language design:** Discussing changes to existing mechanisms, syntax, and semantics.

## Issues and suggestions

Use the [GitHub issue tracker](https://github.com/Censera/astry/issues) to report problems, discuss potential improvements, and submit suggestions.

An implementation is not required when opening an issue.

A problem report should include:

- The output of `astry --version` and the operating system.
- The smallest program that shows the problem.
- The expected and the actual behavior.

Suggestions should explain their intended purpose and how they relate to existing language behavior.

## Code contributions

The existing codebase is open to modification. Contributors may modify, reorganize, replace, or extend existing implementations when appropriate.

Changes should:

- Preserve existing behavior unless modification is intentional.
- Avoid unnecessary dependencies and complexity.
- Include relevant tests when applicable.
- Update documentation when behavior or implementation details change.

The project follows these conventions:

- The source of the compiler uses only features of the last release, because the last release builds it.
- Lines have at most 100 characters.
- Comments are rare, and explain only what the code cannot show.

See the [development documentation](https://astry.censera.space/development/) for build instructions, testing procedures, and compiler development information.

## Use of language models

The use of language models and automated coding agents is permitted, but their use is not encouraged.

Astry is a new language with limited representation in external training data. Generated code, syntax, and explanations may be outdated, incorrect, or based on behavior that does not exist in the current implementation.

Contributors using these tools must:

- Check generated code against the latest compiler, implementation, and documentation.
- Review generated changes critically, including their design, correctness, and consistency with existing code.
- Understand the purpose and behavior of every submitted change.
- Examine generated tests to ensure they test meaningful behavior and cover relevant cases.
- Take full responsibility for the correctness and quality of their submissions.

Every pull request and issue needs a person who has reviewed it, can explain it, and answers questions about it. Submissions that an agent opens on its own, and repeated submissions without this review, are closed without a review.

## Pull requests

The `entry` branch holds the last released state. Development happens on a branch named after the next version, such as `0.1.4`. Open pull requests against that branch.

Run the tests with the changed compiler before opening a pull request:

```sh
tests/all.sh <compiler>
```

Pull requests should:

- Describe the changes and their purpose.
- Explain relevant implementation decisions.
- Include applicable tests or verification results.
- Avoid unrelated modifications.

For substantial changes to language semantics or compiler architecture, discussing the proposal through an issue before implementation is recommended.

## Documentation

Documentation contributions should follow the structure, terminology, and conventions used throughout the [Astry documentation](https://astry.censera.space/).

Examples must reflect current language syntax and actual compiler behavior.

## License

Astry is licensed under the [Apache License 2.0](LICENSE). Contributions are submitted under the same license.
