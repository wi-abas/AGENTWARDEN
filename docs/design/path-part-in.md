# Design: `path_part_in`, deny a file or folder name anywhere in a path

## Problem

A rule that denies `.env` compares the whole text: `eq ".env"` stops `.env` but not
`config/.env` or `/Users/me/project/.env`. `endswith "/.env"` misses a bare `.env`.
`contains ".env"` works, but catches `.envrc` and `my.env.example` too, and can't say
"a folder named `.ssh`" without also matching `.sshd`. People write the first form, it
looks right, and it protects almost nothing. The last security audit lists this as open.

## Approach

A new condition op, `path_part_in`: true when **one part of the path between slashes**
(a folder name or the file name) is one of the listed names.

```json
{ "id": "no-secrets", "tool": "fs.read_text_file", "effect": "deny",
  "when": [{ "arg": "path", "op": "path_part_in",
             "value": [".env", ".ssh", ".aws", "id_rsa"], "ignore_case": true }] }
```

- `.env`, `config/.env`, `/home/me/.ssh/id_ed25519`, `.ssh/` all match.
- `.envrc`, `.env.local`, `my.ssh.txt` don't (list them if you mean them).
- `value`: a list of 1–100 names. A name can't hold `/` or `\`, can't be empty and can't
  be made only of dots and spaces (`.`, `..`): those can never be a part.
- `ignore_case` works like everywhere else (all three case readings must agree).

### Not in `allow` rules

Like `contains`, it's a tripwire, not a fence: `allow when path_part_in ["src"]` would
allow `/etc/src/shadow`. The policy loader refuses it in `allow` rules; use `startswith`
to allow a folder.

### Fail closed

The argument must be a plain path, or the whole request is denied (the same rules
`startswith` uses for paths, so nothing new to learn):

- Not text → denied.
- Hidden or look-alike characters → denied (`_check_unicode`).
- Not a clean path: `//`, `.` or `..` parts, backslashes, any `%`-escape, edge spaces,
  a NUL byte → denied. So `config//.env`, `a/../.env`, `config\.env`, `config/%2eenv`
  can't dodge the rule by being read differently by the tool.
- A URL (`://`) → denied: use `host_in` for URLs.
- A Windows short name (`ENV~1`) → denied.
- Each part is compared as written **and** as a file system reads it (trailing dots and
  spaces dropped, `name:stream` and `name::$DATA` read as `name`). If the two answers
  differ, the request is denied: `.env.`, `.env::$DATA` and `.env ` don't dodge `.env`.

## Threat model

An agent that wants to read or write a secret file and tries to spell its path so the
rule doesn't see the name: nested folders, extra slashes, dot segments, encodings,
Windows spellings, case, Unicode look-alikes. Each of those is either seen through or
denies the request.

## What it doesn't cover

- **Symlinks and hard links.** `notes.txt` may be a link to `.env`. Warden only sees text.
- **Other names for the same file.** `.env.local`, `env`, `.ENV` without `ignore_case`
  are different names; the rule lists names, not meanings.
- **Windows paths with backslashes** are denied, not checked (same as `startswith`).
- **Lists of paths** (`read_multiple_files`'s `paths`): conditions never look inside lists.
  Keep such tools denied.
- **Relative paths resolve against an unknown folder.** `path_part_in` doesn't need the
  folder, but an allow rule with `startswith` still needs absolute paths.
