# promptdiff

`promptdiff` compares two prompt revisions line by line. It normalizes
bullets, casing, and repeated whitespace before matching, so a reworded
instruction becomes a changed line. Removed constraint lines are listed
separately.

## Behavior

- Lines are matched with a sequence matcher after bullet markers and case
  are normalized.
- Matching ignores leading list markers and collapses internal whitespace.
- Removed constraints use a small vocabulary: must, never, always, only,
  required, do not, shall, cannot, at least, no more than.
- `--json` emits the same report as structured data.
- Exit status is `2` only with `--fail-on-removed-constraint` when at
  least one constraint line disappears.

## Usage

```sh
python -m promptdiff.cli prompts/v1.md prompts/v2.md
```

Sample output:

```text
~ old:3 -> new:3
  - Must answer in JSON.
  + Answer in JSON.

removed constraints:
! Must answer in JSON.
```

For JSON output:

```sh
python -m promptdiff.cli prompts/v1.md prompts/v2.md --json
```

## Caveats

The matcher is line-oriented. Reflowing a paragraph without changing its
wording still appears as a change. Blank lines are ignored. Without the
fail flag, removed constraints are reported but the exit status stays 0.

## Tests

```sh
python -m unittest discover -s tests -v
```
