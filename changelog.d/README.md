# Changelog fragments

Every pull request that changes an existing file or drawing adds **one small file here**,
instead of editing `CHANGELOG.md`. Two pull requests then never conflict in the changelog.
`CHANGELOG.md` itself is only touched by the gather script (see below).

## What to write
A file named `<object>-<short-topic>.md`, for example `window-sliding-glass-outline.md`:

```
date: 2026-12-27
- **window-sliding 0.2.5, elevation only:** the outline of the glass was drawn dashed ...
```

- Line 1 is `date: YYYY-MM-DD` (the day of the pull request).
- The rest is the bullet exactly as it would stand in `CHANGELOG.md`: one paragraph, starting
  `- **object version, what changes:** ...`. Say what changed, in which views (3D, plan,
  section, IFC) and what stays the same, as the existing entries do.
- Options that are off by default and new objects are not listed (same rule as before).
- One fragment per object changed. Several fragments in one pull request are fine, but the
  library still takes one object per pull request.

The pull request description still needs its `Intended changes:` line (the "what changed" check).

## Gathering
`just changelog` (`python3 ci/changelog.py gather`) moves every fragment into `CHANGELOG.md`
under its date (newest date first; inside a date, the newest fragment first) and deletes the
fragment files. Run it by hand at a release or when the changelog should be brought up to date,
in its own pull request. `just changelog-check` (also part of `just check`) only checks that
each fragment has the right shape.
