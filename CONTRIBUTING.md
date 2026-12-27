# Contributing

Thanks for your interest. This is a small personal project, so the rules are short.

1. **Never commit a key.** Keys belong in `.env`, which git ignores. If one is ever committed, revoke it first.
2. **Label simulated data.** Never present a simulated number as a real result.
3. **Write your own code.** Don't paste code from a company or another project.
4. **Test your change.** Add or update a test, then run `pytest`.
5. **Keep it dependency-free** unless there's a good reason.

New test cases go in `examples/` as JSON, with an expected label and a `must_not_invent` list. The most useful cases are ones that could catch a real failure, such as an urgent message that sounds calm.
